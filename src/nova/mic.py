"""Reads live audio from a microphone as small frames of 16-bit mono samples.

sounddevice is imported only when the mic is opened, so tests and text chat
never need audio hardware or the PortAudio library.
"""

import queue
from collections.abc import Iterator

SAMPLE_RATE = 16000
FRAME_MS = 30


def pick_device(name: str | None) -> int | str | None:
    """Turn the NOVA_MIC setting into what sounddevice expects: index, name part, or default."""
    if not name or not name.strip():
        return None
    name = name.strip()
    return int(name) if name.isdigit() else name


def mic_frames(
    device: int | str | None = None, rate: int = SAMPLE_RATE, frame_ms: int = FRAME_MS
) -> Iterator[bytes]:
    """Yield raw audio frames from the microphone for as long as the caller keeps reading."""
    import sounddevice

    frames: queue.Queue[bytes] = queue.Queue()

    def on_audio(data, frame_count, time, status) -> None:
        frames.put(bytes(data))

    with sounddevice.RawInputStream(
        samplerate=rate,
        channels=1,
        dtype="int16",
        blocksize=rate * frame_ms // 1000,
        device=device,
        callback=on_audio,
    ):
        while True:
            yield frames.get()
