import csv
import json
from pathlib import Path
import pytest

from robot_comm_lab.capture import build_capture, read_connection
from robot_comm_lab.capture_analysis import summarize, demand_budget, snapshot, signal_series, source_record
from robot_comm_lab.telemetry import decode, equivalent
from robot_comm_lab.capture_project import CaptureProject, validate_project
from robot_comm_lab.robot_reference import company_reference

def csv_file(path, records):
    columns=['robot_id','source','can_id','gateway_boot_id','gateway_seq','dlc','data_hex','payload_json','decoded_json','height_m','left_wheel_rpm','right_wheel_rpm']
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns);w.writeheader()
        for seq,t,data in records:
            p=dict(robot_id='test',source='device',can_id='0x206',gateway_boot_id='boot',gateway_seq=seq,dlc=8,data_hex=data,
                can_interface='can1',gateway_monotonic_ns=t,sampling_max_hz_per_id=10)
            w.writerow(dict(robot_id='test',source='device',can_id='0x206',gateway_boot_id='boot',gateway_seq=seq,dlc=8,data_hex=data,payload_json=json.dumps(p)))
    return path

def test_independent_signed_and_validity_vectors():
    assert equivalent('011E000200051728','011E000200051728')
    d,s=decode(0x203,bytes.fromhex('FF2B00032ADD5D14'))
    assert d==dict(pitch_rad=-.213,pitch_rate_rad_s=.003,mcu_time_ms=10973,mcu_seq=93,flags=20,protocol_version=1,imu_valid=True)
    d,_=decode(0x206,bytes.fromhex('00EEFB2E04D21719'))
    assert (d['height_m'],d['left_wheel_rpm'],d['right_wheel_rpm'])==pytest.approx((.238,-123.4,123.4))
    d,_=decode(0x206,bytes.fromhex('00EEFB2E04D21619'))
    assert d['height_m'] is None and d['height_valid'] is False
    d,_=decode(0x207,bytes.fromhex('139EFFC850073601'))
    assert (d['battery_voltage_v'],d['battery_current_a'],d['battery_soc_pct'])==pytest.approx((50.22,-.56,80))
    assert decode(0x206,bytes.fromhex('00000000000027FF'))[1]=='UNSUPPORTED_PROTOCOL_VERSION'
    assert decode(0x999,b'')[1]=='UNKNOWN_ID'

def test_asc_first_frame_hex_and_distinct_file_domains(tmp_path):
    text='date Thu Oct 22 03:03:48 AM 2026\nbase hex timestamps absolute\n// version 7.0.0\n0.000000 1 97 Rx d 8 00 00 00 00 00 00 00 00\n0.001000 1 98 Tx d 4 00 01 FF 80\nEnd Triggerblock\n'
    a=tmp_path/'a.asc';a.write_text(text)
    b=tmp_path/'b.asc';b.write_text(text.replace('1 97','2 97'))
    db=build_capture([a,b],tmp_path/'cache')
    r=summarize(db)
    assert r['meta']['record_count']==4 and len(r['domains'])==2
    assert {s['can_id'] for s in r['streams']}=={0x97,0x98}
    assert all(g['first_ns']==0 or g['first_ns']==1000000 for g in r['groups'])
    assert build_capture([b,a],tmp_path/'cache')==db
    assert r['comparison_mismatches']=={}

def test_bad_asc_length_does_not_publish_partial_index(tmp_path):
    a=tmp_path/'bad.asc';a.write_text('base hex timestamps absolute\n0.0 1 1 Rx d 8 00\n')
    with pytest.raises(ValueError,match='DLC'):build_capture([a],tmp_path/'cache')
    assert not list((tmp_path/'cache').glob('*.sqlite'))

