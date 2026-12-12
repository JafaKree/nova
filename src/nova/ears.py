"""The `nova-voice` entry point: mic -> ears -> graph -> Kokoro mouth."""

from nova import devices
from nova.graph import start_session
from nova.settings import load_settings
from nova.voice import run_voice


def main() -> None:
    settings = load_settings()
    ears, mouth = devices.make_ears(settings), devices.make_mouth(settings)
    print("Nova is listening. Press Ctrl+C to stop.")
    try:
        graph, thread_id = start_session()
        run_voice(graph, ears, mouth, thread_id=thread_id)
    except KeyboardInterrupt:
        print("\nBye for now.")
