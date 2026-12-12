from nova.listening import MicEars
from nova.parts import Ears, Mouth
from nova.speech import KokoroMouth


def test_real_parts_fit_the_protocols():
    assert isinstance(MicEars(iter(()), lambda audio: ""), Ears)
    assert isinstance(KokoroMouth("http://127.0.0.1:9", "af_heart"), Mouth)


def test_objects_without_the_method_do_not_fit():
    assert not isinstance(object(), Ears)
    assert not isinstance(object(), Mouth)
