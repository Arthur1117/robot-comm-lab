import json
from pathlib import Path
import pytest

from robot_comm_lab.capture import build_capture
from robot_comm_lab.capture_analysis import metadata
from robot_comm_lab.classical_bits import content_bits, content_timing
from robot_comm_lab.validation import (content_budget, train_validate, simulate_bus, repeat_validation,
    public_validation_report, window_rows)
from robot_comm_lab.reference_validation import reference_template, compare_reference

ROOT=Path(__file__).resolve().parents[1]


def fixture(tmp_path, name='normal', change_future=False, gap=False, future_drop=False):
    lines=['date Tue Nov 10 10:00:00 AM 2026','base hex timestamps absolute','// version 7.0.0']
    for i in range(1001):
        if gap and i%7==0:continue
        if future_drop and 601<=i<1000 and i%2==0:continue
        payload='FF' if change_future and i>=601 else '00'
        lines.append(f'{i/1000:.6f} 1 1 Rx d 1 {payload}')
    source=tmp_path/(name+'.asc');source.write_text('\n'.join(lines)+'\n')
    db=build_capture([source],tmp_path/'cache');m=metadata(db)
    return db,m['groups'][0]


def event(t, ident=1, data='00', ext=False):
    return dict(arrival_ns=t,can_id=ident,data_hex=data,dlc=len(bytes.fromhex(data)),extended=ext,is_fd=False,sampling_hz=None)


def test_590_can_utils_table_bitmap_golden_vectors():
    cases=json.loads((ROOT/'tests/oracles/classical_vectors.json').read_text())
    assert len(cases)==590
    for c in cases:
        f=content_bits(c['can_id'],bytes.fromhex(c['data_hex']),c['extended'])
        assert f['service_bits']==c['service_bits']
        assert f['structural_lower_bits']<=f['service_bits']<=f['structural_upper_bits']
        assert f['frame_bits_excluding_ifs']+3==f['service_bits']


@pytest.mark.parametrize('ident,data,ext',[(True,b'',False),(-1,b'',False),(0x800,b'',False),
    (0x20000000,b'',True),(1,b'123456789',False),(1,'00',False),(1,b'',1)])
def test_content_model_rejects_non_classical_inputs(ident,data,ext):
    with pytest.raises(ValueError):content_bits(ident,data,ext)


def test_content_timing_fraction_and_window_boundaries(tmp_path):
    t=content_timing(1,b'\0',False,333333)
    assert t['service_ns_ceil']*333333>=t['service_bits']*1_000_000_000
    assert (t['service_ns_ceil']-1)*333333<t['service_bits']*1_000_000_000
    db,g=fixture(tmp_path)
    rows,w=window_rows(db,g['domain'],g['channel'],.1,.2)
    assert len(rows)==100 and rows[0]['t_ns']==100000000 and rows[-1]['t_ns']==199000000
    r=content_budget(db,g['domain'],g['channel'],.1,.2,1_000_000)
    assert r['totals']['service_bits']==100*t['service_bits']
    assert r['recorded_service_percent']==pytest.approx(t['service_bits']/10)
    assert r['physical_validation'] is False
    with pytest.raises(ValueError):window_rows(db,g['domain'],g['channel'],.5,.4)


def test_training_does_not_use_future_payloads_or_test_intervals(tmp_path):
    a,g=fixture(tmp_path,'a');b,h=fixture(tmp_path,'b',change_future=True)
    first=train_validate(a,g['domain'],g['channel']);second=train_validate(b,h['domain'],h['channel'])
    assert first['training_hash']==second['training_hash']
    assert first['fitted_parameters']==second['fitted_parameters']
    assert first['models']==second['models']
    c,j=fixture(tmp_path,'c',future_drop=True)
    dropped=train_validate(c,j['domain'],j['channel'])
    assert dropped['training_hash']==first['training_hash']
    assert dropped['fitted_parameters']==first['fitted_parameters']
    assert dropped['observed']!=first['observed']
    assert dropped['models']['periodic_median']['arrivals']==first['models']['periodic_median']['arrivals']
    assert first['train_window']['end_ns']==first['test_window']['start_ns']
    for model in first['models'].values():
        assert model['count_absolute_error']<=1
        assert abs(model['comparison'][0]['median_error_ms'])<1e-12
    assert all('arrivals' not in v for v in public_validation_report(first)['models'].values())


def test_sparse_traffic_reproducibility_and_limits(tmp_path):
    db,g=fixture(tmp_path,gap=True)
    a=train_validate(db,g['domain'],g['channel'],seed=3)
    b=train_validate(db,g['domain'],g['channel'],seed=3)
    assert a==b
    assert a['models']['periodic_median']['count_absolute_error']>0
    assert a['physical_validation'] is False
    for fraction in (0,.9,float('nan')):
        with pytest.raises(ValueError):train_validate(db,g['domain'],g['channel'],fraction)
    with pytest.raises(ValueError):train_validate(db,g['domain'],g['channel'],test_duration_s=31)


def test_predeclared_repeats_report_all_cases(tmp_path):
    db,g=fixture(tmp_path,gap=True)
    r=repeat_validation(db,g['domain'],g['channel'])
    assert len(r['checks'])==9 and r['improved']+r['tied']+r['degraded']==9
    assert {(x['train_fraction'],x['seed']) for x in r['checks']}=={(f,s) for f in (.5,.6,.7) for s in (1,17,20261110)}


