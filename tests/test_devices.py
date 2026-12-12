import io
import threading

import pytest

from nova import devices
from nova.body import PrintBody
from nova.events import EventBus
from nova.hearing import LoudTap
from nova.settings import Settings


def test_make_body_choices():
    out, bus = io.StringIO(), EventBus()
    assert devices.make_body(Settings(body="none"), bus, out, threading.Event()) is None
    assert isinstance(devices.make_body(Settings(body="fake"), bus, out, threading.Event()), PrintBody)


def test_chassis_body_needs_a_serial_port():
    with pytest.raises(SystemExit):
        devices.make_body(Settings(body="chassis"), EventBus(), io.StringIO(), threading.Event())


def test_no_mic_array_means_no_direction_sense():
    out = io.StringIO()
    assert devices.start_direction(Settings(mic_array_usb=""), EventBus(), threading.Event(), out) is False
    assert "No mic array" in out.getvalue()


def test_make_ears_and_mouth_build_without_touching_hardware():
    from nova.listening import MicEars
    from nova.speech import KokoroMouth
    from nova.world import World

    settings = Settings(mic="2", speaker="headset", tts_url="http://127.0.0.1:1", voice="af_heart")
    assert isinstance(devices.make_ears(settings), MicEars)
    assert isinstance(devices.make_ears(settings, LoudTap(EventBus(), World())), MicEars)
    mouth = devices.make_mouth(settings)
    assert isinstance(mouth, KokoroMouth) and mouth.device == "headset"
