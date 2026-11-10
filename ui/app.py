"""Configuration workbench. Delegates all checks to the offline core."""

import json
import hashlib
from pathlib import Path

import streamlit as st
import yaml
from pydantic import ValidationError

from robot_comm_lab.config import ConfigInputError, error_report, parse_config, validation_report
from robot_comm_lab import __version__
from robot_comm_lab.planning import markdown_report, plan
from robot_comm_lab.scenarios import TeachingScenario, teaching_config

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="机器人通信实验室", page_icon="🦾", layout="wide")
st.title("机器人通信实验室")
st.caption(f"ROBOT COMMUNICATION LAB · M1 经典 CAN 容量规划 · v{__version__}")
st.info("离线工具：配置检查、经典 CAN 帧时长、总线负载与分组比较。仿真、FD 时长和设备接入尚未实现。")
with st.sidebar:
    st.header("开发进度")
    st.markdown("**已实现：M0 配置 + M1 经典 CAN 容量规划**\n\n后续：FD 核查 → 队列仿真 → SDK / 虚拟电机 / 日志")
    st.divider()
    st.markdown("硬件后端：**未实现**\n\n物理发送：**0**")
    st.caption("示例关节参数仅用于 MOCK，不是实际机器人的规格。")

left, right = st.columns([3, 2])
examples = {
    "经典 CAN：单关节命令与反馈": "configs/examples/classical_demo.yaml",
    "CAN-FD：配置示例（时长模型未核实）": "configs/examples/fd_demo_unverified.yaml",
    "26 关节 / 4 总线 / 1 kHz：超预算": "configs/scenarios/26j_4bus_1000hz.yaml",
    "26 关节 / 4 总线 / 200 Hz：容量比较": "configs/scenarios/26j_4bus_200hz.yaml",
    "错误示例：零周期": "configs/invalid/zero_period.yaml",
    "错误示例：发送节点不存在": "configs/invalid/missing_sender.yaml",
}
with left:
    st.subheader("1. 选择或上传配置")
    choice = st.selectbox("示例", list(examples))
    uploaded = st.file_uploader("或上传 UTF-8 YAML（最大 1 MB）", type=["yaml", "yml"], max_upload_size=1)
    try:
        source = uploaded.getvalue().decode("utf-8-sig") if uploaded else (ROOT / examples[choice]).read_text(encoding="utf-8")
    except UnicodeError:
        st.error("文件编码错误，请使用 UTF-8。")
        st.stop()
    editor_key = f"yaml_{choice}_{uploaded.name if uploaded else 'example'}_{hashlib.sha256(source.encode('utf-8')).hexdigest()}"
    text = st.text_area("2. 编辑参数（更改后自动检查）", value=source, height=520, key=editor_key)
    st.download_button("下载当前 YAML", data=text, file_name="project.yaml", mime="text/yaml")

config = None
with right:
    st.subheader("3. 检查结果")
    try:
        config = parse_config(text)
        report = validation_report(config)
    except (ConfigInputError, ValidationError) as exc:
        report = error_report(exc)
        st.error("配置未通过，请按字段路径修改。")
        for error in report["errors"]:
            st.code(error["path"], language=None)
            st.write(error["message"])
    else:
        st.success("配置结构与引用检查通过")
        a, b = st.columns(2)
        a.metric("独立总线", len(config.buses))
        b.metric("业务流", len(config.streams))
        st.write(f"项目：{config.project.name} ｜ 模式：{config.project.mode}")
        st.dataframe([{"总线": b.name, "帧族": b.frame_family, "仲裁速率 bit/s": b.nominal_bitrate,
                       "后端": b.backend} for b in config.buses], hide_index=True, width="stretch")
        if report["fd_status"] == "UNVERIFIED_MODEL":
            st.warning("UNVERIFIED_MODEL：CAN-FD 仅通过配置检查，尚无已核实的时长模型。")
        st.caption("配置 SHA-256")
        st.code(report["config_hash"], language=None, wrap_lines=True)
        st.warning("配置合法不代表容量、实时性、协议或硬件安全已经通过。")
    st.download_button("下载检查报告 JSON", json.dumps(report, ensure_ascii=False, indent=2),
                       file_name="M0_config_report.json", mime="application/json")
    with st.expander("查看完整检查报告"):
        st.json(report)

