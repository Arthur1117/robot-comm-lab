from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]

def test_workbench_navigation_and_parameters():
    app=AppTest.from_file(str(ROOT/'ui/workbench_app.py'),default_timeout=30).run()
    assert not app.exception
    app.radio[0].set_value('机器人与参数').run()
    assert any(m.value=='26 / 6' for m in app.metric)
    next(n for n in app.number_input if n.label=='命令周期 μs').set_value(1000)
    next(b for b in app.button if b.label=='应用单轴通信参数').click().run()
    assert not app.exception
    assert any(m.value=='43.20%' for m in app.metric)
    # Reset before checking default budgets.
    next(b for b in app.button if b.label=='载入参考模型').click().run()
    app.radio[0].set_value('容量与链路').run()
    assert not app.exception
    assert any(m.value=='32.40%' for m in app.metric)
    app.radio[0].set_value('时序仿真').run()
    assert not app.exception
    next(b for b in app.button if b.label=='运行离线仿真').click().run()
    assert not app.exception
    assert app.session_state['sim_result']['status']=='OBSERVED_ONLY'
    app.radio[0].set_value('虚拟电机与日志').run()
    assert not app.exception
    next(b for b in app.button if b.label=='执行一次虚拟事务').click().run()
    assert not app.exception
    assert app.session_state['virtual_result']['state']=='ACTIVE'
    app.radio[0].set_value('工程与报告').run()
    assert not app.exception
    next(s for s in app.selectbox if s.label=='参考模型').set_value('12轴下肢参考')
    next(b for b in app.button if b.label=='载入参考模型').click().run()
    assert not app.exception
    assert any(m.value=='12 / 2' for m in app.metric)
