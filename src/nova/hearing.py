"""Hearing and speaking for nova-awake.

- LoudTap watches mic frames on their way to speech detection and puts a loud
  sound event on the bus for a sudden bang or shout.
- EchoGuard drops anything heard while Nova is talking (or just after), so she
  doesn't answer her own voice. NOVA_BARGE_IN=1 lets it through, for a mic
  that cancels her echo itself.
- WorldMouth marks Nova as speaking in the world state while she talks.
"""

from collections.abc import Callable, Iterable, Iterator

from nova import events
from nova.events import Event, EventBus
from nova.listening import loudness
from nova.voice import Ears, Mouth
from nova.world import World

LOUD_RMS = 8000.0
LOUD_GAP = 2.0
ECHO_TAIL = 1.0
FRESH_DIRECTION = 2.0


class LoudTap:
    def __init__(self, bus: EventBus, world: World, threshold: float = LOUD_RMS) -> None:
        self.bus, self.world, self.threshold = bus, world, threshold
        self._last: float | None = None

    def check(self, frame: bytes) -> bool:
        if loudness(frame) < self.threshold:
            return False
        s = self.world.snapshot()
        if s.speaking or (self._last is not None and s.now - self._last < LOUD_GAP):
            return False
        self._last = s.now
        fresh = s.sound is not None and s.age(s.sound.at) < FRESH_DIRECTION
        direction = s.sound.direction if fresh else 0.0
        self.bus.put(Event(events.SOUND, "mic", {"direction": direction, "loud": True}, s.now))
        return True

    def frames(self, frames: Iterable[bytes]) -> Iterator[bytes]:
        for frame in frames:
            self.check(frame)
            yield frame


class EchoGuard:
    def __init__(self, ears: Ears, world: World, barge_in: bool = False) -> None:
        self.ears, self.world, self.barge_in = ears, world, barge_in

    def listen(self) -> str | None:
        while True:
            heard = self.ears.listen()
            if heard is None or self.barge_in or not self._own_voice():
                return heard

    def _own_voice(self) -> bool:
        s = self.world.snapshot()
        return s.speaking or s.age(s.last_spoke_at) < ECHO_TAIL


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


def start(settings, bus: EventBus, world: World, stop, log: Callable[[str], None]) -> Mouth:
    """Start the mic, speech-to-text and direction senses; return the mouth to speak with."""
    from nova import direction, senses
    from nova.ears import MicEars
    from nova.listening import LoudnessDetector, utterances
    from nova.mic import mic_frames, pick_device
    from nova.speech import KokoroMouth
    from nova.whisper import transcribe

    tap = LoudTap(bus, world)
    frames = tap.frames(mic_frames(pick_device(settings.mic)))
    ears = MicEars(utterances(frames, LoudnessDetector()), lambda audio: transcribe(audio, settings.whisper_url))
    senses.start(senses.ears, EchoGuard(ears, world, settings.barge_in), bus, name="ears")

    read = direction.open_array(settings.mic_array_usb)
    if read is None:
        log("(No mic array found, so no sound direction.)")
    else:
        sense = direction.DirectionSense(read, bus, settings.doa_offset, settings.doa_reversed)
        senses.start(sense.run, stop, name="direction")
    return KokoroMouth(settings.tts_url, settings.voice, pick_device(settings.speaker))
