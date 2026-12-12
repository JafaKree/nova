from datetime import UTC, datetime, timedelta

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from nova.chat_log import ChatLog, resume
from nova.facts import FactStore
from nova.graph import build_graph


def test_recent_returns_messages_in_order():
    log = ChatLog()
    log.add(HumanMessage("hello"))
    log.add(AIMessage("Hi Alex."))

    assert log.recent() == [HumanMessage("hello"), AIMessage("Hi Alex.")]


def test_recent_keeps_only_the_last_few_and_starts_with_the_user():
    log = ChatLog()
    for n in range(4):
        log.add(HumanMessage(f"q{n}"))
        log.add(AIMessage(f"a{n}"))

    assert [m.text for m in log.recent(limit=3)] == ["q3", "a3"]


def test_recent_skips_old_messages():
    log = ChatLog()
    long_ago = datetime.now(UTC) - timedelta(days=2)
    log.add(HumanMessage("old news"), at=long_ago)
    log.add(AIMessage("indeed"), at=long_ago)
    log.add(HumanMessage("today"))

    assert log.recent(within=timedelta(hours=12)) == [HumanMessage("today")]


def test_only_user_and_nova_messages_are_logged():
    log = ChatLog()
    log.add(SystemMessage("Be kind."))
    log.add(AIMessage(""))

    assert log.recent() == []


def test_log_survives_reopening_the_file(tmp_path):
    first = ChatLog(tmp_path / "nova.db")
    first.add(HumanMessage("hello"))
    first.close()

    assert ChatLog(tmp_path / "nova.db").recent() == [HumanMessage("hello")]


def test_resume_seeds_a_new_thread(fake_llm):
    log = ChatLog()
    log.add(HumanMessage("my name is Alex"))
    log.add(AIMessage("Noted, Alex."))
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=FactStore(), chat_log=log)

    assert resume(graph, log, "t1") == 2
    graph.invoke({"messages": [HumanMessage("what's my name?")]}, {"configurable": {"thread_id": "t1"}})

    assert [m.text for m in fake_llm.calls[0]] == [
        "Be kind.",
        "my name is Alex",
        "Noted, Alex.",
        "what's my name?",
    ]


def test_resume_with_empty_log_does_nothing(fake_llm):
    log = ChatLog()
    graph = build_graph(llm=fake_llm, persona="Be kind.", facts=FactStore(), chat_log=log)

    assert resume(graph, log, "t1") == 0
