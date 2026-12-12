import pytest

from nova.face.moods import MOODS
from nova.face.reactions import REACTIONS, sample


@pytest.mark.parametrize("name", REACTIONS)
def test_reactions_are_short_ordered_and_use_known_moods(name):
    reaction = REACTIONS[name]
    times = [t for t, _, _ in reaction.frames]

    assert times == sorted(times)
    assert 0 < reaction.length <= 2.0
    assert all(mood is None or mood in MOODS for _, _, mood in reaction.frames)


def test_sample_blends_between_keyframes():
    values, mood = sample(REACTIONS["blink"], 0.04)

    assert values["blink"] == pytest.approx(0.5)
    assert mood is None


def test_sample_after_the_end_is_neutral():
    assert sample(REACTIONS["nod"], 5.0) == ({}, None)


def test_laugh_switches_to_happy():
    assert sample(REACTIONS["laugh"], 0.5)[1] == "happy"
