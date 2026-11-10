# Classical CAN 离线容量报告

状态：COMPLETE_ESTIMATE；模型：classical-structural-1.0
软件：1.0.0；依赖：{"pydantic": "2.14.2", "PyYAML": "6.0.3"}
来源：task-book-1.0/6.2; linux-v6.12/include/linux/can/length.h；规划目标：50.000%
配置 SHA-256：ed24c92d24ee221cad02264246fb261d95b9d980a70d371b605e334932aa4ac1

调度/截止期：NOT_ANALYZED；非硬件实测。

| 总线 | 关节 | 流 | 结构下界负载 | 保守上界负载 | 预算余量 | 容量状态 |
|---|---:|---:|---:|---:|---:|---|
| bus_1 | 7 | 14 | 155.400% | 189.000% | -89.000% | LOWER_DEMAND_EXCEEDS_CAPACITY |
| bus_2 | 7 | 14 | 155.400% | 189.000% | -89.000% | LOWER_DEMAND_EXCEEDS_CAPACITY |
| bus_3 | 6 | 12 | 133.200% | 162.000% | -62.000% | LOWER_DEMAND_EXCEEDS_CAPACITY |
| bus_4 | 6 | 12 | 133.200% | 162.000% | -62.000% | LOWER_DEMAND_EXCEEDS_CAPACITY |

## 逐流服务（IFS 已包含）

| 流 | 总线 | 服务位下界/上界 | 上界时间 ns（向上取整） | 上界负载 | 状态 |
|---|---|---:|---:|---:|---|
| joint_1_command | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_1_feedback | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_2_command | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_2_feedback | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_3_command | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_3_feedback | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_4_command | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_4_feedback | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_5_command | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_5_feedback | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_6_command | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_6_feedback | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_7_command | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_7_feedback | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_8_command | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_8_feedback | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_9_command | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_9_feedback | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_10_command | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_10_feedback | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_11_command | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_11_feedback | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_12_command | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_12_feedback | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_13_command | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_13_feedback | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_14_command | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_14_feedback | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_15_command | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_15_feedback | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_16_command | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_16_feedback | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_17_command | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_17_feedback | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_18_command | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_18_feedback | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_19_command | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_19_feedback | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_20_command | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_20_feedback | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_21_command | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_21_feedback | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_22_command | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_22_feedback | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_23_command | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_23_feedback | bus_3 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_24_command | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_24_feedback | bus_4 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_25_command | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_25_feedback | bus_1 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_26_command | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |
| joint_26_feedback | bus_2 | 111/135 | 135000 | 13.500% | ESTIMATED |

## 假设

- 正常 Classical CAN 数据帧，SOF 至 CRC sequence 动态填充上界
- 每帧服务包含一次 3 bit Intermission；不额外叠加 IFS
- 所有配置流均计入，包括命令、反馈、诊断和心跳；未配置流量不自动补齐
- sporadic burst 表示每 min_interval_us 最多释放 burst 帧的长期需求包络
- 只计算长期平均需求包络；相位、抖动和突发峰值由后续调度/仿真处理

## 限制

- 结构下界不代表可达到；通用填充上界也不一定对给定 ID/CRC 可达到
- 低于规划目标不证明截止期或硬件可承载；上界超限通常只表示保守预算不足
- 未计错误、重传、过载帧、error-passive 等待、USB、邮箱与处理延迟
- 不支持 exact_frame/user_assumed/measured 时间输入或 FD 时长模型
- 仅报告现有分组，不改变布线、节点或供应商协议；不提供自动重分组

## 完整输入配置

