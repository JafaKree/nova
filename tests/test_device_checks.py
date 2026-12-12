import os

from nova import device_checks
from nova.device_checks import audio_library, mic_array, port_holders, serial_port
from nova.host_checks import FAIL, OK, WARN


def test_audio_library():
    assert audio_library(lambda name: "libportaudio.so.2").status == OK
    assert audio_library(lambda name: None).fix == "sudo apt install libportaudio2"


def test_mic_array_unset_is_only_a_warning():
    assert mic_array("").status == WARN


def test_mic_array_bad_id():
    assert mic_array("acme").status == FAIL


def test_mic_array_unplugged_is_only_a_warning():
    assert mic_array("abcd:0001", lambda vendor, product: None).status == WARN


def test_mic_array_readable(tmp_path):
    device = tmp_path / "001"
    device.write_bytes(b"")
    seen = []
    assert mic_array("abcd:0001", lambda vendor, product: seen.append((vendor, product)) or str(device)).status == OK
    assert seen == [(0xABCD, 0x0001)]


def test_mic_array_not_readable_suggests_udev_rule(tmp_path, monkeypatch):
    device = tmp_path / "001"
    device.write_bytes(b"")
    monkeypatch.setattr(device_checks.os, "access", lambda path, mode: False)
    result = mic_array("abcd:0001", lambda vendor, product: str(device))
    assert result.status == FAIL
    assert 'ATTR{idVendor}=="abcd"' in result.fix


def test_serial_port_missing_is_a_warning(tmp_path):
    assert serial_port(str(tmp_path / "ttyX"), tmp_path).status == WARN


def test_serial_port_without_permission(tmp_path, monkeypatch):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    monkeypatch.setattr(device_checks.os, "access", lambda path, mode: False)
    assert "dialout" in serial_port(str(port), tmp_path).fix


def fake_proc(tmp_path, port, pid="4242", command=b"python\0robot_app.py\0"):
    proc = tmp_path / "proc"
    fd = proc / pid / "fd"
    fd.mkdir(parents=True)
    os.symlink(port, fd / "3")
    (proc / pid / "cmdline").write_bytes(command)
    (proc / "self").mkdir()
    return proc


def test_port_holders_names_the_program(tmp_path):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    proc = fake_proc(tmp_path, port)
    assert list(port_holders(str(port), proc)) == ["4242 (python robot_app.py)"]


def test_serial_port_in_use_fails(tmp_path):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    result = serial_port(str(port), fake_proc(tmp_path, port))
    assert result.status == FAIL
    assert "4242" in result.fix


def test_serial_port_free(tmp_path):
    port = tmp_path / "ttyX"
    port.write_bytes(b"")
    other = tmp_path / "other"
    other.write_bytes(b"")
    assert serial_port(str(port), fake_proc(tmp_path, other)).status == OK
