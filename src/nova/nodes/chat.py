"""The chat node: sends the persona plus the conversation to the model."""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage

from nova.state import NovaState

HISTORY_LIMIT = 20


def make_chat_node(llm: BaseChatModel, persona: str) -> Callable[[NovaState], dict]:
    """Return a node that replies to the conversation in Nova's voice.

    The persona, and this turn's memory notes, are prepended as system
    messages on every call and never written to `messages`, so the saved
    history stays pure conversation.
    """
    system = SystemMessage(content=persona)

    def chat(state: NovaState) -> dict:
        notes = [
            SystemMessage(content=note)
            for note in (state.get("memory_action"), state.get("memory"))
            if note
        ]
        reply = llm.invoke([system, *notes, *recent_history(state["messages"])])
        return {"messages": [reply]}

    return chat


def recent_history(messages: list, limit: int = HISTORY_LIMIT) -> list:
    """The last `limit` messages, starting at a user message, so long chats fit the context."""
    recent = messages[-limit:]
    while len(recent) > 1 and recent[0].type != "human":
        recent = recent[1:]
    return recent
