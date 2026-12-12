from langchain_core.messages import HumanMessage

from nova.facts import FactStore
from nova.nodes.remember import make_remember_node


def said(text: str) -> dict:
    return {"messages": [HumanMessage(text)]}


def test_remember_saves_the_fact():
    facts = FactStore()

    update = make_remember_node(facts)(said("Remember that Alex's mug is the blue one"))

    [fact] = facts.all()
    assert (fact.subject, fact.detail) == ("Alex's mug", "is the blue one")
    assert "saved this to memory: Alex's mug is the blue one" in update["memory_action"]


def test_remember_asks_again_when_too_short():
    facts = FactStore()

    update = make_remember_node(facts)(said("remember Jordan"))

    assert facts.all() == []
    assert "Ask for the full fact" in update["memory_action"]


def test_forget_deletes_the_best_match_only():
    facts = FactStore()
    facts.add("Alex's mug", "is the blue one")
    facts.add("Jordan", "likes tea")

    update = make_remember_node(facts)(said("Forget Alex's mug"))

    assert [f.subject for f in facts.all()] == ["Jordan"]
    assert "deleted this from memory: Alex's mug is the blue one" in update["memory_action"]


def test_forget_says_when_nothing_matched():
    facts = FactStore()
    facts.add("Jordan", "likes tea")

    update = make_remember_node(facts)(said("forget the garage code"))

    assert len(facts.all()) == 1
    assert "nothing in memory matched" in update["memory_action"]


def test_ordinary_talk_changes_nothing():
    facts = FactStore()

    assert make_remember_node(facts)(said("How are you?")) == {"memory_action": ""}
    assert facts.all() == []
