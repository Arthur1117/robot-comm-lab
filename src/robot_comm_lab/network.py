"""Offline Ethernet IPv4/UDP and SPI budgets; no sockets or hardware access."""
from fractions import Fraction
from typing import Annotated, Literal
from pydantic import Field, model_validator
from .config import StrictModel, PositiveInt, NonNegativeInt
from .planning import ratio

class Ethernet(StrictModel):
    protocol: Literal['udp_ipv4'] = 'udp_ipv4'
    bitrate: PositiveInt = 1_000_000_000
    command_bytes_per_joint: Annotated[int, Field(ge=1, le=1024)] = 12
    state_bytes_per_joint: Annotated[int, Field(ge=1, le=1024)] = 16
    application_header_bytes: Annotated[int, Field(ge=0, le=1024)] = 32
    period_us: PositiveInt = 5000
    vlan: bool = False
    tagged_min_frame_bytes: Literal[64,68] = 68
    hops: Annotated[int, Field(ge=1, le=16)] = 1
    processing_budget_us: NonNegativeInt = 0
    queue_budget_us: NonNegativeInt | None = None
    packing_budget_us: NonNegativeInt = 0

def udp_wire_bytes(payload: int, vlan: bool = False, tagged_min_frame_bytes: int = 68) -> int:
    if type(payload) is not int or not 0 <= payload <= 1472 or type(vlan) is not bool:
        raise ValueError('UDP IPv4 payload must be 0..1472 bytes; VLAN must be bool')
    # Ethernet minimum 64B (DA through FCS); optional VLAN adds 4B.
    # Account for 8B preamble/SFD and 12 byte-times IFG once per packet.
    if type(tagged_min_frame_bytes) is not int or tagged_min_frame_bytes not in (64,68):
        raise ValueError('tagged minimum frame must be 64 or 68 bytes')
    return max(tagged_min_frame_bytes if vlan else 64,14+(4 if vlan else 0)+20+8+payload+4)+20

def ethernet_budget(spec: Ethernet, joint_count: int) -> dict:
    spec = Ethernet.model_validate(spec.model_dump())
    if type(joint_count) is not int or not 0 <= joint_count <= 10000:
        raise ValueError('invalid joint count')
    directions = {}
    for name, size in [('command', spec.command_bytes_per_joint), ('feedback', spec.state_bytes_per_joint)]:
        # Application-level datagrams, never IP fragmentation: each has own app header.
        available = 1472 - spec.application_header_bytes
        per_packet = available // size
        if per_packet < 1:
            raise ValueError('one joint record plus application header exceeds UDP MTU budget')
        chunks = [min(per_packet, joint_count - i) for i in range(0, joint_count, per_packet)]
        lengths = [spec.application_header_bytes + c * size for c in chunks]
        wire = sum(udp_wire_bytes(x, spec.vlan, spec.tagged_min_frame_bytes) for x in lengths)
        service_us = Fraction(wire * 8 * 1_000_000, spec.bitrate)
        u = service_us / spec.period_us
        directions[name] = dict(packet_payload_bytes=lengths, packet_count=len(chunks), wire_bytes=wire,
            utilization=float(u), utilization_exact=ratio(u), serialization_us=float(service_us),
            serialization_us_exact=ratio(service_us))
    command = directions['command']['serialization_us']
    latency = spec.hops * command + spec.processing_budget_us + spec.packing_budget_us
    return dict(status='USER_ASSUMED_BUDGET', protocol='UDP/IPv4, no options, application packetization',
        directions=directions, joint_count=joint_count, config=spec.model_dump(),
        command_path_service_and_processing_us=latency,
        command_path_user_budget_us=None if spec.queue_budget_us is None else latency + spec.queue_budget_us,
        schedulability_status='NOT_PROVEN',
        assumptions=['全双工上下行分别计算，不把两方向相加成单向负载',
            'MTU 1500；UDP 8B + IPv4 20B；每包应用头单独计入；应用分包不等于已有设备协议',
            'VLAN短包补齐由tagged_min_frame_bytes选择64/68B；默认68B保守预算，需按设备校准',
            '每跳 store-and-forward，保守服务预算按含 IFG 线占用相加；同速率、无链路故障',
            '处理/排队/凑包预算由用户假设提供，并非实测或经证明的最坏界'],
        limitations=['不模拟 TCP 重传、EtherCAT、TSN、PTP、交换机队列及内核实时性',
            '该链路结果不能直接与 CAN 时长相加声称整机端到端保证；跨链路排队尚需实测'])

class SpiBudget(StrictModel):
    name: str = 'SPI_1'
    buses: list[str]
    bitrate: PositiveInt = 10_000_000
    bytes_per_can_frame: PositiveInt = 80

def spi_budget(groups: list[SpiBudget], can_report: dict) -> list[dict]:
    result=[]
    for g in groups:
        rows=[s for s in can_report['streams'] if s['bus'] in g.buses]
        known=all('frame_rate_exact' in r for r in rows)
        rate=sum((Fraction(**r['frame_rate_exact']) for r in rows if 'frame_rate_exact' in r), Fraction(0))
        result.append(dict(name=g.name, buses=g.buses, status='USER_ASSUMED_BUDGET' if known else 'INCOMPLETE_MODEL',
            utilization=float(rate*g.bytes_per_can_frame*8/g.bitrate) if known else None,
            frames_per_second=float(rate), bytes_per_can_frame=g.bytes_per_can_frame,
            limitation='每 CAN 帧 SPI 综合开销为用户输入；不含未计入的寄存器/TEF/IRQ流量，不证明时延'))
    return result
