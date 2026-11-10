from pathlib import Path
from streamlit.testing.v1 import AppTest
import pytest

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.skipif(not (ROOT/'configs/capture_examples.json').exists(),reason='Company captures are local private fixtures')
def test_real_replay_and_old_workspace_navigation():
    app=AppTest.from_file(ROOT/'ui/workbench_app.py',default_timeout=45).run()
    assert not app.exception
    app.button(key='example_telemetry').click().run()
    assert not app.exception
    assert app.metric[0].value=='143,358'
    app.slider(key='real_cursor').set_value(120.0).run()
    assert not app.exception
    app.selectbox(key='real_part').set_value('wheel_left').run()
    assert not app.exception
    assert any('左轮速' in m.label for m in app.metric)
    next(b for b in app.button if b.label=='按当前状态生成工程与报告').click().run()
    assert not app.exception
    assert '"cursor_s": 120.0' in app.session_state['real_export']['project']
    import json
    saved=json.loads(app.session_state['real_export']['project'])
    app.slider(key='real_cursor').set_value(20.0).run()
    app.session_state['pending_real_project']=saved
    app.run()
    assert not app.exception
    assert app.slider(key='real_cursor').value==120.0
    assert app.selectbox(key='real_part').value=='wheel_left'
    app.radio(key='navigation').set_value('机器人与参数').run()
    assert not app.exception
    app.radio(key='navigation').set_value('真实数据 · 双轮足').run()
    assert not app.exception
    app.button(key='example_raw_can').click().run()
    assert not app.exception
    assert app.metric[0].value=='13,061'

