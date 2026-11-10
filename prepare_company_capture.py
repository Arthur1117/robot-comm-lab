"""Copy verified user captures into the workspace and run full-data acceptance."""
import json
from pathlib import Path
import shutil
import time
from robot_comm_lab.capture import build_capture, digest
from robot_comm_lab.capture_analysis import summarize

root=Path(__file__).resolve().parent
inventory=json.loads((root/'output/真实采集数据核查_20261110/input_inventory.json').read_text(encoding='utf-8'))
destination=root/'data/source_captures'
destination.mkdir(parents=True,exist_ok=True)
items=[]
for source in inventory:
    src=Path(source['path']);target=destination/(source['sha256'][:12]+'_'+src.name)
    if not target.exists():shutil.copyfile(src,target)
    if digest(target)!=source['sha256']:raise ValueError('源文件副本hash不一致')
    items.append(dict(path=target.relative_to(root).as_posix(),name=src.name,sha256=source['sha256'],original_path=str(src)))
examples=[dict(key='telemetry',label='公司机器人状态 · 两份CSV合并',files=items[3:]),dict(key='raw_can',label='原始电机CAN · 三份ASC，独立时间域',files=items[:3])]
(root/'configs/capture_examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2),encoding='utf-8')
reports=[]
for example in examples:
    started=time.perf_counter()
    db=build_capture([root/x['path'] for x in example['files']],root/'data/sessions',display_names=[x['name'] for x in example['files']])
    summary=summarize(db)
    report=dict(example=example['key'],database=db.relative_to(root).as_posix(),import_and_analysis_seconds=time.perf_counter()-started,sqlite_bytes=db.stat().st_size,summary=summary)
    reports.append(report)
    print(json.dumps({k:v for k,v in report.items() if k!='summary'},ensure_ascii=False),flush=True)
c=reports[0]['summary'];a=reports[1]['summary']
assert c['meta']['record_count']==143358
assert {s['can_id']:s['records'] for s in c['streams']}=={0x203:41755,0x204:39929,0x206:39771,0x207:21903}
assert not c['comparison_mismatches']
assert c['domains'][0]['gateway_seq_integer_gaps']==0
assert c['domains'][0]['gateway_seq_duplicate_records']==0
assert abs(c['domains'][0]['span_s']-4380.621646065)<1e-9
for field,count in [('height_valid',1312),('left_wheel_valid',321),('right_wheel_valid',474),('voltage_valid',320)]:assert c['invalid_flags'][field]==count
assert len(c['wall_clock_events'])==3
assert a['meta']['record_count']==13061
assert len(a['domains'])==3 and a['unsupported_events']==0
assert sorted(s['metadata']['parsed_records'] for s in a['sources'])==[1185,1876,10000]
(root/'reports/R1-real-data.json').write_text(json.dumps(dict(status='PASS_RECORDED_DATA_ACCEPTANCE',hardware_tests='NOT_RUN',physical_tx_count=0,captures=reports),ensure_ascii=False,indent=2),encoding='utf-8')
print('Full supplied-capture acceptance passed.',flush=True)
