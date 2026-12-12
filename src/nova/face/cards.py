"""Still screens Nova can show instead of her eyes: clock, timer, notes and status."""

import textwrap
from dataclasses import dataclass
from datetime import datetime

from nova.face.shapes import DIM, EYE, TEXT, Arc, Label, Shape, circle, rounded_rect


def _mini_eyes(x: float, y: float) -> list[Shape]:
    return [rounded_rect(x - 22, y, 26, 36, 12, EYE), rounded_rect(x + 22, y, 26, 36, 12, EYE)]


def _meter(percent: float, label: str, low: bool = False) -> list[Shape]:
    p = max(0.0, min(100.0, percent))
    width = 440 * p / 100
    color = "#ff8a80" if low else EYE
    shapes: list[Shape] = [rounded_rect(400, 270, 460, 70, 18, DIM)]
    if width > 0:
        shapes.append(rounded_rect(180 + width / 2, 270, max(width, 36), 50, 12, color))
    return shapes + [Label(400, 150, label, 50, TEXT), Label(400, 370, f"{p:.0f}%", 56, color)]


@dataclass(frozen=True)
class ClockCard:
    at: datetime | None = None

    def shapes(self, now: float) -> list[Shape]:
        at = self.at or datetime.now()
        return [Label(400, 210, at.strftime("%H:%M"), 170, EYE), Label(400, 350, at.strftime("%A %d %B"), 40, TEXT)]


@dataclass(frozen=True)
class TimerCard:
    ends_at: float
    total: float
    label: str = "Timer"

    def shapes(self, now: float) -> list[Shape]:
        left = max(0.0, self.ends_at - now)
        minutes, seconds = divmod(int(left + 0.999), 60)
        share = left / self.total if self.total > 0 else 0.0
        ring = (230, 70, 570, 410)
        shapes: list[Shape] = [Arc(ring, 90, -359.9, 18, DIM)]
        if share > 0:
            shapes.append(Arc(ring, 90, -359.9 * share, 18, EYE))
        text = f"{minutes}:{seconds:02d}" if left > 0 else "Done"
        return shapes + [Label(400, 225, text, 96, EYE), Label(400, 320, self.label, 34, TEXT)]


@dataclass(frozen=True)
class NoteCard:
    text: str
    title: str = ""

    def shapes(self, now: float) -> list[Shape]:
        lines = textwrap.wrap(self.text, 22)[:4]
        top = 260 - (len(lines) - 1) * 33
        shapes = _mini_eyes(400, 60)
        if self.title:
            shapes.append(Label(400, 125, self.title, 34, EYE))
        return shapes + [Label(400, top + i * 66, line, 50, TEXT) for i, line in enumerate(lines)]


@dataclass(frozen=True)
class BatteryCard:
    percent: float

    def shapes(self, now: float) -> list[Shape]:
        return _meter(self.percent, "Battery", low=self.percent <= 20)


@dataclass(frozen=True)
class VolumeCard:
    percent: float

    def shapes(self, now: float) -> list[Shape]:
        return _meter(self.percent, "Volume")


@dataclass(frozen=True)
class OfflineCard:
    text: str = "Can't reach my brain"

    def shapes(self, now: float) -> list[Shape]:
        pulse = 1 + 0.15 * ((now * 2) % 1)
        return [
            circle(400, 170, 120 * pulse, DIM),
            circle(400, 170, 80, "#ff8a80"),
            Label(400, 172, "!", 72, "#12151c"),
            Label(400, 330, self.text, 44, TEXT),
            Label(400, 390, "Is the model server running?", 28, TEXT),
        ]


Card = ClockCard | TimerCard | NoteCard | BatteryCard | VolumeCard | OfflineCard
