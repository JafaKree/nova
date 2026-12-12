"""Reflexes: head movements that happen without thinking.

A fresh sound turns the head toward it; a face in view keeps the head
pointed at it, whichever of the two is newer. They run every arbiter tick
and never wait for the language model.
"""

from nova.body import clamp_head
from nova.world import Snapshot

SOUND_FRESH = 1.5
FACE_FRESH = 0.5
FACE_PAN_GAIN = 5.0
FACE_TILT_GAIN = 3.0


def head(s: Snapshot, pan: float, tilt: float) -> tuple[float, float] | None:
    """Return where the head should point now, or None if no reflex wants it."""
    sound = s.sound if s.sound and s.age(s.sound.at) < SOUND_FRESH else None
    face = s.person if s.person and s.age(s.person.at) < FACE_FRESH else None
    if face and (sound is None or face.at >= sound.at):
        return clamp_head(pan + FACE_PAN_GAIN * face.x, tilt - FACE_TILT_GAIN * face.y)
    if sound:
        return clamp_head(sound.direction, 0.0)
    return None

