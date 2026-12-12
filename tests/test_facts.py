import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from nova.facts import FactStore


@pytest.fixture
def store():
    store = FactStore()
    yield store
    store.close()


def test_add_returns_the_saved_fact(store):
    fact = store.add("Alex's mug", "is the blue one")

    assert (fact.subject, fact.detail) == ("Alex's mug", "is the blue one")
    assert fact.saved_at
    assert store.all() == [fact]


def test_add_tidies_whitespace(store):
    fact = store.add("  Alex's   mug ", "is\nthe blue one ")

    assert (fact.subject, fact.detail) == ("Alex's mug", "is the blue one")


def test_adding_the_same_fact_twice_keeps_one(store):
    first = store.add("Jordan", "likes tea")
    second = store.add("Jordan", "likes tea")

    assert first == second
    assert len(store.all()) == 1


@pytest.mark.parametrize("subject, detail", [("", "likes tea"), ("Jordan", "  ")])
def test_add_needs_subject_and_detail(store, subject, detail):
    with pytest.raises(ValueError):
        store.add(subject, detail)


def test_search_finds_by_subject_or_detail(store):
    mug = store.add("Alex's mug", "is the blue one")
    store.add("Jordan", "likes tea")
    keys = store.add("The spare keys", "are in the kitchen drawer")

    assert store.search("where is Alex's mug?") == [mug]
    assert store.search("what's in the kitchen") == [keys]


def test_search_matches_word_forms(store):
    plants = store.add("The plants", "need watering on Sundays")

    assert store.search("did you water the plant?") == [plants]


def test_search_ranks_best_match_first(store):
    store.add("Alex", "works at Acme")
    tea = store.add("Alex", "drinks tea every morning with lemon")

    assert store.search("Alex tea lemon")[0] == tea


def test_search_ignores_filler_words(store):
    store.add("Jordan", "is the neighbour")

    assert store.search("what is the time?") == []


def test_search_respects_limit(store):
    for n in range(8):
        store.add(f"Box {n}", "is in the garage")

    assert len(store.search("garage", limit=3)) == 3


def test_search_handles_punctuation_and_empty_text(store):
    store.add("Acme", "delivers on Fridays")

    assert store.search('"Acme" (OR) NEAR*') != []
    assert store.search("") == []
    assert store.search("?!") == []


def test_forget_removes_fact_from_search(store):
    fact = store.add("Jordan", "likes tea")

    assert store.forget(fact.id) is True
    assert store.search("tea") == []
    assert store.all() == []
    assert store.forget(fact.id) is False


def test_facts_survive_reopening_the_file(tmp_path):
    path = tmp_path / "memory" / "nova.db"
    first = FactStore(path)
    fact = first.add("Alex", "prefers the lights dim")
    first.close()

    second = FactStore(path)
    assert second.search("lights") == [fact]
    second.close()


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def skip(self, days: int) -> None:
        self.now += timedelta(days=days)


def test_facts_remember_where_they_came_from(store):
    assert store.add("Jordan", "likes tea").source == "told"
    assert store.add("Acme", "delivers on Fridays", source="learned").source == "learned"


def test_telling_a_learned_fact_makes_it_told(store):
    store.add("Acme", "delivers on Fridays", source="learned")

    assert store.add("Acme", "delivers on Fridays").source == "told"


def test_a_newer_fact_replaces_the_old_one(store):
    store.add("Alex's mug", "is the blue one")
    store.add("Alex's mug", "is the red one")

    assert [f.detail for f in store.all()] == ["is the red one"]


def test_a_different_kind_of_fact_sits_alongside(store):
    store.add("Jordan", "is the user's sister")
    store.add("Jordan", "likes tea")

    assert len(store.all()) == 2


def test_a_learned_fact_never_replaces_a_told_one(store):
    store.add("Alex's mug", "is the blue one")
    store.add("Alex's mug", "is the red one", source="learned")

    assert {f.detail for f in store.all()} == {"is the blue one", "is the red one"}


def test_mark_used_counts_uses():
    clock = Clock()
    store = FactStore(now=clock)
    fact = store.add("Jordan", "likes tea")
    clock.skip(3)

    store.mark_used([fact])

    [used] = store.all()
    assert used.uses == 1
    assert used.used_at == clock.now.isoformat(timespec="seconds")


def test_search_prefers_fresh_and_useful_facts():
    clock = Clock()
    store = FactStore(now=clock)
    old = store.add("The garage key", "hangs by the door")
    clock.skip(400)
    new = store.add("The shed key", "hangs by the door")

    assert store.search("which key hangs by the door?") == [new, old]

    store.mark_used([old])
    assert store.search("which key hangs by the door?")[0].id == old.id


def test_expire_drops_stale_learned_facts_only():
    clock = Clock()
    store = FactStore(now=clock)
    store.add("Jordan", "likes tea")
    store.add("Acme", "delivers on Fridays", source="learned")
    used = store.add("The cat", "sleeps upstairs", source="learned")
    clock.skip(60)
    store.mark_used([used])
    clock.skip(40)

    assert store.expire(days=90) == 1
    assert {f.subject for f in store.all()} == {"Jordan", "The cat"}


def test_older_memory_files_get_the_new_columns(tmp_path):
    path = tmp_path / "nova.db"
    old = sqlite3.connect(path)
    old.execute(
        "CREATE TABLE facts (id INTEGER PRIMARY KEY, subject TEXT NOT NULL, "
        "detail TEXT NOT NULL, saved_at TEXT NOT NULL, UNIQUE (subject, detail))"
    )
    old.execute("INSERT INTO facts VALUES (1, 'Jordan', 'likes tea', '2026-01-01T00:00:00+00:00')")
    old.commit()
    old.close()

    [fact] = FactStore(path).all()
    assert (fact.source, fact.uses, fact.used_at) == ("told", 0, None)
