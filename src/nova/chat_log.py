"""Every message said in chat, kept in the memory file so a restart can pick up the thread."""

import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langgraph.graph.state import CompiledStateGraph

RESUME_MESSAGES = 10
RESUME_WITHIN = timedelta(hours=12)
SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_log (
    id INTEGER PRIMARY KEY,
    role TEXT NOT NULL CHECK (role IN ('human', 'ai')),
    text TEXT NOT NULL,
    said_at TEXT NOT NULL
);
"""
ROLES = {"human": HumanMessage, "ai": AIMessage}


class ChatLog:
    def __init__(self, path: str | Path = ":memory:") -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(SCHEMA)

    def add(self, message: BaseMessage, at: datetime | None = None) -> None:
        if message.type not in ROLES or not message.text:
            return
        said_at = (at or datetime.now(UTC)).isoformat(timespec="seconds")
        with self._db:
            self._db.execute(
                "INSERT INTO chat_log (role, text, said_at) VALUES (?, ?, ?)",
                (message.type, message.text, said_at),
            )

    def recent(
        self, limit: int = RESUME_MESSAGES, within: timedelta = RESUME_WITHIN
    ) -> list[BaseMessage]:
        since = (datetime.now(UTC) - within).isoformat(timespec="seconds")
        rows = self._db.execute(
            "SELECT role, text FROM chat_log WHERE said_at >= ? ORDER BY id DESC LIMIT ?",
            (since, limit),
        ).fetchall()
        messages = [ROLES[role](text) for role, text in reversed(rows)]
        while messages and messages[0].type != "human":
            messages.pop(0)
        return messages

    def close(self) -> None:
        self._db.close()


def resume(graph: CompiledStateGraph, log: ChatLog, thread_id: str) -> int:
    """Start `thread_id` with the last few recent messages; return how many."""
    earlier = log.recent()
    if earlier:
        config = {"configurable": {"thread_id": thread_id}}
        graph.update_state(config, {"messages": earlier}, as_node="chat")
    return len(earlier)
