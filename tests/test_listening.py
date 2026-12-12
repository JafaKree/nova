from array import array

import pytest

from nova.listening import LoudnessDetector, loudness, utterances

QUIET = array("h", [0] * 480).tobytes()
LOUD = array("h", [3000, -3000] * 240).tobytes()


def frames(*runs: tuple[bytes, int]) -> list[bytes]:
    return [frame for frame, count in runs for _ in range(count)]


def cut(audio: list[bytes], **kwargs) -> list[bytes]:
    return list(utterances(audio, LoudnessDetector(), **kwargs))


def test_loudness_of_silence_and_noise():
    assert loudness(QUIET) == 0
    assert loudness(LOUD) == pytest.approx(3000)
    assert loudness(b"") == 0


def test_detector_threshold():
    detector = LoudnessDetector(threshold=1000)

    assert detector.is_speech(LOUD)
    assert not detector.is_speech(QUIET)


def test_one_utterance_ends_after_a_pause():
    audio = frames((QUIET, 20), (LOUD, 20), (QUIET, 30))

    (said,) = cut(audio)

    # 10 frames of lead-in, 20 loud, 30 quiet that closed it.
    assert said == QUIET * 10 + LOUD * 20 + QUIET * 30


def test_short_pause_inside_speech_does_not_split_it():
    audio = frames((LOUD, 20), (QUIET, 10), (LOUD, 20), (QUIET, 30))

    assert len(cut(audio)) == 1


def test_two_utterances():
    audio = frames((LOUD, 20), (QUIET, 30), (LOUD, 20), (QUIET, 30))

    assert len(cut(audio)) == 2


def test_clicks_are_dropped():
    audio = frames((LOUD, 2), (QUIET, 40))

    assert cut(audio) == []


def test_long_speech_is_cut_at_the_limit():
    audio = frames((LOUD, 200))

    said = cut(audio, max_ms=3000)

    assert [len(s) for s in said] == [len(LOUD) * 100] * 2


def test_unfinished_speech_is_not_yielded():
    assert cut(frames((LOUD, 20))) == []
