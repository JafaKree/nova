"""Long-term facts Nova has been told, kept in a local SQLite file.

Each fact is a subject ("Alex's mug") and a detail ("is the blue one").
Search uses SQLite's built-in full-text index, ranked best match first.
"""

import re
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY,
    subject TEXT NOT NULL,
    detail TEXT NOT NULL,
    saved_at TEXT NOT NULL,
    UNIQUE (subject, detail)
);
CREATE VIRTUAL TABLE IF NOT EXISTS facts_index USING fts5(
    subject, detail, content='facts', content_rowid='id', tokenize='porter unicode61'
);
CREATE TRIGGER IF NOT EXISTS facts_added AFTER INSERT ON facts BEGIN
    INSERT INTO facts_index(rowid, subject, detail) VALUES (new.id, new.subject, new.detail);
END;
CREATE TRIGGER IF NOT EXISTS facts_removed AFTER DELETE ON facts BEGIN
    INSERT INTO facts_index(facts_index, rowid, subject, detail)
    VALUES ('delete', old.id, old.subject, old.detail);
END;
"""

STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do", "does", "for",
    "from", "has", "have", "how", "in", "is", "it", "its", "me", "my", "of", "on",
    "or", "so", "that", "the", "their", "there", "this", "to", "was", "we", "what",
    "when", "where", "which", "who", "why", "will", "with", "you", "your",
})


@dataclass(frozen=True)
class Fact:
    id: int
    subject: str
    detail: str
    saved_at: str


class FactStore:
    def __init__(self, path: str | Path = ":memory:") -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(SCHEMA)

    def add(self, subject: str, detail: str) -> Fact:
        subject, detail = _clean(subject), _clean(detail)
        if not subject or not detail:
            raise ValueError("a fact needs both a subject and a detail")
        with self._db:
            self._db.execute(
                "INSERT OR IGNORE INTO facts (subject, detail, saved_at) VALUES (?, ?, ?)",
                (subject, detail, datetime.now(UTC).isoformat(timespec="seconds")),
            )
        row = self._db.execute(
            "SELECT id, subject, detail, saved_at FROM facts WHERE subject = ? AND detail = ?",
            (subject, detail),
        ).fetchone()
        return Fact(*row)

    def search(self, text: str, limit: int = 5) -> list[Fact]:
        query = _match_query(text)
        if not query:
            return []
        rows = self._db.execute(
            "SELECT f.id, f.subject, f.detail, f.saved_at FROM facts_index "
            "JOIN facts f ON f.id = facts_index.rowid "
            "WHERE facts_index MATCH ? ORDER BY bm25(facts_index) LIMIT ?",
            (query, limit),
        ).fetchall()
        return [Fact(*row) for row in rows]

    def forget(self, fact_id: int) -> bool:
        with self._db:
            cursor = self._db.execute("DELETE FROM facts WHERE id = ?", (fact_id,))
        return cursor.rowcount > 0

    def all(self) -> list[Fact]:
        rows = self._db.execute("SELECT id, subject, detail, saved_at FROM facts ORDER BY id")
        return [Fact(*row) for row in rows]

    def close(self) -> None:
        self._db.close()


def _clean(text: str) -> str:
    return " ".join(text.split())


def _match_query(text: str) -> str:
    words = set(re.findall(r"\w\w+", text.lower())) - STOPWORDS
    return " OR ".join(f'"{w}"' for w in sorted(words))
