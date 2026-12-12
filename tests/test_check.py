import json
import os

import pytest

from nova import check
from nova.check import (
    FAIL,
    OK,
    WARN,
    Result,
    audio_library,
    board_release,
    cuda_on_path,
    mic_array,
    ollama_model,
    port_holders,
    report,
    serial_port,
    server_up,
)
from nova.settings import Settings


def test_cuda_on_path_passes_when_nvcc_found(tmp_path):
    assert cuda_on_path(tmp_path, lambda tool: "/usr/bin/nvcc").status == OK


def test_cuda_on_path_fails_when_installed_but_hidden(tmp_path):
    result = cuda_on_path(tmp_path, lambda tool: None)
    assert result.status == FAIL
    assert str(tmp_path) in result.fix


def test_cuda_on_path_passes_without_cuda(tmp_path):
    assert cuda_on_path(tmp_path / "missing", lambda tool: None).status == OK


RELEASE = "# R36 (release), REVISION: {}, GCID: 1, BOARD: generic, EABI: aarch64, DATE: today\n"


@pytest.mark.parametrize(("revision", "status"), [("4.4", OK), ("4.7", WARN)])
def test_board_release(tmp_path, revision, status):
    release = tmp_path / "release"
    release.write_text(RELEASE.format(revision))
    result = board_release(release)
    assert result.status == status
    assert f"36.{revision}" in result.name


def test_board_release_skipped_off_the_board(tmp_path):
    assert board_release(tmp_path / "missing") is None


def tags(*names: str) -> bytes:
    return json.dumps({"models": [{"name": name} for name in names]}).encode()


def test_ollama_model_found():
    settings = Settings(model="gemma3:4b")
    assert ollama_model(settings, lambda url: tags("gemma3:4b")).status == OK


def test_ollama_model_without_tag_means_latest():
    settings = Settings(model="acme")
    assert ollama_model(settings, lambda url: tags("acme:latest")).status == OK


def test_ollama_model_missing_says_pull():
    result = ollama_model(Settings(model="gemma3:4b"), lambda url: tags("other:1b"))
    assert result.status == FAIL
    assert result.fix == "ollama pull gemma3:4b"


def test_ollama_down():
    def refuse(url: str) -> bytes:
        raise ConnectionRefusedError

    assert ollama_model(Settings(), refuse).status == FAIL


def test_server_up_uses_host_and_port():
    seen = []
    result = server_up("Speech", "http://127.0.0.1:8080", "start it", lambda host, port: seen.append((host, port)))
    assert result.status == OK
    assert seen == [("127.0.0.1", 8080)]


def test_server_down_gives_fix():
    def refuse(host: str, port: int) -> None:
        raise OSError

    assert server_up("Speech", "http://127.0.0.1:8080", "start it", refuse) == Result("Speech", FAIL, "start it")


def test_audio_library():
    assert audio_library(lambda name: "libportaudio.so.2").status == OK
    assert audio_library(lambda name: None).fix == "sudo apt install libportaudio2"


def test_mic_array_unset_is_only_a_warning():
    assert mic_array("").status == WARN


def test_mic_array_bad_id():
    assert mic_array("acme").status == FAIL


def test_mic_array_unplugged_is_only_a_warning():
    assert mic_array("abcd:0001", lambda vendor, product: None).status == WARN


def test_mic_array_readable(tmp_path):
    device = tmp_path / "001"
    device.write_bytes(b"")
    seen = []
    assert mic_array("abcd:0001", lambda vendor, product: seen.append((vendor, product)) or str(device)).status == OK
    assert seen == [(0xABCD, 0x0001)]


def test_mic_array_not_readable_suggests_udev_rule(tmp_path, monkeypatch):
    device = tmp_path / "001"
    device.write_bytes(b"")
    monkeypatch.setattr(check.os, "access", lambda path, mode: False)
    result = mic_array("abcd:0001", lambda vendor, product: str(device))
    assert result.status == FAIL
    assert 'ATTR{idVendor}=="abcd"' in result.fix


def test_serial_port_missing_is_a_warning(tmp_path):
    assert serial_port(str(tmp_path / "ttyX"), tmp_path).status == WARN


def test_serial_port_without_permission(tmp_path, monkeypatch):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    monkeypatch.setattr(check.os, "access", lambda path, mode: False)
    assert "dialout" in serial_port(str(port), tmp_path).fix


def fake_proc(tmp_path, port, pid="4242", command=b"python\0robot_app.py\0"):
    proc = tmp_path / "proc"
    fd = proc / pid / "fd"
    fd.mkdir(parents=True)
    os.symlink(port, fd / "3")
    (proc / pid / "cmdline").write_bytes(command)
    (proc / "self").mkdir()
    return proc


def test_port_holders_names_the_program(tmp_path):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    proc = fake_proc(tmp_path, port)
    assert list(port_holders(str(port), proc)) == ["4242 (python robot_app.py)"]


def test_serial_port_in_use_fails(tmp_path):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    result = serial_port(str(port), fake_proc(tmp_path, port))
    assert result.status == FAIL
    assert "4242" in result.fix


def test_serial_port_free(tmp_path):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    other = tmp_path / "other"
    other.write_bytes(b"")
    assert serial_port(str(port), fake_proc(tmp_path, other)).status == OK


def test_report_passes_with_warnings_and_fails_on_failure():
    lines = []
    assert report([Result("A", OK), Result("B", WARN, "do b")], lines.append)
    assert lines == ["[ok]   A", "[warn] B", "       fix: do b"]
    assert not report([Result("C", FAIL, "do c")], lambda line: None)
