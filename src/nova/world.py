"""World state: what is true right now, shared by the mind and the behaviors.

Senses write it (through `apply`), and the mind and the behavior arbiter read
consistent copies with `snapshot`. It is "now", not history, so it is never
saved with the conversation. `summary` is the short line the chat model sees.
"""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace

from nova import events
from nova.events import Event


@dataclass(frozen=True)
class Sound:
    direction: float
    loud: bool
    at: float


@dataclass(frozen=True)
class Person:
    name: str | None
    x: float
    y: float
    size: float
    at: float


@dataclass(frozen=True)
class Snapshot:
    now: float = 0.0
    last_heard: str = ""
    last_heard_at: float | None = None
    sound: Sound | None = None
    person: Person | None = None
    people_present: frozenset[str] = frozenset()
    obstacle_m: float | None = None
    obstacle_at: float | None = None
    battery_v: float | None = None
    behavior: str = "idle"
    goal: str = ""
    last_spoke_at: float | None = None
    last_event_at: float | None = None
    seen: str = ""
    place: str = ""
    hushed: bool = False
    speaking: bool = False

    def age(self, at: float | None) -> float:
        return float("inf") if at is None else self.now - at


class World:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._state = Snapshot()

    def snapshot(self) -> Snapshot:
        with self._lock:
            return replace(self._state, now=self._clock())

    def set(self, **changes) -> None:
        with self._lock:
            self._state = replace(self._state, **changes)

    def apply(self, event: Event) -> None:
        with self._lock:
            self._state = replace(_applied(self._state, event), last_event_at=event.at)

    def summary(self) -> str:
        s = self.snapshot()
        parts = []
        if s.people_present:
            parts.append("People here: " + ", ".join(sorted(s.people_present)) + ".")
        elif s.person is not None and s.age(s.person.at) < 10:
            parts.append("Someone you don't know is in view.")
        if s.behavior != "idle":
            parts.append(f"You are currently doing: {s.behavior} {s.goal}".rstrip() + ".")
        if s.battery_v is not None:
            parts.append(f"Battery: {s.battery_v:.1f} V.")
        for line in (s.seen, s.place):
            if line:
                parts.append(line)
        return " ".join(parts)


def _applied(s: Snapshot, e: Event) -> Snapshot:
    d = e.data
    if e.kind == events.SPEECH:
        return replace(s, last_heard=d.get("text", ""), last_heard_at=e.at)
    if e.kind == events.SOUND:
        return replace(s, sound=Sound(float(d["direction"]), bool(d.get("loud")), e.at))
    if e.kind == events.PERSON_SEEN:
        person = Person(d.get("name"), float(d["x"]), float(d.get("y", 0.0)), float(d.get("size", 0.0)), e.at)
        present = s.people_present | {person.name} if person.name else s.people_present
        return replace(s, person=person, people_present=present)
    if e.kind == events.PERSON_LOST:
        name = d.get("name")
        return replace(s, person=None, people_present=s.people_present - {name})
    if e.kind == events.OBSTACLE:
        return replace(s, obstacle_m=float(d["distance"]), obstacle_at=e.at)
    if e.kind == events.BATTERY:
        return replace(s, battery_v=float(d["volts"]))
    return s
