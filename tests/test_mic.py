import sys
import types
from typing import ClassVar

import pytest

from nova.mic import mic_frames, pick_device


class FakeStream:
    """Stands in for sounddevice.RawInputStream: feeds set chunks to the callback on open."""

    opened: ClassVar[list[dict]] = []
    chunks: ClassVar[list[bytes]] = []
    closed = False

    def __init__(self, callback, **kwargs) -> None:
        self.callback = callback
        FakeStream.opened.append(kwargs)

    def __enter__(self):
        for chunk in FakeStream.chunks:
            self.callback(memoryview(chunk), len(chunk) // 2, None, None)
        return self

    def __exit__(self, *exc) -> None:
        FakeStream.closed = True


@pytest.fixture
def fake_sounddevice(monkeypatch):
    FakeStream.opened, FakeStream.chunks, FakeStream.closed = [], [], False
    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(RawInputStream=FakeStream))
    return FakeStream


@pytest.mark.parametrize(
    ("setting", "expected"),
    [(None, None), ("", None), ("  ", None), ("3", 3), (" ReSpeaker ", "ReSpeaker")],
)
def test_pick_device(setting, expected):
    assert pick_device(setting) == expected


def test_frames_arrive_in_order_as_bytes(fake_sounddevice):
    fake_sounddevice.chunks = [b"\x01\x00" * 480, b"\x02\x00" * 480]
    frames = mic_frames()

    assert [next(frames), next(frames)] == fake_sounddevice.chunks


def test_mic_opens_16k_mono_30ms_frames(fake_sounddevice):
    fake_sounddevice.chunks = [b"\x00\x00"]
    next(mic_frames(device=2))

    assert fake_sounddevice.opened == [
        {"samplerate": 16000, "channels": 1, "dtype": "int16", "blocksize": 480, "device": 2}
    ]


def test_stopping_closes_the_mic(fake_sounddevice):
    fake_sounddevice.chunks = [b"\x00\x00"]
    frames = mic_frames()
    next(frames)

    frames.close()

    assert fake_sounddevice.closed is True
