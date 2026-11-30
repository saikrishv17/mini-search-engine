from minisearch.tokenizer import stem, terms, tokenize


def test_lowercases_and_splits_on_punctuation():
    assert terms("Hello, WORLD!") == ["hello", "world"]


def test_removes_stopwords_but_keeps_original_positions():
    toks = tokenize("the quick brown fox")
    assert [(t.term, t.position) for t in toks] == [
        ("quick", 1),
        ("brown", 2),
        ("fox", 3),
    ]


def test_stemming_groups_word_forms():
    assert stem("running") == stem("runs") == "run"
    assert stem("claims") == stem("claimed") == "claim"
    assert stem("policies") == "policy"


def test_stemmer_leaves_short_words_and_numbers_alone():
    assert stem("is") == "is"
    assert stem("2026") == "2026"
    assert stem("class") == "class"  # 'ss' ending is not a plural


def test_possessive():
    assert terms("Sai's project") == ["sai", "project"]
