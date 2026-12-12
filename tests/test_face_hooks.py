import pytest

from nova.face.hooks import FaceEars, FaceMouth, mood_for


class RecordingFace:
    def __init__(self):
        self.seen = []

    def show(self, mood):
        self.seen.append(("show", mood))

    def react(self, reaction):
        self.seen.append(("react", reaction))

    def card(self, card):
        self.seen.append(("card", card))


class ScriptedEars:
    def __init__(self, *heard):
        self.heard = list(heard)

    def listen(self):
        return self.heard.pop(0) if self.heard else None


class SilentMouth:
    def __init__(self):
        self.said = []

    def speak(self, text):
        self.said.append(text)


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("The lights are off.", ("speaking", None)),
        ("Done!", ("happy", "bounce")),
        ("Which room, Alex?", ("curious", None)),
        ("Sorry, I can't open doors yet.", ("concerned", None)),
        ("Haha, good one.", ("happy", "laugh")),
    ],
)
def test_mood_for_sentence(sentence, expected):
    assert mood_for(sentence) == expected


def test_ears_look_attentive_then_thoughtful():
    face = RecordingFace()
    ears = FaceEars(ScriptedEars("lights on"), face)

    assert ears.listen() == "lights on"
    assert face.seen == [("show", "listening"), ("show", "thinking")]

    assert ears.listen() is None
    assert face.seen[-1] == ("show", "sleepy")


def test_mouth_sets_the_mood_before_speaking():
    face, mouth = RecordingFace(), SilentMouth()
    FaceMouth(mouth, face).speak("All set!")

    assert face.seen == [("show", "happy"), ("react", "bounce")]
    assert mouth.said == ["All set!"]
