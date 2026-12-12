import queue

from nova.face.animator import Animator
from nova.face.cards import NoteCard
from nova.face.shapes import Arc, Label, Oval, Poly, Stroke
from nova.face.tk_screen import apply_commands, fit, paint


class FakeCanvas:
    def __init__(self):
        self.calls = []

    def delete(self, tag):
        self.calls.append(("delete", tag))

    def __getattr__(self, name):
        return lambda *args, **kwargs: self.calls.append((name, args, kwargs))


def test_paint_clears_then_draws_each_kind():
    canvas = FakeCanvas()
    shapes = [
        Poly(((0, 0), (10, 0), (10, 10)), "#111"),
        Oval((0, 0, 10, 10), "#222"),
        Stroke(((0, 0), (10, 10)), 4, "#333"),
        Arc((0, 0, 10, 10), 0, 180, 4, "#444"),
        Label(5, 5, "hi", 20),
    ]
    paint(canvas, shapes, scale=2.0, ox=1, oy=1)
    names = [c[0] for c in canvas.calls]

    assert names == ["delete", "create_polygon", "create_oval", "create_line", "create_arc", "create_text"]
    assert canvas.calls[1][1][0] == [1, 1, 21, 1, 21, 21]
    assert canvas.calls[3][2]["width"] == 8


def test_fit_centres_and_keeps_the_aspect_ratio():
    assert fit(800, 480) == (1.0, 0.0, 0.0)
    scale, ox, oy = fit(720, 720)

    assert scale == 0.9
    assert ox == 0 and oy == (720 - 480 * 0.9) / 2


def test_apply_commands_feeds_the_animator_and_stops_on_close():
    inbox, animator = queue.Queue(), Animator(now=0.0)
    card = NoteCard("Hi Alex")
    for command in [("mood", "happy"), ("react", "nod")]:
        inbox.put(command)
    assert apply_commands(inbox, animator, now=1.0)
    animator.frame(2.0)
    assert animator.mood == "happy"

    inbox.put(("card", card))
    assert apply_commands(inbox, animator, now=2.5)
    assert animator.card == card

    inbox.put(("close", None))
    assert not apply_commands(inbox, animator, now=3.0)
