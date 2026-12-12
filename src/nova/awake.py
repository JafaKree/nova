"""`uv run nova-awake`: senses, world, gate, mind and (with NOVA_BODY) a body running together."""

import sys
import threading
from typing import TextIO

from nova import devices, hearing, prompts, senses
from nova.arbiter import Arbiter
from nova.behaviors import BEHAVIORS
from nova.body import Body
from nova.events import EventBus
from nova.graph import build_graph
from nova.mind import Mind
from nova.parts import Mouth
from nova.settings import Settings, load_settings
from nova.speech import WorldMouth
from nova.world import World


def wire(graph_factory, body: Body | None, bus: EventBus, world: World, out: TextIO,
         mouth: Mouth | None = None) -> Mind:
    """Connect the mind to the world, the bus and (optionally) the body and a mouth."""
    arbiter = Arbiter(body, world, bus) if body is not None else None

    def show(text: str) -> None:
        print(f"Nova: {text}", file=out, flush=True)

    def context() -> str:
        return prompts.context_for(world.summary(), list(BEHAVIORS) if arbiter else None)

    say = WorldMouth(mouth, world, show) if mouth is not None else show
    return Mind(graph=graph_factory(context), bus=bus, world=world, say=say, arbiter=arbiter)


def run(input_fn=input, out: TextIO = sys.stdout, settings: Settings | None = None,
        graph_factory=None, parts=devices) -> None:
    settings = settings or load_settings()
    bus, world = EventBus(), World()
    print("Nova is awake. Type to talk; /stop, /hush, /unhush, /quit.", file=out)
    stop = threading.Event()
    body = parts.make_body(settings, bus, out, stop)
    mouth = None
    if settings.listen:
        ears = hearing.EchoGuard(parts.make_ears(settings, bus, world), world, settings.barge_in)
        senses.start(senses.ears, ears, bus, name="ears")
        parts.start_direction(settings, bus, stop, out)
        mouth = parts.make_mouth(settings)
    mind = wire(graph_factory or (lambda context: build_graph(context=context)), body, bus, world, out, mouth)
    if mind.arbiter is not None:
        senses.start(mind.arbiter.run, stop, name="arbiter")
    senses.start(senses.Curiosity(bus, world).run, stop, name="curiosity")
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
