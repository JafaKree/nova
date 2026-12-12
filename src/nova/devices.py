"""Builds the real hardware parts nova-awake uses: the body, the ears, the mouth and the direction sense."""

import threading
from typing import TextIO

from nova import senses
from nova.body import Body, PrintBody
from nova.events import EventBus
from nova.hearing import LoudTap
from nova.parts import Ears, Mouth
from nova.settings import Settings


def make_body(settings: Settings, bus: EventBus, out: TextIO, stop: threading.Event) -> Body | None:
    if settings.body == "fake":
        return PrintBody(out)
    if settings.body == "chassis":
        from nova.chassis import ChassisBody, SerialLink

        if not settings.serial_port:
            raise SystemExit("NOVA_BODY=chassis needs NOVA_SERIAL set to the chassis's serial port.")
        body = ChassisBody(SerialLink(settings.serial_port), bus)
        senses.start(body.listen, stop, name="chassis")
        return body
    return None


def make_ears(settings: Settings, tap: LoudTap | None = None) -> Ears:
    from nova.listening import LoudnessDetector, MicEars, utterances
    from nova.mic import mic_frames, pick_device
    from nova.whisper import transcribe

    frames = mic_frames(pick_device(settings.mic))
    if tap is not None:
        frames = tap.frames(frames)
    return MicEars(utterances(frames, LoudnessDetector()), lambda audio: transcribe(audio, settings.whisper_url))


def make_mouth(settings: Settings) -> Mouth:
    from nova.mic import pick_device
    from nova.speech import KokoroMouth

    return KokoroMouth(settings.tts_url, settings.voice, pick_device(settings.speaker))


def start_direction(settings: Settings, bus: EventBus, stop: threading.Event, out: TextIO) -> bool:
    from nova import direction

    read = direction.open_array(settings.mic_array_usb)
    if read is None:
        print("(No mic array set or found, so no sound direction.)", file=out)
        return False
    sense = direction.DirectionSense(read, bus, settings.doa_offset, settings.doa_reversed)
    senses.start(sense.run, stop, name="direction")
    return True
