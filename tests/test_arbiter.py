import threading

import pytest

from nova import events
from nova.arbiter import BLIND_LINEAR, Arbiter
from nova.behaviors import Behavior
from nova.body import MAX_ANGULAR, MAX_LINEAR, Command, FakeBody
from nova.events import Event, EventBus
from nova.world import World


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class Fixed(Behavior):
    name = "fixed"

    def __init__(self, command: Command) -> None:
        super().__init__()
        self.command = command

    def step(self, s):
        return self.command


class Rig:
    def __init__(self) -> None:
        self.clock = Clock()
        self.world = World(self.clock)
        self.bus = EventBus()
        self.body = FakeBody()
        self.arbiter = Arbiter(self.body, self.world, self.bus)


def run_fixed(arbiter, command):
    arbiter.use(Fixed(command))
    return arbiter.tick()


def drained(bus):
    out = []
    while (e := bus.get(timeout=0)) is not None:
        out.append(e)
    return out


def test_unknown_behavior_is_refused():
    r = Rig()
    assert r.arbiter.set_behavior("dance") is False
    assert r.arbiter.set_behavior("look_around") is True


def test_speeds_are_clipped():
    r = Rig()
    r.world.apply(Event(events.OBSTACLE, data={"distance": 3.0}, at=0.0))
    c = run_fixed(r.arbiter, Command(linear=5, angular=-9))
    assert c.linear == MAX_LINEAR and c.angular == -MAX_ANGULAR
    assert r.body.last("drive") == ("drive", MAX_LINEAR, -MAX_ANGULAR)


def test_close_obstacle_blocks_forward_but_not_turning_and_ends_the_behavior():
    r = Rig()
    r.world.apply(Event(events.OBSTACLE, data={"distance": 0.2}, at=0.0))
    c = run_fixed(r.arbiter, Command(linear=0.2, angular=0.5))
    assert c.linear == 0 and c.angular == 0.5
    done = drained(r.bus)
    assert done[0].kind == events.BEHAVIOR_DONE and "blocked" in done[0].data["result"]


def test_without_a_fresh_range_reading_forward_is_a_crawl_and_reverse_never_happens():
    r = Rig()
    r.world.apply(Event(events.OBSTACLE, data={"distance": 0.2}, at=0.0))
    r.clock.now = 5.0
    assert run_fixed(r.arbiter, Command(linear=0.2)).linear == BLIND_LINEAR
    assert run_fixed(Rig().arbiter, Command(linear=-0.2)).linear == 0.0
    assert drained(r.bus) == []


def test_a_halt_during_a_tick_is_never_overwritten_by_a_drive():
    r = Rig()

    class HaltsMidTick(Behavior):
        name = "halts"

        def step(self, s):
            r.arbiter.halt()
            return Command(linear=0.1)

    r.arbiter.use(HaltsMidTick())
    r.arbiter.tick()

    assert r.body.calls == [("stop",)]


def test_run_stops_the_body_even_if_a_tick_fails():
    r = Rig()

    class Broken(Behavior):
        name = "broken"

        def step(self, s):
            raise OSError("serial gone")

    r.arbiter.use(Broken())
    with pytest.raises(OSError):
        r.arbiter.run(threading.Event())
    assert r.body.calls[-1] == ("stop",)


def test_halt_stops_everything_until_a_new_behavior():
    r = Rig()
    run_fixed(r.arbiter, Command(linear=0.2))
    r.arbiter.halt()
    assert r.body.calls[-1] == ("stop",)
    assert r.arbiter.tick() == Command()
    r.arbiter.set_behavior("look_around")
    assert r.arbiter.tick().pan is not None


def test_finished_behavior_is_reported_and_idle_takes_over():
    r = Rig()
    r.arbiter.set_behavior("look_around")
    r.arbiter.tick()
    assert r.world.snapshot().behavior == "look_around"
    r.clock.now = 9.0
    r.arbiter.tick()
    assert [e.data["behavior"] for e in drained(r.bus)] == ["look_around"]
    assert r.world.snapshot().behavior == "idle"


def test_behavior_timeout():
    r = Rig()
    r.arbiter.set_behavior("follow", "Alex")
    r.arbiter.tick()
    r.world.apply(Event(events.PERSON_SEEN, data={"name": "Alex", "x": 0, "size": 0.1}, at=0))
    for t in range(1, 65):
        r.clock.now = float(t)
        r.world.apply(Event(events.PERSON_SEEN, data={"name": "Alex", "x": 0, "size": 0.1}, at=r.clock.now))
        r.arbiter.tick()
    results = [e.data["result"] for e in drained(r.bus)]
    assert results == ["ran out of time"]


def test_reflex_turns_head_to_sound_over_the_behavior():
    r = Rig()
    r.world.apply(Event(events.SOUND, data={"direction": -70}, at=0.0))
    c = run_fixed(r.arbiter, Command(pan=30, tilt=0))
    assert c.pan == -70
    assert r.body.last("look") == ("look", -70, 0.0)


def test_drive_is_resent_while_moving_for_the_heartbeat_but_not_when_still():
    r = Rig()
    r.arbiter.use(Fixed(Command(linear=0.1)))
    for t in (0.0, 0.1, 0.2, 1.1):
        r.clock.now = t
        r.arbiter.tick()
    assert [c for c in r.body.calls if c[0] == "drive"] == [("drive", 0.1, 0.0), ("drive", 0.1, 0.0)]

    r.body.calls.clear()
    r.arbiter.use(Fixed(Command()))
    for t in (2.0, 3.5, 5.0):
        r.clock.now = t
        r.arbiter.tick()
    assert [c for c in r.body.calls if c[0] == "drive"] == [("drive", 0.0, 0.0)]
