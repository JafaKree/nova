"""Nova's mouth: turns text into speech with a local Kokoro server and plays it.

The server speaks the OpenAI-style /v1/audio/speech API (as Kokoro-FastAPI
does) and returns raw 16-bit mono samples at 24 kHz.
"""

import json
import urllib.request
from collections.abc import Callable
from urllib.error import URLError

from nova.parts import Mouth
from nova.world import World

KOKORO_RATE = 24000
TIMEOUT_SECONDS = 30


def synthesize(text: str, url: str, voice: str) -> bytes:
    """Ask the server to say the text and return the raw audio."""
    body = json.dumps(
        {"model": "kokoro", "input": text, "voice": voice, "response_format": "pcm"}
    ).encode()
    request = urllib.request.Request(
        f"{url.rstrip('/')}/v1/audio/speech",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read()


def play(pcm: bytes, rate: int = KOKORO_RATE, device: int | str | None = None) -> None:
    """Play raw 16-bit mono audio and return once it has finished."""
    import sounddevice

    with sounddevice.RawOutputStream(
        samplerate=rate, channels=1, dtype="int16", device=device
    ) as stream:
        stream.write(pcm)


class KokoroMouth:
    def __init__(self, url: str, voice: str, device: int | str | None = None) -> None:
        self.url, self.voice, self.device = url, voice, device

    def speak(self, text: str) -> None:
        try:
            audio = synthesize(text, self.url, self.voice)
        except URLError as error:
            print(f"(Can't reach the text-to-speech server: {error.reason})")
            return
        play(audio, device=self.device)


class WorldMouth:
    def __init__(self, mouth: Mouth, world: World, out: Callable[[str], None] | None = None) -> None:
        self.mouth, self.world, self.out = mouth, world, out

    def __call__(self, text: str) -> None:
        if self.out:
            self.out(text)
        self.world.set(speaking=True)
        try:
            self.mouth.speak(text)
        finally:
            self.world.set(speaking=False, last_spoke_at=self.world.snapshot().now)
