"""The chat node: sends the persona plus the conversation to the model."""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage

from nova.state import NovaState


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
        reply = llm.invoke([system, *notes, *state["messages"]])
        return {"messages": [reply]}

    return chat
