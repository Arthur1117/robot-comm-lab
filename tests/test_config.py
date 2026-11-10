import copy
import importlib.abc
import json
from pathlib import Path
import subprocess
import sys

import jsonschema
import pytest
import yaml
from pydantic import ValidationError

from robot_comm_lab.config import (
    ConfigInputError, ProjectConfig, config_hash, load_config, parse_config, validation_report,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def data():
    return yaml.safe_load((ROOT / "configs/examples/classical_demo.yaml").read_text(encoding="utf-8"))


def test_book_example_and_schema(data):
    config = ProjectConfig.model_validate(data)
    assert len(config.streams) == 2
    assert config.project.mode == "offline"
    jsonschema.validate(data, ProjectConfig.model_json_schema())
    stored = json.loads((ROOT / "schemas/project.schema.json").read_text(encoding="utf-8"))
    assert stored == ProjectConfig.model_json_schema()


@pytest.mark.parametrize("path,value", [
    (("streams", 0, "traffic", "period_us"), 0),
    (("streams", 0, "traffic", "period_us"), -1),
    (("streams", 0, "traffic", "period_us"), True),
    (("streams", 0, "traffic", "period_us"), "5000"),
    (("streams", 0, "can_id"), 2048),
    (("streams", 0, "can_id"), -1),
    (("streams", 0, "extended"), 1),
    (("streams", 0, "sender"), "missing"),
    (("streams", 0, "brs"), True),
    (("streams", 0, "payload_bytes"), 9),
    (("streams", 0, "traffic", "phase_us"), 5000),
    (("streams", 0, "traffic", "min_interval_us"), 100),
    (("buses", 0, "nominal_bitrate"), 0),
    (("buses", 0, "nominal_bitrate"), True),
    (("buses", 0, "data_bitrate"), 1000000),
    (("buses", 0, "backend"), "socketcan"),
    (("buses", 0, "channel"), "can0"),
    (("nodes", 0, "bus"), "missing"),
    (("nodes", 0, "queue_capacity"), 0),
    (("joints", 0, "joint_direction"), True),
    (("joints", 0, "joint_direction"), 0),
    (("joints", 0, "zero_offset_rad"), float("nan")),
    (("joints", 0, "joint_limits", "velocity_max_rad_s"), float("inf")),
    (("joints", 0, "joint_limits", "position_max_rad"), -2.0),
    (("joints", 0, "protocol"), "missing"),
    (("protocols", 0, "path"), "protocols/../../secret"),
    (("protocols", 0, "path"), "C:/secret.yaml"),
    (("protocols", 0, "path"), "protocols\\secret.yaml"),
    (("protocols", 0, "kind"), "vendor"),
    (("analysis", "seeds"), []),
    (("analysis", "duration_s"), float("nan")),
    (("analysis", "planning_load_target"), 1.1),
    (("safety", "allowed_ids"), [257]),
    (("safety", "allowed_ids"), {"missing": [257]}),
    (("safety", "allow_tx"), True),
    (("project", "hardware_enabled"), True),
    (("project", "mode"), "bench"),
    (("schema_version",), "2.0"),
])
def test_invalid_field_paths(data, path, value):
    target = data
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value
    with pytest.raises(ValidationError) as raised:
        ProjectConfig.model_validate(data)
    expected = ("protocols", 0, "provenance") if path == ("protocols", 0, "kind") else path
    assert any(e["loc"][:len(expected)] == expected for e in raised.value.errors())


@pytest.mark.parametrize("collection", ["buses", "nodes", "streams", "protocols", "joints"])
def test_duplicate_names(data, collection):
    data[collection].append(copy.deepcopy(data[collection][0]))
    with pytest.raises(ValidationError):
        ProjectConfig.model_validate(data)


def test_duplicate_ids_and_wrong_bus(data):
    data["streams"][1]["can_id"] = 257
    with pytest.raises(ValidationError, match="CAN ID"):
        ProjectConfig.model_validate(data)
    data["streams"][1]["can_id"] = 385
    bus = copy.deepcopy(data["buses"][0])
    bus["name"] = "another"
    data["buses"].append(bus)
    data["nodes"][0]["bus"] = "another"
    with pytest.raises(ValidationError, match="同一总线"):
        ProjectConfig.model_validate(data)


def test_extra_fields_at_all_levels(data):
    for item in (data, data["project"], data["streams"][0], data["streams"][0]["traffic"], data["safety"]):
        item["typo"] = 1
        with pytest.raises(ValidationError, match="Extra inputs"):
            ProjectConfig.model_validate(data)
        del item["typo"]


@pytest.mark.parametrize("text", ["x: 1\nx: 2", "x: &a [1]\ny: *a", "!!python/object:os.system {}", "x: [", "- " * 40 + "x"])
def test_unsafe_or_malformed_yaml(text):
    with pytest.raises(ConfigInputError):
        parse_config(text)


def test_size_and_unicode(tmp_path):
    with pytest.raises(ConfigInputError):
        parse_config("x" * 1_000_001)
    f = tmp_path / "bad.yaml"
    f.write_bytes(b"\xff")
    with pytest.raises(UnicodeError):
        load_config(f)


def test_hash_is_canonical_and_sensitive(data):
    first = ProjectConfig.model_validate(data)
    reordered = dict(reversed(list(data.items())))
    assert config_hash(first) == config_hash(ProjectConfig.model_validate(reordered))
    data["streams"][0]["traffic"]["period_us"] = 6000
    assert config_hash(first) != config_hash(ProjectConfig.model_validate(data))


def test_fd_config_is_not_timing_approval():
    config = load_config(ROOT / "configs/examples/fd_demo_unverified.yaml")
    assert validation_report(config)["fd_status"] == "UNVERIFIED_MODEL"
    config.streams[0].payload_bytes = 10
    with pytest.raises(ValidationError, match="载荷长度"):
        ProjectConfig.model_validate(config.model_dump())


def test_sporadic_contract(data):
    traffic = data["streams"][0]["traffic"]
    traffic.update(kind="sporadic", period_us=None, min_interval_us=5000, burst=3)
    ProjectConfig.model_validate(data)
    traffic["min_interval_us"] = None
    with pytest.raises(ValidationError):
        ProjectConfig.model_validate(data)


def test_cli_exit_codes_and_offline_import_boundary():
    # Fail the child process immediately if core validation attempts to import
    # a driver, UI, or networking library. Tests themselves never create a bus.
    script = '''
import importlib.abc, sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'can', 'streamlit', 'serial', 'pcan'}:
            raise AssertionError('Forbidden offline import: ' + fullname)
sys.meta_path.insert(0, Block())
def audit(event, args):
    if event in {'socket.__new__', 'ctypes.dlopen'}:
        raise AssertionError('Forbidden offline access: ' + event)
sys.addaudithook(audit)
from robot_comm_lab.cli import main
sys.argv = ['robot-comm', 'validate', sys.argv[1]]
raise SystemExit(main())
'''
    for command, path, code in [("validate", "configs/examples/classical_demo.yaml", 0),
                       ("validate", "configs/invalid/zero_period.yaml", 2),
                       ("validate", "configs/invalid/missing_sender.yaml", 2),
                       ("plan", "configs/examples/classical_demo.yaml", 0)]:
        script_to_run = script.replace("['robot-comm', 'validate', sys.argv[1]]", f"['robot-comm', '{command}', sys.argv[1]]")
        run = subprocess.run([sys.executable, "-X", "utf8", "-c", script_to_run, path], cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8")
        assert run.returncode == code, run.stderr
        result = json.loads(run.stdout)
        assert result["physical_tx_count"] == 0
        expected_status = "COMPLETE_ESTIMATE" if command == "plan" else ("VALID_CONFIG" if code == 0 else "INVALID_CONFIG")
        assert result["status"] == expected_status

