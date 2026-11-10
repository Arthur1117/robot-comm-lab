"""Explicitly fictional teaching configurations; no device commands or motor model."""

from pydantic import BaseModel, ConfigDict, Field

from .config import ProjectConfig


class TeachingScenario(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    joints: int = Field(default=26, ge=1, le=100)
    bus_count: int = Field(default=4, ge=1, le=16)
    period_us: int = Field(default=1000, gt=0, le=10_000_000)
    nominal_bitrate: int = Field(default=1_000_000, gt=0, le=1_000_000)
    payload_bytes: int = Field(default=8, ge=0, le=8)


def teaching_config(scenario: TeachingScenario) -> ProjectConfig:
    """Distribute fictional joints round-robin: 26/4 gives 7/7/6/6."""
    s = TeachingScenario.model_validate(scenario.model_dump())
    buses, nodes, streams, joints = [], [], [], []
    for i in range(s.bus_count):
        name = f"bus_{i + 1}"
        buses.append(dict(name=name, frame_family="classical", nominal_bitrate=s.nominal_bitrate,
                          timing_source="structural_upper", backend="none"))
        nodes.append(dict(name=f"host_{i + 1}", bus=name, tx_queue="priority", queue_capacity=128))
    for i in range(s.joints):
        bus_number = i % s.bus_count + 1
        bus = f"bus_{bus_number}"
        motor = f"MOCK_motor_{i + 1}"
        nodes.append(dict(name=motor, bus=bus, tx_queue="priority", queue_capacity=16))
        joints.append(dict(name=f"MOCK_joint_{i + 1}", bus=bus, node_id=i + 1, protocol="mock_joint_v1",
                           joint_direction=1, zero_offset_rad=0.0,
                           joint_limits=dict(position_min_rad=-1.0, position_max_rad=1.0,
                                             velocity_max_rad_s=0.5, torque_max_Nm=1.0)))
        for role, sender, id_base in (("command", f"host_{bus_number}", 0x100), ("feedback", motor, 0x300)):
            streams.append(dict(name=f"joint_{i + 1}_{role}", bus=bus, sender=sender, can_id=id_base + i,
                                extended=False, frame_type="data", is_fd=False, brs=False,
                                payload_bytes=s.payload_bytes, padding_byte=0,
                                traffic=dict(kind="periodic", period_us=s.period_us, deadline_us=s.period_us,
                                             jitter_us=0, phase_us=0)))
    return ProjectConfig.model_validate(dict(schema_version="1.0",
        project=dict(name=f"MOCK_teaching_{s.joints}j_{s.bus_count}b_{s.period_us}us", mode="offline"),
        buses=buses, nodes=nodes, streams=streams, joints=joints,
        protocols=[dict(name="mock_joint_v1", path="protocols/mock_joint_v1/protocol.yaml", kind="mock")],
        analysis=dict(duration_s=60, seeds=[1], planning_load_target=0.5,
                      error_model=dict(kind="none", max_events_per_window=0, window_ms=1000, max_retries_per_frame=0)),
        safety=dict(allow_tx=False, allowed_ids=[], command_ttl_ms=20, feedback_timeout_ms=50, owner_lease_ms=500)))
