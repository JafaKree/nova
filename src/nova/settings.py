"""Model settings for Nova.

Defaults live here. Any value can be overridden on one machine with an
environment variable, so the PC and the Jetson can differ without code edits:

    NOVA_MODEL       Ollama model name      (default: qwen3.5:9b)
    NOVA_OLLAMA_URL  Ollama server address  (default: http://localhost:11434)
    NOVA_THINK       let the model "think" before answering (default: off)
    NOVA_DB          file where Nova keeps her memory (default: data/nova.db)
    NOVA_BODY        none, fake (prints moves) or chassis (default: none)
    NOVA_SERIAL      the chassis's serial port (default: /dev/ttyTHS1)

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
TRUE_WORDS = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    model: str = DEFAULT_MODEL
    ollama_url: str = DEFAULT_OLLAMA_URL
    think: bool = DEFAULT_THINK
    db_path: str = DEFAULT_DB
    body: str = DEFAULT_BODY
    serial_port: str = DEFAULT_SERIAL


def load_settings() -> Settings:
    """Return the defaults, with any NOVA_* environment variables applied."""
    return Settings(
        model=os.environ.get("NOVA_MODEL", DEFAULT_MODEL),
        ollama_url=os.environ.get("NOVA_OLLAMA_URL", DEFAULT_OLLAMA_URL),
        think=_env_flag("NOVA_THINK", DEFAULT_THINK),
        db_path=os.environ.get("NOVA_DB", DEFAULT_DB),
        body=os.environ.get("NOVA_BODY", DEFAULT_BODY).strip().lower(),
        serial_port=os.environ.get("NOVA_SERIAL", DEFAULT_SERIAL),
    )


def _env_flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in TRUE_WORDS
