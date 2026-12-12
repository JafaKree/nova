import json
import sys
import threading
import types
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from nova.speech import KokoroMouth, WorldMouth, play, synthesize
from nova.world import World

AUDIO = b"\x10\x00\x20\x00" * 100


class FakeKokoroServer:
    def __init__(self, status: int = 200) -> None:
        self.requests: list[dict] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"]))
                fake.requests.append({"path": self.path, "json": json.loads(body)})
                self.send_response(status)
                self.send_header("Content-Type", "audio/pcm")
                self.end_headers()
                self.wfile.write(AUDIO)

            def log_message(self, *args) -> None:
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class FakeOutputStream:
    def __init__(self, played: list, **kwargs) -> None:
        self.played, self.kwargs = played, kwargs

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        pass

    def write(self, pcm: bytes) -> None:
        self.played.append((self.kwargs, pcm))


@pytest.fixture
def kokoro():
    server = FakeKokoroServer()
    yield server
    server.close()


@pytest.fixture
def speaker(monkeypatch):
    played: list = []
    fake = types.SimpleNamespace(RawOutputStream=lambda **kw: FakeOutputStream(played, **kw))
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    return played


def test_synthesize_asks_for_raw_audio_in_the_chosen_voice(kokoro):
    audio = synthesize("Lights are on.", kokoro.url + "/", "af_heart")

    assert audio == AUDIO
    assert kokoro.requests == [
        {
            "path": "/v1/audio/speech",
            "json": {"model": "kokoro", "input": "Lights are on.", "voice": "af_heart", "response_format": "pcm"},
        }
    ]


def test_server_error_is_raised():
    server = FakeKokoroServer(status=500)
    try:
        with pytest.raises(urllib.error.HTTPError):
            synthesize("hi", server.url, "af_heart")
    finally:
        server.close()


def test_play_writes_24k_mono_audio(speaker):
    play(AUDIO, device=1)

    assert speaker == [({"samplerate": 24000, "channels": 1, "dtype": "int16", "device": 1}, AUDIO)]


def test_mouth_says_the_text_out_loud(kokoro, speaker):
    KokoroMouth(kokoro.url, "af_heart").speak("Done.")

    assert kokoro.requests[0]["json"]["input"] == "Done."
    assert speaker[0][1] == AUDIO


def test_mouth_without_a_server_reports_it_and_stays_quiet(speaker, capsys):
    KokoroMouth("http://127.0.0.1:9", "af_heart").speak("Done.")

    assert speaker == []
    assert "Can't reach the text-to-speech server" in capsys.readouterr().out


def test_world_mouth_marks_speaking_and_shows_the_text():
    world = World(lambda: 10.0)
    seen, shown = [], []

    class Mouth:
        def speak(self, text):
            seen.append((text, world.snapshot().speaking))

    WorldMouth(Mouth(), world, shown.append)("Hello.")

    assert seen == [("Hello.", True)] and shown == ["Hello."]
    s = world.snapshot()
    assert not s.speaking and s.last_spoke_at == 10.0
