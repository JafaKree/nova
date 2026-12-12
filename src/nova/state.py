"""The graph's state: the conversation so far, plus this run's stimulus.

MessagesState gives a `messages` list whose reducer appends new messages
instead of replacing the list. The persona is NOT stored here; the chat node
adds it on every call. `stimulus` is set for runs started by something other
than speech (a person arriving, a quiet spell) and is replaced on every run.
"""

from langgraph.graph import MessagesState


class NovaState(MessagesState):
    stimulus: str | None
