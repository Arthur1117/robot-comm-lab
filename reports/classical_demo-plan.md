# Classical CAN 离线容量报告

状态：COMPLETE_ESTIMATE；模型：classical-structural-1.0
软件：1.0.0；依赖：{"pydantic": "2.14.2", "PyYAML": "6.0.3"}
来源：task-book-1.0/6.2; linux-v6.12/include/linux/can/length.h；规划目标：50.000%
配置 SHA-256：8ec3a2ddeaa797114ea6700790976c5cd47bb485e2bca11d187e4653a1270607

调度/截止期：NOT_ANALYZED；非硬件实测。

| 总线 | 关节 | 流 | 结构下界负载 | 保守上界负载 | 预算余量 | 容量状态 |
|---|---:|---:|---:|---:|---:|---|
| leg_left | 1 | 2 | 4.440% | 5.400% | 94.600% | WITHIN_PLANNING_TARGET |

## 逐流服务（IFS 已包含）

| 流 | 总线 | 服务位下界/上界 | 上界时间 ns（向上取整） | 上界负载 | 状态 |
|---|---|---:|---:|---:|---|
| joint_1_command | leg_left | 111/135 | 135000 | 2.700% | ESTIMATED |
| joint_1_feedback | leg_left | 111/135 | 135000 | 2.700% | ESTIMATED |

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
    "name": "mock_single_joint",
    "mode": "offline",
    "hardware_enabled": false
  },
  "buses": [
    {
      "name": "leg_left",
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
      "name": "host",
      "bus": "leg_left",
      "tx_queue": "priority",
      "queue_capacity": 64,
      "mailboxes": null
    },
    {
      "name": "mock_motor_1",
      "bus": "leg_left",
      "tx_queue": "priority",
      "queue_capacity": 16,
      "mailboxes": null
    }
  ],
  "streams": [
    {
      "name": "joint_1_command",
      "bus": "leg_left",
      "sender": "host",
      "can_id": 257,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 5000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 4000,
        "jitter_us": 100,
        "phase_us": 0
      }
    },
    {
      "name": "joint_1_feedback",
      "bus": "leg_left",
      "sender": "mock_motor_1",
      "can_id": 385,
      "extended": false,
      "frame_type": "data",
      "is_fd": false,
      "brs": false,
      "payload_bytes": 8,
      "padding_byte": 0,
      "traffic": {
        "kind": "periodic",
        "period_us": 5000,
        "min_interval_us": null,
        "burst": 1,
        "deadline_us": 4000,
        "jitter_us": 100,
        "phase_us": 1000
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
      "name": "left_knee",
      "bus": "leg_left",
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
    }
  ],
  "analysis": {
    "duration_s": 60.0,
    "seeds": [
      1,
      2,
      3,
      4,
      5,
      6,
      7,
      8,
      9,
      10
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
