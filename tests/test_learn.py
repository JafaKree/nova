from langchain_core.messages import AIMessage, HumanMessage

from nova.facts import FactStore
from nova.graph import build_graph
from nova.nodes.learn import EXTRACT, make_learn_node, parse_facts


def turn(text: str, **extra) -> dict:
    return {"messages": [HumanMessage(text), AIMessage("Noted.")], **extra}


def test_learn_saves_facts_the_model_picks_out(scripted_llm):
    facts = FactStore()
    model = scripted_llm("Alex's mug | is the blue one\nJordan | is the user's sister")

    make_learn_node(model, facts)(turn("My sister Jordan always uses the blue mug, it's Alex's"))

    assert {f.source for f in facts.all()} == {"learned"}
    assert [(f.subject, f.detail) for f in facts.all()] == [
        ("Alex's mug", "is the blue one"),
        ("Jordan", "is the user's sister"),
    ]
    assert model.calls[0][0] == EXTRACT
    assert model.calls[0][1].text.startswith("My sister Jordan")


def test_learn_saves_nothing_when_the_model_says_none(scripted_llm):
    facts = FactStore()

    make_learn_node(scripted_llm("NONE"), facts)(turn("how was your day today then?"))

    assert facts.all() == []


def test_learn_skips_short_messages_and_explicit_commands(scripted_llm):
    facts = FactStore()
    model = scripted_llm("Acme | delivers on Fridays")
    learn = make_learn_node(model, facts)

    learn(turn("thanks"))
    learn(turn("remember that Acme delivers on Fridays", memory_action="Saved."))

    assert model.calls == []


def test_learn_caps_facts_per_message(scripted_llm):
    facts = FactStore()
    model = scripted_llm("\n".join(f"Box {n} | is in the garage" for n in range(6)))

    make_learn_node(model, facts)(turn("all the boxes are in the garage now"))

    assert len(facts.all()) == 3


def test_learn_shrugs_off_a_missing_model(scripted_llm, monkeypatch):
    def offline(*args, **kwargs):
        raise ConnectionError

    model = scripted_llm("unused")
    monkeypatch.setattr(type(model), "_generate", offline)
    facts = FactStore()

    assert make_learn_node(model, facts)(turn("Jordan likes tea a lot")) == {}
    assert facts.all() == []


def test_parse_facts_reads_subject_detail_lines():
    text = "- Acme | delivers on Fridays.\nnot a fact\n | no subject\nJordan |\n* The cat | sleeps upstairs"

    assert parse_facts(text) == [("Acme", "delivers on Fridays"), ("The cat", "sleeps upstairs")]


def test_graph_learns_after_replying_and_recalls_later(fake_llm, scripted_llm):
    facts = FactStore()
    model = scripted_llm("Acme | delivers on Fridays")
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=facts, learner=model)
    config = {"configurable": {"thread_id": "t1"}}

    result = graph.invoke({"messages": [HumanMessage("Acme always delivers on Fridays")]}, config)
    graph.invoke({"messages": [HumanMessage("When does Acme come?")]}, config)

    assert [m.type for m in result["messages"]] == ["human", "ai"]
    assert any("- Acme delivers on Fridays" in m.text for m in fake_llm.calls[1] if m.type == "system")


def test_tests_with_a_fake_chat_model_do_not_learn(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=FactStore())

    assert "learn" not in graph.nodes


def test_the_real_build_learns():
    assert "learn" in build_graph(facts=FactStore()).nodes
