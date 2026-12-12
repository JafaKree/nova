"""The real body: the driver board on the tracked chassis, over a serial line.

The main computer talks to the chassis's driver board with one JSON object per
line at 115200 baud, on the port set by NOVA_SERIAL. Commands used here, from the
board's published JSON command set:

    {"T":13,"X":0.1,"Z":0.3}               drive: X m/s forward, Z rad/s (left +)
    {"T":133,"X":0,"Y":0,"SPD":0,"ACC":0}  pan-tilt to X deg (right +), Y deg (up +)
    {"T":135}                              pan-tilt stop
    {"T":4,"cmd":2}                        module type: pan-tilt
    {"T":136,"cmd":2000}                   heartbeat: wheels stop if no motion command in 2 s

The board reports {"T":1001, ..., "v":...} continuously. Its ROS2 driver reads
"v" as volts x 100; plain volts are accepted too. The battery voltage goes on
the bus as a battery event about once a minute.
"""

import json
import os
import threading
import time
from collections.abc import Callable

from nova import events, reflexes
from nova.arbiter import MAX_ANGULAR, MAX_LINEAR
from nova.events import Event, EventBus

BAUD = 115200
HEARTBEAT_MS = 2000
BATTERY_EVERY = 60.0
FEEDBACK = 1001


class SerialLink:
    """A raw serial port, standard library only (Linux)."""

    def __init__(self, port: str, baud: int = BAUD) -> None:
        import termios
        import tty

        self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(self.fd)
        attrs = termios.tcgetattr(self.fd)
        speed = getattr(termios, f"B{baud}")
        attrs[4] = attrs[5] = speed
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        self._buffer = b""

    def write_line(self, text: str) -> None:
        os.write(self.fd, text.encode("utf-8") + b"\n")

    def read_line(self) -> str | None:
        while b"\n" not in self._buffer:
            chunk = os.read(self.fd, 256)
            if not chunk:
                return None
            self._buffer += chunk
        line, self._buffer = self._buffer.split(b"\n", 1)
        return line.decode("utf-8", errors="replace").strip()

    def close(self) -> None:
        os.close(self.fd)


class ChassisBody:
    def __init__(self, link, bus: EventBus | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        self.link = link
        self.bus = bus
        self.clock = clock
        self._lock = threading.Lock()
        self._last_battery: float | None = None
        self.send({"T": 4, "cmd": 2})
        self.send({"T": 136, "cmd": HEARTBEAT_MS})

    def send(self, command: dict) -> None:
        with self._lock:
            self.link.write_line(json.dumps(command, separators=(",", ":")))

    def drive(self, linear: float, angular: float) -> None:
        linear = reflexes.clamp(linear, -MAX_LINEAR, MAX_LINEAR)
        angular = reflexes.clamp(angular, -MAX_ANGULAR, MAX_ANGULAR)
        self.send({"T": 13, "X": round(linear, 3), "Z": round(angular, 3)})

    def look(self, pan: float, tilt: float) -> None:
        pan, tilt = reflexes.clamp_head(pan, tilt)
        self.send({"T": 133, "X": round(pan, 1), "Y": round(tilt, 1), "SPD": 0, "ACC": 0})

    def stop(self) -> None:
        self.send({"T": 13, "X": 0, "Z": 0})
        self.send({"T": 135})

    def handle(self, line: str) -> None:
        """Read one feedback line from the board."""
        try:
            data = json.loads(line)
        except ValueError:
            return
        if not isinstance(data, dict) or data.get("T") != FEEDBACK or "v" not in data:
            return
        now = self.clock()
        if self.bus and (self._last_battery is None or now - self._last_battery >= BATTERY_EVERY):
            self._last_battery = now
            volts = float(data["v"])
            volts = volts / 100 if volts > 100 else volts
            self.bus.put(Event(events.BATTERY, "chassis", {"volts": volts}, now))

    def listen(self, stop: threading.Event) -> None:
        while not stop.is_set():
            line = self.link.read_line()
            if line is None:
                return
            self.handle(line)
