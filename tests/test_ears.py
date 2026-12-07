from urllib.error import URLError

from nova.ears import MicEars


def test_listen_returns_text_for_each_utterance():
    ears = MicEars([b"a", b"b"], {b"a": "lights on", b"b": "thanks"}.get)

    assert [ears.listen(), ears.listen(), ears.listen()] == ["lights on", "thanks", None]


def test_empty_transcripts_are_skipped():
    ears = MicEars([b"noise", b"a"], {b"noise": "", b"a": "hello"}.get)

    assert ears.listen() == "hello"


def test_server_down_is_reported_and_listening_continues(capsys):
    def to_text(audio: bytes) -> str:
        if audio == b"first":
            raise URLError("connection refused")
        return "hello"

    ears = MicEars([b"first", b"second"], to_text)

    assert ears.listen() == "hello"
    assert "Can't reach the speech-to-text server" in capsys.readouterr().out