def show_plan(result, key):
    def display_percent(value):
        return None if value is None else round(100 * value, 6)

    st.caption("服务时间含 3 bit IFS 一次；正常无错误数据帧模型。百分比可以超过 100%，不会压缩图表掩盖超预算。")
    if result["status"] == "INCOMPLETE_MODEL":
        st.warning("INCOMPLETE_MODEL：存在未核实的帧或时长来源，整组负载与最忙组不作数值结论。")
    else:
        a, b, c = st.columns(3)
        a.metric("最忙总线", result["busiest_bus"])
        b.metric("最忙组保守负载", f"{100 * result['busiest_utilization_upper']:.3f}%")
        c.metric("规划目标", f"{100 * result['planning_load_target']:.1f}%")
    labels = {"WITHIN_PLANNING_TARGET": "保守预算在目标内", "ABOVE_PLANNING_TARGET": "超过规划目标",
              "UPPER_BUDGET_EXHAUSTED": "保守预算耗尽", "LOWER_DEMAND_EXCEEDS_CAPACITY": "结构下界已超物理容量",
              "INCOMPLETE_MODEL": "模型未完整核实"}
    rows = []
    for bus in result["buses"]:
        rows.append({"总线": bus["name"], "关节数": bus["joint_count"], "流数": bus["stream_count"],
                     "下界负载 %": display_percent(bus["utilization_lower"]),
                     "上界负载 %": display_percent(bus["utilization_upper"]),
                     "预算余量 %": display_percent(bus["margin_upper_budget"]),
                     "状态": labels[bus["capacity_status"]]})
    st.dataframe(rows, hide_index=True, width="stretch")
    if result["status"] != "INCOMPLETE_MODEL":
        st.bar_chart(rows, x="总线", y=["下界负载 %", "上界负载 %"], stack=False)
    st.warning("调度/截止期：未分析。容量预算在目标内不表示实时性或硬件验收通过。")
    details = []
    for stream in result["streams"]:
        timing = stream["timing"]
        details.append({"流": stream["name"], "总线": stream["bus"], "发送节点": stream["sender"],
                        "ID": hex(stream["can_id"]), "格式": "扩展" if stream["extended"] else "标准",
                        "载荷 B": timing["payload_bytes"] if timing else None,
                        "服务上界 bit": timing["service_bits_upper"] if timing else None,
                        "服务上界 μs（ns向上取整）": timing["service_time_upper_ns_ceil"] / 1000 if timing else None,
                        "帧率 Hz": stream.get("frame_rate_hz"),
                        "上界负载 %": display_percent(stream["utilization_upper"]),
                        "状态": stream["status"]})
    with st.expander("逐流服务时间与负载"):
        st.dataframe(details, hide_index=True, width="stretch")
    a, b = st.columns(2)
    a.download_button("下载容量报告 JSON", json.dumps(result, ensure_ascii=False, indent=2),
                       file_name="capacity_report.json", mime="application/json", key=key + "_json")
    b.download_button("下载容量报告 Markdown", markdown_report(result), file_name="capacity_report.md",
                      mime="text/markdown", key=key + "_md")
    with st.expander("模型假设、限制与完整结果"):
        st.json(result)


st.divider()
capacity_tab, comparison_tab, formula_tab = st.tabs(["当前配置容量", "教学参数比较", "计算依据"])
with capacity_tab:
    st.subheader("当前配置的经典 CAN 容量与分组")
    if config is None:
        st.info("请先修正上方配置错误，再计算容量。")
    else:
        show_plan(plan(config), "current")
with comparison_tab:
    st.subheader("修改总线数和周期，比较最忙分组")
    st.caption("MOCK_ONLY 教学场景：每关节命令和反馈各一帧；轮流分配关节到独立总线。不是实际机器人的选型参数。")
    with st.form("teaching_parameters"):
        a, b, c = st.columns(3)
        joint_count = a.number_input("教学关节数", min_value=1, max_value=100, value=26, step=1)
        bus_count = b.number_input("独立总线数", min_value=1, max_value=16, value=4, step=1)
        period = c.number_input("发送周期 μs（命令和反馈各一帧）", min_value=1, max_value=10_000_000, value=1000, step=100)
        a, b = st.columns(2)
        bitrate = a.number_input("经典 CAN 位速率 bit/s", min_value=1, max_value=1_000_000, value=1_000_000, step=10000)
        payload = b.number_input("每帧载荷 B", min_value=0, max_value=8, value=8, step=1)
        apply = st.form_submit_button("计算教学场景")
    if apply or "teaching" not in st.session_state:
        st.session_state.teaching = teaching_config(TeachingScenario(joints=joint_count, bus_count=bus_count,
                period_us=period, nominal_bitrate=bitrate, payload_bytes=payload)).model_dump()
    teaching = parse_config(yaml.safe_dump(st.session_state.teaching, allow_unicode=True, sort_keys=False))
    show_plan(plan(teaching), "teaching")
    st.download_button("下载教学场景 YAML", yaml.safe_dump(teaching.model_dump(), allow_unicode=True, sort_keys=False),
                       file_name="MOCK_teaching.yaml", mime="text/yaml")
    st.caption("固定手算：26 关节 / 4 总线，1 kHz 最忙 189%；200 Hz 最忙 37.8%。可把周期从 1000 改成 5000 μs 验证。")
with formula_tab:
    st.markdown("**经典标准数据帧**（d 为字节数，r 为 bit/s）：")
    st.latex(r"L_{lower}=47+8d,\quad L_{upper}=47+8d+\lfloor(33+8d)/4\rfloor")
    st.markdown("**经典扩展数据帧**：")
    st.latex(r"L_{lower}=67+8d,\quad L_{upper}=67+8d+\lfloor(53+8d)/4\rfloor")
    st.latex(r"C=L/r,\quad U_b=\sum_{i\in b} C_i/T_i,\quad Margin_b=1-U_b")
    st.write("以上长度均含一次 3 bit IFS。使用精确分数求负载，上界 ns 展示向上取整。")
    st.write("不实现 CRC 和逐位重建，因此只给结构下界与通用保守上界。FD 不套用以上公式。")
    st.caption("详细字段推导、独立手算向量和来源见 docs/calculations.md。")
