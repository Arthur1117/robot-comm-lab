import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from robot_comm_lab.config import ProjectConfig
from robot_comm_lab.workbench import template, Workspace, workspace_report
from robot_comm_lab.editor import joint_rows, apply_rows
from robot_comm_lab.network import Ethernet, udp_wire_bytes, ethernet_budget
from robot_comm_lab.simulation import simulate, SimOptions
from robot_comm_lab.scheduling import screen
from robot_comm_lab.mock_sdk import MockCodec, JointCommand, VirtualJoint, LabError, virtual_demo
from robot_comm_lab.replay import parse_log, jsonl

@pytest.mark.parametrize('name,count,buses',[('26轴六路参考',26,6),('26轴四路比较',26,4),('12轴下肢参考',12,2)])
def test_templates_roundtrip(name,count,buses):
    ws=template(name)
    assert len(ws.can.joints)==count and len(ws.can.buses)==buses
    assert Workspace.model_validate_json(ws.model_dump_json()).model_dump()==ws.model_dump()
    result=workspace_report(ws)
    assert result['can']['status']=='COMPLETE_ESTIMATE'
    edited=apply_rows(ws,joint_rows(ws))
    assert workspace_report(edited)['can']['busiest_utilization_upper']==result['can']['busiest_utilization_upper']

def test_editor_frequency_count_and_reference():
    ws=template(); rows=joint_rows(ws)
    rows[0]['command_period_us']=1000
    rows[0]['frames_per_direction']=2
    changed=apply_rows(ws,rows)
    assert len(changed.can.streams)==54
    assert workspace_report(changed)['can']['busiest_utilization_upper']>0.324
    rows[0]['bus']='missing'
    with pytest.raises(ValueError): apply_rows(ws,rows)

def test_workspace_spi_duplicate_and_mapping_invalid():
    data=template().model_dump(); data['spi_groups'][1]['buses'].append('bus_1')
    with pytest.raises(ValidationError): Workspace.model_validate(data)
    data=template().model_dump(); data['can']['joints']=[]; data['joint_parts']={}
    with pytest.raises(ValidationError): Workspace.model_validate(data)
    data=template().model_dump(); data['joint_parts'].pop('left_leg_1')
    with pytest.raises(ValidationError): Workspace.model_validate(data)

def test_ethernet_hand_vectors():
    assert udp_wire_bytes(0)==84
    assert udp_wire_bytes(0,True)==88
    assert udp_wire_bytes(0,True,64)==84
    # App payload 344/448 + UDP8 + IP20 + Ethernet18 + preamble8 + IFG12.
    assert udp_wire_bytes(32+26*12)==410
    assert udp_wire_bytes(32+26*16)==514
    assert udp_wire_bytes(32+26*12,True)==414
    report=ethernet_budget(Ethernet(),26)
    assert report['directions']['command']['serialization_us']==3.28
    assert report['directions']['command']['utilization']==0.000656
    assert report['directions']['feedback']['utilization']==0.0008224
    assert report['command_path_user_budget_us'] is None
    assert ethernet_budget(Ethernet(queue_budget_us=10,processing_budget_us=5,hops=2),26)['command_path_user_budget_us']==21.56

def test_ethernet_packetization_and_invalid():
    result=ethernet_budget(Ethernet(command_bytes_per_joint=1024),3)
    assert result['directions']['command']['packet_count']==3
    with pytest.raises(ValueError): udp_wire_bytes(1473)
    with pytest.raises(ValueError): ethernet_budget(Ethernet(command_bytes_per_joint=1024,application_header_bytes=1024),1)

def tiny_config():
    data=template('12轴下肢参考').can.model_dump()
    data['streams']=data['streams'][:2]
    # Each stream is from a distinct node: simultaneous 8B frames take 135us.
    for i,s in enumerate(data['streams']):
        s.update(can_id=0x100+i)
        s['traffic'].update(period_us=1000,deadline_us=1000,jitter_us=0,phase_us=0)
    return data

def test_simultaneous_arbitration_nonpreemption_and_determinism():
    data=tiny_config()
    a=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1))
    rows={r['can_id']:r for r in a['events']}
    assert rows[0x100]['start_ns']==0 and rows[0x100]['completion_ns']==135000
    assert rows[0x101]['start_ns']==135000 and rows[0x101]['completion_ns']==270000
    reverse=copy.deepcopy(data); reverse['streams'].reverse()
    b=simulate(ProjectConfig.model_validate(reverse),SimOptions(duration_ms=1))
    assert a==b
    # Low priority starts first. High priority released 50us later cannot preempt.
    data['streams'][0]['can_id']=0x500
    data['streams'][1]['can_id']=0x100
    data['streams'][1]['traffic']['phase_us']=50
    trace=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1))['events']
    high=next(r for r in trace if r['can_id']==0x100)
    assert high['start_ns']==135000 and high['queue_wait_ns']==85000

def test_fifo_counterexample_and_finite_queue():
    data=tiny_config()
    low=copy.deepcopy(data['streams'][0]); high=copy.deepcopy(data['streams'][0])
    low.update(name='a_low',can_id=0x500); high.update(name='b_high',can_id=0x100)
    data['streams']=[low,high]
    sender=low['sender']; node=next(n for n in data['nodes'] if n['name']==sender)
    node['tx_queue']='fifo'
    result=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1))
    assert result['events'][0]['start_ns']==0
    node['tx_queue']='priority'
    result=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1))
    assert result['events'][1]['start_ns']==0
    node['queue_capacity']=1
    result=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1))
    assert result['metrics']['queue_full']==1

