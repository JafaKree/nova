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
