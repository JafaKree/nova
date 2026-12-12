from datetime import UTC, datetime, timedelta

import pytest

from nova.triage import replaces, score

NOW = datetime(2026, 6, 1, tzinfo=UTC)


def ago(days: int) -> str:
    return (NOW - timedelta(days=days)).isoformat(timespec="seconds")


def test_fresh_facts_score_higher_than_old_ones():
    assert score(1.0, ago(0), 0, NOW) > score(1.0, ago(90), 0, NOW) > score(1.0, ago(900), 0, NOW)


def test_old_facts_never_drop_below_half_weight():
    assert score(1.0, ago(100_000), 0, NOW) > 0.5


def test_useful_facts_score_higher():
    assert score(1.0, ago(10), 5, NOW) > score(1.0, ago(10), 0, NOW)


def test_a_much_better_match_still_wins_over_freshness():
    assert score(3.0, ago(365), 0, NOW) > score(1.0, ago(0), 0, NOW)


@pytest.mark.parametrize(
    "old, new, expected",
    [
        (("Alex's mug", "is the blue one"), ("alex's mug", "is red now"), True),
        (("Jordan", "likes tea"), ("Jordan", "likes coffee"), True),
        (("Jordan", "is the user's sister"), ("Jordan", "likes coffee"), False),
        (("Jordan", "likes tea"), ("Alex", "likes coffee"), False),
        (("Jordan", "likes tea"), ("Jordan", "likes tea"), False),
    ],
)
def test_replaces_same_subject_saying_the_same_kind_of_thing(old, new, expected):
    assert replaces(*old, *new) is expected