```json
{
  "schema_version": "1.0",
  "project": {
    "name": "MOCK_teaching_26j_4b_1000us",
    "mode": "offline",
    "hardware_enabled": false
  },
  "buses": [
    {
      "name": "bus_1",
      "frame_family": "classical",
      "nominal_bitrate": 1000000,
      "data_bitrate": null,
      "timing_source": "structural_upper",
      "backend": "none",
      "channel": null
    },
    {
      "name": "bus_2",
      "frame_family": "classical",
      "nominal_bitrate": 1000000,
      "data_bitrate": null,
      "timing_source": "structural_upper",
      "backend": "none",
      "channel": null
    },
    {
      "name": "bus_3",
      "frame_family": "classical",
      "nominal_bitrate": 1000000,
      "data_bitrate": null,
      "timing_source": "structural_upper",
      "backend": "none",
      "channel": null
    },
    {
      "name": "bus_4",
      "frame_family": "classical",
      "nominal_bitrate": 1000000,
      "data_bitrate": null,
      "timing_source": "structural_upper",
      "backend": "none",
      "channel": null
    }
  ],
  "nodes": [
    {
      "name": "host_1",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 128,
      "mailboxes": null
    },
    {
      "name": "host_2",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 128,
      "mailboxes": null
    },
    {
      "name": "host_3",
      "bus": "bus_3",
      "tx_queue": "priority",
      "queue_capacity": 128,
      "mailboxes": null
    },
    {
      "name": "host_4",
      "bus": "bus_4",
      "tx_queue": "priority",
      "queue_capacity": 128,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_1",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_2",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_3",
      "bus": "bus_3",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_4",
      "bus": "bus_4",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_5",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_6",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_7",
      "bus": "bus_3",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_8",
      "bus": "bus_4",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_9",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_10",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_11",
      "bus": "bus_3",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_12",
      "bus": "bus_4",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_13",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_14",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_15",
      "bus": "bus_3",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_16",
      "bus": "bus_4",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_17",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_18",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_19",
      "bus": "bus_3",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_20",
      "bus": "bus_4",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_21",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_22",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_23",
      "bus": "bus_3",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_24",
      "bus": "bus_4",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_25",
      "bus": "bus_1",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    },
    {
      "name": "MOCK_motor_26",
      "bus": "bus_2",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    }
  ],
  "streams": [
    {
      "name": "joint_1_command",
      "bus": "bus_1",
      "sender": "host_1",
      "can_id": 256,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_1_feedback",
      "bus": "bus_1",
      "sender": "MOCK_motor_1",
      "can_id": 768,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_2_command",
      "bus": "bus_2",
      "sender": "host_2",
      "can_id": 257,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_2_feedback",
      "bus": "bus_2",
      "sender": "MOCK_motor_2",
      "can_id": 769,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_3_command",
      "bus": "bus_3",
      "sender": "host_3",
      "can_id": 258,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_3_feedback",
      "bus": "bus_3",
      "sender": "MOCK_motor_3",
      "can_id": 770,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_4_command",
      "bus": "bus_4",
      "sender": "host_4",
      "can_id": 259,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_4_feedback",
      "bus": "bus_4",
      "sender": "MOCK_motor_4",
      "can_id": 771,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_5_command",
      "bus": "bus_1",
      "sender": "host_1",
      "can_id": 260,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_5_feedback",
      "bus": "bus_1",
      "sender": "MOCK_motor_5",
      "can_id": 772,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_6_command",
      "bus": "bus_2",
      "sender": "host_2",
      "can_id": 261,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_6_feedback",
      "bus": "bus_2",
      "sender": "MOCK_motor_6",
      "can_id": 773,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_7_command",
      "bus": "bus_3",
      "sender": "host_3",
      "can_id": 262,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_7_feedback",
      "bus": "bus_3",
      "sender": "MOCK_motor_7",
      "can_id": 774,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_8_command",
      "bus": "bus_4",
      "sender": "host_4",
      "can_id": 263,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_8_feedback",
      "bus": "bus_4",
      "sender": "MOCK_motor_8",
      "can_id": 775,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_9_command",
      "bus": "bus_1",
      "sender": "host_1",
      "can_id": 264,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_9_feedback",
      "bus": "bus_1",
      "sender": "MOCK_motor_9",
      "can_id": 776,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_10_command",
      "bus": "bus_2",
      "sender": "host_2",
      "can_id": 265,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_10_feedback",
      "bus": "bus_2",
      "sender": "MOCK_motor_10",
      "can_id": 777,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_11_command",
      "bus": "bus_3",
      "sender": "host_3",
      "can_id": 266,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_11_feedback",
      "bus": "bus_3",
      "sender": "MOCK_motor_11",
      "can_id": 778,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_12_command",
      "bus": "bus_4",
      "sender": "host_4",
      "can_id": 267,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_12_feedback",
      "bus": "bus_4",
      "sender": "MOCK_motor_12",
      "can_id": 779,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_13_command",
      "bus": "bus_1",
      "sender": "host_1",
      "can_id": 268,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_13_feedback",
      "bus": "bus_1",
      "sender": "MOCK_motor_13",
      "can_id": 780,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_14_command",
      "bus": "bus_2",
      "sender": "host_2",
      "can_id": 269,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_14_feedback",
      "bus": "bus_2",
      "sender": "MOCK_motor_14",
      "can_id": 781,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_15_command",
      "bus": "bus_3",
      "sender": "host_3",
      "can_id": 270,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_15_feedback",
      "bus": "bus_3",
      "sender": "MOCK_motor_15",
      "can_id": 782,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_16_command",
      "bus": "bus_4",
      "sender": "host_4",
      "can_id": 271,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_16_feedback",
      "bus": "bus_4",
      "sender": "MOCK_motor_16",
      "can_id": 783,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_17_command",
      "bus": "bus_1",
      "sender": "host_1",
      "can_id": 272,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_17_feedback",
      "bus": "bus_1",
      "sender": "MOCK_motor_17",
      "can_id": 784,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_18_command",
      "bus": "bus_2",
      "sender": "host_2",
      "can_id": 273,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_18_feedback",
      "bus": "bus_2",
      "sender": "MOCK_motor_18",
      "can_id": 785,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_19_command",
      "bus": "bus_3",
      "sender": "host_3",
      "can_id": 274,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_19_feedback",
      "bus": "bus_3",
      "sender": "MOCK_motor_19",
      "can_id": 786,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_20_command",
      "bus": "bus_4",
      "sender": "host_4",
      "can_id": 275,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_20_feedback",
      "bus": "bus_4",
      "sender": "MOCK_motor_20",
      "can_id": 787,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_21_command",
      "bus": "bus_1",
      "sender": "host_1",
      "can_id": 276,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_21_feedback",
      "bus": "bus_1",
      "sender": "MOCK_motor_21",
      "can_id": 788,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_22_command",
      "bus": "bus_2",
      "sender": "host_2",
      "can_id": 277,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_22_feedback",
      "bus": "bus_2",
      "sender": "MOCK_motor_22",
      "can_id": 789,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_23_command",
      "bus": "bus_3",
      "sender": "host_3",
      "can_id": 278,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_23_feedback",
      "bus": "bus_3",
      "sender": "MOCK_motor_23",
      "can_id": 790,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_24_command",
      "bus": "bus_4",
      "sender": "host_4",
      "can_id": 279,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_24_feedback",
      "bus": "bus_4",
      "sender": "MOCK_motor_24",
      "can_id": 791,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_25_command",
      "bus": "bus_1",
      "sender": "host_1",
      "can_id": 280,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_25_feedback",
      "bus": "bus_1",
      "sender": "MOCK_motor_25",
      "can_id": 792,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_26_command",
      "bus": "bus_2",
      "sender": "host_2",
      "can_id": 281,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    },
    {
      "name": "joint_26_feedback",
      "bus": "bus_2",
      "sender": "MOCK_motor_26",
      "can_id": 793,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 1000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 1000,
        "jitter_us": 0,
        "phase_us": 0
      }
    }
  ],
  "protocols": [
    {
      "name": "mock_joint_v1",
      "path": "protocols/mock_joint_v1/protocol.yaml",
      "kind": "mock",
      "revision": null,
      "provenance": null
    }
  ],
  "joints": [
    {
      "name": "MOCK_joint_1",
      "bus": "bus_1",
      "node_id": 1,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_2",
      "bus": "bus_2",
      "node_id": 2,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_3",
      "bus": "bus_3",
      "node_id": 3,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_4",
      "bus": "bus_4",
      "node_id": 4,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_5",
      "bus": "bus_1",
      "node_id": 5,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_6",
      "bus": "bus_2",
      "node_id": 6,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_7",
      "bus": "bus_3",
      "node_id": 7,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_8",
      "bus": "bus_4",
      "node_id": 8,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_9",
      "bus": "bus_1",
      "node_id": 9,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_10",
      "bus": "bus_2",
      "node_id": 10,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_11",
      "bus": "bus_3",
      "node_id": 11,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_12",
      "bus": "bus_4",
      "node_id": 12,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_13",
      "bus": "bus_1",
      "node_id": 13,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_14",
      "bus": "bus_2",
      "node_id": 14,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_15",
      "bus": "bus_3",
      "node_id": 15,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_16",
      "bus": "bus_4",
      "node_id": 16,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_17",
      "bus": "bus_1",
      "node_id": 17,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_18",
      "bus": "bus_2",
      "node_id": 18,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_19",
      "bus": "bus_3",
      "node_id": 19,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_20",
      "bus": "bus_4",
      "node_id": 20,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_21",
      "bus": "bus_1",
      "node_id": 21,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_22",
      "bus": "bus_2",
      "node_id": 22,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_23",
      "bus": "bus_3",
      "node_id": 23,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_24",
      "bus": "bus_4",
      "node_id": 24,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_25",
      "bus": "bus_1",
      "node_id": 25,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    },
    {
      "name": "MOCK_joint_26",
      "bus": "bus_2",
      "node_id": 26,
      "protocol": "mock_joint_v1",
      "joint_direction": 1,
      "zero_offset_rad": 0.0,
      "joint_limits": {
        "position_min_rad": -1.0,
        "position_max_rad": 1.0,
        "velocity_max_rad_s": 0.5,
        "torque_max_Nm": 1.0
      }
    }
  ],
  "analysis": {
    "duration_s": 60.0,
    "seeds": [
      1
    ],
    "planning_load_target": 0.5,
    "error_model": {
      "kind": "none",
      "max_events_per_window": 0,
      "window_ms": 1000,
      "max_retries_per_frame": 0
    }
  },
  "safety": {
    "allow_tx": false,
    "allowed_ids": [],
    "command_ttl_ms": 20,
    "feedback_timeout_ms": 50,
    "owner_lease_ms": 500
  }
}
```
