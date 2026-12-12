"""Builds Nova's LangGraph: START -> remember -> recall -> chat -> END."""

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from nova.facts import FactStore
from nova.llm import make_llm
from nova.nodes.chat import make_chat_node
from nova.nodes.recall import make_recall_node
from nova.nodes.remember import make_remember_node
from nova.persona import load_persona
from nova.settings import load_settings
from nova.state import NovaState


def build_graph(
    llm: BaseChatModel | None = None,
    persona: str | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    facts: FactStore | None = None,
) -> CompiledStateGraph:
    """Compile the graph. Every argument has a real default; tests pass fakes.

    History is kept per `thread_id` by the checkpointer (in RAM by default),
    so callers send only the new message each turn.
    """
    llm = llm if llm is not None else make_llm(load_settings())
    persona = persona if persona is not None else load_persona().prompt
    facts = facts if facts is not None else FactStore(load_settings().db_path)

    builder = StateGraph(NovaState)
    builder.add_node("remember", make_remember_node(facts))
    builder.add_node("recall", make_recall_node(facts))
    builder.add_node("chat", make_chat_node(llm, persona))
    builder.add_edge(START, "remember")
    builder.add_edge("remember", "recall")
    builder.add_edge("recall", "chat")
    builder.add_edge("chat", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())
