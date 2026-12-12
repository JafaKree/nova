"""Read-only checks that this machine is ready to run Nova (`uv run nova-check`)."""

from collections.abc import Callable

from nova.device_checks import audio_library, mic_array, serial_port
from nova.host_checks import (
    FAIL,
    OK,
    WARN,
    Result,
    board_release,
    cuda_on_path,
    ollama_model,
    server_up,
)
from nova.settings import Settings, load_settings

MARKS = {OK: "[ok]  ", WARN: "[warn]", FAIL: "[FAIL]"}


def run_checks(settings: Settings) -> list[Result]:
    results = [cuda_on_path(), board_release(), ollama_model(settings)]
    results += [
        server_up("Speech-to-text server", settings.whisper_url, "start the speech-to-text server (see nova-setup)"),
        server_up("Text-to-speech server", settings.tts_url, "start the text-to-speech server (see nova-setup)"),
        audio_library(),
        mic_array(settings.mic_array_usb),
        serial_port(settings.serial_port),
    ]
    return [result for result in results if result is not None]


def report(results: list[Result], say: Callable[[str], None] = print) -> bool:
    for result in results:
        say(f"{MARKS[result.status]} {result.name}")
        if result.fix:
            say(f"       fix: {result.fix}")
    return all(result.status != FAIL for result in results)


def main() -> None:
    raise SystemExit(0 if report(run_checks(load_settings())) else 1)
