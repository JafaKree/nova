"""Nova awake: senses, world state, gate, mind and body running together.

Run with `uv run nova-awake`. Type to talk, or with NOVA_LISTEN=1 talk out
loud too; she may also speak up on her own when it has been quiet a while.
NOVA_BODY picks the body: none (talk only), fake (prints what the body would
do) or chassis (the real one, over serial).
"""

import sys
import threading
from typing import TextIO

from nova import hearing, senses
from nova.arbiter import Arbiter
from nova.body import Body, PrintBody
from nova.events import EventBus
from nova.graph import build_graph
from nova.mind import Mind, context_for
from nova.settings import Settings, load_settings
from nova.world import World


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


def start_hearing(settings: Settings, bus: EventBus, world: World, stop: threading.Event, out: TextIO):
    """Start the mic, speech-to-text and direction senses; return the mouth to speak with."""
    from nova import direction
    from nova.ears import MicEars
    from nova.listening import LoudnessDetector, utterances
    from nova.mic import mic_frames, pick_device
    from nova.speech import KokoroMouth
    from nova.whisper import transcribe

    frames = hearing.LoudTap(bus, world).frames(mic_frames(pick_device(settings.mic)))
    ears = MicEars(utterances(frames, LoudnessDetector()), lambda audio: transcribe(audio, settings.whisper_url))
    senses.start(senses.ears, hearing.EchoGuard(ears, world, settings.barge_in), bus, name="ears")

    read = direction.open_array(settings.mic_array_usb)
    if read is None:
        print("(No mic array set or found, so no sound direction.)", file=out)
    else:
        sense = direction.DirectionSense(read, bus, settings.doa_offset, settings.doa_reversed)
        senses.start(sense.run, stop, name="direction")
    return KokoroMouth(settings.tts_url, settings.voice, pick_device(settings.speaker))


def wire(graph_factory, body: Body | None, bus: EventBus, world: World, out: TextIO,
         mouth: hearing.Speaker | None = None) -> Mind:
    """Connect the mind to the world, the bus and (optionally) the body and a mouth."""
    arbiter = Arbiter(body, world, bus) if body is not None else None

    def show(text: str) -> None:
        print(f"Nova: {text}", file=out, flush=True)

    say = hearing.WorldMouth(mouth, world, show) if mouth is not None else show
    graph = graph_factory(lambda: context_for(world, arbiter is not None))
    return Mind(graph=graph, bus=bus, world=world, say=say, arbiter=arbiter)


def run(input_fn=input, out: TextIO = sys.stdout, settings: Settings | None = None, graph_factory=None) -> None:
    settings = settings or load_settings()
    bus, world = EventBus(), World()
    print("Nova is awake. Type to talk; /stop, /hush, /unhush, /quit.", file=out)
    stop = threading.Event()
    body = make_body(settings, bus, out, stop)
    mouth = None
    if settings.listen:
        mouth = start_hearing(settings, bus, world, stop, out)
    factory = graph_factory or (lambda context: build_graph(context=context))
    mind = wire(factory, body, bus, world, out, mouth)
    if mind.arbiter is not None:
        senses.start(mind.arbiter.run, stop, name="arbiter")
    curiosity = senses.Curiosity(bus, world)
    senses.start(curiosity.run, stop, name="curiosity")
    senses.start(senses.keyboard, input_fn, bus, world, name="keyboard")
    try:
        mind.run()
    finally:
        stop.set()
        if body is not None:
            body.stop()
    print("Bye for now.", file=out)


def main() -> None:
    run()
