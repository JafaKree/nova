"""The `nova-voice` entry point: mic -> ears -> graph -> Kokoro mouth."""

from nova.graph import start_session
from nova.listening import LoudnessDetector, MicEars, utterances
from nova.mic import mic_frames, pick_device
from nova.settings import load_settings
from nova.speech import KokoroMouth
from nova.voice import run_voice
from nova.whisper import transcribe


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
