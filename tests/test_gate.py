import pytest

from nova import events
from nova.events import Event
from nova.gate import Gate, side


def ev(kind, at, **data):
    return Event(kind, data=data, at=at)


def test_speech_always_gets_through_without_a_stimulus():
    gate = Gate()
    for at in (0.0, 0.1, 0.2):
        attention = gate.check(ev(events.SPEECH, at, text="hi"))
        assert attention.priority == 100 and attention.stimulus is None


def test_blank_speech_is_ignored():
    assert Gate().check(ev(events.SPEECH, 0, text="  ")) is None


def test_new_person_wakes_the_mind_once_per_cooldown():
    gate = Gate()
    first = gate.check(ev(events.PERSON_SEEN, 0, name="Alex", x=0))
    assert "Alex" in first.stimulus
    assert gate.check(ev(events.PERSON_SEEN, 30, name="Alex", x=0)) is None
    assert gate.check(ev(events.PERSON_SEEN, 700, name="Alex", x=0)) is not None


def test_min_gap_spaces_out_spontaneous_thoughts():
    gate = Gate(min_gap=20)
    assert gate.check(ev(events.PERSON_SEEN, 0, name="Alex", x=0))
    assert gate.check(ev(events.PERSON_SEEN, 5, name="Jordan", x=0)) is None
    assert gate.check(ev(events.PERSON_SEEN, 25, name="Jordan", x=0))


def test_only_loud_sounds_and_low_batteries_count():
    gate = Gate(min_gap=0)
    assert gate.check(ev(events.SOUND, 0, direction=90, loud=False)) is None
    assert "right" in gate.check(ev(events.SOUND, 1, direction=90, loud=True)).stimulus
    assert gate.check(ev(events.BATTERY, 2, volts=12.1)) is None
    assert "low" in gate.check(ev(events.BATTERY, 3, volts=10.2)).stimulus


def test_behavior_done_and_tick_are_described():
    gate = Gate(min_gap=0)
    done = gate.check(ev(events.BEHAVIOR_DONE, 0, behavior="follow", result="lost sight of Alex"))
    assert "lost sight of Alex" in done.stimulus
    tick = gate.check(ev(events.TICK, 1, quiet_s=300))
    assert tick.priority < done.priority and "5 minutes" in tick.stimulus


def test_events_the_mind_never_hears_about():
    gate = Gate(min_gap=0)
    for kind in (events.OBSTACLE, events.WAKE, events.STOP, events.PERSON_LOST):
        assert gate.check(ev(kind, 0, distance=0.1)) is None


@pytest.mark.parametrize(
    "direction, words",
    [(0, "straight ahead"), (20, "straight ahead"), (90, "your right"), (-90, "your left"), (180, "behind you"), (-170, "behind you")],
)
def test_side(direction, words):
    assert side(direction) == words
