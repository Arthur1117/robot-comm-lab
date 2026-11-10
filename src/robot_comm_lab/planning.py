"""Classical CAN structural capacity planning, independent of UI and hardware."""

from fractions import Fraction
import json

from pydantic import BaseModel, ConfigDict, Field

from .config import ProjectConfig, validation_report

MODEL_REVISION = "classical-structural-1.0"
SOURCE_REVISION = "task-book-1.0/6.2; linux-v6.12/include/linux/can/length.h"


class ClassicalFrame(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    payload_bytes: int = Field(ge=0, le=8)
    extended: bool = False
    nominal_bitrate: int = Field(gt=0)


def ratio(value: Fraction) -> dict:
    return {"numerator": value.numerator, "denominator": value.denominator}


def ceil_fraction(value: Fraction) -> int:
    return -(-value.numerator // value.denominator)


def frame_timing(frame: ClassicalFrame) -> dict:
    """Return a no-stuff lower bound and generic stuffing upper bound, with IFS once."""
    # SOF, arbitration, control, data, CRC sequence, CRC delimiter, ACK, EOF.
    fields = {"sof": 1, "arbitration": 32 if frame.extended else 12,
              "control": 6, "data": 8 * frame.payload_bytes, "crc_sequence": 15,
              "crc_delimiter": 1, "ack": 2, "eof": 7}
    raw_bits = sum(fields.values())
    stuff_region = sum(fields[f] for f in ("sof", "arbitration", "control", "data", "crc_sequence"))
    stuffing_upper = (stuff_region - 1) // 4
    lower_bits, upper_bits = raw_bits + 3, raw_bits + stuffing_upper + 3
    lower_ns = Fraction(lower_bits * 1_000_000_000, frame.nominal_bitrate)
    upper_ns = Fraction(upper_bits * 1_000_000_000, frame.nominal_bitrate)
    return {"format": "extended" if frame.extended else "standard", "family": "classical",
            "dlc": frame.payload_bytes, "payload_bytes": frame.payload_bytes,
            "nominal_bitrate": frame.nominal_bitrate, "field_bits_no_stuff": fields,
            "frame_bits_no_stuff": raw_bits, "stuffed_region_bits": stuff_region,
            "dynamic_stuff_bits_upper": stuffing_upper, "ifs_bits": 3,
            "frame_bits_upper_excluding_ifs": raw_bits + stuffing_upper,
            "service_bits_lower": lower_bits, "service_bits_upper": upper_bits,
            "ifs_time_ns_exact": ratio(Fraction(3_000_000_000, frame.nominal_bitrate)),
            "service_time_lower_ns_floor": lower_ns.numerator // lower_ns.denominator,
            "service_time_upper_ns_ceil": ceil_fraction(upper_ns),
            "service_time_lower_ns_exact": ratio(lower_ns),
            "service_time_upper_ns_exact": ratio(upper_ns),
            "fidelity": "structural_upper", "source_revision": SOURCE_REVISION,
            "model_revision": MODEL_REVISION}


def _budget_status(lower: Fraction, upper: Fraction, target: Fraction) -> str:
    if lower > 1:
        return "LOWER_DEMAND_EXCEEDS_CAPACITY"
    if upper >= 1:
        return "UPPER_BUDGET_EXHAUSTED"
    if upper > target:
        return "ABOVE_PLANNING_TARGET"
    return "WITHIN_PLANNING_TARGET"


def plan(config: ProjectConfig) -> dict:
    # Revalidate public input so mutated Pydantic objects cannot bypass limits.
    config = ProjectConfig.model_validate(config.model_dump())
    base = validation_report(config)
    buses = {b.name: b for b in config.buses}
    totals = {b.name: [Fraction(0), Fraction(0), 0, []] for b in config.buses}
    streams = []
    for s in config.streams:
        bus = buses[s.bus]
        row = {"name": s.name, "bus": s.bus, "sender": s.sender,
               "can_id": s.can_id, "extended": s.extended, "traffic_kind": s.traffic.kind}
        # FD is deliberately never routed through the Classical timing formula.
        if s.is_fd or bus.timing_source != "structural_upper":
            row.update(status="UNVERIFIED_MODEL" if s.is_fd else "UNSUPPORTED_TIMING_SOURCE",
                       timing=None, utilization_lower=None, utilization_upper=None)
            totals[s.bus][3].append(s.name)
        else:
            timing = frame_timing(ClassicalFrame(payload_bytes=s.payload_bytes, extended=s.extended,
                                                  nominal_bitrate=bus.nominal_bitrate))
            t = s.traffic
            interval = t.period_us if t.kind == "periodic" else t.min_interval_us
            multiplicity = 1 if t.kind == "periodic" else t.burst
            frequency = Fraction(multiplicity * 1_000_000, interval)
            lower = Fraction(timing["service_bits_lower"], bus.nominal_bitrate) * frequency
            upper = Fraction(timing["service_bits_upper"], bus.nominal_bitrate) * frequency
            totals[s.bus][0] += lower
            totals[s.bus][1] += upper
            totals[s.bus][2] += 1
            row.update(status="ESTIMATED", timing=timing, arrival_interval_us=interval,
                       frames_per_interval=multiplicity, frame_rate_hz=float(frequency),
                       frame_rate_exact=ratio(frequency), utilization_lower=float(lower),
                       utilization_upper=float(upper), utilization_lower_exact=ratio(lower),
                       utilization_upper_exact=ratio(upper), deadline_us=t.deadline_us,
                       jitter_us=t.jitter_us, phase_us=t.phase_us)
        streams.append(row)

    target = Fraction(str(config.analysis.planning_load_target))
    bus_results = []
    for b in config.buses:
        lower, upper, count, unknown = totals[b.name]
        complete = not unknown
        bus_results.append({"name": b.name, "nominal_bitrate": b.nominal_bitrate,
                            "stream_count": count + len(unknown), "estimated_stream_count": count,
                            "unestimated_streams": unknown, "complete": complete,
                            "known_utilization_lower": float(lower), "known_utilization_upper": float(upper),
                            "utilization_lower": float(lower) if complete else None,
                            "utilization_upper": float(upper) if complete else None,
                            "utilization_lower_exact": ratio(lower) if complete else None,
                            "utilization_upper_exact": ratio(upper) if complete else None,
                            "margin_upper_budget": float(1 - upper) if complete else None,
                            "capacity_status": _budget_status(lower, upper, target) if complete else "INCOMPLETE_MODEL",
                            "joint_count": sum(j.bus == b.name for j in config.joints)})
    complete = all(b["complete"] for b in bus_results)
    busiest = max(bus_results, key=lambda b: b["utilization_upper"]) if complete else None
    return {"status": "COMPLETE_ESTIMATE" if complete else "INCOMPLETE_MODEL", "stage": "M1",
            "input_config": config.model_dump(),
            "software_version": base["software_version"], "dependencies": base["dependencies"],
            "config_hash": base["config_hash"], "model_revision": MODEL_REVISION,
            "source_revision": SOURCE_REVISION, "planning_load_target": float(target),
            "hardware_access": "NOT_IMPLEMENTED", "physical_tx_count": 0,
            "schedulability_status": "NOT_ANALYZED", "fd_status": base["fd_status"],
            "busiest_bus": busiest["name"] if busiest else None,
            "busiest_utilization_upper": busiest["utilization_upper"] if busiest else None,
            "sum_bus_utilization_upper": float(sum((v[1] for v in totals.values()), Fraction(0))) if complete else None,
            "buses": bus_results, "streams": streams,
            "assumptions": ["正常 Classical CAN 数据帧，SOF 至 CRC sequence 动态填充上界",
                            "每帧服务包含一次 3 bit Intermission；不额外叠加 IFS",
                            "所有配置流均计入，包括命令、反馈、诊断和心跳；未配置流量不自动补齐",
                            "sporadic burst 表示每 min_interval_us 最多释放 burst 帧的长期需求包络",
                            "只计算长期平均需求包络；相位、抖动和突发峰值由后续调度/仿真处理"],
            "limitations": ["结构下界不代表可达到；通用填充上界也不一定对给定 ID/CRC 可达到",
                            "低于规划目标不证明截止期或硬件可承载；上界超限通常只表示保守预算不足",
                            "未计错误、重传、过载帧、error-passive 等待、USB、邮箱与处理延迟",
                            "不支持 exact_frame/user_assumed/measured 时间输入或 FD 时长模型",
                            "仅报告现有分组，不改变布线、节点或供应商协议；不提供自动重分组"]}


def markdown_report(report: dict) -> str:
    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")

    def percent(value):
        return "未核实" if value is None else f"{value * 100:.3f}%"

    lines = ["# Classical CAN 离线容量报告", "", f"状态：{report['status']}；模型：{report['model_revision']}",
             f"软件：{report['software_version']}；依赖：{json.dumps(report['dependencies'], ensure_ascii=False)}",
             f"来源：{report['source_revision']}；规划目标：{percent(report['planning_load_target'])}",
             f"配置 SHA-256：{report['config_hash']}", "", "调度/截止期：NOT_ANALYZED；非硬件实测。", "",
             "| 总线 | 关节 | 流 | 结构下界负载 | 保守上界负载 | 预算余量 | 容量状态 |",
             "|---|---:|---:|---:|---:|---:|---|"]
    for b in report["buses"]:
        lines.append(f"| {cell(b['name'])} | {b['joint_count']} | {b['stream_count']} | {percent(b['utilization_lower'])} | {percent(b['utilization_upper'])} | {percent(b['margin_upper_budget'])} | {b['capacity_status']} |")
    lines.extend(["", "## 逐流服务（IFS 已包含）", "", "| 流 | 总线 | 服务位下界/上界 | 上界时间 ns（向上取整） | 上界负载 | 状态 |", "|---|---|---:|---:|---:|---|"])
    for s in report["streams"]:
        t = s["timing"]
        bits = f"{t['service_bits_lower']}/{t['service_bits_upper']}" if t else "—"
        time = t["service_time_upper_ns_ceil"] if t else "—"
        lines.append(f"| {cell(s['name'])} | {cell(s['bus'])} | {bits} | {time} | {percent(s['utilization_upper'])} | {s['status']} |")
    lines.extend(["", "## 假设", "", *[f"- {a}" for a in report["assumptions"]],
                  "", "## 限制", "", *[f"- {a}" for a in report["limitations"]],
                  "", "## 完整输入配置", "", "```json", json.dumps(report["input_config"], ensure_ascii=False, indent=2), "```", ""])
    return "\n".join(lines)
