from nova.check import report, run_checks
from nova.host_checks import FAIL, OK, WARN, Result
from nova.settings import Settings


def test_report_passes_with_warnings_and_fails_on_failure():
    lines = []
    assert report([Result("A", OK), Result("B", WARN, "do b")], lines.append)
    assert lines == ["[ok]   A", "[warn] B", "       fix: do b"]
    assert not report([Result("C", FAIL, "do c")], lambda line: None)


def test_run_checks_skips_checks_that_do_not_apply(monkeypatch):
    monkeypatch.setattr("nova.check.board_release", lambda: None)
    monkeypatch.setattr("nova.check.ollama_model", lambda settings: Result("Ollama", OK))
    names = [result.name for result in run_checks(Settings(whisper_url="http://127.0.0.1:9", tts_url="http://127.0.0.1:9"))]
    assert "Speech-to-text server" in names
    assert not any(name.startswith("Board release") for name in names)
