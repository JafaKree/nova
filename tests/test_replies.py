from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage

from nova.graph import build_graph
from nova.replies import stream_reply, stream_run


def test_stream_reply_yields_the_reply_text(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.")

    assert "".join(stream_reply(graph, "hello", "t1")) == "Hi Alex!"


def test_reply_arrives_in_several_pieces():
    llm = GenericFakeChatModel(messages=iter([AIMessage("one two three")]))
    graph = build_graph(llm=llm, persona="Be kind.")

    pieces = list(stream_reply(graph, "count", "t1"))

    assert len(pieces) > 1
    assert "".join(pieces) == "one two three"


def test_stream_run_takes_any_input(fake_llm):
    graph = build_graph(llm=fake_llm, persona="Be kind.")

    assert "".join(stream_run(graph, {"messages": [HumanMessage("hi")], "stimulus": None}, "t1")) == "Hi Alex!"
