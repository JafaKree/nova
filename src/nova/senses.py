"""Senses that run in their own threads and put events on the bus.

- keyboard: each typed line is speech. /stop halts the body, /hush and
  /unhush turn curiosity off and on, /quit ends the session.
- ears: anything with a blocking `listen()` that returns text (or None to
  end), such as the voice loop's Ears.
- curiosity: every 30 to 90 seconds of quiet, a tick, so Nova can choose to
  do something on her own.
"""

import random
import threading
from collections.abc import Callable
from typing import Protocol

from nova import events
from nova.events import Event, EventBus
from nova.world import World

QUIT_WORDS = {"/quit", "/exit"}


class Listener(Protocol):
    def listen(self) -> str | None: ...


def keyboard(input_fn: Callable[[str], str], bus: EventBus, world: World) -> None:
    while True:
        try:
            text = input_fn("").strip()
        except (EOFError, KeyboardInterrupt):
            text = "/quit"
        command = text.lower()
        if command in QUIT_WORDS:
            bus.put(Event(events.QUIT, "keyboard"))
            return
        if command == "/stop":
            bus.put(Event(events.STOP, "keyboard"))
        elif command in ("/hush", "/unhush"):
            world.set(hushed=command == "/hush")
        elif text:
            bus.put(Event(events.SPEECH, "keyboard", {"text": text}))


def ears(listener: Listener, bus: EventBus) -> None:
    for heard in iter(listener.listen, None):
        if heard.strip():
            bus.put(Event(events.SPEECH, "voice", {"text": heard.strip()}))
    bus.put(Event(events.QUIT, "voice"))


class Curiosity:
    def __init__(self, bus: EventBus, world: World, shortest: float = 30.0, longest: float = 90.0,
                 rng: random.Random | None = None) -> None:
        self.bus = bus
        self.world = world
        self.shortest = shortest
        self.longest = longest
        self.rng = rng or random.Random()
        self.started = world.snapshot().now

    def check(self) -> bool:
        """Put a tick on the bus if it has been quiet long enough. Returns True if it did."""
        s = self.world.snapshot()
        if s.hushed:
            return False
        last = max((t for t in (s.last_heard_at, s.last_spoke_at) if t is not None), default=self.started)
        quiet = s.now - last
        if quiet < self.shortest:
            return False
        self.bus.put(Event(events.TICK, "curiosity", {"quiet_s": quiet}, s.now))
        return True

    def run(self, stop: threading.Event) -> None:
        while not stop.wait(self.rng.uniform(self.shortest, self.longest)):
            self.check()


def start(target: Callable, *args, name: str) -> threading.Thread:
    thread = threading.Thread(target=target, args=args, name=name, daemon=True)
    thread.start()
    return thread
