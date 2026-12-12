import random

import pytest

from nova.face.animator import SWITCH_BLINK, Animator
from nova.face.cards import NoteCard
from nova.face.shapes import Label, Stroke


def animator():
    return Animator(rng=random.Random(1), now=0.0)


def test_mood_switch_blinks_then_changes():
    a = animator()
    a.set_mood("happy", now=1.0)
    a.frame(1.0 + SWITCH_BLINK * 0.25)
    assert a.mood == "idle"

    a.frame(1.0 + SWITCH_BLINK * 0.6)
    assert a.mood == "happy"


def test_unknown_names_are_rejected():
    with pytest.raises(ValueError):
        animator().set_mood("grumpy", 0)
    with pytest.raises(ValueError):
        animator().react("backflip", 0)


def test_reaction_mood_is_temporary():
    a = animator()
    a.react("startle", now=1.0)
    during = a.frame(1.3)
    after = a.frame(3.0)

    assert during != after
    assert a.mood == "idle"


def test_card_replaces_the_eyes_until_cleared():
    a = animator()
    a.set_card(NoteCard("Hello Jordan"))
    assert any(isinstance(s, Label) and s.text == "Hello Jordan" for s in a.frame(1))

    a.set_card(None)
    assert not any(isinstance(s, Label) for s in a.frame(1))


def test_eyes_blink_on_their_own():
    a = animator()
    closed = [t / 100 for t in range(1000) if any(isinstance(s, Stroke) for s in a.frame(t / 100))]

    assert closed
    assert len(closed) < 100


def test_speaking_bobs():
    a = animator()
    a.set_mood("speaking", 0)
    a.frame(1.0)
    tops = {round(a.frame(1.0 + i * 0.05)[0].points[0][1]) for i in range(8)}

    assert len(tops) > 1
