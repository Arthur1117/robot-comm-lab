# RobotComm Studio 1.2.0

V2新增“实录约束仿真”：正常经典CAN逐帧CRC/填充长度计算、前段建模与留出检验、多窗口多种子复测、同流量队列场景对照，以及独立参照JSON导入与误差判定。进入“真实数据 · 双轮足”→“仿真校验”。通信流量仿真已可用；真实硬件精度仍待独立测量，机器人画面仍为实录回放，没有电机/整机动力学模型。

本轮136项测试通过；13,651组逐帧交叉核对无差异；本地156,419条记录、5个通道组完成检验。45组敏感性复测中经验模型帧数误差均改善，窗口可能重叠，不是未来精度保证。证据：reports/V2.md。独立实物测试NOT_RUN。

精度补充复核：上述45组改善是相对中位数周期基线。时间箱MAE有7组退化；加入平均间隔周期基线后，经验模型帧数误差仅9组改善、5组持平、31组退化。因此不能据此宣称整体精度领先或硬件精度已经提高。详见output/工具对比与仿真精度复核_20261110.md和reports/V2-baseline-audit.json。

Git仓库保存源码、配置样例、合成测试向量、操作书和阶段证据；原始采集、SQLite索引、环境、缓存与本地数据清单不入库。新电脑的数据恢复方式见docs/私有仓库与本地数据.md。

本版操作书：output/pdf/RobotCommStudio_1.2_V2_仿真校验操作书.pdf；详细方法与下一步测量要求：docs/V2_实录约束仿真与验证.md。参考源文件与BSD许可在docs/third_party/can_utils，计算边界和参考程序移植说明均有记录。

复现本轮：先安装本项目，再运行 `python validate_v2_captures.py`（需本地公司索引）；`python verify_classical_oracle.py --asc-db data/sessions/653c23317e5fdf712edc9288.sqlite`（需Windows PowerShell编译C#参考）。不带asc-db只复测590组合成向量。公司报文不会放进合成向量文件。`python build_release.py`生成当前V2源码包，排除原始数据、索引和运行环境。

R1新增真实数据离线验证：ASC/MD3568 CSV导入、SQLite索引、同名分片合并、候选DBC解码、采样/时钟分析、可点击双轮足回放、参考参数、工况及工程/报告导出。物理接入仍未实现。

本机点击“真实数据 · 双轮足”→“打开公司状态记录”，直接使用143,358条公司状态记录；“打开原始CAN记录”读取三份ASC共13,061帧。副本和索引均在本项目data目录。

新操作指南：docs/R1_真实数据操作指南.md；PDF：output/pdf/RobotCommStudio_1.1_R1_操作指南.pdf。旧17页手册适用于原规划/仿真工作区。

源码包不包含公司原始数据和索引。本机完整目录已保留它们；搬迁环境时保留data目录，或重新上传文件。configs/capture_examples.json是本机数据清单。

新CLI：capture-import <文件...>；capture-report <索引.sqlite>。新增依赖及模型边界见docs/R1_开源复用与计算边界.md。

可运行的机器人离线通信规划与测试工作台。硬件参数均可后期修改；默认参考为26驱动槽位、六路CAN、上位计算机→Ethernet→RK3588→SPI/CAN。模板是设计假设，不是已冻结硬件。

## 启动与操作书

双击 start.cmd，访问 http://127.0.0.1:8501 。启动窗口保留，Ctrl+C停止。

旧17页操作书：output/pdf/机器人通信工作台_操作手册.pdf。交付已合并到本项目，旧桌面入口说明以本目录为准。页面“工程与报告”也可下载旧PDF。

## 五个工作区

| 工作区 | 功能 |
|---|---|
| 机器人与参数 | 点击部位引线定位；部位/全身驱动表增删；单轴周期、载荷、帧数、总线、型号备注；限值/标定记录 |
| 容量与链路 | 经典CAN下界/上界/余量；拓扑；Ethernet双向包预算、分包、VLAN；SPI预算；保守忙期筛查 |
| 时序仿真 | SimPy同刻仲裁、非抢占、priority/FIFO、有界队列、抖动、合成失败/重试；事件CSV/JSON |
| 虚拟电机与日志 | 两个MOCK DBC；VirtualBus一次有界事务、所有权/TTL/限值/超时；JSONL/CSV、只读逐帧解码 |
| 工程与报告 | 完整工程JSON导入/导出、联合报告、CAN Markdown、高级CAN YAML和PDF |

可编辑模板：26轴六路、26轴四路、12轴下肢。图是通信示意，不是CAD或动力学模型。增加左右手等驱动后可出现对应标记；工作台支持1..100槽位。

## 第一次试用

