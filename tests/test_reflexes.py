from nova.reflexes import clamp_head, head
from nova.world import Person, Snapshot, Sound


def snap(sound=None, person=None, now=10.0):
    return Snapshot(now=now, sound=sound, person=person)


def test_no_reflex_when_nothing_is_fresh():
    assert head(snap(), 0, 0) is None
    assert head(snap(sound=Sound(40, False, at=1.0)), 0, 0) is None


def test_head_turns_to_a_fresh_sound():
    assert head(snap(sound=Sound(-60, False, at=9.5)), 0, 10) == (-60, 0)


def test_head_follows_a_face_from_where_it_points():
    face = Person("Alex", x=0.5, y=-0.5, size=0.3, at=9.9)
    pan, tilt = head(snap(person=face), 20, 5)
    assert pan > 20 and tilt > 5


def test_newer_of_sound_and_face_wins():
    sound = Sound(90, False, at=9.95)
    face = Person("Alex", x=0.0, y=0.0, size=0.3, at=9.8)
    assert head(snap(sound=sound, person=face), 0, 0) == (90, 0)


def test_head_limits():
    assert clamp_head(200, 120) == (-160, 90)
    assert clamp_head(0, -50) == (0, -30)
