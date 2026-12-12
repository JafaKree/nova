"""Turns mood, reactions and time into the shapes of one frame.

Pure logic with an injected clock and random source, so it can be tested
without a screen. The Tk window calls frame() about 30 times a second.
"""

import math
import random

from nova.face.cards import Card
from nova.face.moods import MOODS, Pose, draw_mood
from nova.face.reactions import REACTIONS, sample
from nova.face.shapes import Shape

SWITCH_BLINK = 0.16
IDLE_GLANCE_MOODS = {"idle", "listening"}


class Animator:
    def __init__(self, rng: random.Random | None = None, now: float = 0.0) -> None:
        self.rng = rng or random.Random()
        self.mood = "idle"
        self._next_mood: str | None = None
        self._switch_at = 0.0
        self._reaction: tuple[str, float] | None = None
        self.card: Card | None = None
        self._next_blink = now + self.rng.uniform(2.5, 6.0)
        self._glance: tuple[float, float, float] = (0.0, 0.0, now + self.rng.uniform(6, 12))

    def set_mood(self, mood: str, now: float) -> None:
        if mood not in MOODS:
            raise ValueError(f"unknown mood: {mood}")
        if mood != self.mood:
            self._next_mood, self._switch_at = mood, now

    def react(self, name: str, now: float) -> None:
        if name not in REACTIONS:
            raise ValueError(f"unknown reaction: {name}")
        self._reaction = (name, now)

    def set_card(self, card: Card | None) -> None:
        self.card = card

    def frame(self, now: float) -> list[Shape]:
        if self.card is not None:
            return self.card.shapes(now)
        values, mood = self._reaction_values(now)
        pose = Pose(
            gaze=(values.get("gx", 0.0) + self._idle_gaze(now)[0], values.get("gy", 0.0) + self._idle_gaze(now)[1]),
            blink=max(values.get("blink", 0.0), self._switch_blink(now), self._auto_blink(now)),
            squash=values.get("squash", 0.0),
            bob=values.get("bob", 0.0) + (5 * math.sin(now * 2 * math.pi * 2.5) if self.mood == "speaking" else 0.0),
            wink="right" if values.get("wink", 0.0) > 0.5 else "",
        )
        return draw_mood(MOODS[mood or self.mood], pose, now)

    def _reaction_values(self, now: float) -> tuple[dict[str, float], str | None]:
        if self._reaction is None:
            return {}, None
        name, start = self._reaction
        reaction = REACTIONS[name]
        if now - start >= reaction.length:
            self._reaction = None
            return {}, None
        return sample(reaction, now - start)

    def _switch_blink(self, now: float) -> float:
        if self._next_mood is None:
            return 0.0
        k = (now - self._switch_at) / SWITCH_BLINK
        if k >= 0.5:
            self.mood, self._next_mood = self._next_mood, None
        return 1 - abs(1 - 2 * min(k, 1.0))

    def _auto_blink(self, now: float) -> float:
        k = (now - self._next_blink) / 0.18
        if k < 0:
            return 0.0
        if k >= 1:
            self._next_blink = now + self.rng.uniform(2.5, 6.0)
            return 0.0
        return 1 - abs(1 - 2 * k)

    def _idle_gaze(self, now: float) -> tuple[float, float]:
        gx, gy, until = self._glance
        if now >= until:
            looking = gx == gy == 0.0 and self.mood in IDLE_GLANCE_MOODS
            if looking:
                gx, gy = self.rng.uniform(-0.4, 0.4), self.rng.uniform(-0.2, 0.2)
                until = now + self.rng.uniform(0.8, 1.6)
            else:
                gx, gy, until = 0.0, 0.0, now + self.rng.uniform(6, 12)
            self._glance = (gx, gy, until)
        return gx, gy
