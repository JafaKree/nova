"""The log node: writes this turn's message and reply to the chat log."""

from collections.abc import Callable

from langchain_core.messages import HumanMessage

from nova.chat_log import ChatLog
from nova.state import NovaState


def make_log_node(log: ChatLog) -> Callable[[NovaState], dict]:
    def log_turn(state: NovaState) -> dict:
        *earlier, reply = state["messages"]
        said = next((m for m in reversed(earlier) if isinstance(m, HumanMessage)), None)
        if said is not None:
            log.add(said)
        log.add(reply)
        return {}

    return log_turn
