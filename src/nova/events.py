"""Events: what Nova's senses report, and the one queue they travel on.

Every sense runs in its own thread and puts events on the bus. The mind takes
them off one at a time. Speech also raises the `urgent` flag, so anything
Nova is in the middle of saying can stop between sentences. A watcher sees
each event the moment it is put, in the sender's thread, which is how a stop
reaches the body without waiting for the mind.
"""

import queue
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

SPEECH = "speech"
WAKE = "wake"
SOUND = "sound"
PERSON_SEEN = "person_seen"
PERSON_LOST = "person_lost"
OBSTACLE = "obstacle"
BATTERY = "battery"
TICK = "tick"
BEHAVIOR_DONE = "behavior_done"
STOP = "stop"
QUIT = "quit"

URGENT_KINDS = {SPEECH, WAKE, STOP, QUIT}


@dataclass(frozen=True)
class Event:
    kind: str
    source: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    at: float = field(default_factory=time.monotonic)


class EventBus:
    def __init__(self) -> None:
        self._queue: queue.Queue[Event] = queue.Queue()
        self._lock = threading.Lock()
        self._urgent_waiting = 0
        self.urgent = threading.Event()
        self._watchers: list[Callable[[Event], None]] = []

    def watch(self, watcher: Callable[[Event], None]) -> None:
        self._watchers.append(watcher)

    def put(self, event: Event) -> None:
        for watcher in self._watchers:
            watcher(event)
        if event.kind in URGENT_KINDS:
            with self._lock:
                self._urgent_waiting += 1
                self.urgent.set()
        self._queue.put(event)

    def get(self, timeout: float | None = None) -> Event | None:
        """Return the next event, or None if none arrives within `timeout` seconds."""
        try:
            event = self._queue.get(timeout=timeout)
        except queue.Empty:
            return None
        if event.kind in URGENT_KINDS:
            with self._lock:
                self._urgent_waiting -= 1
                if not self._urgent_waiting:
                    self.urgent.clear()
        return event
