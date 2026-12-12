from pathlib import Path

import pytest

from nova import voice_setup
from nova.voice_setup import (
    clone,
    download,
    missing_tools,
    setup,
    start_commands,
    system_hints,
    whisper_build_command,
    whisper_server_path,
)


def test_missing_tools():
    assert missing_tools(lambda tool: None if tool == "cmake" else "/usr/bin/" + tool) == ["cmake"]


def test_download_writes_then_skips(tmp_path):
    fetched = []

    def fetch(url: str, target: Path) -> None:
        fetched.append(url)
        target.write_bytes(b"model")

    target = tmp_path / "models" / "m.bin"

    assert download("http://x/m.bin", target, fetch) is True
    assert download("http://x/m.bin", target, fetch) is False
    assert fetched == ["http://x/m.bin"]
    assert target.read_bytes() == b"model"
    assert not target.with_suffix(".bin.part").exists()


def test_failed_download_leaves_no_model(tmp_path):
    def fetch(url: str, target: Path) -> None:
        target.write_bytes(b"half")
        raise OSError("network gone")

    target = tmp_path / "m.bin"
    with pytest.raises(OSError):
        download("http://x/m.bin", target, fetch)

    assert not target.exists()


def test_clone_skips_existing_folder(tmp_path):
    calls = []

    assert clone("https://repo", tmp_path / "new", lambda cmd, check: calls.append(cmd)) is True
    assert clone("https://repo", tmp_path, lambda cmd, check: calls.append(cmd)) is False
    assert calls == [["git", "clone", "--depth", "1", "https://repo", str(tmp_path / "new")]]


@pytest.mark.parametrize(("gpu", "has_cuda_flag"), [(True, True), (False, False)])
def test_whisper_build_uses_cuda_only_with_gpu(gpu, has_cuda_flag):
    configure, build = whisper_build_command(Path("src"), gpu)

    assert ("-DGGML_CUDA=1" in configure) is has_cuda_flag
    assert build[-2:] == ["--target", "whisper-server"]


@pytest.mark.parametrize("built", ["build/bin/whisper-server", "build/bin/Release/whisper-server.exe"])
def test_whisper_server_found_on_linux_and_windows(tmp_path, built):
    (tmp_path / built).parent.mkdir(parents=True)
    (tmp_path / built).touch()

    assert whisper_server_path(tmp_path) == tmp_path / built


def test_whisper_server_not_built(tmp_path):
    assert whisper_server_path(tmp_path) is None


@pytest.mark.parametrize(("windows", "script"), [(True, r".\start-gpu.ps1"), (False, "./start-gpu.sh")])
def test_start_commands(tmp_path, windows, script):
    whisper, kokoro, nova = start_commands(tmp_path, tmp_path / "m.bin", windows)

    assert whisper.endswith("--port 8080") and "-m " in whisper
    assert script in kokoro
    assert nova == "uv run nova-voice"


def test_portaudio_hint_only_on_linux_without_it():
    hints = system_hints("Linux", lambda name: None)
    assert any("libportaudio2" in h for h in hints)
    assert not any("libportaudio2" in h for h in system_hints("Windows", lambda name: None))
    assert not any("libportaudio2" in h for h in system_hints("Linux", lambda name: "libportaudio.so"))


def test_setup_stops_when_tools_are_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(voice_setup, "missing_tools", lambda: ["cmake"])
    said = []

    assert setup(tmp_path, "base.en", run=pytest.fail, say=said.append) is False
    assert "cmake" in said[0]


def test_setup_runs_every_step(monkeypatch, tmp_path):
    monkeypatch.setattr(voice_setup, "missing_tools", list)
    downloads = []
    monkeypatch.setattr(voice_setup, "download", lambda url, target: downloads.append(url))
    commands = []

    assert setup(tmp_path, "small.en", run=lambda cmd, check: commands.append(cmd[:2]), say=lambda _: None)
    assert commands[0] == ["git", "clone"] and commands[-1] == ["git", "clone"]
    assert ["cmake", "-S"] in commands
    assert downloads == [voice_setup.WHISPER_MODEL_URL.format("small.en"), voice_setup.SILERO_URL]
