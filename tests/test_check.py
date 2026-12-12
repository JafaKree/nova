import pytest

from nova.check import main, report, run_checks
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


def test_run_checks_feeds_settings_to_each_check(monkeypatch):
    seen = {}
    monkeypatch.setattr("nova.check.ollama_model", lambda settings: seen.setdefault("model", settings.model) and None)
    monkeypatch.setattr("nova.check.server_up", lambda name, url, fix: seen.setdefault(name, url) and None)
    monkeypatch.setattr("nova.check.mic_array", lambda usb_id: seen.setdefault("mic", usb_id) and None)
    monkeypatch.setattr("nova.check.serial_port", lambda port: seen.setdefault("serial", port) and None)
    settings = Settings(
        model="acme:1b", whisper_url="http://a:1", tts_url="http://b:2", mic_array_usb="abcd:0001", serial_port="/dev/x"
    )
    run_checks(settings)
    assert seen == {
        "model": "acme:1b",
        "Speech-to-text server": "http://a:1",
        "Text-to-speech server": "http://b:2",
        "mic": "abcd:0001",
        "serial": "/dev/x",
    }


@pytest.mark.parametrize(("status", "code"), [(OK, 0), (WARN, 0), (FAIL, 1)])
def test_main_exit_code(monkeypatch, status, code):
    monkeypatch.setattr("nova.check.run_checks", lambda settings: [Result("A", status)])
    monkeypatch.setattr("nova.check.report", lambda results: status != FAIL)
    with pytest.raises(SystemExit) as exit_info:
        main()
    assert exit_info.value.code == code
