"""Nova's ears: mic frames -> utterances -> text, plus the `nova-voice` entry point."""

from collections.abc import Callable, Iterable, Iterator
from urllib.error import URLError

from nova.graph import start_session
from nova.listening import LoudnessDetector, utterances
from nova.mic import mic_frames, pick_device
from nova.settings import load_settings
from nova.speech import KokoroMouth
from nova.voice import run_voice
from nova.whisper import transcribe


class MicEars:
    def __init__(self, speech: Iterable[bytes], to_text: Callable[[bytes], str]) -> None:
        self._speech: Iterator[bytes] = iter(speech)
        self._to_text = to_text

    def listen(self) -> str | None:
        """Wait for the next utterance and return its text, or None when the mic stops."""
        for audio in self._speech:
            try:
                text = self._to_text(audio)
            except URLError as error:
                print(f"(Can't reach the speech-to-text server: {error.reason})")
                continue
            if text:
                return text
        return None


def main() -> None:
    settings = load_settings()
    speech = utterances(mic_frames(pick_device(settings.mic)), LoudnessDetector())
    ears = MicEars(speech, lambda audio: transcribe(audio, settings.whisper_url))
    mouth = KokoroMouth(settings.tts_url, settings.voice, pick_device(settings.speaker))
    print("Nova is listening. Press Ctrl+C to stop.")
    try:
        graph, thread_id = start_session()
        run_voice(graph, ears, mouth, thread_id=thread_id)
    except KeyboardInterrupt:
        print("\nBye for now.")
