"""Short reactions: a few keyframes of pose (and sometimes mood) over time.

Each keyframe is (seconds, pose values, mood or None). Values are blended
linearly between keyframes; the mood switches when its keyframe is reached.
"""

from dataclasses import dataclass
from itertools import pairwise

Frame = tuple[float, dict[str, float], str | None]


@dataclass(frozen=True)
class Reaction:
    frames: tuple[Frame, ...]

    @property
    def length(self) -> float:
        return self.frames[-1][0]


def _r(*frames: Frame) -> Reaction:
    return Reaction(frames)


REACTIONS: dict[str, Reaction] = {
    "blink": _r((0, {}, None), (0.08, {"blink": 1}, None), (0.18, {}, None)),
    "double_blink": _r((0, {}, None), (0.08, {"blink": 1}, None), (0.16, {}, None), (0.24, {"blink": 1}, None), (0.34, {}, None)),
    "wink": _r((0, {}, None), (0.1, {"wink": 1}, None), (0.45, {"wink": 1}, None), (0.55, {}, None)),
    "nod": _r((0, {}, None), (0.15, {"gy": 0.6}, None), (0.3, {"gy": -0.2}, None), (0.45, {"gy": 0.5}, None), (0.65, {}, None)),
    "shake": _r((0, {}, None), (0.12, {"gx": -0.6}, None), (0.3, {"gx": 0.6}, None), (0.48, {"gx": -0.5}, None), (0.66, {}, None)),
    "glance_left": _r((0, {}, None), (0.12, {"gx": -0.8}, None), (0.8, {"gx": -0.8}, None), (0.95, {}, None)),
    "glance_right": _r((0, {}, None), (0.12, {"gx": 0.8}, None), (0.8, {"gx": 0.8}, None), (0.95, {}, None)),
    "bounce": _r((0, {}, None), (0.1, {"squash": 0.5, "bob": 12}, None), (0.25, {"squash": -0.3, "bob": -14}, None), (0.45, {}, None)),
    "laugh": _r((0, {}, "happy"), (0.15, {"bob": -10}, "happy"), (0.3, {"bob": 6}, "happy"), (0.45, {"bob": -10}, "happy"),
                (0.6, {"bob": 6}, "happy"), (0.8, {}, "happy"), (1.2, {}, None)),
    "startle": _r((0, {"squash": -0.4}, "surprised"), (0.25, {"squash": -0.2}, "surprised"), (0.9, {}, "surprised"), (1.0, {}, None)),
    "double_take": _r((0, {}, None), (0.12, {"gx": 0.7}, None), (0.3, {"gx": 0.0}, None), (0.42, {"gx": 0.8, "squash": -0.3}, "surprised"),
                      (1.0, {"gx": 0.8}, "surprised"), (1.15, {}, None)),
    "eye_roll": _r((0, {}, None), (0.2, {"gx": -0.6, "gy": -0.6}, None), (0.45, {"gy": -1.0}, None),
                   (0.7, {"gx": 0.6, "gy": -0.6}, None), (0.95, {}, "deadpan"), (1.6, {}, "deadpan"), (1.7, {}, None)),
}


def sample(reaction: Reaction, elapsed: float) -> tuple[dict[str, float], str | None]:
    """The pose values and mood override at `elapsed` seconds into a reaction."""
    frames = reaction.frames
    if elapsed >= reaction.length:
        return {}, None
    for (t0, a, mood), (t1, b, _) in pairwise(frames):
        if t0 <= elapsed < t1:
            k = (elapsed - t0) / (t1 - t0) if t1 > t0 else 1.0
            keys = set(a) | set(b)
            return {key: a.get(key, 0.0) + (b.get(key, 0.0) - a.get(key, 0.0)) * k for key in keys}, mood
    return {}, None
