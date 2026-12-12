import json
import threading

import pytest

from nova import events
from nova.chassis import HEARTBEAT_MS, ChassisBody
from nova.events import EventBus


class FakeLink:
    def __init__(self, incoming=()):
        self.sent: list[dict] = []
        self.incoming = list(incoming)

    def write_line(self, text: str) -> None:
        self.sent.append(json.loads(text))

    def read_line(self):
        return self.incoming.pop(0) if self.incoming else None


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_startup_sets_pan_tilt_module_and_heartbeat():
    link = FakeLink()
    ChassisBody(link)
    assert link.sent == [{"T": 4, "cmd": 2}, {"T": 136, "cmd": HEARTBEAT_MS}]


def test_drive_look_and_stop_commands():
    link = FakeLink()
    body = ChassisBody(link)
    link.sent.clear()

    body.drive(0.1234, -0.5)
    body.look(-45.04, 10)
    body.stop()

    assert link.sent == [
        {"T": 13, "X": 0.123, "Z": -0.5},
        {"T": 133, "X": -45.0, "Y": 10, "SPD": 0, "ACC": 0},
        {"T": 13, "X": 0, "Z": 0},
        {"T": 135},
    ]


def test_commands_are_compact_json_lines():
    class Raw(FakeLink):
        def write_line(self, text):
            self.raw = text

    link = Raw()
    ChassisBody(link).drive(0.1, 0.0)
    assert link.raw == '{"T":13,"X":0.1,"Z":0.0}'


@pytest.mark.parametrize("v, volts", [(1180, 11.8), (11.8, 11.8)])
def test_battery_feedback_becomes_an_event(v, volts):
    bus = EventBus()
    body = ChassisBody(FakeLink(), bus, Clock())
    body.handle(json.dumps({"T": 1001, "L": 0, "R": 0, "v": v}))

    event = bus.get(timeout=0)
    assert event.kind == events.BATTERY and event.data["volts"] == pytest.approx(volts)


def test_battery_events_are_spaced_out_and_junk_is_ignored():
    bus, clock = EventBus(), Clock()
    body = ChassisBody(FakeLink(), bus, clock)
    for line in ("not json", "[1]", '{"T":1002}', '{"T":1001,"v":1200}', '{"T":1001,"v":1190}'):
        body.handle(line)
    clock.now = 61
    body.handle('{"T":1001,"v":1150}')

    volts = []
    while (e := bus.get(timeout=0)) is not None:
        volts.append(e.data["volts"])
    assert volts == [12.0, 11.5]


def test_listen_reads_until_the_link_closes():
    bus = EventBus()
    body = ChassisBody(FakeLink(['{"T":1001,"v":1200}']), bus, Clock())
    body.listen(threading.Event())
    assert bus.get(timeout=0).data["volts"] == 12.0


def test_the_body_clamps_speeds_and_head_angles_itself():
    link = FakeLink()
    body = ChassisBody(link)
    link.sent.clear()

    body.drive(5, -9)
    body.drive(-0.2, 0)
    body.look(0, 200)

    assert link.sent == [
        {"T": 13, "X": 0.3, "Z": -1.0},
        {"T": 13, "X": 0.0, "Z": 0},
        {"T": 133, "X": 0, "Y": 90, "SPD": 0, "ACC": 0},
    ]
