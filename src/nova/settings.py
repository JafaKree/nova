"""Model settings for Nova.

Defaults live here. Any value can be overridden on one machine with an
environment variable, so the PC and the Jetson can differ without code edits:

    NOVA_MODEL       Ollama model name      (default: qwen3.5:9b)
    NOVA_OLLAMA_URL  Ollama server address  (default: http://localhost:11434)
    NOVA_THINK       let the model "think" before answering (default: off)
    NOVA_DB          file where Nova keeps her memory (default: data/nova.db)
    NOVA_BODY        none, fake (prints moves) or chassis (default: none)
    NOVA_SERIAL      the chassis's serial port (default: /dev/ttyTHS1)
    NOVA_WHISPER_URL speech-to-text server (default: http://127.0.0.1:8080)
    NOVA_MIC         microphone index or part of its name (default: system default)
    NOVA_TTS_URL     text-to-speech server (default: http://127.0.0.1:8880)
    NOVA_VOICE       voice name on that server (default: af_heart)
    NOVA_SPEAKER     speaker index or part of its name (default: system default)
    NOVA_LISTEN      nova-awake uses the mic and speaker too (default: off)
    NOVA_BARGE_IN    keep listening while Nova talks, for an echo-cancelling mic (default: off)
    NOVA_DOA_OFFSET  degrees added to the mic array's sound direction (default: 0)
    NOVA_DOA_REVERSED  the mic array's angle runs the other way round (default: off)
    NOVA_MIC_ARRAY_USB the mic array's USB id, vendor:product in hex (default: 2886:001a)

Thinking is off by default: qwen3.5 otherwise reasons silently for a long
time before the first word appears. Set NOVA_THINK=1 to turn it back on.
"""

import os
from dataclasses import dataclass

DEFAULT_MODEL = "gemma3:12b"
DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_THINK = False
DEFAULT_DB = "data/nova.db"
DEFAULT_BODY = "none"
DEFAULT_SERIAL = "/dev/ttyTHS1"
DEFAULT_MIC_ARRAY_USB = "2886:001a"
DEFAULT_WHISPER_URL = "http://127.0.0.1:8080"
DEFAULT_TTS_URL = "http://127.0.0.1:8880"
DEFAULT_VOICE = "af_heart"
TRUE_WORDS = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    model: str = DEFAULT_MODEL
    ollama_url: str = DEFAULT_OLLAMA_URL
    think: bool = DEFAULT_THINK
    db_path: str = DEFAULT_DB
    body: str = DEFAULT_BODY
    serial_port: str = DEFAULT_SERIAL
    whisper_url: str = DEFAULT_WHISPER_URL
    mic: str = ""
    tts_url: str = DEFAULT_TTS_URL
    voice: str = DEFAULT_VOICE
    speaker: str = ""
    listen: bool = False
    barge_in: bool = False
    doa_offset: float = 0.0
    doa_reversed: bool = False
    mic_array_usb: str = DEFAULT_MIC_ARRAY_USB


def load_settings() -> Settings:
    """Return the defaults, with any NOVA_* environment variables applied."""
    return Settings(
        model=os.environ.get("NOVA_MODEL", DEFAULT_MODEL),
        ollama_url=os.environ.get("NOVA_OLLAMA_URL", DEFAULT_OLLAMA_URL),
        think=_env_flag("NOVA_THINK", DEFAULT_THINK),
        db_path=os.environ.get("NOVA_DB", DEFAULT_DB),
        body=os.environ.get("NOVA_BODY", DEFAULT_BODY).strip().lower(),
        serial_port=os.environ.get("NOVA_SERIAL", DEFAULT_SERIAL),
        whisper_url=os.environ.get("NOVA_WHISPER_URL", DEFAULT_WHISPER_URL),
        mic=os.environ.get("NOVA_MIC", ""),
        tts_url=os.environ.get("NOVA_TTS_URL", DEFAULT_TTS_URL),
        voice=os.environ.get("NOVA_VOICE", DEFAULT_VOICE),
        speaker=os.environ.get("NOVA_SPEAKER", ""),
        listen=_env_flag("NOVA_LISTEN", False),
        barge_in=_env_flag("NOVA_BARGE_IN", False),
        doa_offset=float(os.environ.get("NOVA_DOA_OFFSET", "0") or 0),
        doa_reversed=_env_flag("NOVA_DOA_REVERSED", False),
        mic_array_usb=os.environ.get("NOVA_MIC_ARRAY_USB", DEFAULT_MIC_ARRAY_USB),
    )


def _env_flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in TRUE_WORDS
