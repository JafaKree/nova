"""Sets up the voice servers and models. Run with `uv run nova-setup`; safe to re-run.

Builds the whisper.cpp server, fetches Kokoro-FastAPI, and downloads the
whisper and Silero models. Everything lands in voice-stack/ (gitignored).
"""

import argparse
import ctypes.util
import platform
import shutil
import subprocess
import urllib.request
from collections.abc import Callable
from pathlib import Path

WHISPER_REPO = "https://github.com/ggml-org/whisper.cpp"
KOKORO_REPO = "https://github.com/remsky/Kokoro-FastAPI"
WHISPER_MODEL_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-{}.bin"
SILERO_URL = "https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx"

Run = Callable[..., object]


def missing_tools(which: Callable[[str], str | None] = shutil.which) -> list[str]:
    return [tool for tool in ("git", "cmake") if which(tool) is None]


def download(url: str, target: Path, fetch: Callable[[str, Path], object] | None = None) -> bool:
    """Download to target unless it is already there. Returns True if it downloaded."""
    if target.exists():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    (fetch or urllib.request.urlretrieve)(url, partial)
    partial.replace(target)
    return True


def clone(repo: str, target: Path, run: Run = subprocess.run) -> bool:
    if target.exists():
        return False
    run(["git", "clone", "--depth", "1", repo, str(target)], check=True)
    return True


def whisper_build_command(source: Path, gpu: bool) -> list[list[str]]:
    build = source / "build"
    configure = ["cmake", "-S", str(source), "-B", str(build)]
    if gpu:
        configure.append("-DGGML_CUDA=1")
    return [
        configure,
        ["cmake", "--build", str(build), "--config", "Release", "-j", "--target", "whisper-server"],
    ]


def whisper_server_path(source: Path) -> Path | None:
    for candidate in ("build/bin/whisper-server", "build/bin/Release/whisper-server.exe"):
        if (source / candidate).exists():
            return source / candidate
    return None


def start_commands(stack: Path, whisper_model: Path, windows: bool) -> list[str]:
    server = whisper_server_path(stack / "whisper.cpp") or stack / "whisper.cpp/build/bin/whisper-server"
    kokoro = r".\start-gpu.ps1" if windows else "./start-gpu.sh"
    return [
        f"{server} -m {whisper_model} --port 8080",
        f"cd {stack / 'Kokoro-FastAPI'} && {kokoro}   (or start-cpu)",
        "uv run nova-voice",
    ]


def setup(stack: Path, whisper_model: str, run: Run = subprocess.run, say: Callable[[str], None] = print) -> bool:
    missing = missing_tools()
    if missing:
        say(f"Please install {', '.join(missing)} first, then run this again.")
        return False

    source = stack / "whisper.cpp"
    clone(WHISPER_REPO, source, run)
    if whisper_server_path(source) is None:
        gpu = shutil.which("nvcc") is not None
        say(f"Building whisper.cpp server ({'GPU' if gpu else 'CPU only, nvcc not found'})...")
        for command in whisper_build_command(source, gpu):
            run(command, check=True)

    model = stack / "models" / f"ggml-{whisper_model}.bin"
    say(f"Whisper model {whisper_model}...")
    download(WHISPER_MODEL_URL.format(whisper_model), model)
    say("Silero voice detector model...")
    download(SILERO_URL, stack / "models" / "silero_vad.onnx")
    clone(KOKORO_REPO, stack / "Kokoro-FastAPI", run)

    for hint in system_hints():
        say(hint)
    say("Done. To talk to Nova, start each of these in its own terminal:")
    for command in start_commands(stack, model, platform.system() == "Windows"):
        say(f"  {command}")
    return True


def system_hints(
    system: str = platform.system(), find: Callable[[str], str | None] = ctypes.util.find_library
) -> list[str]:
    hints = []
    if system == "Linux" and find("portaudio") is None:
        hints.append("Mic/speaker library missing. On Linux: sudo apt install libportaudio2")
    if shutil.which("espeak-ng") is None:
        hints.append("Optional: install espeak-ng so Kokoro can say unusual words.")
    return hints


def main() -> None:
    parser = argparse.ArgumentParser(description="Set up Nova's voice servers and models.")
    parser.add_argument("--dir", type=Path, default=Path("voice-stack"), help="where to put everything")
    parser.add_argument("--whisper-model", default="base.en", help="e.g. tiny.en, base.en, small.en")
    args = parser.parse_args()
    raise SystemExit(0 if setup(args.dir, args.whisper_model) else 1)
