"""Long-term facts Nova has been told or has learned, kept in a local SQLite file.

Each fact is a subject ("Alex's mug") and a detail ("is the blue one").
Search uses SQLite's built-in full-text index; results are ranked by match,
freshness and use (see triage.py).
"""

import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from nova.triage import EXPIRE_DAYS, replaces, score

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY,
    subject TEXT NOT NULL,
    detail TEXT NOT NULL,
    saved_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'told',
    used_at TEXT,
    uses INTEGER NOT NULL DEFAULT 0,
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
ADDED_COLUMNS = {
    "source": "TEXT NOT NULL DEFAULT 'told'",
    "used_at": "TEXT",
    "uses": "INTEGER NOT NULL DEFAULT 0",
}
COLUMNS = "id, subject, detail, saved_at, source, used_at, uses"
CANDIDATES = 4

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
    source: str = "told"
    used_at: str | None = None
    uses: int = 0

    @property
    def last_touched(self) -> str:
        return max(self.saved_at, self.used_at or "")


class FactStore:
    def __init__(
        self, path: str | Path = ":memory:", now: Callable[[], datetime] | None = None
    ) -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._now = now or (lambda: datetime.now(UTC))
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(SCHEMA)
        have = {row[1] for row in self._db.execute("PRAGMA table_info(facts)")}
        with self._db:
            for name, kind in ADDED_COLUMNS.items():
                if name not in have:
                    self._db.execute(f"ALTER TABLE facts ADD COLUMN {name} {kind}")

    def add(self, subject: str, detail: str, source: str = "told") -> Fact:
        subject, detail = _clean(subject), _clean(detail)
        if not subject or not detail:
            raise ValueError("a fact needs both a subject and a detail")
        with self._db:
            for old in self._about(subject):
                if (source == "told" or old.source == "learned") and replaces(
                    old.subject, old.detail, subject, detail
                ):
                    self._db.execute("DELETE FROM facts WHERE id = ?", (old.id,))
            self._db.execute(
                "INSERT OR IGNORE INTO facts (subject, detail, saved_at, source) "
                "VALUES (?, ?, ?, ?)",
                (subject, detail, self._stamp(), source),
            )
            if source == "told":
                self._db.execute(
                    "UPDATE facts SET source = 'told' WHERE subject = ? AND detail = ?",
                    (subject, detail),
                )
        return self._one("WHERE subject = ? AND detail = ?", (subject, detail))

    def search(self, text: str, limit: int = 5) -> list[Fact]:
        query = _match_query(text)
        if not query:
            return []
        rows = self._db.execute(
            f"SELECT {', '.join('f.' + c for c in COLUMNS.split(', '))}, bm25(facts_index) "
            "FROM facts_index JOIN facts f ON f.id = facts_index.rowid "
            "WHERE facts_index MATCH ? ORDER BY bm25(facts_index) LIMIT ?",
            (query, limit * CANDIDATES),
        ).fetchall()
        now = self._now()
        ranked = sorted(
            rows, key=lambda r: score(-r[-1], Fact(*r[:-1]).last_touched, r[6], now), reverse=True
        )
        return [Fact(*row[:-1]) for row in ranked[:limit]]

    def mark_used(self, facts: list[Fact]) -> None:
        with self._db:
            self._db.executemany(
                "UPDATE facts SET uses = uses + 1, used_at = ? WHERE id = ?",
                [(self._stamp(), fact.id) for fact in facts],
            )

    def expire(self, days: int = EXPIRE_DAYS) -> int:
        """Delete learned facts untouched for `days`. Facts the user told Nova stay."""
        cutoff = (self._now() - timedelta(days=days)).isoformat(timespec="seconds")
        with self._db:
            cursor = self._db.execute(
                "DELETE FROM facts WHERE source = 'learned' "
                "AND max(saved_at, coalesce(used_at, '')) < ?",
                (cutoff,),
            )
        return cursor.rowcount

    def forget(self, fact_id: int) -> bool:
        with self._db:
            cursor = self._db.execute("DELETE FROM facts WHERE id = ?", (fact_id,))
        return cursor.rowcount > 0

    def all(self) -> list[Fact]:
        return [Fact(*row) for row in self._db.execute(f"SELECT {COLUMNS} FROM facts ORDER BY id")]

    def close(self) -> None:
        self._db.close()

    def _about(self, subject: str) -> list[Fact]:
        rows = self._db.execute(
            f"SELECT {COLUMNS} FROM facts WHERE subject = ? COLLATE NOCASE", (subject,)
        )
        return [Fact(*row) for row in rows]

    def _one(self, where: str, args: tuple) -> Fact:
        return Fact(*self._db.execute(f"SELECT {COLUMNS} FROM facts {where}", args).fetchone())

    def _stamp(self) -> str:
        return self._now().isoformat(timespec="seconds")


def _clean(text: str) -> str:
    return " ".join(text.split())


def _match_query(text: str) -> str:
    words = set(re.findall(r"\w\w+", text.lower())) - STOPWORDS
    return " OR ".join(f'"{w}"' for w in sorted(words))
