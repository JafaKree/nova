from langchain_core.messages import AIMessage, HumanMessage

from nova.facts import FactStore
from nova.nodes.recall import MEMORY_HEADER, format_memory, make_recall_node


def test_recall_finds_facts_about_what_was_just_said():
    facts = FactStore()
    facts.add("Alex's mug", "is the blue one")
    facts.add("Jordan", "likes tea")
    recall = make_recall_node(facts)

    update = recall({"messages": [HumanMessage("Which mug is Alex's?")]})

    assert update["memory"] == f"{MEMORY_HEADER}\n- Alex's mug is the blue one"


def test_recall_uses_the_latest_user_message():
    facts = FactStore()
    facts.add("Jordan", "likes tea")
    recall = make_recall_node(facts)
    history = [HumanMessage("Does Jordan like tea?"), AIMessage("Yes."), HumanMessage("Thanks")]

    assert recall({"messages": history}) == {"memory": ""}


def test_recall_returns_nothing_when_nothing_matches():
    facts = FactStore()
    facts.add("Jordan", "likes tea")

    assert make_recall_node(facts)({"messages": [HumanMessage("what time is it?")]}) == {
        "memory": ""
    }


def test_recall_caps_how_many_facts_it_adds():
    facts = FactStore()
    for n in range(6):
        facts.add(f"Box {n}", "is in the garage")

    memory = make_recall_node(facts, limit=3)({"messages": [HumanMessage("the garage")]})

    assert memory["memory"].count("\n- ") == 3


def test_format_memory_is_empty_without_facts():
    assert format_memory([]) == ""


def test_recall_counts_the_facts_it_used():
    facts = FactStore()
    facts.add("Jordan", "likes tea")
    facts.add("Acme", "delivers on Fridays")

    make_recall_node(facts)({"messages": [HumanMessage("Does Jordan like tea?")]})

    assert {f.subject: f.uses for f in facts.all()} == {"Jordan": 1, "Acme": 0}
