"""The chat node: sends the persona plus the conversation to the model."""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage

from nova import prompts
from nova.state import NovaState


def make_chat_node(
    llm: BaseChatModel,
    persona: str,
    context: Callable[[], str] | None = None,
) -> Callable[[NovaState], dict]:
    """Return a node that replies to the conversation in Nova's voice.

    The persona is prepended as a system message on every call and is never
    written to state, so the saved history stays pure conversation. `context`
    supplies extra system text each call, such as the world summary.
    A reply of exactly [quiet] to a stimulus is not saved.
    """
    system = SystemMessage(content=persona)

    def chat(state: NovaState) -> dict:
        prompt = [system]
        extra = context() if context else ""
        if extra:
            prompt.append(SystemMessage(content=extra))
        prompt.extend(state["messages"])
        stimulus = state.get("stimulus")
        if stimulus:
            prompt.append(SystemMessage(content=prompts.STIMULUS.format(stimulus=stimulus)))
        reply = llm.invoke(prompt)
        if stimulus and str(reply.content).strip() == prompts.QUIET:
            return {"messages": []}
        return {"messages": [reply]}

    return chat
