import pytest

from nova.settings import (
    DEFAULT_DB,
    DEFAULT_MODEL,
    DEFAULT_OLLAMA_URL,
    DEFAULT_WHISPER_URL,
    load_settings,
)


def test_defaults_without_env(monkeypatch):
    monkeypatch.delenv("NOVA_MODEL", raising=False)
    monkeypatch.delenv("NOVA_OLLAMA_URL", raising=False)
    monkeypatch.delenv("NOVA_THINK", raising=False)
    monkeypatch.delenv("NOVA_DB", raising=False)
    monkeypatch.delenv("NOVA_WHISPER_URL", raising=False)
    monkeypatch.delenv("NOVA_MIC", raising=False)
    for name in ("NOVA_TTS_URL", "NOVA_VOICE", "NOVA_SPEAKER"):
        monkeypatch.delenv(name, raising=False)

    settings = load_settings()

    assert settings.model == DEFAULT_MODEL == "gemma3:12b"
    assert settings.ollama_url == DEFAULT_OLLAMA_URL == "http://localhost:11434"
    assert settings.think is False
    assert settings.db_path == DEFAULT_DB == "data/nova.db"
    assert settings.whisper_url == DEFAULT_WHISPER_URL == "http://127.0.0.1:8080"
    assert settings.mic == ""
    assert settings.tts_url == "http://127.0.0.1:8880"
    assert settings.voice == "af_heart"
    assert settings.speaker == ""


def test_env_vars_override_defaults(monkeypatch):
    monkeypatch.setenv("NOVA_MODEL", "qwen3.5:2b")
    monkeypatch.setenv("NOVA_OLLAMA_URL", "http://jetson.local:11434")

    settings = load_settings()

    assert settings.model == "qwen3.5:2b"
    assert settings.ollama_url == "http://jetson.local:11434"


@pytest.mark.parametrize("value", ["1", "true", "YES", " on "])
def test_nova_think_turns_thinking_on(monkeypatch, value):
    monkeypatch.setenv("NOVA_THINK", value)

    assert load_settings().think is True


@pytest.mark.parametrize("value", ["0", "false", "no", ""])
def test_nova_think_other_values_keep_it_off(monkeypatch, value):
    monkeypatch.setenv("NOVA_THINK", value)

    assert load_settings().think is False


def test_nova_db_sets_where_memory_is_kept(monkeypatch):
    monkeypatch.setenv("NOVA_DB", "/home/alex/nova/memory.db")

    assert load_settings().db_path == "/home/alex/nova/memory.db"


def test_body_defaults_to_none_and_can_be_set(monkeypatch):
    monkeypatch.delenv("NOVA_BODY", raising=False)
    monkeypatch.delenv("NOVA_SERIAL", raising=False)
    assert load_settings().body == "none"
    assert load_settings().serial_port == "/dev/ttyTHS1"

    monkeypatch.setenv("NOVA_BODY", " Chassis ")
    monkeypatch.setenv("NOVA_SERIAL", "/dev/ttyUSB0")
    assert load_settings().body == "chassis"
    assert load_settings().serial_port == "/dev/ttyUSB0"


def test_whisper_url_can_be_overridden(monkeypatch):
    monkeypatch.setenv("NOVA_WHISPER_URL", "http://jetson.local:9000")

    assert load_settings().whisper_url == "http://jetson.local:9000"


def test_mic_can_be_chosen(monkeypatch):
    monkeypatch.setenv("NOVA_MIC", "ReSpeaker")

    assert load_settings().mic == "ReSpeaker"


def test_voice_settings_can_be_overridden(monkeypatch):
    monkeypatch.setenv("NOVA_TTS_URL", "http://jetson.local:8880")
    monkeypatch.setenv("NOVA_VOICE", "bf_emma")
    monkeypatch.setenv("NOVA_SPEAKER", "2")

    settings = load_settings()

    assert (settings.tts_url, settings.voice, settings.speaker) == ("http://jetson.local:8880", "bf_emma", "2")


def test_hearing_settings(monkeypatch):
    for name in ("NOVA_LISTEN", "NOVA_BARGE_IN", "NOVA_DOA_OFFSET", "NOVA_DOA_REVERSED"):
        monkeypatch.delenv(name, raising=False)
    s = load_settings()
    assert (s.listen, s.barge_in, s.doa_offset, s.doa_reversed) == (False, False, 0.0, False)

    monkeypatch.setenv("NOVA_LISTEN", "1")
    monkeypatch.setenv("NOVA_BARGE_IN", "yes")
    monkeypatch.setenv("NOVA_DOA_OFFSET", "-90")
    monkeypatch.setenv("NOVA_DOA_REVERSED", "on")
    s = load_settings()
    assert (s.listen, s.barge_in, s.doa_offset, s.doa_reversed) == (True, True, -90.0, True)


def test_mic_array_usb_id(monkeypatch):
    monkeypatch.delenv("NOVA_MIC_ARRAY_USB", raising=False)
    assert load_settings().mic_array_usb == "2886:001a"

    monkeypatch.setenv("NOVA_MIC_ARRAY_USB", "1234:abcd")
    assert load_settings().mic_array_usb == "1234:abcd"
