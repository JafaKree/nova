"""Text chat with Nova in the terminal. Run with `uv run nova`.

Each run starts a new thread that picks up the last few messages from the
past 12 hours, so a restart does not lose the conversation. Replies stream in
word by word as the model produces them. Type /quit, or press Ctrl+C or
Ctrl+D, to leave.
"""

import sys
import uuid
from collections.abc import Callable, Iterator
from typing import TextIO

from langgraph.graph.state import CompiledStateGraph

from nova.graph import start_session
from nova.llm import OFFLINE
from nova.replies import stream_reply
from nova.settings import load_settings

QUIT_WORDS = {"/quit", "/exit"}


def user_messages(input_fn: Callable[[str], str], out: TextIO) -> Iterator[str]:
    """Yield each non-empty line the user types, stopping at /quit, Ctrl+C or Ctrl+D."""

    def read_one() -> str | None:
        try:
            text = input_fn("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print(file=out)
            return None
        return None if text.lower() in QUIT_WORDS else text

    # iter(fn, None) calls read_one until it returns None; filter drops blank lines.
    return filter(None, iter(read_one, None))


def run(
    graph: CompiledStateGraph,
    input_fn: Callable[[str], str] = input,
    out: TextIO = sys.stdout,
    thread_id: str | None = None,
) -> None:
    """The chat loop. input_fn and out are swappable so tests can drive it."""
    thread_id = thread_id or str(uuid.uuid4())
    print("Nova is here. Type /quit to leave.", file=out)
    for text in user_messages(input_fn, out):
        print("Nova: ", end="", file=out, flush=True)
        try:
            for piece in stream_reply(graph, text, thread_id):
                print(piece, end="", file=out, flush=True)
        except KeyboardInterrupt:
            print(" [stopped]", end="", file=out)
        except OFFLINE:
            url = load_settings().ollama_url
            print(f"\n(Can't reach Ollama at {url}. Is it running?)", end="", file=out)
        print(file=out)
    print("Bye for now.", file=out)


def main() -> None:
    graph, thread_id = start_session()
    run(graph, thread_id=thread_id)
