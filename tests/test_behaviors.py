import pytest

from nova.behaviors import BEHAVIORS, Explore, Follow, GoToSound, LookAround
from nova.world import Person, Snapshot, Sound


def at(t, **kw):
    return Snapshot(now=t, **kw)


def test_all_behaviors_are_registered():
    assert set(BEHAVIORS) == {"idle", "go_to_sound", "follow", "look_around", "explore"}


def test_go_to_sound_turns_then_creeps_then_finishes():
    b = GoToSound()
    b.start(at(0, sound=Sound(90, True, at=0)))

    turning = b.step(at(0.5))
    assert turning.angular < 0 and turning.linear == 0
    creeping = b.step(at(b.turn_time + 1))
    assert creeping.linear > 0 and creeping.angular == 0
    assert b.result(at(b.turn_time + 1)) is None
    assert b.result(at(b.turn_time + b.drive_time)) == "moved toward the sound"


def test_go_to_sound_without_a_sound_ends_at_once():
    b = GoToSound()
    b.start(at(0))
    assert b.step(at(0)).linear == 0
    assert "no sound" in b.result(at(0))


def test_follow_turns_toward_and_approaches_the_named_person():
    b = Follow("Alex")
    b.start(at(0))
    far_right = Person("Alex", x=0.5, y=0, size=0.1, at=1.0)

    c = b.step(at(1.0, person=far_right))
    assert c.angular < 0 and c.linear > 0


def test_follow_stops_when_close_and_ignores_other_people():
    b = Follow("Alex")
    b.start(at(0))
    assert b.step(at(1, person=Person("Alex", 0, 0, 0.6, at=1))).linear == 0
    assert b.step(at(2, person=Person("Jordan", 0.5, 0, 0.1, at=2))).angular == 0


def test_follow_gives_up_when_the_person_is_lost():
    b = Follow("Alex")
    b.start(at(0))
    b.step(at(1, person=Person("Alex", 0, 0, 0.1, at=1)))
    assert b.result(at(5)) is None
    assert b.result(at(7)) == "lost sight of Alex"


@pytest.mark.parametrize("cls", [LookAround, Explore])
def test_looking_behaviors_sweep_the_head_and_end(cls):
    b = cls()
    b.start(at(0))
    pans = {round(b.step(at(t)).pan) for t in (0, 1, 2, 3)}
    assert len(pans) > 1
    assert b.result(at(1)) is None
    assert b.result(at(cls.duration)) is not None


def test_explore_turns_in_place_and_never_drives():
    b = Explore()
    b.start(at(0))
    commands = [b.step(at(t)) for t in range(30)]
    assert any(c.angular for c in commands)
    assert all(c.linear == 0 for c in commands)
