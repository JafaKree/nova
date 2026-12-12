"""Checks of the devices: audio library, mic array and the chassis serial port."""

import ctypes.util
import os
from collections.abc import Callable, Iterator
from pathlib import Path

from nova.direction import find_device, parse_usb_id
from nova.host_checks import FAIL, OK, WARN, Result


def audio_library(find: Callable[[str], str | None] = ctypes.util.find_library) -> Result:
    if find("portaudio"):
        return Result("Audio library", OK)
    return Result("Audio library", FAIL, "sudo apt install libportaudio2")


def mic_array(usb_id: str, find: Callable[[int, int], str | None] = find_device) -> Result:
    if not usb_id:
        return Result("Mic array", WARN, "set NOVA_MIC_ARRAY_USB to its vendor:product id from lsusb")
    try:
        vendor, product = parse_usb_id(usb_id)
    except ValueError:
        return Result("Mic array", FAIL, f"NOVA_MIC_ARRAY_USB={usb_id!r} is not vendor:product in hex")
    path = find(vendor, product)
    if path is None:
        return Result("Mic array plugged in", WARN, f"no USB device {usb_id}; plug it in")
    if os.access(path, os.R_OK | os.W_OK):
        return Result("Mic array readable", OK)
    rule = f'SUBSYSTEM=="usb", ATTR{{idVendor}}=="{vendor:04x}", ATTR{{idProduct}}=="{product:04x}", MODE="0666"'
    return Result("Mic array readable", FAIL, f"add a udev rule: {rule}")


def serial_port(port: str, proc: Path = Path("/proc")) -> Result:
    name = f"Serial port {port}"
    if not os.path.exists(port):
        return Result(name, WARN, "no such port (fine off the robot; set NOVA_SERIAL if it moved)")
    if not os.access(port, os.R_OK | os.W_OK):
        return Result(name, FAIL, "sudo usermod -aG dialout $USER, then log out and back in")
    holders = list(port_holders(port, proc))
    if holders:
        return Result(name, FAIL, f"in use by {', '.join(holders)}; stop it (crontab -e if it starts on boot)")
    return Result(name, OK)


def port_holders(port: str, proc: Path = Path("/proc")) -> Iterator[str]:
    target = os.path.realpath(port)
    for pid_dir in proc.iterdir():
        if not pid_dir.name.isdigit() or int(pid_dir.name) == os.getpid():
            continue
        try:
            fds = list((pid_dir / "fd").iterdir())
            if any(os.path.realpath(fd) == target for fd in fds):
                command = (pid_dir / "cmdline").read_bytes().replace(b"\0", b" ").decode().strip()
                yield f"{pid_dir.name} ({command})"
        except OSError:
            continue
