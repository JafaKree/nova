from array import array

from nova import events
from nova.events import Event, EventBus
from nova.hearing import EchoGuard, LoudTap, WorldMouth
from nova.world import World


class Clock:
    def __init__(self, now: float = 10.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def frame(level: int) -> bytes:
    return array("h", [level] * 480).tobytes()


def test_loud_frames_become_loud_sounds_with_a_fresh_direction():
    clock = Clock()
    bus, world = EventBus(), World(clock)
    world.apply(Event(events.SOUND, data={"direction": -90}, at=9.5))
    tap = LoudTap(bus, world)

    assert list(tap.frames([frame(100), frame(20000)])) == [frame(100), frame(20000)]
    event = bus.get(timeout=0)
    assert event.kind == events.SOUND and event.data == {"direction": -90, "loud": True}
    assert bus.get(timeout=0) is None


def test_loud_sounds_are_spaced_out_and_ignored_while_nova_talks():
    clock = Clock()
    bus, world = EventBus(), World(clock)
    tap = LoudTap(bus, world)

    assert tap.check(frame(20000))
    assert not tap.check(frame(20000))
    clock.now = 13
    world.set(speaking=True)
    assert not tap.check(frame(20000))


class ScriptedEars:
    def __init__(self, world, script):
        self.world, self.script = world, iter(script)

    def listen(self):
        heard, speaking = next(self.script)
        self.world.set(speaking=speaking)
        return heard


def test_echo_guard_drops_what_is_heard_while_nova_talks():
    world = World(Clock())
    ears = ScriptedEars(world, [("Nova's own words", True), ("hello", False), (None, False)])
    guard = EchoGuard(ears, world)

    assert guard.listen() == "hello"
    assert guard.listen() is None


def test_echo_guard_drops_what_is_heard_just_after_she_stops():
    clock = Clock()
    world = World(clock)
    world.set(last_spoke_at=9.8)
    ears = ScriptedEars(world, [("tail of her words", False), (None, False)])

    assert EchoGuard(ears, world).listen() is None


def test_barge_in_lets_everything_through():
    world = World(Clock())
    ears = ScriptedEars(world, [("wait", True)])

    assert EchoGuard(ears, world, barge_in=True).listen() == "wait"


def test_world_mouth_marks_speaking_and_shows_the_text():
    clock = Clock()
    world = World(clock)
    seen, shown = [], []

    class Mouth:
        def speak(self, text):
            seen.append((text, world.snapshot().speaking))

    WorldMouth(Mouth(), world, shown.append)("Hello.")

    assert seen == [("Hello.", True)] and shown == ["Hello."]
    s = world.snapshot()
    assert not s.speaking and s.last_spoke_at == 10.0
