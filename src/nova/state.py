"""The graph's state: the conversation so far, plus this turn's memory notes.

MessagesState gives a `messages` list whose reducer appends new messages
instead of replacing the list. The persona is NOT stored here; the chat node
adds it on every call. `memory` is replaced every turn and never joins
`messages`, so remembered facts are not repeated back into the history.
"""

from langgraph.graph import MessagesState


class NovaState(MessagesState):
    memory: str
