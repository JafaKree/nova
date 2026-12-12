import io

from nova.body import MAX_LINEAR, Command, FakeBody, PrintBody, clamp_head, limit_drive


def test_fake_body_records_calls():
    body = FakeBody()
    body.drive(0.1, -0.2)
    body.look(30, 10)
    body.stop()

    assert body.calls == [("drive", 0.1, -0.2), ("look", 30, 10), ("stop",)]
    assert body.last("drive") == ("drive", 0.1, -0.2)
    assert body.last("nothing") is None


def test_command_defaults_to_standing_still():
    assert Command() == Command(0.0, 0.0, None, None)


def test_print_body_prints_each_move():
    out = io.StringIO()
    body = PrintBody(out)
    body.drive(0.1, -0.2)
    body.look(30, 10)
    body.stop()

    assert out.getvalue().splitlines() == [
        "  (drive +0.10 m/s, turn -0.20 rad/s)",
        "  (look pan +30°, tilt +10°)",
        "  (stop)",
    ]


def test_head_limits():
    assert clamp_head(200, 120) == (-160, 90)
    assert clamp_head(0, -50) == (0, -30)


def test_drive_limits_forbid_reversing():
    assert limit_drive(5, -9) == (MAX_LINEAR, -1.0)
    assert limit_drive(-0.2, 0.3) == (0.0, 0.3)
