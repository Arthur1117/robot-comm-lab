"""Normal Classical CAN data frames: bitwise CRC15 and dynamic stuffing.

Cross-checked against a separately ported can-utils bitmap/table implementation.
This is a digital frame model, not a measurement of errors, retries or hardware.
"""
from functools import lru_cache
from fractions import Fraction

MODEL_REVISION='classical-content-crc15-1'

def _bits(value,width):
    return [(value >> i)&1 for i in range(width-1,-1,-1)]

def _validate(can_id,data,extended):
    if type(can_id) is not int or type(extended) is not bool:
        raise ValueError('CAN ID必须为整数，扩展标志必须为布尔值')
    if not 0<=can_id<=(0x1FFFFFFF if extended else 0x7FF):raise ValueError('CAN ID超出范围')
    if not isinstance(data,bytes) or len(data)>8:raise ValueError('仅支持0至8字节经典CAN数据帧')

@lru_cache(maxsize=16384)
def content_bits(can_id:int,data:bytes,extended:bool=False):
    _validate(can_id,data,extended)
    if extended:
        header=[0]+_bits(can_id>>18,11)+[1,1]+_bits(can_id&0x3FFFF,18)+[0,0,0]+_bits(len(data),4)
    else:
        header=[0]+_bits(can_id,11)+[0,0,0]+_bits(len(data),4)
    unstuffed=header+[bit for value in data for bit in _bits(value,8)]
    crc=0
    for bit in unstuffed:
        feedback=((crc>>14)&1)^bit
        crc=(crc<<1)&0x7FFF
        if feedback:crc^=0x4599
    region=unstuffed+_bits(crc,15)
    run=0;previous=None;stuffed=0
    for bit in region:
        if bit==previous:run+=1
        else:previous=bit;run=1
        if run==5:
            stuffed+=1;previous=1-bit;run=1
    # CRC delimiter 1, ACK slot/delimiter 2, EOF 7, IFS 3.
    service=len(region)+stuffed+13
    lower=(67 if extended else 47)+8*len(data)
    upper=(80 if extended else 55)+10*len(data)
    if not lower<=service<=upper:raise RuntimeError('帧长超出结构边界')
    return dict(model_revision=MODEL_REVISION,can_id=can_id,extended=extended,payload_bytes=len(data),
        crc15=crc,stuff_bits=stuffed,service_bits=service,frame_bits_excluding_ifs=service-3,
        ifs_bits=3,structural_lower_bits=lower,structural_upper_bits=upper,
        scope='NORMAL_CLASSICAL_DATA_FRAME_ONLY',physical_validation=False)

def content_timing(can_id,data,extended,bitrate):
    if type(bitrate) is not int or bitrate<=0:raise ValueError('速率必须为正整数')
    result=dict(content_bits(can_id,data,extended))
    ns=Fraction(result['service_bits']*1_000_000_000,bitrate)
    result.update(bitrate=bitrate,service_ns_numerator=ns.numerator,service_ns_denominator=ns.denominator,
        service_ns_ceil=-(-ns.numerator//ns.denominator))
    return result
