from conftest import RecordingChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from nova.nodes.chat import make_chat_node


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
