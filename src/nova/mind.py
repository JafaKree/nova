"""The mind: events in, graph runs when the gate says so, speech and [do: ...] actions out.

A stop halts the body the moment it reaches the bus; new speech cuts a reply off after the current sentence.
"""

import re
import uuid
from collections.abc import Callable
from typing import Protocol

from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from nova import events, prompts
from nova.events import Event, EventBus, is_stop
from nova.gate import Attention, Gate
from nova.llm import OFFLINE
from nova.replies import stream_run
from nova.sentences import sentences
from nova.world import World

DIRECTIVE = re.compile(r"\[do:\s*([a-z_]+)\s*([^\]]*)\]", re.IGNORECASE)


class Actions(Protocol):
    def set_behavior(self, name: str, goal: str = "") -> bool: ...

    def halt(self) -> None: ...


class Mind:
    def __init__(
        self,
        graph: CompiledStateGraph,
        bus: EventBus,
        world: World,
        say: Callable[[str], None],
        arbiter: Actions | None = None,
        gate: Gate | None = None,
        thread_id: str | None = None,
    ) -> None:
        self.graph = graph
        self.bus = bus
        self.world = world
        self.say = say
        self.arbiter = arbiter
        self.gate = gate or Gate()
        self.thread_id = thread_id or str(uuid.uuid4())
        if arbiter is not None:
            bus.watch(self._halt_on_stop)

    def _halt_on_stop(self, event: Event) -> None:
        if is_stop(event):
            self.arbiter.halt()

    def run(self) -> None:
        while True:
            event = self.bus.get(timeout=0.5)
            if event is None:
                continue
            if event.kind == events.QUIT:
                return
            self.handle(event)

    def handle(self, event: Event) -> None:
        self.world.apply(event)
        attention = self.gate.check(event)
        if attention is not None:
            self.think(event, attention)

    def think(self, event: Event, attention: Attention) -> None:
        if attention.stimulus is None:
            run_input = {"messages": [HumanMessage(event.data["text"])], "stimulus": None}
        else:
            run_input = {"messages": [], "stimulus": attention.stimulus}
        try:
            for sentence in sentences(stream_run(self.graph, run_input, self.thread_id)):
                self._act_on(sentence)
                if self.bus.urgent.is_set():
                    break
        except OFFLINE:
            self.say(prompts.NO_OLLAMA)

    def _act_on(self, sentence: str) -> None:
        for name, goal in DIRECTIVE.findall(sentence):
            if self.arbiter is None:
                continue
            if name.lower() == "stop":
                self.arbiter.halt()
            else:
                self.arbiter.set_behavior(name.lower(), goal.strip())
        spoken = DIRECTIVE.sub("", sentence).replace(prompts.QUIET, "").strip()
        if spoken:
            self.say(spoken)
            self.world.set(last_spoke_at=self.world.snapshot().now)

