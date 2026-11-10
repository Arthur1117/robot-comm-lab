"""Schema v1 structural and semantic validation; no device access."""

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

PositiveInt = Annotated[int, Field(gt=0)]
NonNegativeInt = Annotated[int, Field(ge=0)]
Name = Annotated[str, Field(min_length=1, max_length=200, pattern=r"\S")]
Finite = Annotated[float, Field(allow_inf_nan=False)]
PositiveFloat = Annotated[float, Field(gt=0, allow_inf_nan=False)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Project(StrictModel):
    name: Name
    mode: Literal["offline", "virtual", "replay", "listen_only", "bench"] = "offline"
    hardware_enabled: bool = False


class Bus(StrictModel):
    name: Name
    frame_family: Literal["classical", "fd_iso"]
    nominal_bitrate: PositiveInt
    data_bitrate: PositiveInt | None = None
    timing_source: Literal["structural_upper", "exact_frame", "user_assumed", "measured"]
    backend: Literal["none", "virtual", "replay", "pcan", "socketcan"] = "none"
    channel: Name | None = None


class Node(StrictModel):
    name: Name
    bus: Name
    tx_queue: Literal["priority", "fifo"]
    queue_capacity: Annotated[int, Field(gt=0, le=100000)]
    mailboxes: PositiveInt | None = None


class Traffic(StrictModel):
    kind: Literal["periodic", "sporadic"]
    period_us: PositiveInt | None = None
    min_interval_us: PositiveInt | None = None
    burst: PositiveInt = 1
    deadline_us: PositiveInt
    jitter_us: NonNegativeInt
    phase_us: NonNegativeInt


class Stream(StrictModel):
    name: Name
    bus: Name
    sender: Name
    can_id: Annotated[int, Field(ge=0, le=0x1FFFFFFF)]
    extended: bool
    frame_type: Literal["data"]
    is_fd: bool
    brs: bool
    payload_bytes: Annotated[int, Field(ge=0, le=64)]
    padding_byte: Annotated[int, Field(ge=0, le=255)]
    traffic: Traffic


class Provenance(StrictModel):
    document: Name
    version: Name
    published: Name
    sha256: Annotated[str, Field(pattern=r"^[0-9a-fA-F]{64}$")]
    license_or_authorization: Name
    reviewer: Name


class Protocol(StrictModel):
    name: Name
    path: Name
    kind: Literal["mock", "vendor"]
    revision: Name | None = None
    provenance: Provenance | None = None


class JointLimits(StrictModel):
    position_min_rad: Finite
    position_max_rad: Finite
    velocity_max_rad_s: PositiveFloat
    torque_max_Nm: PositiveFloat


class Joint(StrictModel):
    name: Name
    bus: Name
    node_id: NonNegativeInt
    protocol: Name
    joint_direction: int
    zero_offset_rad: Finite
    joint_limits: JointLimits


class ErrorModel(StrictModel):
    # Other error models need a reviewed schema and are intentionally rejected in M0.
    kind: Literal["none"]
    max_events_per_window: Annotated[int, Field(ge=0, le=0)]
    window_ms: PositiveInt
    max_retries_per_frame: Annotated[int, Field(ge=0, le=0)]


class Analysis(StrictModel):
    duration_s: Annotated[float, Field(gt=0, le=3600, allow_inf_nan=False)]
    seeds: Annotated[list[Annotated[int, Field(ge=0, le=0xFFFFFFFF)]], Field(min_length=1, max_length=100)]
    planning_load_target: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 0.5
    error_model: ErrorModel


class Safety(StrictModel):
    allow_tx: bool = False
    # Empty list retains compatibility with the task-book example. Nonempty IDs
    # must be scoped by bus, avoiding accidental cross-bus authorization.
    allowed_ids: dict[str, list[Annotated[int, Field(ge=0, le=0x1FFFFFFF)]]] | list[int] = Field(default_factory=list)
    command_ttl_ms: PositiveInt
    feedback_timeout_ms: PositiveInt
    owner_lease_ms: PositiveInt


class ProjectConfig(StrictModel):
    schema_version: Literal["1.0"]
    project: Project
    buses: Annotated[list[Bus], Field(min_length=1, max_length=1000)]
    nodes: Annotated[list[Node], Field(min_length=1, max_length=10000)]
    streams: Annotated[list[Stream], Field(max_length=10000)]
    protocols: Annotated[list[Protocol], Field(max_length=1000)]
    joints: Annotated[list[Joint], Field(max_length=10000)]
    analysis: Analysis
    safety: Safety

    @model_validator(mode="after")
    def semantic_checks(self):
        errors = []

        def check(ok, loc, message):
            if not ok:
                errors.append({"type": "value_error", "loc": tuple(loc), "input": None,
                               "ctx": {"error": ValueError(message)}})

        for collection in ("buses", "nodes", "streams", "protocols", "joints"):
            seen = set()
            for i, item in enumerate(getattr(self, collection)):
                check(item.name not in seen, (collection, i, "name"), "名称必须唯一")
                seen.add(item.name)
        buses = {b.name: b for b in self.buses}
        nodes = {n.name: n for n in self.nodes}
        protocols = {p.name: p for p in self.protocols}
        check(not self.project.hardware_enabled, ("project", "hardware_enabled"), "M0 不支持硬件访问")
        check(self.project.mode in ("offline", "virtual", "replay"), ("project", "mode"), "UNSUPPORTED_BACKEND：M0 仅检查离线/虚拟/回放配置")
        check(not self.safety.allow_tx, ("safety", "allow_tx"), "M0 未实现发送门禁，禁止 allow_tx=true")
        for i, b in enumerate(self.buses):
            loc = ("buses", i)
            check(b.frame_family != "classical" or b.data_bitrate is None, (*loc, "data_bitrate"), "经典 CAN 不允许数据段速率")
            check(b.backend in ("none", "virtual", "replay"), (*loc, "backend"), "UNSUPPORTED_BACKEND：未实现物理后端")
            if self.project.mode == "offline":
                check(b.backend == "none", (*loc, "backend"), "offline 模式必须使用 none")
                check(b.channel is None, (*loc, "channel"), "offline 模式不使用通道")
            else:
                check(b.backend in ("none", self.project.mode), (*loc, "backend"), "后端与 project.mode 不匹配")
        for i, n in enumerate(self.nodes):
            check(n.bus in buses, ("nodes", i, "bus"), "引用的总线不存在")
        ids = set()
        fd_lengths = {0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64}
        for i, s in enumerate(self.streams):
            loc = ("streams", i)
            check(s.bus in buses, (*loc, "bus"), "引用的总线不存在")
            check(s.sender in nodes, (*loc, "sender"), "引用的发送节点不存在")
            if s.sender in nodes:
                check(nodes[s.sender].bus == s.bus, (*loc, "sender"), "发送节点与流不在同一总线")
            check(s.extended or s.can_id <= 0x7FF, (*loc, "can_id"), "标准帧 ID 必须 <= 0x7FF")
            key = (s.bus, s.extended, s.can_id)
            check(key not in ids, (*loc, "can_id"), "同总线、格式的 CAN ID 重复；v1 每 ID 仅定义一条流")
            ids.add(key)
            check(not s.brs or s.is_fd, (*loc, "brs"), "BRS 必须用于 FD 帧")
            check(s.payload_bytes in fd_lengths if s.is_fd else s.payload_bytes <= 8,
                  (*loc, "payload_bytes"), "载荷长度不是合法的线上长度；不隐式填充")
            if s.bus in buses:
                b = buses[s.bus]
                check(not s.is_fd or b.frame_family == "fd_iso", (*loc, "is_fd"), "FD 帧需要 fd_iso 总线")
                check(not s.brs or b.data_bitrate is not None, ("buses", self.buses.index(b), "data_bitrate"), "BRS 需要数据段速率")
            t = s.traffic
            if t.kind == "periodic":
                check(t.period_us is not None, (*loc, "traffic", "period_us"), "periodic 必须设置 period_us")
                check(t.min_interval_us is None, (*loc, "traffic", "min_interval_us"), "periodic 不允许 min_interval_us")
                check(t.burst == 1, (*loc, "traffic", "burst"), "周期流 burst 必须为 1")
                interval = t.period_us
            else:
                check(t.min_interval_us is not None, (*loc, "traffic", "min_interval_us"), "sporadic 必须设置 min_interval_us")
                check(t.period_us is None, (*loc, "traffic", "period_us"), "sporadic 不允许 period_us")
                interval = t.min_interval_us
            if interval is not None:
                check(t.phase_us < interval, (*loc, "traffic", "phase_us"), "相位必须小于周期/最小间隔")
        for i, p in enumerate(self.protocols):
            # Lexical check only: never open a protocol file from an uploaded config.
            path = PurePosixPath(p.path)
            check(not path.is_absolute() and "\\" not in p.path and ":" not in p.path
                  and ".." not in path.parts and len(path.parts) >= 3 and path.parts[0] == "protocols",
                  ("protocols", i, "path"), "路径必须位于 protocols/ 内，使用相对路径和正斜杠")
            if p.kind == "vendor":
                check(p.revision is not None and p.provenance is not None, ("protocols", i, "provenance"), "供应商协议必须有版本与资料来源/hash；不表示内容已审核")
        joint_nodes = set()
        for i, j in enumerate(self.joints):
            loc = ("joints", i)
            check(j.bus in buses, (*loc, "bus"), "引用的总线不存在")
            check(j.protocol in protocols, (*loc, "protocol"), "引用的协议不存在")
            check(j.joint_direction in (-1, 1), (*loc, "joint_direction"), "方向只能为 -1 或 1")
            check(j.joint_limits.position_min_rad < j.joint_limits.position_max_rad,
                  (*loc, "joint_limits", "position_max_rad"), "位置上限必须大于下限")
            check((j.bus, j.node_id) not in joint_nodes, (*loc, "node_id"), "同总线关节 node_id 重复")
            joint_nodes.add((j.bus, j.node_id))
        if isinstance(self.safety.allowed_ids, list):
            check(not self.safety.allowed_ids, ("safety", "allowed_ids"), "非空白名单必须使用 总线名: [ID] 映射")
        else:
            for bus, allowed in self.safety.allowed_ids.items():
                check(bus in buses, ("safety", "allowed_ids", bus), "白名单总线不存在")
                check(len(allowed) == len(set(allowed)), ("safety", "allowed_ids", bus), "白名单 ID 重复")
        if errors:
            raise ValidationError.from_exception_data(type(self).__name__, errors)
        return self


class ConfigInputError(ValueError):
    pass


class UniqueSafeLoader(yaml.SafeLoader):
    """Reject duplicate keys, aliases and YAML merge keys rather than hide inputs."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ConfigInputError("YAML 不允许别名/锚点引用")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ConfigInputError("YAML 对象字段名必须为字符串")
            if key in result:
                raise ConfigInputError(f"YAML 重复字段 {key!r}，第 {key_node.start_mark.line + 1} 行")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def parse_config(text: str) -> ProjectConfig:
    if len(text.encode("utf-8")) > 1_000_000:
        raise ConfigInputError("配置文件不得超过 1 MB")
    # Bounded nesting also avoids exhausting Python recursion in the safe loader.
    try:
        depth = 0
        for event in yaml.parse(text, Loader=UniqueSafeLoader):
            if isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
                depth += 1
                if depth > 32:
                    raise ConfigInputError("YAML 嵌套不得超过 32 层")
            elif isinstance(event, (yaml.MappingEndEvent, yaml.SequenceEndEvent)):
                depth -= 1
        data = yaml.load(text, Loader=UniqueSafeLoader)
    except (yaml.YAMLError, RecursionError) as exc:
        raise ConfigInputError(f"YAML 解析失败：{exc}") from exc
    return ProjectConfig.model_validate(data)


def load_config(path: Path) -> ProjectConfig:
    with path.open("rb") as source:
        raw = source.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ConfigInputError("配置文件不得超过 1 MB")
    return parse_config(raw.decode("utf-8-sig"))


def config_hash(config: ProjectConfig) -> str:
    canonical = json.dumps(config.model_dump(), ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validation_report(config: ProjectConfig) -> dict:
    from importlib.metadata import version
    from . import __version__

    return {"status": "VALID_CONFIG", "stage": "M0", "config_hash": config_hash(config),
            "model_revision": "schema-1.0/m0-1", "software_version": __version__,
            "dependencies": {p: version(p) for p in ("pydantic", "PyYAML")},
            "summary": {"project": config.project.name, "buses": len(config.buses),
                        "nodes": len(config.nodes), "streams": len(config.streams),
                        "joints": len(config.joints)},
            "hardware_access": "NOT_IMPLEMENTED", "physical_tx_count": 0,
            "timing_status": "NOT_IMPLEMENTED",
            "fd_status": "UNVERIFIED_MODEL" if any(s.is_fd for s in config.streams) else "NOT_REQUESTED",
            "assumptions": ["仅校验配置结构和跨字段语义；不加载协议资产或后端"],
            "limitations": ["配置通过不表示带宽、可调度性、协议、标定或硬件安全通过",
                            "virtual/replay 仅为配置值，本阶段没有运行传输"]}


def error_report(exc: Exception) -> dict:
    if isinstance(exc, ValidationError):
        errors = [{"path": ".".join(map(str, e["loc"])) or "$", "message": e["msg"]}
                  for e in exc.errors(include_url=False)]
    else:
        errors = [{"path": "$", "message": str(exc)}]
    return {"status": "INVALID_CONFIG", "errors": errors, "physical_tx_count": 0}
