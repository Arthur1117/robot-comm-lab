# M1 经典 CAN 计算与边界

本模型是正常 Classical CAN 数据帧的结构容量模型，不是 CRC 逐位重建、事件仿真或硬件测量。`model_revision=classical-structural-1.0`。

## 字段推导

| 字段 | 标准帧 bit | 扩展帧 bit | 动态填充区域 |
|---|---:|---:|---|
| SOF | 1 | 1 | 是 |
| Arbitration | 12（11 ID + RTR） | 32（11 ID + SRR + IDE + 18 ID + RTR） | 是 |
| Control | 6（IDE + r0 + DLC） | 6（r1 + r0 + DLC） | 是 |
| Data | 8d | 8d | 是 |
| CRC sequence | 15 | 15 | 是 |
| CRC delimiter | 1 | 1 | 否 |
| ACK slot/delimiter | 2 | 2 | 否 |
| EOF | 7 | 7 | 否 |
| Intermission（IFS 的首段） | 3 | 3 | 否，单独加入一次 |

SOF→EOF 未填充：44+8d / 64+8d。可填充区 N=34+8d / 54+8d。通用插位上界 floor((N−1)/4)，所以含 IFS 服务位：

```text
standard lower = 47 + 8d
standard upper = 47 + 8d + floor((33 + 8d)/4)
extended lower = 67 + 8d
extended upper = 67 + 8d + floor((53 + 8d)/4)
C = service_bits / nominal_bitrate  [s]
Ubus = sum(Ci * fi)
margin = 1 - Uupper
```

结构下界不表示存在对应的无填充合法帧；通用上界也可能因固定字段和 CRC 约束无法达到。不会把任一数值标为 exact。M1 仅支持 d=0..8、数据帧；remote/error 业务流由配置拒绝。

独立手算固定在测试里：

| 格式/载荷 | 结构服务下界 bit | 填充上界 bit | 服务上界 bit | 1 Mbit/s 时间 μs |
|---|---:|---:|---:|---:|
| 标准/0 B | 47 | 8 | 55 | 55 |
| 标准/8 B | 111 | 24 | 135 | 135 |
| 扩展/0 B | 67 | 13 | 80 | 80 |
| 扩展/8 B | 131 | 29 | 160 | 160 |

时间保留 Fraction 的分子/分母；展示整数 ns 时，下界向下、上界向上取整。负载在未取整的分数上求和，避免每条流的时间取整误差积累。UI 的百分比舍入仅用于显示，报告同时保留精确分数。

## 26 关节独立算例

每关节命令和反馈各一帧，8 B 标准数据帧，1 Mbit/s，上界服务 135 μs。

- 1 kHz：26×2×1000=52000 frame/s；52000×135μs=7.02，即一总线 702%。
- 四总线按 7/7/6/6 关节分组：最忙组 7×2×1000×135μs=1.89，即 189%；最忙组结构下界也达 155.4%，该输入在结构上已超容量。
- 200 Hz：最忙组 7×2×200×135μs=0.378，即 37.8%；四总线各上界 37.8/37.8/32.4/32.4%。

四组负载求和可用于看总需求的“总线当量”，不能当成一根已合并的物理总线；平均值也不能代替最忙组。

## 报告状态

`COMPLETE_ESTIMATE` 表示所有输入流都获得结构估算，不是 PASS。预算状态独立列出：

- LOWER_DEMAND_EXCEEDS_CAPACITY：结构下界的长期需求 >100%，必要容量条件已经失败。
- UPPER_BUDGET_EXHAUSTED：上界预算 ≥100%；当下界未超限时不能仅凭上界宣称实际不可能。
- ABOVE_PLANNING_TARGET：低于 100% 但高于用户规划目标。
- WITHIN_PLANNING_TARGET：上界在规划目标内，截止期仍 NOT_ANALYZED。
- INCOMPLETE_MODEL：有 FD 或未支持时间来源，总负载、余量、最忙组置 null；保留已知流 subtotal，避免把未知项当成零。

所有配置流逐条计入，不按名称猜测或丢弃反馈/诊断。sporadic 流按每 min_interval_us 最大 burst 帧的长期包络计算；不分析短窗口突发。相位、抖动、deadline、FIFO 和邮箱保留为输入，但不参与长期负载计算，不能据此声称排队时延已分析。

error_model 当前仅允许 none。报告明确没有错误、重传、overload、error-passive 等待、USB、节点处理和未配置流量。没有默加或重复加入 20% 余量。

## 交叉来源与核实范围

基础契约来自本项目任务书 §6.2、§6.4。另阅读了 [Linux v6.12 官方源码中的 CAN 长度说明](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/linux/can/length.h)，核对了经典帧字段总数、3 bit Intermission 和通用填充上界；未复制其宏代码。

该参考的 CRC 字段长度包含 delimiter，用于长度估算的分组口径更宽；对本阶段 0..8 整数字节数据帧，所得保守服务位数相同。本项目依据任务书把 delimiter 明确放到非填充区。此核对不等价于完整 ISO 合规审核。

尝试读取 Bosch CAN 2.0 公开镜像时遇超时或重定向，本轮未将这些镜像标为已读全文。FD 完整标准、逐位 CRC 与正式 RTA 留待 M2 审核，不因 M1 通过而宣称完成。
