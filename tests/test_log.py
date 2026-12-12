from langchain_core.messages import AIMessage, HumanMessage

from nova.chat_log import ChatLog
from nova.nodes.log import make_log_node


def test_log_writes_the_message_and_the_reply():
    log = ChatLog()
    history = [HumanMessage("earlier"), AIMessage("sure"), HumanMessage("hello"), AIMessage("Hi.")]

    assert make_log_node(log)({"messages": history}) == {}

    assert log.recent() == [HumanMessage("hello"), AIMessage("Hi.")]
