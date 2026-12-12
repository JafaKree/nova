"""The learn node: after Nova replies, picks lasting facts out of what was said and saves them.

It only saves. Facts come back into a conversation through recall, and only
when they match what is being talked about.
"""

from collections.abc import Callable

import httpx
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from nova.facts import FactStore
from nova.nodes.recall import last_user_text
from nova.state import NovaState

MAX_FACTS = 3
MIN_WORDS = 4
EXTRACT = SystemMessage(
    "Read the user's message and list lasting facts worth remembering: about the user, "
    "people, pets, rooms, where things are kept, preferences, routines and dates. "
    "Write one per line as: subject | detail. The detail must read on from the subject, "
    "for example: Alex's mug | is the blue one. Write 'the user' for I, me or my. "
    "Skip questions, requests, small talk and anything only true right now. "
    "If there is nothing worth remembering, reply NONE."
)


def make_learn_node(llm: BaseChatModel, facts: FactStore) -> Callable[[NovaState], dict]:
    def learn(state: NovaState) -> dict:
        said = last_user_text(state["messages"])
        if state.get("memory_action") or len(said.split()) < MIN_WORDS:
            return {}
        try:
            reply = llm.invoke([EXTRACT, HumanMessage(said)])
        except (ConnectionError, httpx.ConnectError):
            return {}
        for subject, detail in parse_facts(reply.text)[:MAX_FACTS]:
            facts.add(subject, detail, source="learned")
        return {}

    return learn


def parse_facts(text: str) -> list[tuple[str, str]]:
    found = []
    for line in text.splitlines():
        subject, bar, detail = line.strip(" -*•\t").partition("|")
        subject, detail = subject.strip(), detail.strip().rstrip(".")
        if bar and subject and detail:
            found.append((subject, detail))
    return found
