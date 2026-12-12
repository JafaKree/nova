"""The behavior arbiter: Nova's fast loop, ten times a second, no language model.

Each tick, in priority order:
1. Safety: a stop holds everything still; a close obstacle blocks driving
   forward; without a fresh range reading, forward speed is kept to a crawl;
   she never reverses, since nothing watches behind her; speeds are clipped;
   a behavior that runs longer than a minute is ended.
2. Reflexes: the head turns to a fresh sound or follows a face.
3. The active behavior: what the mind asked for.

The mind changes the behavior with `set_behavior`. When a behavior ends, a
behavior_done event goes on the bus so the mind can hear about it.
"""

import threading

from nova import events, reflexes
from nova.behaviors import BEHAVIORS, Behavior
from nova.body import MAX_ANGULAR, MAX_LINEAR, Body, Command
from nova.events import Event, EventBus
from nova.world import Snapshot, World

OBSTACLE_STOP_M = 0.35
OBSTACLE_FRESH = 1.0
BLIND_LINEAR = 0.1
BEHAVIOR_TIMEOUT = 60.0
RESEND_EVERY = 1.0
HEAD_STEP = 1.0


class Arbiter:
    def __init__(self, body: Body, world: World, bus: EventBus, hz: float = 10.0) -> None:
        self.body = body
        self.world = world
        self.bus = bus
        self.period = 1.0 / hz
        self._lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._behavior = Behavior()
        self._pending: Behavior | None = None
        self._halted = False
        self._pan = 0.0
        self._tilt = 0.0
        self._last_drive: tuple[float, float] | None = None
        self._last_drive_at = 0.0

    def set_behavior(self, name: str, goal: str = "") -> bool:
        """Ask for a behavior by name. Returns False if there is no such behavior."""
        cls = BEHAVIORS.get(name)
        if cls is None:
            return False
        self.use(cls(goal))
        return True

    def use(self, behavior: Behavior) -> None:
        with self._lock:
            self._pending = behavior
            self._halted = False

    def halt(self) -> None:
        """Stop everything now and stay still until a new behavior is set."""
        with self._lock:
            self._halted = True
            self._pending = Behavior()
        with self._send_lock:
            self.body.stop()
            self._last_drive = (0.0, 0.0)

    def run(self, stop: threading.Event) -> None:
        try:
            while not stop.is_set():
                self.tick()
                stop.wait(self.period)
        finally:
            self.body.stop()

    def tick(self) -> Command:
        s = self.world.snapshot()
        with self._lock:
            if self._pending is not None:
                self._behavior, self._pending = self._pending, None
                self._behavior.start(s)
                self.world.set(behavior=self._behavior.name, goal=self._behavior.goal)
            behavior, halted = self._behavior, self._halted
        if halted:
            return Command()

        result = behavior.result(s)
        if result is None and behavior.name != "idle" and behavior.elapsed(s) > BEHAVIOR_TIMEOUT:
            result = "ran out of time"
        if result is not None:
            self._finish(behavior, result)
            return self.tick()

        wanted = behavior.step(s)
        command, blocked = self._safe(wanted, s)
        if blocked:
            self._finish(behavior, "blocked by something close in front")
        with self._send_lock:
            if self._halted:
                return Command()
            self._send(command, s.now)
        return command

    def _finish(self, behavior: Behavior, result: str) -> None:
        with self._lock:
            if self._pending is None:
                self._pending = Behavior()
        if behavior.name != "idle":
            self.bus.put(Event(events.BEHAVIOR_DONE, "arbiter", {"behavior": behavior.name, "result": result}))

    def _safe(self, c: Command, s: Snapshot) -> tuple[Command, bool]:
        linear = reflexes.clamp(c.linear, 0.0, MAX_LINEAR)
        angular = reflexes.clamp(c.angular, -MAX_ANGULAR, MAX_ANGULAR)
        seeing = s.obstacle_m is not None and s.age(s.obstacle_at) < OBSTACLE_FRESH
        blocked = seeing and s.obstacle_m < OBSTACLE_STOP_M and linear > 0
        if blocked:
            linear = 0.0
        elif not seeing:
            linear = min(linear, BLIND_LINEAR)
        head = reflexes.head(s, self._pan, self._tilt)
        if head is None and c.pan is not None:
            head = reflexes.clamp_head(c.pan, c.tilt if c.tilt is not None else self._tilt)
        pan, tilt = head if head is not None else (self._pan, self._tilt)
        return Command(linear, angular, pan, tilt), blocked

    def _send(self, c: Command, now: float) -> None:
        drive = (c.linear, c.angular)
        moving = drive != (0.0, 0.0)
        if drive != self._last_drive or (moving and now - self._last_drive_at >= RESEND_EVERY):
            self.body.drive(*drive)
            self._last_drive, self._last_drive_at = drive, now
        if abs(c.pan - self._pan) >= HEAD_STEP or abs(c.tilt - self._tilt) >= HEAD_STEP:
            self.body.look(c.pan, c.tilt)
            self._pan, self._tilt = c.pan, c.tilt

