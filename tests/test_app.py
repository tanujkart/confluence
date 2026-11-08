import os, pytest
from streamlit.testing.v1 import AppTest

ROOT = os.path.join(os.path.dirname(__file__), "..")


@pytest.mark.skipif(not os.path.exists(os.path.join(ROOT, "data", "cache", "live_opps.json")), reason="no cached data")
def test_app_renders_without_exceptions(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.setenv("GRANTSCOUT_DB", str(tmp_path / "t.sqlite"))   # never write test votes into the real app database
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=120).run()
    assert not at.exception, [e.value for e in at.exception]
    at.sidebar.text_input[0].set_value("tester").run()
    assert not at.exception
    assert len(at.tabs) == 7
    # voting shows an "Input saved" confirmation
    good = next(b for b in at.button if b.label == "Good match")
    good.click().run()
    assert not at.exception
    assert any("Input saved" in s.value for s in at.success)
