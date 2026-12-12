"""Nova's moods: how the two eyes, cheeks and small extras look.

A mood is static. Pose (gaze, blink, squash, bob) is layered on top by the
animator, so every mood can blink, look around and react the same way.
"""

import math
from dataclasses import dataclass, field

from nova.face.shapes import (
    BACKGROUND,
    CHEEK,
    EYE,
    SHINE,
    Arc,
    Label,
    Poly,
    Shape,
    Stroke,
    circle,
    rounded_rect,
)

EYE_GAP = 280
EYE_Y = 215


@dataclass(frozen=True)
class Look:
    eye: str = "pill"          # pill | arc | line | cross
    w: float = 110
    h: float = 150
    r: float = 48
    lid: float = 0.0           # share of the eye hidden by a flat upper lid
    slant: float = 0.0         # lid slope: positive hides more on the inner side
    cheeks: bool = False
    shine: bool = True
    gaze: tuple[float, float] = (0.0, 0.0)
    sizes: tuple[float, float] = (1.0, 1.0)   # left, right
    extra: str = ""            # dots | zz | bars | question


@dataclass(frozen=True)
class Pose:
    gaze: tuple[float, float] = (0.0, 0.0)
    blink: float = 0.0
    squash: float = 0.0        # >0 wider and shorter, <0 taller
    bob: float = 0.0
    wink: str = ""             # "", "left" or "right"
    extras: dict = field(default_factory=dict)


MOODS: dict[str, Look] = {
    "idle": Look(),
    "happy": Look(eye="arc", cheeks=True),
    "thinking": Look(gaze=(0.45, -0.55), extra="dots"),
    "sleepy": Look(eye="line", extra="zz"),
    "concerned": Look(w=118, h=130, lid=0.12, slant=26, shine=False),
    "curious": Look(w=124, h=170, r=54, sizes=(0.92, 1.08)),
    "listening": Look(w=116, h=158, extra="bars"),
    "speaking": Look(),
    "surprised": Look(w=132, h=178, r=66),
    "deadpan": Look(w=122, lid=0.5, shine=False),
    "sad": Look(lid=0.1, slant=-28, gaze=(0.0, 0.35), shine=False),
    "confused": Look(sizes=(1.0, 0.72), extra="question"),
    "dizzy": Look(eye="cross"),
}


def draw_mood(look: Look, pose: Pose, t: float) -> list[Shape]:
    gx = (pose.gaze[0] + look.gaze[0]) * 42
    gy = (pose.gaze[1] + look.gaze[1]) * 30 + pose.bob
    shapes: list[Shape] = []
    for side, sign, size in (("left", -1, look.sizes[0]), ("right", 1, look.sizes[1])):
        cx, cy = 400 + sign * EYE_GAP / 2 + gx, EYE_Y + gy
        closed = 1.0 if pose.wink == side else pose.blink
        shapes += _eye(look, cx, cy, size, sign, closed, pose.squash)
        if look.cheeks:
            shapes.append(rounded_rect(400 + sign * 190 + gx * 0.5, EYE_Y + 120 + gy * 0.5, 78, 28, 14, CHEEK))
    return shapes + _extra(look.extra, t)


def _eye(look: Look, cx: float, cy: float, size: float, sign: int, closed: float, squash: float) -> list[Shape]:
    w, h = look.w * size * (1 + squash * 0.25), look.h * size * (1 - squash * 0.25)
    if look.eye == "arc":
        return [Arc((cx - w / 2, cy - w / 2 + 20, cx + w / 2, cy + w / 2 + 20), 0, 180, 22, EYE)]
    if look.eye == "cross":
        d = w * 0.4
        return [Stroke(((cx - d, cy - d), (cx + d, cy + d)), 22, EYE), Stroke(((cx - d, cy + d), (cx + d, cy - d)), 22, EYE)]
    if look.eye == "line" or closed >= 0.92:
        return [Stroke(((cx - w / 2, cy + h * 0.3), (cx + w / 2, cy + h * 0.3)), 16, EYE)]
    h *= 1 - closed
    shapes: list[Shape] = [rounded_rect(cx, cy, w, h, min(look.r * size, h / 2), EYE)]
    if look.lid or look.slant:
        top = cy - h / 2 - 2
        inner = top + h * look.lid + max(look.slant, 0)
        outer = top + h * look.lid + max(-look.slant, 0)
        xi, xo = cx - sign * (w / 2 + 3), cx + sign * (w / 2 + 3)
        shapes.append(_lid(xi, xo, top, inner, outer))
    if look.shine and closed < 0.5:
        shapes.append(circle(cx + w * 0.2, cy - h * 0.24, w * 0.2, SHINE))
    return shapes


def _lid(xi: float, xo: float, top: float, inner: float, outer: float) -> Poly:
    return Poly(((xi, top - 20), (xo, top - 20), (xo, outer), (xi, inner)), BACKGROUND)


def _extra(kind: str, t: float) -> list[Shape]:
    if kind == "dots":
        lit = int(t * 3) % 3
        return [circle(360 + i * 40, 380, 22 if i == lit else 16, EYE) for i in range(3)]
    if kind == "zz":
        return [Label(560, 120, "z", 44, EYE), Label(600, 90, "z", 56, EYE)]
    if kind == "bars":
        return [
            rounded_rect(340 + i * 30, 390, 14, 16 + 26 * abs(math.sin(t * 5 + i * 1.3)), 7, EYE)
            for i in range(5)
        ]
    if kind == "question":
        return [Label(560, 90, "?", 72, EYE)]
    return []