1. 载入六路参考：26/6，最忙32.40%，Ethernet命令方向0.0656%。
2. 默认左腿第一轴命令周期5000改1000μs，应用单轴参数：最忙43.20%。
3. 重置模板，运行200ms无故障仿真：释放2080帧，结果为OBSERVED_ONLY。
4. 一次虚拟事务返回ACTIVE和设定值回显；勾丢反馈后为TIMEOUT/FAULT。物理发送0。
5. 工程与联合报告JSON导出，再导入可继续修改。关闭/刷新页面前请导出，下载位置由浏览器决定。

## 安装与命令行

本机已有项目内Python3.11和虚拟环境。新机器需uv与网络；源码修改后也须重新安装：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --basetemp reports/test_tmp_v1
.\.venv\Scripts\python.exe -X utf8 -m robot_comm_lab.cli validate configs/examples/classical_demo.yaml
.\.venv\Scripts\python.exe -X utf8 -m robot_comm_lab.cli workspace-report configs/examples/humanoid_26_6can.workspace.json
.\.venv\Scripts\python.exe -X utf8 -m robot_comm_lab.cli plan configs/scenarios/26j_4bus_1000hz.yaml --format markdown
.\.venv\Scripts\python.exe -X utf8 -m robot_comm_lab.cli simulate configs/examples/classical_demo.yaml --duration-ms 200 --seed 1
.\.venv\Scripts\python.exe -X utf8 -m robot_comm_lab.cli sdk-demo --variant mock_be
.\.venv\Scripts\python.exe -X utf8 -m robot_comm_lab.cli replay MOCK_frames.jsonl --variant mock_le
```

0表示命令完成，不表示容量/实时性通过；2输入失败；3模型不完整、不支持或资源预算不足。CLI与UI共用核心。

setup.ps1采用uv.lock及普通安装，避免Python3.11中文路径editable .pth编码冲突。不要改为默认editable uv sync。

生成PDF需额外docs依赖：uv sync --locked --python 3.11 --extra ui --extra dev --extra docs --no-editable，然后运行build_manual.py。构建使用本机SimHei字体，验证用Poppler；阅读预生成PDF不需要构建工具。

## 模型边界

- CAN：正常经典数据帧，标准/扩展0..8B，含3bit IFS一次，精确分数求负载。没有CRC逐位重建，不标exact。55/135/80/160bit手算向量通过。
- Ethernet：全双工UDP/IPv4、无IP选项、MTU1500、应用级分包。VLAN短包64/68B最小MAC帧可选，默认68保守；处理/排队/凑包预算为用户假设。
- SPI：每CAN帧综合事务字节数为待测输入，不能从控制器名字推断实际开销。
- 筛查：仅任务书§7.3保守充分条件，最多200条标准周期流、理想priority队列、无有限邮箱约束，不是完整修正RTA。
- SimPy：有限窗口帧级观察；deadline相对实际入队释放；末端积压保留。合成整帧失败不是ISO错误状态机；邮箱/USB/设备处理未建模。
- SDK：两个MOCK_ONLY布局，固定演示限值、TTL20ms与租约500ms；设定值回显，不是电机动力学，独立于工作区限值记录。
- 原MOCK日志入口：支持本软件标准经典8B JSONL。新增R1入口另行支持经典数据帧ASC和本批MD3568 CSV，保留来源、时间域、采样和未知项；两条路径都不持有物理发送句柄。

简化驱动表会重建MOCK规划ID、周期流与默认时序。复杂逐流配置请持续使用高级YAML，避免被简化表覆盖。应用高级YAML会清空SPI分组，需重新填写。

## 尚未完成

完整ISO FD/CRC/独立oracle、完整修正RTA、真实有限邮箱与CAN错误状态机、长期多seed验收、完整周期虚拟电机服务、任意厂商日志、Ubuntu/vcan、供应商协议、真实后端、ROS/MCU和整机实测尚未完成。FD保持UNVERIFIED_MODEL。

1.1.0完成R1真实数据离线阶段，不是整本M0-M8全部完成，也不是可直接控制机器人运动的软件。可用于参数化通信计算与文件观测，不能计算关节强度、步态、动力学、电机热行为或保证实际控制deadline。

## 文件索引

- src/robot_comm_lab：核心；ui/workbench_app.py：新工作台；ui/app.py：保留M1页面。
- configs/examples/*.workspace.json：三个工程；schemas：模式；跨字段语义仍由核心校验。
- protocols：MOCK DBC、独立向量与供应商接入模板。
- docs/calculations.md、docs/机器人适用性与参考核查.md：公式、来源及边界。
- reports/V1.md、V1-tests.xml：本轮范围与102项测试；manifest.json与dependencies.json记录hash/许可元数据。
- output/pdf：操作书；output/release：不含环境/缓存的源码包。
