"""Nova's face: a swappable output like Ears and Mouth; it draws only the dark screen content."""

from typing import Protocol

from nova.face.cards import Card
from nova.face.moods import MOODS
from nova.face.names import check_name
from nova.face.reactions import REACTIONS


class Face(Protocol):
    def show(self, mood: str) -> None:
        """Switch to a mood; it stays until the next one."""

    def react(self, reaction: str) -> None:
        """Play a short reaction on top of the current mood."""

    def card(self, card: Card | None) -> None:
        """Show a still card instead of the eyes, or None to go back to the eyes."""

    def close(self) -> None:
        """Shut the screen down."""


class NullFace:
    """For machines without a screen: accepts everything and draws nothing."""

    def show(self, mood: str) -> None:
        check_name(mood, MOODS)

    def react(self, reaction: str) -> None:
        check_name(reaction, REACTIONS)

    def card(self, card: Card | None) -> None:
        pass

    def close(self) -> None:
        pass
