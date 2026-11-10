"""Read-only log validation and decode. This module has no transport handle."""
import csv
import io
import json
from typing import Literal
from pydantic import Field
from .config import StrictModel
from .mock_sdk import MockCodec

class LogFrame(StrictModel):
    index: int = Field(ge=0)
    source: Literal['MOCK_ONLY']
    bus: str
    direction: Literal['command','feedback']
    arbitration_id: int = Field(ge=0,le=0x1FFFFFFF)
    extended: bool
    is_fd: bool
    data_hex: str = Field(pattern=r'^(?:[0-9a-fA-F]{2}){8}$')
    host_monotonic_ns: int = Field(ge=0)
    timestamp_domain: Literal['host_monotonic']
    timestamp_point: Literal['application']
    device_timestamp: None = None
    device_timestamp_reason: str

def parse_log(text, variant='mock_le'):
    if len(text.encode('utf-8'))>1_000_000: raise ValueError('日志上限1MB')
    codec=MockCodec(variant); frames=[]; previous=-1; last_time=-1
    for number,line in enumerate(text.splitlines(),1):
        if not line.strip(): continue
        frame=LogFrame.model_validate(json.loads(line))
        if frame.index<=previous: raise ValueError(f'第{number}行：index必须递增')
        if frame.host_monotonic_ns<last_time: raise ValueError(f'第{number}行：单调时钟回退，需要新会话')
        if frame.extended or frame.is_fd: raise ValueError('本mock日志只支持经典标准数据帧')
        expected=257 if frame.direction=='command' else 385
        if frame.arbitration_id!=expected: raise ValueError('方向/ID不一致')
        frames.append({**frame.model_dump(),'decoded':codec.decode(frame.arbitration_id,bytes.fromhex(frame.data_hex))})
        previous=frame.index; last_time=frame.host_monotonic_ns
    return frames

def jsonl(events): return '\n'.join(json.dumps(e,ensure_ascii=False) for e in events)+'\n'

def csv_export(events):
    stream=io.StringIO()
    if events:
        writer=csv.DictWriter(stream,fieldnames=list(events[0])); writer.writeheader(); writer.writerows(events)
    return stream.getvalue()
