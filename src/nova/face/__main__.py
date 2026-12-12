"""Preview every mood, reaction and card: `uv run python -m nova.face [--window]`."""

import sys
import time
from collections.abc import Callable

from nova.face import Face
from nova.face.cards import (
    BatteryCard,
    ClockCard,
    NoteCard,
    OfflineCard,
    TimerCard,
    VolumeCard,
)
from nova.face.moods import MOODS
from nova.face.reactions import REACTIONS


def preview(face: Face, sleep: Callable[[float], None] = time.sleep, now: float = 0.0) -> None:
    for mood in MOODS:
        print("mood:", mood)
        face.show(mood)
        sleep(2.5)
    face.show("idle")
    for reaction in REACTIONS:
        print("reaction:", reaction)
        face.react(reaction)
        sleep(2.0)
    cards = [ClockCard(), TimerCard(now + 95, 300, "Tea"), NoteCard("Take the bins out before 8", "Reminder"),
             BatteryCard(18), VolumeCard(60), OfflineCard()]
    for card in cards:
        print("card:", type(card).__name__)
        face.card(card)
        sleep(3.0)
    face.card(None)


def main(argv: list[str]) -> None:
    from nova.face.tk_screen import TkFace

    face = TkFace(fullscreen="--window" not in argv)
    try:
        preview(face, now=time.monotonic())
        time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    face.close()


if __name__ == "__main__":
    main(sys.argv[1:])
