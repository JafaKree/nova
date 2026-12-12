"""The body Nova moves: wheels (tracks) and a pan-tilt head.

Directions follow two conventions on purpose, because the hardware does:
`angular` is radians per second with positive turning left (as in ROS),
while `pan` is degrees with positive looking right (as the pan-tilt expects).
"""

from dataclasses import dataclass
from typing import Protocol, TextIO

MAX_LINEAR = 0.3
MAX_ANGULAR = 1.0
PAN_LIMIT = (-180.0, 180.0)
TILT_LIMIT = (-30.0, 90.0)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def limit_drive(linear: float, angular: float) -> tuple[float, float]:
    """The hard limits every body obeys: a top speed and turn rate, and no reversing."""
    return clamp(linear, 0.0, MAX_LINEAR), clamp(angular, -MAX_ANGULAR, MAX_ANGULAR)


def clamp_head(pan: float, tilt: float) -> tuple[float, float]:
    pan = (pan + 180) % 360 - 180
    return clamp(pan, *PAN_LIMIT), clamp(tilt, *TILT_LIMIT)


@dataclass(frozen=True)
class Command:
    linear: float = 0.0
    angular: float = 0.0
    pan: float | None = None
    tilt: float | None = None


class Body(Protocol):
    def drive(self, linear: float, angular: float) -> None:
        """Set forward speed (m/s) and turn rate (rad/s, positive = left)."""

    def look(self, pan: float, tilt: float) -> None:
        """Point the head: pan in degrees (positive = right), tilt in degrees (positive = up)."""

    def stop(self) -> None:
        """Stop the wheels and the head at once."""


class FakeBody:
    """A body that only records what it was told. Used in tests and on the PC."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def drive(self, linear: float, angular: float) -> None:
        self.calls.append(("drive", linear, angular))

    def look(self, pan: float, tilt: float) -> None:
        self.calls.append(("look", pan, tilt))

    def stop(self) -> None:
        self.calls.append(("stop",))

    def last(self, kind: str) -> tuple | None:
        return next((c for c in reversed(self.calls) if c[0] == kind), None)


class PrintBody:
    """Prints each move instead of making it. For trying behaviors on the PC."""

    def __init__(self, out: TextIO) -> None:
        self.out = out

    def drive(self, linear: float, angular: float) -> None:
        print(f"  (drive {linear:+.2f} m/s, turn {angular:+.2f} rad/s)", file=self.out, flush=True)

    def look(self, pan: float, tilt: float) -> None:
        print(f"  (look pan {pan:+.0f}°, tilt {tilt:+.0f}°)", file=self.out, flush=True)

    def stop(self) -> None:
        print("  (stop)", file=self.out, flush=True)
