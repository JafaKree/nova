from datetime import UTC, datetime

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from nova.chat_log import ChatLog
from nova.facts import FactStore
from nova.graph import build_graph, start_session
from nova.persona import PERSONA_PATH, load_persona
from nova.settings import load_settings


def config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def test_persona_file_ships_with_package():
    assert PERSONA_PATH.exists()
    assert "Nova" in load_persona().prompt


def test_one_turn_appends_user_and_reply(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.")

    result = graph.invoke({"messages": [HumanMessage("hello")]}, config("t1"))

    assert [m.type for m in result["messages"]] == ["human", "ai"]
    assert result["messages"][-1].content == "Hi Alex!"


def test_history_is_remembered_within_a_thread(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.")

    graph.invoke({"messages": [HumanMessage("hello")]}, config("t1"))
    result = graph.invoke({"messages": [HumanMessage("again")]}, config("t1"))

    assert [m.content for m in result["messages"]] == ["hello", "Hi Alex!", "again", "Still here."]
    # The second call saw the whole conversation, with the persona first.
    assert [m.content for m in fake_llm.calls[1]] == ["Be kind.", "hello", "Hi Alex!", "again"]


def test_threads_are_separate(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.")

    graph.invoke({"messages": [HumanMessage("hello")]}, config("t1"))
    result = graph.invoke({"messages": [HumanMessage("new chat")]}, config("t2"))

    assert [m.content for m in result["messages"]] == ["new chat", "Still here."]


def test_persona_is_never_saved_in_state(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.")

    result = graph.invoke({"messages": [HumanMessage("hello")]}, config("t1"))

    assert not any(isinstance(m, SystemMessage) for m in result["messages"])


def test_default_build_needs_no_running_ollama():
    # Building with the real ChatOllama must not connect until it is invoked.
    graph = build_graph()

    assert "chat" in graph.nodes


def test_stimulus_run_adds_only_the_reply(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.", context=lambda: "Alex is here.")

    result = graph.invoke({"messages": [], "stimulus": "Alex just came into view."}, config("t1"))

    assert [m.type for m in result["messages"]] == ["ai"]
    assert fake_llm.calls[0][1].content == "Alex is here."


def test_related_facts_reach_the_model_but_not_the_history(fake_llm):
    facts = FactStore()
    facts.add("The spare keys", "are in the kitchen drawer")
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=facts)

    result = graph.invoke({"messages": [HumanMessage("where are the spare keys?")]}, config("t1"))

    assert "- The spare keys are in the kitchen drawer" in fake_llm.calls[0][1].content
    assert [m.type for m in result["messages"]] == ["human", "ai"]


def test_memory_is_cleared_when_the_next_turn_matches_nothing(fake_llm):
    facts = FactStore()
    facts.add("The spare keys", "are in the kitchen drawer")
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=facts)

    graph.invoke({"messages": [HumanMessage("where are the spare keys?")]}, config("t1"))
    graph.invoke({"messages": [HumanMessage("thanks")]}, config("t1"))

    assert not any("spare keys" in m.content for m in fake_llm.calls[1] if m.type == "system")


def test_remember_then_recall_in_a_later_chat(fake_llm):
    facts = FactStore()
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=facts)

    graph.invoke({"messages": [HumanMessage("Remember that Acme delivers on Fridays")]}, config("t1"))
    graph.invoke({"messages": [HumanMessage("When does Acme deliver?")]}, config("t2"))

    first_notes = [m.content for m in fake_llm.calls[0] if m.type == "system"]
    assert any("saved this to memory: Acme delivers on Fridays" in n for n in first_notes)
    later_notes = [m.content for m in fake_llm.calls[1] if m.type == "system"]
    assert any("- Acme delivers on Fridays" in n for n in later_notes)
    assert not any("saved this to memory" in n for n in later_notes)


def test_forgotten_facts_are_not_recalled(fake_llm):
    facts = FactStore()
    facts.add("Acme", "delivers on Fridays")
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=facts)

    graph.invoke({"messages": [HumanMessage("Forget Acme")]}, config("t1"))

    assert facts.all() == []
    assert not any("- Acme" in m.content for m in fake_llm.calls[0] if m.type == "system")


def test_each_turn_is_written_to_the_chat_log(fake_llm):
    log = ChatLog()
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=FactStore(), chat_log=log)

    graph.invoke({"messages": [HumanMessage("hello")]}, config("t1"))

    assert [m.text for m in log.recent()] == ["hello", "Hi Alex!"]


def test_a_new_session_picks_up_where_the_last_left_off():
    earlier = ChatLog(load_settings().db_path)
    earlier.add(HumanMessage("my name is Alex"))
    earlier.add(AIMessage("Noted, Alex."))
    earlier.close()

    graph, thread_id = start_session()

    messages = graph.get_state(config(thread_id)).values["messages"]
    assert [m.text for m in messages] == ["my name is Alex", "Noted, Alex."]


def test_a_new_session_lets_stale_learned_facts_expire():
    facts = FactStore(load_settings().db_path, now=lambda: datetime(2020, 1, 1, tzinfo=UTC))
    facts.add("Acme", "delivers on Fridays", source="learned")
    facts.add("Jordan", "likes tea")
    facts.close()

    start_session()

    assert [f.subject for f in FactStore(load_settings().db_path).all()] == ["Jordan"]


def test_stimulus_run_skips_remember_log_and_learn_but_recalls(scripted_llm):
    facts, log = FactStore(), ChatLog()
    facts.add("Jordan", "likes tea")
    llm, learner = scripted_llm("Hi."), scripted_llm("Jordan | is tall")
    graph = build_graph(llm=llm, persona="Be kind.", facts=facts, chat_log=log, learner=learner)
    graph.invoke({"messages": [HumanMessage("remember that Alex likes coffee")], "stimulus": None}, config("t1"))
    saved, logged, learned = len(facts.all()), len(log.recent()), len(learner.calls)

    graph.invoke({"messages": [], "stimulus": "Jordan just came into view."}, config("t1"))

    assert (len(facts.all()), len(log.recent()), len(learner.calls)) == (saved, logged, learned)
    assert any("likes tea" in m.content for m in llm.calls[-1])
