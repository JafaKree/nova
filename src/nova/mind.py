"""The mind: takes events off the bus and decides when to think.

Every event updates the world state. A spoken "stop" halts the body at once,
before any thinking. Then the gate decides whether the event is worth a
graph run. Speech goes in as the user's message; anything else goes in as a
stimulus, and Nova may answer [quiet]. Replies are spoken sentence by
sentence, and [do: ...] lines are taken out and handed to the arbiter. If
someone speaks while Nova is talking, she stops after the current sentence.
"""

import re
import uuid
from collections.abc import Callable, Iterable, Iterator

import httpx
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from nova import events, prompts
from nova.behaviors import BEHAVIORS
from nova.events import Event, EventBus
from nova.gate import Attention, Gate
from nova.world import World

SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")
DIRECTIVE = re.compile(r"\[do:\s*([a-z_]+)\s*([^\]]*)\]", re.IGNORECASE)
STOP_WORDS = {"stop", "halt", "freeze", "stop nova", "nova stop"}
NO_OLLAMA = "I can't reach my language model right now."


class Mind:
    def __init__(
        self,
        graph: CompiledStateGraph,
        bus: EventBus,
        world: World,
        say: Callable[[str], None],
        arbiter=None,
        gate: Gate | None = None,
        thread_id: str | None = None,
    ) -> None:
        self.graph = graph
        self.bus = bus
        self.world = world
        self.say = say
        self.arbiter = arbiter
        self.gate = gate or Gate()
        self.config = {"configurable": {"thread_id": thread_id or str(uuid.uuid4())}}

    def context(self) -> str:
        parts = []
        summary = self.world.summary()
        if summary:
            parts.append(prompts.WORLD.format(summary=summary))
        if self.arbiter is not None:
            parts.append(prompts.ACTIONS.format(behaviors=", ".join(sorted(BEHAVIORS))))
        return "\n".join(parts)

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
        if self.arbiter is not None and is_stop(event):
            self.arbiter.halt()
        attention = self.gate.check(event)
        if attention is not None:
            self.think(event, attention)

    def think(self, event: Event, attention: Attention) -> None:
        if attention.stimulus is None:
            run_input = {"messages": [HumanMessage(event.data["text"])], "stimulus": None}
        else:
            run_input = {"messages": [], "stimulus": attention.stimulus}
        try:
            for sentence in sentences(self._stream(run_input)):
                self._act_on(sentence)
                if self.bus.urgent.is_set():
                    break
        except (ConnectionError, httpx.ConnectError):
            self.say(NO_OLLAMA)

    def _stream(self, run_input: dict) -> Iterator[str]:
        for chunk, meta in self.graph.stream(run_input, self.config, stream_mode="messages"):
            if meta.get("langgraph_node") == "chat" and chunk.content:
                yield chunk.content

    def _act_on(self, sentence: str) -> None:
        for name, goal in DIRECTIVE.findall(sentence):
            if self.arbiter is not None:
                self.arbiter.set_behavior(name.lower(), goal.strip())
        spoken = DIRECTIVE.sub("", sentence).replace(prompts.QUIET, "").strip()
        if spoken:
            self.say(spoken)
            self.world.set(last_spoke_at=self.world.snapshot().now)


def is_stop(event: Event) -> bool:
    if event.kind == events.STOP:
        return True
    if event.kind != events.SPEECH:
        return False
    words = re.sub(r"[^a-z ]", "", event.data.get("text", "").lower()).strip()
    return words in STOP_WORDS


def sentences(pieces: Iterable[str]) -> Iterator[str]:
    """Regroup streamed text pieces into whole sentences, so speech can start early."""
    buffer = ""
    for piece in pieces:
        buffer += piece
        *done, buffer = SENTENCE_END.split(buffer)
        yield from (s.strip() for s in done if s.strip())
    if buffer.strip():
        yield buffer.strip()
