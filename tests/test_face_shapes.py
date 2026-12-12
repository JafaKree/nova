from nova.face.shapes import Oval, Poly, circle, rounded_rect


def test_rounded_rect_stays_inside_its_box():
    shape = rounded_rect(100, 50, 40, 20, 8, "#fff")
    xs = [x for x, _ in shape.points]
    ys = [y for _, y in shape.points]

    assert isinstance(shape, Poly)
    assert min(xs) >= 80 - 1e-9 and max(xs) <= 120 + 1e-9
    assert min(ys) >= 40 - 1e-9 and max(ys) <= 60 + 1e-9


def test_rounded_rect_radius_is_capped_by_the_short_side():
    shape = rounded_rect(0, 0, 40, 10, 50, "#fff")

    assert max(y for _, y in shape.points) <= 5 + 1e-9


def test_circle_box_is_centred():
    assert circle(10, 20, 8, "#000") == Oval((6, 16, 14, 24), "#000")
