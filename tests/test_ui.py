import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from robot_comm_lab.config import load_config, validation_report
from robot_comm_lab.planning import plan

ROOT = Path(__file__).resolve().parents[1]


def test_ui_valid_invalid_recovery_and_core_parity():
    app = AppTest.from_file(str(ROOT / "ui/app.py"), default_timeout=30).run()
    assert not app.exception
    assert len(app.success) == 1
    assert json.loads(app.json[0].value) == validation_report(load_config(ROOT / "configs/examples/classical_demo.yaml"))
    assert json.loads(app.json[1].value) == plan(load_config(ROOT / "configs/examples/classical_demo.yaml"))
    original = app.text_area[0].value
    app.text_area[0].set_value(original.replace("period_us: 5000", "period_us: 0", 1)).run()
    assert not app.exception
    assert app.error
    assert any("streams.0.traffic.period_us" in c.value for c in app.code)
    app.text_area[0].set_value(original).run()
    assert not app.exception
    assert app.success
    app.selectbox[0].select("CAN-FD：配置示例（时长模型未核实）").run()
    assert not app.exception
    assert any("UNVERIFIED_MODEL" in w.value for w in app.warning)
    assert any("INCOMPLETE_MODEL" in w.value for w in app.warning)


def test_ui_teaching_comparison_and_overload():
    app = AppTest.from_file(str(ROOT / "ui/app.py"), default_timeout=30).run()
    assert not app.exception
    assert any(m.value == "189.000%" for m in app.metric)
    app.number_input[2].set_value(5000)
    app.button[0].click().run()
    assert not app.exception
    assert any(m.value == "37.800%" for m in app.metric)
    assert json.loads(app.json[-1].value)["busiest_utilization_upper"] == 0.378
    app.selectbox[0].select("26 关节 / 4 总线 / 1 kHz：超预算").run()
    assert not app.exception
    current = json.loads(app.json[1].value)
    assert current["busiest_utilization_upper"] == 1.89
    assert all(b["capacity_status"] == "LOWER_DEMAND_EXCEEDS_CAPACITY" for b in current["buses"])
