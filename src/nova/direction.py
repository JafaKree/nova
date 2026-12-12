"""Sound direction from the USB mic array, as sound events on the bus.

The array reports where speech is coming from through a vendor USB control
request (resource 20, command 18): two little-endian uint16 values, the angle
0 to 359 and 1 if speech is heard. It is read here with a plain Linux usbfs
ioctl, standard library only. On other systems the sense is simply off.

NOVA_MIC_ARRAY_USB names the array by its USB id. Its zero and turning
direction depend on how it is mounted, so NOVA_DOA_OFFSET and
NOVA_DOA_REVERSED map it to Nova's frame: 0 straight ahead, positive right.
"""

import ctypes
import os
import struct
import threading
import time
from collections.abc import Callable
from pathlib import Path

from nova import events
from nova.events import Event, EventBus

DOA_RESOURCE = 20
DOA_COMMAND = 18
STATUS_OK = 0
STATUS_RETRY = 64
USBDEVFS_CONTROL = 0xC0185500
VENDOR_IN = 0xC0


def find_device(vid: int, pid: int, sysfs: Path = Path("/sys/bus/usb/devices")) -> str | None:
    """Return the /dev/bus/usb path of the first device with this vendor and product id."""
    if not sysfs.is_dir():
        return None
    for dev in sorted(sysfs.iterdir()):
        try:
            if int((dev / "idVendor").read_text(), 16) == vid and int((dev / "idProduct").read_text(), 16) == pid:
                bus, num = int((dev / "busnum").read_text()), int((dev / "devnum").read_text())
                return f"/dev/bus/usb/{bus:03d}/{num:03d}"
        except (OSError, ValueError):
            continue
    return None


def parse_doa(response: bytes) -> tuple[int, bool]:
    angle, speech = struct.unpack("<HH", response[1:5])
    return angle, bool(speech)


def to_robot(angle: float, offset: float = 0.0, reversed_: bool = False) -> float:
    """Map the array's angle to Nova's frame: 0 ahead, positive to the right, -180..180."""
    a = -angle if reversed_ else angle
    return (a + offset + 180) % 360 - 180


class UsbControl:
    def __init__(self, path: str) -> None:
        self.fd = os.open(path, os.O_RDWR)

    def read(self, resource: int, command: int, length: int, timeout_ms: int = 500) -> bytes:
        import fcntl

        for _ in range(100):
            buffer = ctypes.create_string_buffer(length)
            request = bytearray(struct.pack(
                "@BBHHHIP", VENDOR_IN, 0, 0x80 | command, resource, length, timeout_ms, ctypes.addressof(buffer)
            ))
            fcntl.ioctl(self.fd, USBDEVFS_CONTROL, request)
            if buffer.raw[0] != STATUS_RETRY:
                return buffer.raw
            time.sleep(0.01)
        raise OSError("the mic array kept asking to retry")

    def close(self) -> None:
        os.close(self.fd)


def parse_usb_id(text: str) -> tuple[int, int]:
    """Turn "vvvv:pppp" (hex, as lsusb shows it) into vendor and product ids."""
    vendor, _, product = text.strip().partition(":")
    return int(vendor, 16), int(product, 16)


def open_array(usb_id: str) -> Callable[[], tuple[int, bool]] | None:
    """Return a function that reads (angle, speech) from the array, or None if there is none."""
    try:
        path = find_device(*parse_usb_id(usb_id))
    except ValueError:
        return None
    if path is None:
        return None
    try:
        usb = UsbControl(path)
    except OSError:
        return None

    def read() -> tuple[int, bool]:
        response = usb.read(DOA_RESOURCE, DOA_COMMAND, 5)
        if response[0] != STATUS_OK:
            raise OSError(f"mic array status {response[0]}")
        return parse_doa(response)

    return read


class DirectionSense:
    """Polls the array and puts a sound event on the bus while someone is speaking."""

    def __init__(self, read: Callable[[], tuple[int, bool]], bus: EventBus, offset: float = 0.0,
                 reversed_: bool = False, every: float = 0.1, min_gap: float = 0.3,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.read, self.bus = read, bus
        self.offset, self.reversed_ = offset, reversed_
        self.every, self.min_gap, self.clock = every, min_gap, clock
        self._last: float | None = None

    def poll(self) -> bool:
        angle, speech = self.read()
        now = self.clock()
        if not speech or (self._last is not None and now - self._last < self.min_gap):
            return False
        self._last = now
        direction = to_robot(angle, self.offset, self.reversed_)
        self.bus.put(Event(events.SOUND, "mic array", {"direction": direction, "loud": False}, now))
        return True

    def run(self, stop: threading.Event) -> None:
        while not stop.wait(self.every):
            try:
                self.poll()
            except OSError:
                return
