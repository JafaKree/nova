"""Cuts a stream of mic frames into utterances: one chunk of audio per thing said,
and MicEars, which turns those utterances into text.

The speech detector is swappable. LoudnessDetector is the simple one: a frame
counts as speech when it is loud enough.
"""

import math
from array import array
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from typing import Protocol
from urllib.error import URLError

FRAME_MS = 30


class SpeechDetector(Protocol):
    def is_speech(self, frame: bytes) -> bool: ...


def loudness(frame: bytes) -> float:
    """Root-mean-square level of 16-bit samples (0 is silence, 32767 is the maximum)."""
    samples = array("h", frame)
    if not samples:
        return 0.0
    return math.sqrt(sum(s * s for s in samples) / len(samples))


class LoudnessDetector:
    def __init__(self, threshold: float = 500.0) -> None:
        self.threshold = threshold

    def is_speech(self, frame: bytes) -> bool:
        return loudness(frame) >= self.threshold


def utterances(
    frames: Iterable[bytes],
    detector: SpeechDetector,
    frame_ms: int = FRAME_MS,
    end_silence_ms: int = 900,
    min_speech_ms: int = 300,
    max_ms: int = 15000,
    lead_in_ms: int = 300,
) -> Iterator[bytes]:
    """Yield the audio of each utterance once the speaker pauses.

    A little audio from just before speech starts is kept, so first sounds
    are not clipped. Very short bursts (a click, a cough) are dropped.
    """
    lead_in: deque[bytes] = deque(maxlen=max(1, lead_in_ms // frame_ms))
    current: list[bytes] = []
    speech_frames = quiet_frames = 0

    for frame in frames:
        speaking = detector.is_speech(frame)
        if not current:
            if speaking:
                current, speech_frames, quiet_frames = [*lead_in, frame], 1, 0
                lead_in.clear()
            else:
                lead_in.append(frame)
            continue

        current.append(frame)
        speech_frames += speaking
        quiet_frames = 0 if speaking else quiet_frames + 1
        too_long = len(current) * frame_ms >= max_ms
        if quiet_frames * frame_ms >= end_silence_ms or too_long:
            if speech_frames * frame_ms >= min_speech_ms:
                yield b"".join(current)
            current, speech_frames, quiet_frames = [], 0, 0


class MicEars:
    def __init__(self, speech: Iterable[bytes], to_text: Callable[[bytes], str]) -> None:
        self._speech: Iterator[bytes] = iter(speech)
        self._to_text = to_text

    def listen(self) -> str | None:
        """Wait for the next utterance and return its text, or None when the mic stops."""
        for audio in self._speech:
            try:
                text = self._to_text(audio)
            except URLError as error:
                print(f"(Can't reach the speech-to-text server: {error.reason})")
                continue
            if text:
                return text
        return None
