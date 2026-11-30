import pytest

from minisearch.index import InvertedIndex
from minisearch.ranking import idf, rank


@pytest.fixture
def index():
    idx = InvertedIndex()
    idx.add("a", "Cats", "cats are great pets. cats sleep a lot.")
    idx.add("b", "Dogs", "dogs are loyal pets that love walks.")
    idx.add("c", "Birds", "some birds can talk; parrots are birds.")
    return idx


def test_postings_store_positions(index):
    # "cats" appears at title position 0 and body positions 1 and 5
    assert index.positions("cat", 0) == [0, 1, 5]
    assert index.doc_freq("pet") == 2
    assert index.term_freq("bird", 2) == 3


def test_readding_same_url_replaces_document(index):
    index.add("a", "Cats", "totally different text")
    assert index.num_docs == 3
    assert index.doc_freq("sleep") == 0
    assert "sleep" not in index.postings


def test_remove_updates_stats(index):
    before = index.avg_doc_length
    index.remove(2)
    assert index.num_docs == 2
    assert index.doc_freq("bird") == 0
    assert index.avg_doc_length != before


def test_rare_terms_have_higher_idf(index):
    assert idf(index, "parrot") > idf(index, "pet")


def test_rank_orders_by_relevance(index):
    results = rank(index, index.all_doc_ids(), ["cat", "pet"])
    assert results[0][0] == 0  # the cat doc mentions both terms
    assert results[0][1] > results[1][1]


def test_rank_respects_top_k(index):
    assert len(rank(index, index.all_doc_ids(), ["pet"], top_k=1)) == 1
