import json

import pytest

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


def test_server_up_connects_for_real():
    import socket

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        assert server_up("Local", f"http://127.0.0.1:{port}", "start it").status == OK
