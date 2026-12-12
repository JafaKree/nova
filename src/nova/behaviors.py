"""Behaviors: what Nova is doing with her body, one small class each.

The mind picks a behavior and a goal; the arbiter calls `step` many times a
second. A behavior only reads the world snapshot and returns a Command, so
each one is tested with made-up snapshots and no hardware. `result` returns
None while the behavior is still going, or a few words once it has ended.

There is no wheel odometry here yet, so turns are timed rather than measured.
"""

import math

from nova.body import Command
from nova.world import Snapshot

TURN_SPEED = 0.8
CREEP_SPEED = 0.15
FOLLOW_SPEED = 0.25
FOLLOW_CLOSE_ENOUGH = 0.4
LOST_AFTER = 5.0
FRESH = 0.5


class Behavior:
    name = "idle"

    def __init__(self, goal: str = "") -> None:
        self.goal = goal.strip()
        self.started: float | None = None

    def start(self, s: Snapshot) -> None:
        self.started = s.now

    def elapsed(self, s: Snapshot) -> float:
        return s.now - (self.started if self.started is not None else s.now)

    def step(self, s: Snapshot) -> Command:
        return Command()

    def result(self, s: Snapshot) -> str | None:
        return None


class GoToSound(Behavior):
    name = "go_to_sound"
    drive_time = 3.0

    def start(self, s: Snapshot) -> None:
        super().start(s)
        self.target = s.sound.direction if s.sound else None
        turn = math.radians(abs(self.target or 0.0))
        self.turn_time = turn / TURN_SPEED

    def step(self, s: Snapshot) -> Command:
        if self.target is None:
            return Command()
        t = self.elapsed(s)
        if t < self.turn_time:
            return Command(angular=-math.copysign(TURN_SPEED, self.target), pan=0.0)
        if t < self.turn_time + self.drive_time:
            return Command(linear=CREEP_SPEED, pan=0.0)
        return Command()

    def result(self, s: Snapshot) -> str | None:
        if self.target is None:
            return "there was no sound to go to"
        if self.elapsed(s) >= self.turn_time + self.drive_time:
            return "moved toward the sound"
        return None


class Follow(Behavior):
    name = "follow"

    def start(self, s: Snapshot) -> None:
        super().start(s)
        self.last_seen = s.now

    def _target(self, s: Snapshot):
        p = s.person
        if p is None or s.age(p.at) > FRESH:
            return None
        if self.goal and (p.name or "").lower() != self.goal.lower():
            return None
        return p

    def step(self, s: Snapshot) -> Command:
        p = self._target(s)
        if p is None:
            return Command()
        self.last_seen = s.now
        linear = FOLLOW_SPEED if p.size < FOLLOW_CLOSE_ENOUGH else 0.0
        return Command(linear=linear, angular=-1.2 * p.x)

    def result(self, s: Snapshot) -> str | None:
        if s.now - self.last_seen > LOST_AFTER:
            return f"lost sight of {self.goal or 'them'}"
        return None


class LookAround(Behavior):
    name = "look_around"
    duration = 8.0

    def step(self, s: Snapshot) -> Command:
        return Command(pan=sweep(self.elapsed(s), self.duration), tilt=0.0)

    def result(self, s: Snapshot) -> str | None:
        return "looked around" if self.elapsed(s) >= self.duration else None


class Explore(Behavior):
    name = "explore"
    duration = 30.0

    def step(self, s: Snapshot) -> Command:
        t = self.elapsed(s)
        turning = int(t // 5) % 2 == 1
        return Command(angular=0.4 if turning else 0.0, pan=sweep(t, 8.0), tilt=0.0)

    def result(self, s: Snapshot) -> str | None:
        return "explored the room from here" if self.elapsed(s) >= self.duration else None


def sweep(t: float, period: float, reach: float = 90.0) -> float:
    return reach * math.sin(2 * math.pi * t / period)


BEHAVIORS: dict[str, type[Behavior]] = {
    b.name: b for b in (Behavior, GoToSound, Follow, LookAround, Explore)
}
