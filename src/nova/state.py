"""The graph's state: the conversation so far, plus this turn's notes.

MessagesState gives a `messages` list whose reducer appends new messages
instead of replacing the list. The persona is NOT stored here; the chat node
adds it on every call. `memory` (facts recalled) and `memory_action` (what
was just saved or forgotten) are replaced every turn and never join
`messages`, so remembered facts are not repeated back into the history.
`stimulus` is set for runs started by something other than speech (a person
arriving, a quiet spell) and is replaced on every run.
"""

from langgraph.graph import MessagesState


class NovaState(MessagesState):
    memory: str
    memory_action: str
    stimulus: str | None