def test_csv_merge_duplicate_conflict_and_raw_provenance(tmp_path):
    a=csv_file(tmp_path/'a.csv',[(0,100000000,'00EEFB2E04D21719')])
    b=csv_file(tmp_path/'b.csv',[(1,200000000,'00EF00000000171A')])
    db=build_capture([b,a],tmp_path/'cache')
    r=summarize(db)
    assert r['meta']['record_count']==2
    assert r['domains'][0]['gateway_seq_integer_gaps']==0
    assert r['streams'][0]['interval_ms']['median']==100
    g=r['groups'][0]
    from robot_comm_lab.capture_analysis import frame_page
    frames=frame_page(db,g['domain'],g['channel'],0,10**9)
    assert len(source_record(db,frames[0]['fid']))==1
    assert source_record(db,frames[0]['fid'])[0]['line']==2
    c=csv_file(tmp_path/'c.csv',[(0,100000000,'00EEFB2E04D21719'),(1,200000000,'00EF00000000171A')])
    duplicate=summarize(build_capture([a,b,c],tmp_path/'cache'))
    assert duplicate['meta']['record_count']==2 and duplicate['meta']['duplicate_records']==2
    bad=csv_file(tmp_path/'bad.csv',[(0,100000000,'00FFFB2E04D21719')])
    with pytest.raises(ValueError,match='冲突'):build_capture([a,bad],tmp_path/'cache')

def test_sampled_unknown_format_and_stale_do_not_invent_data(tmp_path):
    a=csv_file(tmp_path/'a.csv',[(0,100000000,'00EEFB2E04D21719'),(1,200000000,'00EF00000000161A')])
    db=build_capture([a],tmp_path/'cache');r=summarize(db);g=r['groups'][0]
    d=demand_budget(db,g['domain'],g['channel'],1_000_000)
    assert d['equivalent_bps'] is None and d['status']=='INCOMPLETE_FORMAT'
    d=demand_budget(db,g['domain'],g['channel'],1_000_000,assume_standard_classic=True)
    assert d['recorded_demand_percent']==pytest.approx([.222,.27])
    assert d['coverage']=='SAMPLED_RECORDS_ONLY' and d['measured_bus_utilization'] is None
    current=snapshot(db,g['domain'],g['channel'],200000000)
    assert current[0x206]['decoded']['height_m'] is None
    assert snapshot(db,g['domain'],g['channel'],10**9)[0x206]['state']=='STALE'
    assert snapshot(db,g['domain'],g['channel'],0)[0x206]['state']=='NOT_YET_OBSERVED'
    points=signal_series(db,g['domain'],g['channel'],'height_m',0,10**9)
    assert any(p['value'] is None for p in points)

def test_reference_unknowns_and_project_bounds(tmp_path):
    ref=company_reference()
    assert len(ref.buses)==3 and all(x.bitrate is None for x in ref.buses)
    assert not ref.ethernet_enabled and not ref.spi_enabled
    a=csv_file(tmp_path/'a.csv',[(0,0,'0000000000001701'),(1,10**9,'0000000000001702')])
    r=summarize(build_capture([a],tmp_path/'cache'))
    p=CaptureProject(dataset_id=r['meta']['dataset_id'])
    validate_project(p.model_dump(),r)
    bad=p.model_dump();bad['annotations']=[dict(domain=r['groups'][0]['domain'],start_s=1,end_s=0,label='错误')]
    with pytest.raises(ValueError):validate_project(bad,r)
    bad=p.model_dump();bad['dataset_id']='0'*24
    with pytest.raises(ValueError,match='不匹配'):validate_project(bad,r)

def test_unknown_asc_event_is_visible(tmp_path):
    a=tmp_path/'event.asc';a.write_text('base hex timestamps absolute\n0.000000 1 1 Rx d 0\n0.010000 1 ErrorFrame\n')
    r=summarize(build_capture([a],tmp_path/'cache'))
    assert r['unsupported_events']==1 and r['meta']['record_count']==1

def test_nan_input_rejected(tmp_path):
    a=csv_file(tmp_path/'nan.csv',[(0,0,'0000000000001701')])
    a.write_text(a.read_text().replace('""sampling_max_hz_per_id"": 10','""sampling_max_hz_per_id"": NaN'))
    with pytest.raises(ValueError):build_capture([a],tmp_path/'cache')
