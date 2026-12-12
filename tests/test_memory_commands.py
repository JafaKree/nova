import pytest

from nova.memory_commands import Command, parse_command, split_fact


@pytest.mark.parametrize(
    "said, expected",
    [
        ("Remember that Alex's mug is the blue one.", Command("remember", "Alex's mug is the blue one")),
        ("remember Jordan likes tea", Command("remember", "Jordan likes tea")),
        ("Nova, please remember the wifi box is in the hall!", Command("remember", "the wifi box is in the hall")),
        ("Hey Nova remember   Acme   delivers on Fridays", Command("remember", "Acme delivers on Fridays")),
        ("Forget Alex's mug.", Command("forget", "Alex's mug")),
        ("please forget about the spare keys", Command("forget", "the spare keys")),
        ("Nova, forget that Jordan likes tea", Command("forget", "Jordan likes tea")),
    ],
)
def test_parse_spots_commands(said, expected):
    assert parse_command(said) == expected


@pytest.mark.parametrize(
    "said",
    [
        "Do you remember where the keys are?",
        "I always forget my keys",
        "Remember to buy milk",
        "What's the weather like?",
        "",
    ],
)
def test_parse_ignores_everything_else(said):
    assert parse_command(said) is None


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Alex's mug is the blue one", ("Alex's mug", "is the blue one")),
        ("Jordan likes tea", ("Jordan", "likes tea")),
        ("the spare keys are in the kitchen drawer", ("the spare keys", "are in the kitchen drawer")),
        ("Acme delivers on Fridays", ("Acme", "delivers on Fridays")),
        ("The dog's name is Rex", ("The dog's name", "is Rex")),
    ],
)
def test_split_fact_into_subject_and_detail(text, expected):
    assert split_fact(text) == expected


def test_split_fact_needs_two_parts():
    assert split_fact("Jordan") is None
