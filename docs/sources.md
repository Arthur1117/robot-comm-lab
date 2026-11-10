# 实施资料

查阅日期：2026-11-02。原始机器人/CAN 研究来源见 `开发任务书.md`，本阶段没有重新核实全部历史调研结论，也没有将其声明为已完成的软件。

- Pydantic 配置与严格模式：[官方配置文档](https://pydantic.dev/docs/validation/2.8/api/pydantic/config/)。实际锁定版本以 uv.lock 为准，配置行为由本项目测试核验。
- Pydantic JSON Schema：[上游文档源码](https://github.com/pydantic/pydantic/blob/main/docs/concepts/json_schema.md)。只从模型生成 schema，跨字段语义由 Python 校验。
- Streamlit 上传：[官方文档](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader)。
- Streamlit 下载：[官方文档](https://docs.streamlit.io/develop/api-reference/widgets/st.download_button)。
- Streamlit 启动：[官方文档](https://docs.streamlit.io/develop/api-reference/cli/run)。

外部内容作为实现参考，实际验收以 reports/ 中记录的命令与结果为准。

M1：阅读 [Linux v6.12 include/linux/can/length.h](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/linux/can/length.h) 的字段/长度说明，交叉核对经典帧结构、Intermission 和通用填充上界。未复制上游宏；公式推导与边界见 calculations.md。Bosch CAN 2.0 镜像访问失败或重定向，未宣称本轮读到全文。FD 完整标准与 CRC 未审核。
