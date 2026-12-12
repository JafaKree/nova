"""Checks that this machine is ready to run Nova. Run with `uv run nova-check`.

Changes nothing: each failed check prints the command that fixes it.
"""

import ctypes.util
import json
import os
import shutil
import socket
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from nova.direction import find_device, parse_usb_id
from nova.settings import Settings, load_settings

OK, WARN, FAIL = "ok", "warn", "fail"
MARKS = {OK: "[ok]  ", WARN: "[warn]", FAIL: "[FAIL]"}
CUDA_BIN = Path("/usr/local/cuda/bin")
RELEASE_FILE = Path("/etc/nv_tegra_release")
BAD_RELEASES = {"36.4.7"}


@dataclass(frozen=True)
class Result:
    name: str
    status: str
    fix: str = ""


def cuda_on_path(cuda_bin: Path = CUDA_BIN, which: Callable[[str], str | None] = shutil.which) -> Result:
    if which("nvcc") or not cuda_bin.exists():
        return Result("CUDA compiler on PATH", OK)
    return Result("CUDA compiler on PATH", FAIL, f"export PATH={cuda_bin}:$PATH  (add it to ~/.bashrc)")


def board_release(release_file: Path = RELEASE_FILE) -> Result | None:
    if not release_file.exists():
        return None
    head = release_file.read_text().split(",")
    major = head[0].split("R")[-1].split()[0]
    revision = next((part.split(":")[1].strip() for part in head if "REVISION" in part), "")
    version = f"{major}.{revision}"
    if version in BAD_RELEASES:
        return Result(f"Board release {version}", WARN, "known to break the GPU for Ollama; reflash 36.4.4")
    return Result(f"Board release {version}", OK)


def ollama_model(settings: Settings, fetch: Callable[[str], bytes] | None = None) -> Result:
    name = f"Ollama has {settings.model}"
    try:
        body = (fetch or _get)(settings.ollama_url.rstrip("/") + "/api/tags")
    except OSError:
        return Result(name, FAIL, "start Ollama: sudo systemctl start ollama")
    models = {model["name"] for model in json.loads(body).get("models", [])}
    wanted = settings.model if ":" in settings.model else settings.model + ":latest"
    if wanted in models:
        return Result(name, OK)
    return Result(name, FAIL, f"ollama pull {settings.model}")


def server_up(name: str, url: str, fix: str, connect: Callable[[str, int], object] | None = None) -> Result:
    parts = urllib.parse.urlsplit(url)
    try:
        (connect or _connect)(parts.hostname or "127.0.0.1", parts.port or 80)
    except OSError:
        return Result(name, FAIL, fix)
    return Result(name, OK)


def audio_library(find: Callable[[str], str | None] = ctypes.util.find_library) -> Result:
    if find("portaudio"):
        return Result("Audio library", OK)
    return Result("Audio library", FAIL, "sudo apt install libportaudio2")


def mic_array(usb_id: str, find: Callable[[int, int], str | None] = find_device) -> Result:
    if not usb_id:
        return Result("Mic array", WARN, "set NOVA_MIC_ARRAY_USB to its vendor:product id from lsusb")
    try:
        vendor, product = parse_usb_id(usb_id)
    except ValueError:
        return Result("Mic array", FAIL, f"NOVA_MIC_ARRAY_USB={usb_id!r} is not vendor:product in hex")
    path = find(vendor, product)
    if path is None:
        return Result("Mic array plugged in", WARN, f"no USB device {usb_id}; plug it in")
    if os.access(path, os.R_OK | os.W_OK):
        return Result("Mic array readable", OK)
    rule = f'SUBSYSTEM=="usb", ATTR{{idVendor}}=="{vendor:04x}", ATTR{{idProduct}}=="{product:04x}", MODE="0666"'
    return Result("Mic array readable", FAIL, f"add a udev rule: {rule}")


def serial_port(port: str, proc: Path = Path("/proc")) -> Result:
    name = f"Serial port {port}"
    if not os.path.exists(port):
        return Result(name, WARN, "no such port (fine off the robot; set NOVA_SERIAL if it moved)")
    if not os.access(port, os.R_OK | os.W_OK):
        return Result(name, FAIL, "sudo usermod -aG dialout $USER, then log out and back in")
    holders = list(port_holders(port, proc))
    if holders:
        return Result(name, FAIL, f"in use by {', '.join(holders)}; stop it (crontab -e if it starts on boot)")
    return Result(name, OK)


def port_holders(port: str, proc: Path = Path("/proc")) -> Iterator[str]:
    target = os.path.realpath(port)
    for pid_dir in proc.iterdir():
        if not pid_dir.name.isdigit() or int(pid_dir.name) == os.getpid():
            continue
        try:
            fds = list((pid_dir / "fd").iterdir())
            if any(os.path.realpath(fd) == target for fd in fds):
                command = (pid_dir / "cmdline").read_bytes().replace(b"\0", b" ").decode().strip()
                yield f"{pid_dir.name} ({command})"
        except OSError:
            continue


def run_checks(settings: Settings) -> list[Result]:
    results = [cuda_on_path(), board_release(), ollama_model(settings)]
    results += [
        server_up("Speech-to-text server", settings.whisper_url, "start whisper-server (see nova-setup)"),
        server_up("Text-to-speech server", settings.tts_url, "start Kokoro (start-cpu.sh in voice-stack)"),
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


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=3) as response:
        return response.read()


def _connect(host: str, port: int) -> None:
    socket.create_connection((host, port), timeout=2).close()


def main() -> None:
    raise SystemExit(0 if report(run_checks(load_settings())) else 1)
