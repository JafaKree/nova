"""The chat node: sends the persona plus the conversation to the model."""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage

from nova import prompts
from nova.state import NovaState

HISTORY_LIMIT = 20


def make_chat_node(
    llm: BaseChatModel,
    persona: str,
    context: Callable[[], str] | None = None,
) -> Callable[[NovaState], dict]:
    """Return a node that replies to the conversation in Nova's voice.

    The persona, `context` (such as the world summary) and this turn's memory
    notes are prepended as system messages on every call and never written to
    `messages`, so the saved history stays pure conversation. A reply of
    exactly [quiet] to a stimulus is not saved.
    """
    system = SystemMessage(content=persona)

    def chat(state: NovaState) -> dict:
        prompt = [system]
        extra = context() if context else ""
        if extra:
            prompt.append(SystemMessage(content=extra))
        prompt += [
            SystemMessage(content=note)
            for note in (state.get("memory_action"), state.get("memory"))
            if note
        ]
        prompt += recent_history(state["messages"])
        stimulus = state.get("stimulus")
        if stimulus:
            prompt.append(SystemMessage(content=prompts.STIMULUS.format(stimulus=stimulus)))
        reply = llm.invoke(prompt)
        if stimulus and str(reply.content).strip() == prompts.QUIET:
            return {"messages": []}
        return {"messages": [reply]}

    return chat


def recent_history(messages: list, limit: int = HISTORY_LIMIT) -> list:
    """The last `limit` messages, starting at a user message, so long chats fit the context."""
    recent = messages[-limit:]
    while len(recent) > 1 and recent[0].type != "human":
        recent = recent[1:]
    return recent
