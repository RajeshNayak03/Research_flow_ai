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
CROSSREF = {"message": {"items": [{"title": ["RAG for NLP"], "type": "journal-article", "DOI": "10.1/abc", "URL": "https://doi.org/10.1/abc",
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
                return NS(json=lambda v=v: v, raise_for_status=lambda: None, status_code=200, headers={})
        if "arxiv" in url:
            return NS(text=ARXIV, raise_for_status=lambda: None, status_code=200, headers={})
        raise httpx.ConnectError("blocked")
    monkeypatch.setattr(httpx, "get", get)
    monkeypatch.setattr(academic, "_GAP", {})  # no rate-limit sleeps offline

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


def test_open_access_pdf_and_peer_review_fields(monkeypatch):
    oa = {"results": [{**OPENALEX["results"][0], "best_oa_location": {"is_oa": True, "pdf_url": "https://x.org/a.pdf",
                                                                        "license": "cc-by"},
                       "primary_location": {"landing_page_url": "https://x.org/a",
                                            "source": {"display_name": "NeurIPS", "type": "conference"}}}]}
    monkeypatch.setattr(httpx, "get", lambda url, **kw: NS(json=lambda: oa, raise_for_status=lambda: None,
                                                           status_code=200, headers={}))
    r = academic.openalex("rag")[0]
    assert (r["pdf_url"], r["license"], r["peer_reviewed"]) == ("https://x.org/a.pdf", "cc-by", True)


def test_arxiv_links_its_open_pdf_and_is_not_peer_reviewed():
    r = academic.arxiv("rag")[0]
    assert r["pdf_url"] == "http://arxiv.org/pdf/2005.11401v4" and r["peer_reviewed"] is False


def test_published_version_marks_merged_record_peer_reviewed(monkeypatch):
    monkeypatch.setitem(academic.PROVIDERS, "arxiv", lambda q, limit: [academic._rec(
        "arxiv", "RAG for NLP", doi="10.1/abc", is_preprint=True)])
    out = academic.search("rag", providers=["arxiv", "crossref"])
    assert out["results"][0]["peer_reviewed"] is True and out["results"][0]["is_preprint"] is False


def test_rate_limited_request_is_retried_once(monkeypatch):
    replies = [NS(status_code=429, headers={"retry-after": "0"}), NS(json=lambda: OPENALEX, raise_for_status=lambda: None,
                                                                     status_code=200, headers={})]
    monkeypatch.setattr(httpx, "get", lambda url, **kw: replies.pop(0))
    assert academic.openalex("rag")[0]["doi"] == "10.1/abc" and not replies


def test_updates_merge_work_and_notices_from_both_sources(monkeypatch):
    work = {"message": {"DOI": "10.1/orig", "updated-by": [
        {"DOI": "10.1/notice", "type": "retraction", "source": "retraction-watch", "label": "Retraction",
         "updated": {"date-parts": [[2023, 4, 22]]}}]}}
    notices = {"message": {"items": [
        {"DOI": "10.1/NOTICE", "update-to": [{"DOI": "10.1/orig", "type": "retraction", "source": "publisher",
                                              "updated": {"date-parts": [[2023, 4, 20]]}}]},
        {"DOI": "10.1/fix", "update-to": [{"DOI": "10.1/orig", "type": "erratum"},
                                          {"DOI": "10.1/other", "type": "retraction"}]}]}}
    calls = []

    def get(url, params=None, **kw):
        calls.append((url, params))
        body = notices if params and "filter" in params else work
        return NS(json=lambda: body, raise_for_status=lambda: None, status_code=200, headers={})
    monkeypatch.setattr(httpx, "get", get)
    got = academic.updates("https://doi.org/10.1/ORIG".replace("ORIG", "orig"))
    assert [(u["kind"], u["source"], u["notice_doi"]) for u in got] == [
        ("retraction", "retraction-watch", "10.1/notice"), ("retraction", "publisher", "10.1/notice"),
        ("correction", "publisher", "10.1/fix")]
    assert got[0]["date"] == "2023-04-22"
    assert calls[1][1]["filter"] == "updates:10.1/orig"


PUBMED_IDS = {"esearchresult": {"idlist": ["111", "222"]}}
PUBMED_XML = """<PubmedArticleSet>
<PubmedArticle><MedlineCitation><PMID>111</PMID><Article><Journal><JournalIssue><PubDate><Year>2021</Year></PubDate></JournalIssue>
<Title>The Lancet</Title></Journal><ArticleTitle>Statins and <i>stroke</i> risk</ArticleTitle>
<Abstract><AbstractText Label="BACKGROUND">Statins lower LDL.</AbstractText><AbstractText Label="RESULTS">Stroke fell 20%.</AbstractText></Abstract>
<AuthorList><Author><LastName>Smith</LastName><ForeName>Jane</ForeName></Author><Author><CollectiveName>Group</CollectiveName></Author></AuthorList>
<PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList></Article></MedlineCitation>
<PubmedData><ArticleIdList><ArticleId IdType="pubmed">111</ArticleId><ArticleId IdType="doi">10.1016/X.1</ArticleId>
<ArticleId IdType="pmc">PMC123</ArticleId></ArticleIdList></PubmedData></PubmedArticle>
<PubmedArticle><MedlineCitation><Article><Journal><JournalIssue><PubDate><MedlineDate>2019 Jan-Feb</MedlineDate></PubDate></JournalIssue>
<Title>medRxiv</Title></Journal><ArticleTitle>A preprint</ArticleTitle>
<PublicationTypeList><PublicationType>Preprint</PublicationType></PublicationTypeList></Article></MedlineCitation>
<PubmedData><ArticleIdList><ArticleId IdType="pubmed">222</ArticleId></ArticleIdList></PubmedData></PubmedArticle>
</PubmedArticleSet>"""


def test_pubmed_parses_efetch_records(monkeypatch):
    def get(url, params=None, **kw):
        if "esearch" in url:
            return NS(json=lambda: PUBMED_IDS, raise_for_status=lambda: None, status_code=200, headers={})
        assert params["id"] == "111,222"
        return NS(text=PUBMED_XML, raise_for_status=lambda: None, status_code=200, headers={})
    monkeypatch.setattr(httpx, "get", get)
    a, b = academic.pubmed("statins stroke", 2)
    assert a["title"] == "Statins and stroke risk" and a["year"] == 2021 and a["doi"] == "10.1016/x.1"
    assert a["authors"] == ["Jane Smith"] and a["abstract"] == "Statins lower LDL. Stroke fell 20%."
    assert a["venue"] == "The Lancet" and a["peer_reviewed"] is True and a["url"] == "https://pubmed.ncbi.nlm.nih.gov/111/"
    assert a["pdf_url"] == "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC123/pdf/"
    assert b["year"] == 2019 and b["is_preprint"] is True and b["peer_reviewed"] is False and b["doi"] is None
