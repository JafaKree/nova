import email.parser
import email.policy
import io
import json
import threading
import urllib.error
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from nova.whisper import to_wav, transcribe


class FakeWhisperServer:
    """A stand-in for whisper-server that records each upload and replies with set text."""

    def __init__(self, text: str = " Turn on the lights. ", status: int = 200) -> None:
        self.uploads: list[dict] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"]))
                fake.uploads.append({"path": self.path, "form": _parse_form(self.headers, body)})
                payload = json.dumps({"text": text}).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args) -> None:
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def _parse_form(headers, body: bytes) -> dict[str, bytes]:
    raw = f"Content-Type: {headers['Content-Type']}\r\n\r\n".encode() + body
    message = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(raw)
    return {part.get_param("name", header="content-disposition"): part.get_payload(decode=True)
            for part in message.iter_parts()}


@pytest.fixture
def whisper_server():
    server = FakeWhisperServer()
    yield server
    server.close()


def test_to_wav_makes_16k_mono_16bit():
    with wave.open(io.BytesIO(to_wav(b"\x01\x00" * 160))) as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 16000)
        assert wav.getnframes() == 160


def test_transcribe_returns_trimmed_text(whisper_server):
    assert transcribe(b"\x00\x00" * 1600, whisper_server.url) == "Turn on the lights."


def test_transcribe_posts_a_wav_file_to_inference(whisper_server):
    pcm = b"\x02\x00" * 800

    transcribe(pcm, whisper_server.url + "/")

    upload = whisper_server.uploads[0]
    assert upload["path"] == "/inference"
    assert upload["form"]["response_format"] == b"json"
    with wave.open(io.BytesIO(upload["form"]["file"])) as wav:
        assert wav.readframes(800) == pcm


def test_server_error_is_raised():
    server = FakeWhisperServer(status=500)
    try:
        with pytest.raises(urllib.error.HTTPError):
            transcribe(b"\x00\x00", server.url)
    finally:
        server.close()


def test_no_server_raises_a_connection_error():
    with pytest.raises(urllib.error.URLError):
        transcribe(b"\x00\x00", "http://127.0.0.1:9")
