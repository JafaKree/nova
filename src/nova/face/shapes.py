"""Drawing primitives for the face screen, in an 800 x 480 design space.

Moods, reactions and cards all produce lists of these shapes. A renderer
(the Tk window, or a test fake) only has to know how to draw five kinds.
"""

import math
from dataclasses import dataclass

WIDTH, HEIGHT = 800, 480
BACKGROUND = "#12151c"
EYE = "#7fe6ff"
CHEEK = "#f59ab0"
SHINE = "#ffffff"
TEXT = "#c9d1d9"
DIM = "#3a4150"

Point = tuple[float, float]


@dataclass(frozen=True)
class Poly:
    points: tuple[Point, ...]
    fill: str


@dataclass(frozen=True)
class Oval:
    box: tuple[float, float, float, float]
    fill: str


@dataclass(frozen=True)
class Stroke:
    points: tuple[Point, ...]
    width: float
    color: str


@dataclass(frozen=True)
class Arc:
    box: tuple[float, float, float, float]
    start: float
    extent: float
    width: float
    color: str


@dataclass(frozen=True)
class Label:
    x: float
    y: float
    text: str
    size: float
    color: str = TEXT
    anchor: str = "center"


Shape = Poly | Oval | Stroke | Arc | Label


def rounded_rect(cx: float, cy: float, w: float, h: float, r: float, fill: str, steps: int = 6) -> Poly:
    """A rounded rectangle as a polygon, so every renderer can draw it."""
    r = max(0.0, min(r, w / 2, h / 2))
    corners = ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180))
    points = []
    for dx, dy, start in corners:
        for i in range(steps + 1):
            a = math.radians(start + 90 * i / steps)
            points.append((cx + dx + r * math.cos(a), cy + dy + r * math.sin(a)))
    return Poly(tuple(points), fill)


def circle(cx: float, cy: float, d: float, fill: str) -> Oval:
    return Oval((cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2), fill)
