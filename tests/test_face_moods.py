import pytest

from nova.face.moods import MOODS, Pose, draw_mood
from nova.face.shapes import CHEEK, HEIGHT, SHINE, WIDTH, Arc, Label, Oval, Poly, Stroke


def points(shapes):
    for s in shapes:
        if isinstance(s, Poly | Stroke):
            yield from s.points
        elif isinstance(s, Oval | Arc):
            yield s.box[:2]
            yield s.box[2:]
        elif isinstance(s, Label):
            yield s.x, s.y


@pytest.mark.parametrize("mood", MOODS)
def test_every_mood_draws_on_screen(mood):
    shapes = draw_mood(MOODS[mood], Pose(), 0.0)

    assert shapes
    assert all(-20 <= x <= WIDTH + 20 and -20 <= y <= HEIGHT + 20 for x, y in points(shapes))


def test_happy_has_cheeks_and_idle_does_not():
    def has_cheeks(mood):
        return any(getattr(s, "fill", None) == CHEEK for s in draw_mood(MOODS[mood], Pose(), 0))

    assert has_cheeks("happy")
    assert not has_cheeks("idle")


def test_gaze_moves_the_eyes():
    still = draw_mood(MOODS["idle"], Pose(), 0)[0].points[0]
    looking = draw_mood(MOODS["idle"], Pose(gaze=(1.0, 0.0)), 0)[0].points[0]

    assert looking[0] > still[0]


def test_closed_eyes_become_lines_without_shine():
    shapes = draw_mood(MOODS["idle"], Pose(blink=1.0), 0)

    assert all(isinstance(s, Stroke) for s in shapes)


def test_wink_closes_one_eye_only():
    shapes = draw_mood(MOODS["idle"], Pose(wink="right"), 0)

    assert sum(isinstance(s, Stroke) for s in shapes) == 1
    assert sum(isinstance(s, Oval) and s.fill == SHINE for s in shapes) == 1


def test_thinking_dots_take_turns():
    def lit(t):
        dots = draw_mood(MOODS["thinking"], Pose(), t)[-3:]
        return max(range(3), key=lambda i: dots[i].box[2] - dots[i].box[0])

    assert lit(0.0) != lit(0.4)
