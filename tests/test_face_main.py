from nova.face.__main__ import preview
from nova.face.moods import MOODS
from nova.face.reactions import REACTIONS


class RecordingFace:
    def __init__(self):
        self.seen = []

    def show(self, mood):
        self.seen.append(("show", mood))

    def react(self, reaction):
        self.seen.append(("react", reaction))

    def card(self, card):
        self.seen.append(("card", card))

    def close(self):
        self.seen.append(("close", None))


def test_preview_visits_every_mood_reaction_and_card(capsys):
    face = RecordingFace()
    preview(face, sleep=lambda _: None)

    assert {m for kind, m in face.seen if kind == "show"} == set(MOODS)
    assert [r for kind, r in face.seen if kind == "react"] == list(REACTIONS)
    assert sum(kind == "card" and c is not None for kind, c in face.seen) == 6
    assert face.seen[-1] == ("card", None)
