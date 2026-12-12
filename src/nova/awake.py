"""Nova awake: senses, world state, gate, mind and body running together.

Run with `uv run nova-awake`. Type to talk; she may also speak up on her own
when it has been quiet a while. NOVA_BODY picks the body: none (talk only),
fake (prints what the body would do) or chassis (the real one, over serial).
"""

import sys
import threading
from typing import TextIO

from nova import senses
from nova.arbiter import Arbiter
from nova.body import Body
from nova.events import EventBus
from nova.graph import build_graph
from nova.mind import Mind
from nova.settings import Settings, load_settings
from nova.world import World


class PrintBody:
    """Prints each move instead of making it. For trying behaviors on the PC."""

    def __init__(self, out: TextIO) -> None:
        self.out = out

    def drive(self, linear: float, angular: float) -> None:
        print(f"  (drive {linear:+.2f} m/s, turn {angular:+.2f} rad/s)", file=self.out, flush=True)

    def look(self, pan: float, tilt: float) -> None:
        print(f"  (look pan {pan:+.0f}°, tilt {tilt:+.0f}°)", file=self.out, flush=True)

    def stop(self) -> None:
        print("  (stop)", file=self.out, flush=True)


def make_body(settings: Settings, bus: EventBus, out: TextIO) -> Body | None:
    if settings.body == "fake":
        return PrintBody(out)
    if settings.body == "chassis":
        from nova.chassis import ChassisBody, SerialLink

        body = ChassisBody(SerialLink(settings.serial_port), bus)
        stop = threading.Event()
        senses.start(body.listen, stop, name="chassis")
        return body
    return None


def wire(graph_factory, body: Body | None, bus: EventBus, world: World, out: TextIO) -> Mind:
    """Connect the mind to the world, the bus and (optionally) the body."""
    arbiter = Arbiter(body, world, bus) if body is not None else None

    def say(text: str) -> None:
        print(f"Nova: {text}", file=out, flush=True)

    mind = Mind(graph=None, bus=bus, world=world, say=say, arbiter=arbiter)
    mind.graph = graph_factory(mind.context)
    return mind


def run(input_fn=input, out: TextIO = sys.stdout, settings: Settings | None = None, graph_factory=None) -> None:
    settings = settings or load_settings()
    bus, world = EventBus(), World()
    body = make_body(settings, bus, out)
    mind = wire(graph_factory or (lambda context: build_graph(context=context)), body, bus, world, out)

    print("Nova is awake. Type to talk; /stop, /hush, /unhush, /quit.", file=out)
    stop = threading.Event()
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
