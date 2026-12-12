"""Checks of the host: the GPU toolchain, the board release, Ollama and the speech servers."""

import json
import shutil
import socket
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from nova.settings import Settings

OK, WARN, FAIL = "ok", "warn", "fail"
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


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=3) as response:
        return response.read()


def _connect(host: str, port: int) -> None:
    socket.create_connection((host, port), timeout=2).close()
