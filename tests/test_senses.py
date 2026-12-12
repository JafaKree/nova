import random
import threading

from nova import events, senses
from nova.events import EventBus
from nova.world import World


class Clock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def drained(bus):
    out = []
    while (e := bus.get(timeout=0)) is not None:
        out.append(e)
    return out


def test_keyboard_lines_become_events():
    bus, world = EventBus(), World()
    lines = iter(["hello", "", "/stop", "/hush", "/quit", "never read"])

    senses.keyboard(lambda _: next(lines), bus, world)

    got = drained(bus)
    assert [e.kind for e in got] == [events.SPEECH, events.STOP, events.QUIT]
    assert got[0].data == {"text": "hello"}
    assert world.snapshot().hushed


def test_keyboard_ctrl_d_quits():
    bus = EventBus()

    def eof(_):
        raise EOFError

    senses.keyboard(eof, bus, World())
    assert [e.kind for e in drained(bus)] == [events.QUIT]


def test_ears_turn_what_is_heard_into_speech():
    class Ears:
        heard = iter([" hi Nova ", "  ", None])

        def listen(self):
            return next(self.heard)

    bus = EventBus()
    senses.ears(Ears(), bus)
    got = drained(bus)
    assert [(e.kind, e.data.get("text")) for e in got] == [(events.SPEECH, "hi Nova"), (events.QUIT, None)]


def test_curiosity_ticks_only_after_enough_quiet():
    clock = Clock()
    bus, world = EventBus(), World(clock)
    curiosity = senses.Curiosity(bus, world, shortest=30)

    clock.now = 10
    assert not curiosity.check()
    clock.now = 40
    assert curiosity.check()
    assert drained(bus)[0].data["quiet_s"] == 40

    world.set(last_spoke_at=35.0)
    assert not curiosity.check()


def test_curiosity_respects_hush():
    clock = Clock(100)
    bus, world = EventBus(), World(clock)
    curiosity = senses.Curiosity(bus, world, shortest=1)
    clock.now = 200
    world.set(hushed=True)

    assert not curiosity.check()


def test_curiosity_thread_stops():
    stop = threading.Event()
    curiosity = senses.Curiosity(EventBus(), World(), shortest=0.01, longest=0.02, rng=random.Random(1))
    thread = senses.start(curiosity.run, stop, name="curiosity")
    stop.set()
    thread.join(timeout=1)
    assert not thread.is_alive()
