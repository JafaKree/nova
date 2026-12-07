"""Spoken chat with Nova: Ears turn sound into text, Mouth turns text into sound.

The graph is the same one the text chat uses. Ears and Mouth are swappable,
so a desk microphone and the robot's mic array plug in the same way.
"""

import re
import sys
import uuid
from collections.abc import Iterable, Iterator
from typing import Protocol, TextIO

import httpx
from langgraph.graph.state import CompiledStateGraph

from nova.cli import stream_reply

SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")
NO_OLLAMA = "I can't reach my language model right now."


class Ears(Protocol):
    def listen(self) -> str | None:
        """Block until someone has said something; return it as text, or None to stop."""


class Mouth(Protocol):
    def speak(self, text: str) -> None:
        """Say the text out loud and return when finished."""


def sentences(pieces: Iterable[str]) -> Iterator[str]:
    """Regroup streamed text pieces into whole sentences, so speech can start early."""
    buffer = ""
    for piece in pieces:
        buffer += piece
        *done, buffer = SENTENCE_END.split(buffer)
        yield from (s.strip() for s in done if s.strip())
    if buffer.strip():
        yield buffer.strip()


def run_voice(
    graph: CompiledStateGraph,
    ears: Ears,
    mouth: Mouth,
    out: TextIO = sys.stdout,
    thread_id: str | None = None,
) -> None:
    """The spoken chat loop. Everything heard and said is also printed to `out`."""
    thread_id = thread_id or str(uuid.uuid4())
    for heard in iter(ears.listen, None):
        heard = heard.strip()
        if not heard:
            continue
        print(f"You: {heard}", file=out)
        try:
            for sentence in sentences(stream_reply(graph, heard, thread_id)):
                print(f"Nova: {sentence}", file=out, flush=True)
                mouth.speak(sentence)
        except (ConnectionError, httpx.ConnectError):
            print(f"Nova: {NO_OLLAMA}", file=out)
            mouth.speak(NO_OLLAMA)
