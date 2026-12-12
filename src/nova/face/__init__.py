"""Nova's face: a swappable output, like the voice loop's Ears and Mouth.

A Face shows a mood (idle, happy, thinking...), plays short reactions
(blink, nod, eye_roll...) and can swap the eyes for a still card
(clock, timer, note...). The app draws only the dark screen content;
the white shell around it is printed, not drawn.
"""

from typing import Protocol

from nova.face.cards import Card
from nova.face.moods import MOODS
from nova.face.reactions import REACTIONS


class Face(Protocol):
    def show(self, mood: str) -> None:
        """Switch to a mood; it stays until the next one."""

    def react(self, reaction: str) -> None:
        """Play a short reaction on top of the current mood."""

    def card(self, card: Card | None) -> None:
        """Show a still card instead of the eyes, or None to go back to the eyes."""


class NullFace:
    """For machines without a screen: accepts everything and draws nothing."""

    def show(self, mood: str) -> None:
        _check(mood, MOODS)

    def react(self, reaction: str) -> None:
        _check(reaction, REACTIONS)

    def card(self, card: Card | None) -> None:
        pass


def _check(name: str, known: dict) -> None:
    if name not in known:
        raise ValueError(f"unknown name: {name}")
