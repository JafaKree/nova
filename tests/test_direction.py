import struct
import threading

import pytest

from nova import events
from nova.direction import (
    DirectionSense,
    find_device,
    open_array,
    parse_doa,
    parse_usb_id,
    to_robot,
)
from nova.events import EventBus


def test_parse_doa_reads_angle_and_speech_flag():
    assert parse_doa(bytes([0]) + struct.pack("<HH", 270, 1)) == (270, True)
    assert parse_doa(bytes([0]) + struct.pack("<HH", 15, 0)) == (15, False)


@pytest.mark.parametrize(
    "angle, offset, reversed_, expected",
    [(0, 0, False, 0), (90, 0, False, 90), (270, 0, False, -90), (90, 0, True, -90), (0, -90, False, -90), (180, 0, False, -180)],
)
def test_to_robot(angle, offset, reversed_, expected):
    assert to_robot(angle, offset, reversed_) == expected


def test_find_device_reads_sysfs(tmp_path):
    other = tmp_path / "1-1"
    array = tmp_path / "1-2"
    for folder, ids in ((other, ("1d6b", "0002")), (array, ("1234", "001a"))):
        folder.mkdir()
        (folder / "idVendor").write_text(ids[0] + "\n")
        (folder / "idProduct").write_text(ids[1] + "\n")
        (folder / "busnum").write_text("1\n")
        (folder / "devnum").write_text("7\n")
    (tmp_path / "usb1").mkdir()

    assert find_device(0x1234, 0x001A, sysfs=tmp_path) == "/dev/bus/usb/001/007"
    assert find_device(0x1234, 0x9999, sysfs=tmp_path) is None
    assert find_device(0x1234, 0x001A, sysfs=tmp_path / "missing") is None


def test_parse_usb_id():
    assert parse_usb_id(" 1234:001a ") == (0x1234, 0x001A)


def test_open_array_with_a_bad_id_finds_nothing():
    assert open_array("not an id") is None


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_sense_posts_direction_only_while_speech_is_heard():
    readings = iter([(30, False), (90, True), (95, True), (100, True)])
    bus, clock = EventBus(), Clock()
    sense = DirectionSense(lambda: next(readings), bus, offset=0, clock=clock, min_gap=0.3)

    assert not sense.poll()
    assert sense.poll()
    clock.now = 0.1
    assert not sense.poll()
    clock.now = 0.5
    assert sense.poll()

    got = [bus.get(timeout=0), bus.get(timeout=0)]
    assert [(e.kind, e.data["direction"], e.data["loud"]) for e in got] == [(events.SOUND, 90, False), (events.SOUND, 100, False)]


def test_sense_stops_when_the_array_goes_away():
    def broken():
        raise OSError("unplugged")

    sense = DirectionSense(broken, EventBus(), every=0.001)
    sense.run(threading.Event())
