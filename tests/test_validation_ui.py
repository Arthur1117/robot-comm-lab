from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not (ROOT/'configs/capture_examples.json').exists(),reason='Local private company captures required')
def test_validation_models_queue_and_dataset_switch():
    app=AppTest.from_file(ROOT/'ui/workbench_app.py',default_timeout=60).run()
    app.button(key='example_raw_can').click().run()
    assert not app.exception
    assert any(t.label=='仿真校验' for t in app.tabs)
    next(b for b in app.button if b.label=='建立并检验观测流模型').click().run()
    assert not app.exception
    next(b for b in app.button if b.label=='运行队列场景对照').click().run()
    assert not app.exception
    assert any('以下是上次运行快照' in c.value for c in app.caption)
    app.button(key='example_telemetry').click().run()
    assert not app.exception
    assert any('当前为采样CSV' in w.value for w in app.warning)
    next(b for b in app.button if b.label=='建立并检验观测流模型').click().run()
    assert not app.exception
    next(b for b in app.button if b.label=='运行队列场景对照').click().run()
    assert not app.exception
    assert any('帧格式不明' in e.value for e in app.error)
    next(c for c in app.checkbox if c.label.startswith('仅为试算')).check().run()
    next(b for b in app.button if b.label=='运行队列场景对照').click().run()
    assert not app.exception and not app.error
