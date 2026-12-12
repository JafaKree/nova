from conftest import RecordingChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from nova.nodes.chat import make_chat_node, recent_history


def test_chat_returns_only_the_new_reply(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.")

    update = chat({"messages": [HumanMessage("hello")]})

    assert len(update["messages"]) == 1
    assert isinstance(update["messages"][0], AIMessage)
    assert update["messages"][0].content == "Hi Alex!"


def test_chat_prepends_persona_then_history(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.")
    history = [HumanMessage("hello"), AIMessage("hi"), HumanMessage("how are you?")]

    chat({"messages": history})

    prompt = fake_llm.calls[0]
    assert prompt[0] == SystemMessage("Be kind.")
    assert prompt[1:] == history


def test_context_is_added_after_the_persona(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.", context=lambda: "Alex is here.")

    chat({"messages": [HumanMessage("hello")]})

    assert fake_llm.calls[0][:2] == [SystemMessage("Be kind."), SystemMessage("Alex is here.")]


def test_empty_context_adds_nothing(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.", context=lambda: "")

    chat({"messages": [HumanMessage("hello")]})


def test_chat_adds_recalled_memory_after_persona(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.")
    history = [HumanMessage("where are the keys?")]

    chat({"messages": history, "memory": "Things you remember.\n- The keys are in the drawer"})

    prompt = fake_llm.calls[0]
    assert prompt[:2] == [
        SystemMessage("Be kind."),
        SystemMessage("Things you remember.\n- The keys are in the drawer"),
    ]
    assert prompt[2:] == history


def test_chat_skips_empty_memory(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.")

    chat({"messages": [HumanMessage("hello")], "memory": ""})

    assert len(fake_llm.calls[0]) == 2


def test_stimulus_is_shown_last_and_a_quiet_answer_is_not_saved():
    llm = RecordingChatModel(replies=["[quiet]"], calls=[])
    chat = make_chat_node(llm, persona="Be kind.")

    update = chat({"messages": [HumanMessage("hello")], "stimulus": "Alex just came into view."})

    assert "Alex just came into view." in llm.calls[0][-1].content
    assert update == {"messages": []}


def test_a_spoken_answer_to_a_stimulus_is_saved(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.")

    update = chat({"messages": [], "stimulus": "Alex just came into view."})

    assert update["messages"][0].content == "Hi Alex!"


def test_chat_puts_memory_action_before_recalled_facts(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.")

    chat({"messages": [HumanMessage("hi")], "memory_action": "Saved.", "memory": "Facts."})

    assert [m.content for m in fake_llm.calls[0][:3]] == ["Be kind.", "Saved.", "Facts."]


def test_long_chats_are_trimmed_to_recent_history(fake_llm):
    chat = make_chat_node(fake_llm, persona="Be kind.")
    history = [m for n in range(30) for m in (HumanMessage(f"q{n}"), AIMessage(f"a{n}"))]

    chat({"messages": [*history, HumanMessage("last")]})

    sent = fake_llm.calls[0][1:]
    assert len(sent) <= 20
    assert sent[0].type == "human"
    assert sent[-1] == HumanMessage("last")


def test_recent_history_never_starts_with_a_reply():
    history = [HumanMessage("q"), AIMessage("a"), HumanMessage("q2"), AIMessage("a2")]

    assert recent_history(history, limit=3) == history[2:]
