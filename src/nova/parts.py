"""The swappable voice parts: anything that listens, and anything that speaks."""

from typing import Protocol


class Ears(Protocol):
    def listen(self) -> str | None:
        """Block until someone has said something; return it as text, or None to stop."""


class Mouth(Protocol):
    def speak(self, text: str) -> None:
        """Say the text out loud and return when finished."""
