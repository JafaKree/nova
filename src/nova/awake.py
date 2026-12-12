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
from nova.mind import Mind
from nova.settings import Settings, load_settings
from nova.voice import Mouth
from nova.world import World


def make_body(settings: Settings, bus: EventBus, out: TextIO, stop: threading.Event) -> Body | None:
    if settings.body == "fake":
        return PrintBody(out)
    if settings.body == "chassis":
        from nova.chassis import ChassisBody, SerialLink

        body = ChassisBody(SerialLink(settings.serial_port), bus)
        senses.start(body.listen, stop, name="chassis")
        return body
    return None


def wire(graph_factory, body: Body | None, bus: EventBus, world: World, out: TextIO,
         mouth: Mouth | None = None) -> Mind:
    """Connect the mind to the world, the bus and (optionally) the body and a mouth."""
    arbiter = Arbiter(body, world, bus) if body is not None else None

    def show(text: str) -> None:
        print(f"Nova: {text}", file=out, flush=True)

    say = hearing.WorldMouth(mouth, world, show) if mouth is not None else show
    mind = Mind(graph=None, bus=bus, world=world, say=say, arbiter=arbiter)
    mind.graph = graph_factory(mind.context)
    return mind


def run(input_fn=input, out: TextIO = sys.stdout, settings: Settings | None = None, graph_factory=None) -> None:
    settings = settings or load_settings()
    bus, world = EventBus(), World()
    print("Nova is awake. Type to talk; /stop, /hush, /unhush, /quit.", file=out)
    stop = threading.Event()
    body = make_body(settings, bus, out, stop)
    mouth = None
    if settings.listen:
        mouth = hearing.start(settings, bus, world, stop, lambda line: print(line, file=out))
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
