"""The remember node: saves or forgets a fact when told to, before Nova replies."""

from collections.abc import Callable

from nova.facts import FactStore
from nova.memory_commands import parse_command, split_fact
from nova.nodes.recall import last_user_text
from nova.state import NovaState

CONFIRM = "Confirm it in one short line."


def make_remember_node(facts: FactStore) -> Callable[[NovaState], dict]:
    def remember(state: NovaState) -> dict:
        command = parse_command(last_user_text(state["messages"]))
        if command is None:
            return {"memory_action": ""}
        if command.action == "remember":
            return {"memory_action": _save(facts, command.text)}
        return {"memory_action": _forget(facts, command.text)}

    return remember


def _save(facts: FactStore, text: str) -> str:
    parts = split_fact(text)
    if parts is None:
        return "You were asked to remember something too short to save. Ask for the full fact."
    fact = facts.add(*parts)
    return f"You just saved this to memory: {fact.subject} {fact.detail}. {CONFIRM}"


def _forget(facts: FactStore, text: str) -> str:
    found = facts.search(text, limit=1)
    if not found or not facts.forget(found[0].id):
        return f'You were asked to forget "{text}", but nothing in memory matched. Say so briefly.'
    fact = found[0]
    return f"You just deleted this from memory: {fact.subject} {fact.detail}. {CONFIRM}"
