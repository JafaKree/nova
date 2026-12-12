"""Hearing while awake: loud sounds become events, and Nova's own voice is not heard as speech."""

from collections.abc import Callable, Iterable, Iterator

from nova import events
from nova.events import Event, EventBus
from nova.listening import loudness
from nova.parts import Ears, Mouth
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
