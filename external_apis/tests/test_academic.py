"""Offline tests with trimmed sample payloads in each provider's documented response shape."""
from types import SimpleNamespace as NS

import httpx
import pytest

from external_apis import academic

OPENALEX = {"results": [{"title": "RAG for NLP", "publication_year": 2020, "doi": "https://doi.org/10.1/ABC",
                         "type": "article", "cited_by_count": 9,
                         "authorships": [{"author": {"display_name": "P. Lewis"}}],
                         "abstract_inverted_index": {"Retrieval": [0], "helps": [1]},
                         "primary_location": {"landing_page_url": "https://x.org/a",
                                              "source": {"display_name": "NeurIPS"}}}]}
CROSSREF = {"message": {"items": [{"title": ["RAG for NLP"], "DOI": "10.1/abc", "URL": "https://doi.org/10.1/abc",
                                   "issued": {"date-parts": [[2020, 5]]}, "author": [{"given": "P.", "family": "Lewis"}],
                                   "abstract": "<jats:p>Retrieval helps.</jats:p>", "container-title": ["NeurIPS"],
                                   "is-referenced-by-count": 12}]}}
ARXIV = """<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
<entry><id>http://arxiv.org/abs/2005.11401v4</id><published>2020-05-22T00:00:00Z</published>
<title>Retrieval-Augmented
  Generation</title><summary> Large models... </summary><author><name>Patrick Lewis</name></author></entry></feed>"""
S2 = {"data": [{"title": "Other paper", "authors": [{"name": "A"}], "year": 2023, "url": "https://s2/p",
                "externalIds": {"ArXiv": "2301.1"}, "abstract": None, "venue": "", "citationCount": 3}]}


@pytest.fixture(autouse=True)
def fake_http(monkeypatch):
    def get(url, params=None, **kw):
        body = {"openalex": OPENALEX, "crossref": CROSSREF, "semanticscholar": S2}
        for k, v in body.items():
            if k in url:
                return NS(json=lambda v=v: v, raise_for_status=lambda: None)
        if "arxiv" in url:
            return NS(text=ARXIV, raise_for_status=lambda: None)
        raise httpx.ConnectError("blocked")
    monkeypatch.setattr(httpx, "get", get)

    def web_blocked(q, limit):  # ddgs uses its own HTTP client, so fake it here too
        raise httpx.ConnectError("blocked")
    monkeypatch.setitem(academic.PROVIDERS, "web", web_blocked)


def test_openalex_normalizes_doi_and_abstract():
    r = academic.openalex("rag")[0]
    assert (r["doi"], r["abstract"], r["venue"], r["authors"]) == ("10.1/abc", "Retrieval helps", "NeurIPS", ["P. Lewis"])


def test_crossref_strips_jats():
    r = academic.crossref("rag")[0]
    assert (r["year"], r["abstract"], r["authors"]) == (2020, "Retrieval helps.", ["P. Lewis"])


def test_arxiv_parses_atom():
    r = academic.arxiv("rag")[0]
    assert (r["title"], r["year"], r["is_preprint"], r["abstract"]) == (
        "Retrieval-Augmented Generation", 2020, True, "Large models...")


def test_search_merges_by_doi_and_reports_failures():
    out = academic.search("rag", providers=["openalex", "crossref", "semantic_scholar", "web"])
    assert out["counts"] == {"openalex": 1, "crossref": 1, "semantic_scholar": 1}
    assert "web" in out["errors"]  # a failing provider is reported, not raised
    merged = [r for r in out["results"] if r["doi"] == "10.1/abc"]
    assert len(merged) == 1 and merged[0]["source"] == "openalex" and merged[0]["citations"] == 9
    assert len(out["results"]) == 2
