"""Wrap the voice loop's Ears and Mouth so the face follows the conversation."""

import re
from typing import TYPE_CHECKING

from nova.face import Face

if TYPE_CHECKING:
    from nova.voice import Ears, Mouth

SORRY = re.compile(r"\b(sorry|can't|cannot|unable|afraid)\b", re.IGNORECASE)
AMUSED = re.compile(r"\b(ha(ha)+|funny|joke)\b", re.IGNORECASE)


def mood_for(sentence: str) -> tuple[str, str | None]:
    """The mood to speak a sentence with, and an optional reaction to start it."""
    text = sentence.strip()
    if SORRY.search(text):
        return "concerned", None
    if AMUSED.search(text):
        return "happy", "laugh"
    if text.endswith("!"):
        return "happy", "bounce"
    if text.endswith("?"):
        return "curious", None
    return "speaking", None


class FaceEars:
    """Looks attentive while listening, then thoughtful while the reply is made."""

    def __init__(self, ears: "Ears", face: Face) -> None:
        self.ears, self.face = ears, face

    def listen(self) -> str | None:
        self.face.show("listening")
        heard = self.ears.listen()
        if heard is None:
            self.face.show("sleepy")
        elif heard.strip():
            self.face.show("thinking")
        return heard


class FaceMouth:
    """Matches the face to each sentence as it is spoken."""

    def __init__(self, mouth: "Mouth", face: Face) -> None:
        self.mouth, self.face = mouth, face

    def speak(self, text: str) -> None:
        mood, reaction = mood_for(text)
        self.face.show(mood)
        if reaction:
            self.face.react(reaction)
        self.mouth.speak(text)
