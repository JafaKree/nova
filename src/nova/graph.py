"""Builds Nova's LangGraph: START -> remember -> recall -> chat -> log -> learn -> END.

A run started by a stimulus instead of speech goes START -> recall -> chat ->
END: there is nothing new from the user to remember, log or learn from.
"""

import uuid
from collections.abc import Callable

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from nova.chat_log import ChatLog, resume
from nova.facts import FactStore
from nova.llm import make_llm
from nova.nodes.chat import make_chat_node
from nova.nodes.learn import make_learn_node
from nova.nodes.log import make_log_node
from nova.nodes.recall import make_recall_node
from nova.nodes.remember import make_remember_node
from nova.persona import load_persona
from nova.settings import load_settings
from nova.state import NovaState


def build_graph(
    llm: BaseChatModel | None = None,
    persona: str | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    context: Callable[[], str] | None = None,
    facts: FactStore | None = None,
    chat_log: ChatLog | None = None,
    learner: BaseChatModel | None = None,
) -> CompiledStateGraph:
    """Compile the graph. Every argument has a real default; tests pass fakes.

    History is kept per `thread_id` by the checkpointer (in RAM by default),
    so callers send only the new message each turn. Learning facts on its own
    uses `learner`; it defaults to the real model only when `llm` does too,
    so a test that passes a fake chat model gets no extra model calls.
    """
    if llm is None:
        llm = make_llm(load_settings())
        learner = learner if learner is not None else llm
    persona = persona if persona is not None else load_persona().prompt
    facts = facts if facts is not None else FactStore(load_settings().db_path)
    chat_log = chat_log if chat_log is not None else ChatLog(load_settings().db_path)

    builder = StateGraph(NovaState)
    builder.add_node("remember", make_remember_node(facts))
    builder.add_node("recall", make_recall_node(facts))
    builder.add_node("chat", make_chat_node(llm, persona, context))
    builder.add_conditional_edges(START, _first_step, ["remember", "recall"])
    builder.add_edge("remember", "recall")
    builder.add_edge("recall", "chat")
    builder.add_node("log", make_log_node(chat_log))
    builder.add_conditional_edges("chat", _after_chat, ["log", END])
    if learner is not None:
        builder.add_node("learn", make_learn_node(learner, facts))
        builder.add_edge("log", "learn")
        builder.add_edge("learn", END)
    else:
        builder.add_edge("log", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())


def _first_step(state: NovaState) -> str:
    return "recall" if state.get("stimulus") else "remember"


def _after_chat(state: NovaState) -> str:
    return END if state.get("stimulus") else "log"


def start_session() -> tuple[CompiledStateGraph, str]:
    """Build the real graph, let stale learned facts expire, and start a thread
    that picks up the last few recent messages."""
    db_path = load_settings().db_path
    facts = FactStore(db_path)
    facts.expire()
    chat_log = ChatLog(db_path)
    graph = build_graph(facts=facts, chat_log=chat_log)
    thread_id = str(uuid.uuid4())
    resume(graph, chat_log, thread_id)
    return graph, thread_id