def test_sim_budget_fault_and_horizon():
    data=tiny_config()
    result=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1,max_events=1))
    assert result['status']=='RESOURCE_LIMIT'
    result=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1,drop_probability=1.0,max_retries=1))
    assert result['metrics']['fault_dropped']==2
    assert result['events'][0]['completion_ns']==270000
    result=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1,extra_service_us=1000))
    assert result['metrics']['pending']==2
    assert result['metrics']['completed']==0

def test_mixed_format_arbitration():
    data=tiny_config()
    data['streams'][0].update(can_id=0x100,extended=False)
    data['streams'][1].update(can_id=(0x100<<18)|1,extended=True)
    trace=simulate(ProjectConfig.model_validate(data),SimOptions(duration_ms=1))['events']
    assert next(r for r in trace if r['can_id']==0x100)['start_ns']==0

def test_conservative_screen_hand_example():
    data=tiny_config(); data['streams']=data['streams'][:1]
    result=screen(ProjectConfig.model_validate(data))
    assert result['status']=='PASS_BOUND'
    assert result['streams'][0]['busy_bound_ns']==135000
    data['streams'][0]['traffic']['deadline_us']=10
    assert screen(ProjectConfig.model_validate(data))['status']=='INCONCLUSIVE'
    data['nodes'][0]['tx_queue']='fifo'
    assert screen(ProjectConfig.model_validate(data))['status']=='UNSUPPORTED'

@pytest.mark.parametrize('variant,expected',[('mock_le','0100e8030cfed007'),('mock_be','000103e8fe0c07d0')])
def test_independent_codec_vectors(variant,expected):
    codec=MockCodec(variant)
    command=JointCommand(1,1.0,-0.5,2.0,0,1)
    assert codec.encode(command).hex()==expected
    assert codec.decode(257,bytes.fromhex(expected))['velocity']==-0.5
    assert codec.encode(JointCommand(0,0.,0.,0.,0,1))==bytes(8)
    with pytest.raises(LabError): codec.encode(JointCommand(1,float('nan'),0.,0.,0,1))
    with pytest.raises(LabError): codec.decode(1,bytes(8))
    with pytest.raises(LabError): codec.decode(257,bytes(7))

def test_codec_rounding_boundaries():
    codec=MockCodec()
    assert codec.encode(JointCommand(1,0.0005,0.0015,-0.0015,0,1)).hex()=='010000000200feff'
    assert codec.encode(JointCommand(65535,-0.001,0.001,0.,0,1)).hex()=='ffffffff01000000'
    with pytest.raises(LabError): codec.encode(JointCommand(1,32.768,0.,0.,0,1))

def test_virtual_gate_ttl_lease_sequence_and_feedback():
    now=[1_000_000_000]
    with VirtualJoint(clock=lambda:now[0],lease_ms=100,feedback_timeout_ms=5) as joint:
        token=joint.request_owner()
        with pytest.raises(LabError,match='OWNER_CONFLICT'): joint.request_owner()
        with pytest.raises(LabError,match='INTERLOCK_OPEN'): joint.arm(token,False)
        joint.arm(token,True)
        expired=JointCommand(1,0.,0.,0.,now[0]-2,now[0]-1)
        with pytest.raises(LabError,match='STALE_COMMAND'): joint.command(expired,token)
        assert joint.virtual_tx_count==0
        with pytest.raises(LabError,match='INVALID_TTL'):
            joint.command(JointCommand(1,0.,0.,0.,now[0],now[0]+21_000_000),token)
        assert joint.rejections[-1]['code']=='INVALID_TTL'
        cmd=JointCommand(1,0.2,0.1,0.,now[0],now[0]+20_000_000)
        state=joint.command(cmd,token)
        assert state['values']['position']==0.2
        with pytest.raises(LabError,match='SEQUENCE_MISMATCH'): joint.command(cmd,token)
        assert joint.virtual_tx_count==1
        now[0]+=6_000_000
        with pytest.raises(LabError,match='STALE_STATE'): joint.get_state()
        now[0]+=100_000_000
        with pytest.raises(LabError,match='LEASE_EXPIRED'): joint.command(cmd,token)
        assert joint.state=='FAULT' and joint.virtual_tx_count==1
    assert joint.state=='OFFLINE'

def test_virtual_timeout_and_log_readonly():
    result=virtual_demo(drop_feedback=True)
    assert result['error']=='TIMEOUT' and result['physical_tx_count']==0
    result=virtual_demo()
    frames=parse_log(jsonl(result['events']))
    assert len(frames)==2 and frames[1]['decoded']['position']==0.2
    bad=copy.deepcopy(result['events']); bad[1]['host_monotonic_ns']=0
    with pytest.raises(ValueError): parse_log(jsonl(bad))
    bad=copy.deepcopy(result['events']); bad[1]['data_hex']='00'
    with pytest.raises(ValidationError): parse_log(jsonl(bad))
