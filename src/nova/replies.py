"""Runs the graph once and yields the chat node's reply as it streams in."""

from collections.abc import Iterator

import httpx
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

# ChatOllama reports "Ollama is not running" as httpx.ConnectError; the
# ollama library itself may raise the built-in ConnectionError.
OFFLINE = (ConnectionError, httpx.ConnectError)


def stream_run(graph: CompiledStateGraph, run_input: dict, thread_id: str) -> Iterator[str]:
    config = {"configurable": {"thread_id": thread_id}}
    for chunk, meta in graph.stream(run_input, config, stream_mode="messages"):
        if meta.get("langgraph_node") == "chat" and chunk.content:
            yield chunk.content


def stream_reply(graph: CompiledStateGraph, text: str, thread_id: str) -> Iterator[str]:
    """Send one user message and yield the reply's text pieces as they arrive."""
    return stream_run(graph, {"messages": [HumanMessage(text)]}, thread_id)