def test_nonpreemption_arbitration_and_analytical_service():
    arrivals=[event(0,100),event(1,3),event(1,1)]
    r=simulate_bus(arrivals,.01,1_000_000)
    trace={x['index']:x for x in r['trace']}
    first=content_bits(100,b'\0')['service_bits']*1000
    assert trace[0]['start_ns']==0 and trace[0]['completion_ns']==first
    assert trace[2]['start_ns']==first
    assert trace[1]['start_ns']==trace[2]['completion_ns']
    assert r['metrics']['completed']==3
    assert r['metrics']['wire_service_percent']==pytest.approx(sum(x['bits'] for x in r['trace'])/100)
    fifo=simulate_bus(arrivals,.01,1_000_000,policy='fifo')
    assert fifo['trace'][1]['start_ns']==first


def test_standard_beats_extended_with_same_base_and_ifs_once():
    r=simulate_bus([event(0,0x123<<18,ext=True),event(0,0x123)],.01,1_000_000)
    assert r['trace'][0]['can_id']==0x123<<18
    assert r['trace'][1]['start_ns']==0
    assert r['trace'][0]['start_ns']==r['trace'][1]['bits']*1000


def test_capacity_horizon_and_turnaround_are_explicit():
    r=simulate_bus([event(0),event(1,2),event(2,3)],.00001,1_000_000,capacity=1,extra_service_us=10)
    assert r['metrics']=={**r['metrics'],'arrivals':3,'completed':0,'queue_full':1,'pending':2}
    assert r['metrics']['wire_service_percent']==100
    assert r['metrics']['extra_service_percent']==0
    r=simulate_bus([event(0)],.01,1_000_000,extra_service_us=10)
    assert r['trace'][0]['completion_ns']==r['trace'][0]['bits']*1000+10000
    assert r['metrics']['extra_service_percent']==pytest.approx(.1)


@pytest.mark.parametrize('overrides',[{'capacity':0},{'bitrate':True},{'duration_s':31},
    {'extra_service_us':float('nan')},{'policy':'lifo'},{'length_model':'fd'}])
def test_scenario_rejects_invalid(overrides):
    kwargs=dict(duration_s=.01,bitrate=1_000_000);kwargs.update(overrides)
    with pytest.raises(ValueError):simulate_bus([event(0)],**kwargs)


def test_unknown_format_requires_explicit_assumption_and_fd_not_supported():
    unknown=event(0);unknown.update(extended=None,is_fd=None)
    with pytest.raises(ValueError):simulate_bus([unknown],.01,1_000_000)
    assert simulate_bus([unknown],.01,1_000_000,assume_standard_classic=True)['metrics']['completed']==1
    unknown['is_fd']=True
    with pytest.raises(ValueError):simulate_bus([unknown],.01,1_000_000,assume_standard_classic=True)


def test_reference_conditions_and_zero_denominator(tmp_path):
    db,g=fixture(tmp_path);m=metadata(db)
    ref=reference_template(m['meta']['dataset_id'],g['domain'],g['channel'],.1,.2)
    assert compare_reference(db,ref)['verdict']=='NOT_ELIGIBLE'
    ref.update(measured_percent=0.,uncertainty_pp=.1,instrument='Synthetic fixture',evidence='Unit test, not hardware')
    for k,v in list(ref.items()):
        if type(v) is bool:ref[k]=True
    r=compare_reference(db,ref)
    assert r['verdict']=='DISAGREES_WITH_DECLARED_REFERENCE' and r['relative_error_pct'] is None
    ref['measured_percent']=r['predicted_percent']
    assert compare_reference(db,ref)['verdict']=='AGREES_WITH_DECLARED_REFERENCE'
    assert compare_reference(db,ref)['physical_validation'] is False
    ref['source_kind']='same_log_derived'
    assert compare_reference(db,ref)['verdict']=='NOT_ELIGIBLE'
    ref['dataset_id']='other'
    with pytest.raises(ValueError,match='不匹配'):compare_reference(db,ref)


def test_sampled_unknown_csv_cannot_be_physical_reference(tmp_path):
    from test_real_capture import csv_file
    src=csv_file(tmp_path/'a.csv',[(i,i*100000000,'00EEFB2E04D21719') for i in range(20)])
    db=build_capture([src],tmp_path/'cache');m=metadata(db);g=m['groups'][0]
    model=content_budget(db,g['domain'],g['channel'],0,1,1_000_000)
    assert model['unmodeled_records']==10
    assumed=content_budget(db,g['domain'],g['channel'],0,1,1_000_000,True)
    assert assumed['assumed_format_records']==10
    ref=reference_template(m['meta']['dataset_id'],g['domain'],g['channel'],0,1)
    ref.update(measured_percent=1,uncertainty_pp=1,instrument='test',evidence='test')
    for k,v in list(ref.items()):
        if type(v) is bool:ref[k]=True
    r=compare_reference(db,ref)
    assert r['verdict']=='NOT_ELIGIBLE' and '采样记录不能检验完整总线需求' in r['ineligibility_reasons']
