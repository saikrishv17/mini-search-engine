import pytest

from minisearch.engine import SearchEngine
from minisearch.query import And, Not, Or, Phrase, QuerySyntaxError, Term, parse


# ---- parsing ---------------------------------------------------------------


def test_implicit_and():
    assert parse("cats dogs") == And((Term("cat"), Term("dog")))


def test_or_binds_looser_than_and():
    assert parse("a1 b1 OR c1") == Or((And((Term("a1"), Term("b1"))), Term("c1")))


def test_parentheses_override_precedence():
    assert parse("a1 (b1 OR c1)") == And((Term("a1"), Or((Term("b1"), Term("c1")))))


def test_not_and_minus_are_equivalent():
    assert parse("cats NOT dogs") == parse("cats -dogs")
    assert parse("cats -dogs") == And((Term("cat"), Not(Term("dog"))))


def test_phrase_keeps_stopword_gaps():
    assert parse('"bank of america"') == Phrase((("bank", 0), ("america", 2)))


def test_stopword_only_query_is_empty():
    assert parse("the of") is None
    assert parse("") is None


@pytest.mark.parametrize("bad", ["(cats", "cats)", '"open quote', "cats OR", "NOT"])
def test_syntax_errors(bad):
    with pytest.raises(QuerySyntaxError):
        parse(bad)


# ---- end-to-end search -----------------------------------------------------


@pytest.fixture
def engine():
    e = SearchEngine()
    e.add("1", "Bank of America", "a large bank headquartered in Charlotte")
    e.add("2", "Bank account basics", "open an account at america's local bank")
    e.add("3", "River banks", "the river bank was muddy after rain")
    e.add("4", "Cooking pasta", "boil water and add salt")
    return e


def ids(results):
    return sorted(r.doc.url for r in results)


def test_phrase_requires_adjacency(engine):
    assert ids(engine.search('"bank of america"')) == ["1"]
    assert ids(engine.search("bank america")) == ["1", "2"]


def test_or(engine):
    assert ids(engine.search("pasta OR river")) == ["3", "4"]


def test_not(engine):
    assert ids(engine.search("bank -river")) == ["1", "2"]
    assert ids(engine.search("NOT bank")) == ["4"]


def test_results_are_ranked(engine):
    results = engine.search("bank")
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)
    assert len(results) == 3


def test_no_matches(engine):
    assert engine.search("zebra") == []
