from nova.sentences import sentences


def test_sentences_split_at_sentence_ends():
    pieces = ["Lights are ", "on. Anything", " else? Yes", "!"]

    assert list(sentences(pieces)) == ["Lights are on.", "Anything else?", "Yes!"]


def test_sentences_keep_decimals_and_flush_the_tail():
    assert list(sentences(["It is 3.5 metres", "\n\nDone"])) == ["It is 3.5 metres", "Done"]


def test_sentences_skip_empty_input():
    assert list(sentences(["", "  "])) == []
