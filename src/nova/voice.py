"""Spoken chat with Nova: Ears turn sound into text, Mouth turns text into sound.

The graph is the same one the text chat uses. Ears and Mouth are swappable,
so a desk microphone and the robot's mic array plug in the same way.
"""

import sys
import uuid
from typing import TextIO

from langgraph.graph.state import CompiledStateGraph

from nova.llm import OFFLINE
from nova.parts import Ears, Mouth
from nova.prompts import NO_OLLAMA
from nova.replies import stream_reply
from nova.sentences import sentences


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
        except OFFLINE:
            print(f"Nova: {NO_OLLAMA}", file=out)
            mouth.speak(NO_OLLAMA)
