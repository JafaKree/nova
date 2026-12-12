"""The recall node: finds a few saved facts related to what was just said."""

from collections.abc import Callable

from langchain_core.messages import HumanMessage

from nova.facts import Fact, FactStore
from nova.state import NovaState

RECALL_LIMIT = 3
MEMORY_HEADER = (
    "Things you remember. Use them only if they help answer what was just said; "
    "otherwise do not mention them."
)


def make_recall_node(facts: FactStore, limit: int = RECALL_LIMIT) -> Callable[[NovaState], dict]:
    def recall(state: NovaState) -> dict:
        found = facts.search(state.get("stimulus") or last_user_text(state["messages"]), limit=limit)
        facts.mark_used(found)
        return {"memory": format_memory(found)}

    return recall


def format_memory(found: list[Fact]) -> str:
    if not found:
        return ""
    lines = [f"- {fact.subject} {fact.detail}" for fact in found]
    return "\n".join([MEMORY_HEADER, *lines])


def last_user_text(messages: list) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return message.text
    return ""
