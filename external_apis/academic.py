"""OpenAlex, Crossref, arXiv, Semantic Scholar, PubMed and DuckDuckGo web search. All free, no key needed.

Every function returns a list of records:
{title, authors, year, doi, url, abstract, venue, source, is_preprint, citations, pdf_url, peer_reviewed, license}
Missing fields are None. pdf_url is set only for open-access copies (no paywall bypass); peer_reviewed is
True/False only where the provider says so (journal/conference vs preprint), otherwise None. A provider that fails raises httpx.HTTPError; search() skips it and reports it.
"""
import os
import re
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import httpx

# Polite-pool contact for OpenAlex/Crossref. Optional; set CONTACT_EMAIL in backend/.env if you want it.
_MAIL = os.getenv("CONTACT_EMAIL", "")
_UA = {"User-Agent": "ResearchFlow/0.1 (student research project)" + (f" mailto:{_MAIL}" if _MAIL else "")}
_S2_KEY = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")  # optional; without it the shared public rate limit applies
TIMEOUT = 20


# Minimum seconds between calls per host: arXiv asks for 3 s; the Semantic Scholar public pool is ~1 rps shared.
_GAP = {"eutils.ncbi.nlm.nih.gov": 0.34, "export.arxiv.org": 3.0, "api.semanticscholar.org": 1.1, "api.openalex.org": 0.15, "api.crossref.org": 0.1}
_last: dict[str, float] = {}
_gap_lock = threading.Lock()


def _wait_turn(url: str) -> None:
    host = httpx.URL(url).host
    with _gap_lock:
        t = max(time.monotonic(), _last.get(host, 0) + _GAP.get(host, 0))
        _last[host] = t
    time.sleep(max(0.0, t - time.monotonic()))


def _get(url: str, headers: dict | None = None, **params) -> httpx.Response:
    for attempt in (0, 1):
        _wait_turn(url)
        r = httpx.get(url, params=params, headers=headers or _UA, timeout=TIMEOUT, follow_redirects=True)
        if r.status_code in (429, 503) and attempt == 0:  # one polite retry, honouring Retry-After (capped)
            ra = r.headers.get("retry-after", "")
            time.sleep(min(float(ra) if ra.isdigit() else 3.0, 10.0))
            continue
        r.raise_for_status()
        return r


def _rec(source, title, authors=None, year=None, doi=None, url=None, abstract=None, venue=None,
         is_preprint=False, citations=None, pdf_url=None, peer_reviewed=None, license=None) -> dict:
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi, flags=re.I).lower() if doi else None
    return {"title": (title or "").strip() or None, "authors": authors or [], "year": year, "doi": doi,
            "url": url or (f"https://doi.org/{doi}" if doi else None), "abstract": abstract, "venue": venue,
            "source": source, "is_preprint": is_preprint, "citations": citations, "pdf_url": pdf_url,
            "peer_reviewed": False if is_preprint else peer_reviewed, "license": license}


def _inverted_to_text(inv: dict | None) -> str | None:
    if not inv:
        return None
    words = sorted((i, w) for w, idxs in inv.items() for i in idxs)
    return " ".join(w for _, w in words)


def openalex(query: str, limit: int = 10) -> list[dict]:
    params = {"search": query, "per-page": limit}
    if _MAIL:
        params["mailto"] = _MAIL
    out = []
    for w in _get("https://api.openalex.org/works", **params).json().get("results", []):
        loc = w.get("primary_location") or {}
        oa = w.get("best_oa_location") or {}
        src_type = (loc.get("source") or {}).get("type")
        out.append(_rec("openalex", w.get("title"), [a["author"]["display_name"] for a in w.get("authorships", [])],
                        w.get("publication_year"), w.get("doi"), loc.get("landing_page_url"),
                        _inverted_to_text(w.get("abstract_inverted_index")),
                        (loc.get("source") or {}).get("display_name"), w.get("type") == "preprint",
                        w.get("cited_by_count"), oa.get("pdf_url") if oa.get("is_oa") else None,
                        True if src_type in ("journal", "conference") else None, oa.get("license")))
    return out


def crossref(query: str, limit: int = 10) -> list[dict]:
    items = _get("https://api.crossref.org/works", query=query, rows=limit).json()["message"]["items"]
    out = []
    for it in items:
        year = ((it.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        abstract = re.sub(r"<[^>]+>", "", it["abstract"]).strip() if it.get("abstract") else None  # JATS XML
        out.append(_rec("crossref", (it.get("title") or [None])[0],
                        [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in it.get("author", [])],
                        year, it.get("DOI"), it.get("URL"), abstract, (it.get("container-title") or [None])[0],
                        it.get("subtype") == "preprint" or it.get("type") == "posted-content",
                        it.get("is-referenced-by-count"),
                        peer_reviewed=True if it.get("type") in ("journal-article", "proceedings-article") else None))
    return out


_UPDATE_KIND = {"retraction": "retraction", "withdrawal": "retraction", "removal": "retraction",
                "expression_of_concern": "concern", "expression-of-concern": "concern",
                "correction": "correction", "erratum": "correction", "corrigendum": "correction", "addendum": "correction"}


def _update(u: dict, notice: str | None = None) -> dict:
    date = (u.get("updated") or {}).get("date-parts") or [[None]]
    kind = str(u.get("type") or "").lower()
    return {"kind": _UPDATE_KIND.get(kind, "other"), "type": kind, "label": u.get("label") or kind.replace("_", " ").title(),
            "source": u.get("source") or "publisher", "notice_doi": (notice or u.get("DOI") or "").lower() or None,
            "date": "-".join(f"{x:02d}" for x in date[0] if isinstance(x, int)) or None}


def updates(doi: str) -> list[dict]:
    """Retractions, corrections and expressions of concern recorded against a DOI in Crossref, from the publisher
    or Retraction Watch: [{kind: retraction|correction|concern|other, type, label, source, notice_doi, date}].
    Reads the work's own updated-by list and the notices that point at it (filter=updates:DOI). Empty if none."""
    doi = doi.lower().removeprefix("https://doi.org/")
    found = []
    work = _get(f"https://api.crossref.org/works/{doi}").json()["message"]
    found += [_update(u) for u in work.get("updated-by", []) if isinstance(u, dict)]
    for it in _get("https://api.crossref.org/works", filter=f"updates:{doi}", rows=20).json()["message"]["items"]:
        found += [_update(u, it.get("DOI")) for u in it.get("update-to", [])
                  if isinstance(u, dict) and str(u.get("DOI", "")).lower() == doi]
    seen, out = set(), []
    for u in found:  # the same notice can come from the work, the notice and both sources
        if (key := (u["kind"], u["notice_doi"], u["source"])) not in seen:
            seen.add(key)
            out.append(u)
    return out


_ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def arxiv(query: str, limit: int = 10) -> list[dict]:
    root = ET.fromstring(_get("https://export.arxiv.org/api/query", search_query=f"all:{query}",
                              max_results=limit).text)
    out = []
    for e in root.findall("a:entry", _ATOM):
        t = lambda tag: (e.findtext(tag, default="", namespaces=_ATOM) or "").strip()  # noqa: E731
        out.append(_rec("arxiv", re.sub(r"\s+", " ", t("a:title")),
                        [a.findtext("a:name", namespaces=_ATOM) for a in e.findall("a:author", _ATOM)],
                        int(t("a:published")[:4]) if t("a:published") else None, t("arxiv:doi") or None,
                        t("a:id"), re.sub(r"\s+", " ", t("a:summary")), "arXiv", True,
                        pdf_url=t("a:id").replace("/abs/", "/pdf/") or None))
    return out


def semantic_scholar(query: str, limit: int = 10) -> list[dict]:
    r = _get("https://api.semanticscholar.org/graph/v1/paper/search",
             headers=_UA | ({"x-api-key": _S2_KEY} if _S2_KEY else {}), query=query, limit=limit,
             fields="title,authors,year,externalIds,url,abstract,venue,citationCount,publicationTypes,openAccessPdf")
    out = []
    for p in r.json().get("data") or []:
        ids = p.get("externalIds") or {}
        out.append(_rec("semantic_scholar", p.get("title"), [a["name"] for a in p.get("authors", [])], p.get("year"),
                        ids.get("DOI"), p.get("url"), p.get("abstract"), p.get("venue") or None,
                        "ArXiv" in ids and "DOI" not in ids, p.get("citationCount"),
                        (p.get("openAccessPdf") or {}).get("url") or None,
                        True if {"JournalArticle", "Conference"} & set(p.get("publicationTypes") or []) else None))
    return out


_EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def pubmed(query: str, limit: int = 10) -> list[dict]:
    """PubMed via NCBI E-utilities (no key needed at 3 requests/s): search ids, then fetch title, abstract, authors,
    year, journal and DOI. Indexed journal articles count as peer reviewed; PubMed Central copies get a link."""
    ids = _get(f"{_EUTILS}/esearch.fcgi", db="pubmed", term=query, retmax=limit, sort="relevance", retmode="json").json()
    ids = ids.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []
    root = ET.fromstring(_get(f"{_EUTILS}/efetch.fcgi", db="pubmed", id=",".join(ids), retmode="xml").text)
    out = []
    for a in root.findall(".//PubmedArticle"):
        art = a.find(".//Article")
        if art is None:
            continue
        text = lambda el: re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""  # noqa: E731
        ids_ = {i.get("IdType"): (i.text or "").strip() for i in a.findall(".//PubmedData/ArticleIdList/ArticleId")}
        year = a.findtext(".//JournalIssue/PubDate/Year") or (a.findtext(".//JournalIssue/PubDate/MedlineDate") or "")[:4]
        authors = [f"{x.findtext('ForeName') or x.findtext('Initials') or ''} {x.findtext('LastName') or ''}".strip()
                   for x in art.findall(".//AuthorList/Author") if x.findtext("LastName")]
        abstract = " ".join(text(t) for t in art.findall(".//Abstract/AbstractText")) or None
        types = {text(t) for t in art.findall(".//PublicationTypeList/PublicationType")}
        out.append(_rec("pubmed", text(art.find("ArticleTitle")), authors, int(year) if year.isdigit() else None,
                        ids_.get("doi"), f"https://pubmed.ncbi.nlm.nih.gov/{ids_.get('pubmed', '')}/", abstract,
                        text(art.find(".//Journal/Title")) or None, "Preprint" in types,
                        peer_reviewed=None if "Preprint" in types else True,
                        pdf_url=f"https://www.ncbi.nlm.nih.gov/pmc/articles/{ids_['pmc']}/pdf/" if ids_.get("pmc") else None))
    return out


def web(query: str, limit: int = 10) -> list[dict]:
    """General web results via DuckDuckGo (pip install ddgs). Unofficial and rate-limited: fine for a
    personal project, not for production."""
    from ddgs import DDGS

    return [_rec("web", r.get("title"), url=r.get("href"), abstract=r.get("body"))
            for r in DDGS().text(query, max_results=limit)]


PROVIDERS = {"openalex": openalex, "crossref": crossref, "arxiv": arxiv,
             "semantic_scholar": semantic_scholar, "pubmed": pubmed, "web": web}


def _key(r: dict) -> str:
    return r["doi"] or re.sub(r"\W+", "", (r["title"] or r["url"] or "").lower())


def search(query: str, providers: list[str] | None = None, limit: int = 10) -> dict:
    """Query providers in parallel, merge duplicates (same DOI or same normalized title; first one wins,
    later ones fill its empty fields). Returns {"results": [...], "errors": {provider: message},
    "counts": {provider: n}} so the run log can record what was searched."""
    names = providers or ["openalex", "crossref", "arxiv", "semantic_scholar"]
    errors, counts, merged = {}, {}, {}
    with ThreadPoolExecutor(len(names)) as pool:
        futures = {n: pool.submit(PROVIDERS[n], query, limit) for n in names}
    for n, f in futures.items():
        try:
            rows = f.result()
        except Exception as e:  # one provider down (429, timeout, missing ddgs) must not sink the search
            errors[n] = f"{type(e).__name__}: {e}"[:200]
            continue
        counts[n] = len(rows)
        for r in rows:
            if not (k := _key(r)):
                continue
            if k in merged:
                old = merged[k]
                merged[k] = {f: old[f] if old[f] not in (None, [], "") else r[f] for f in old}
                merged[k]["is_preprint"] = old["is_preprint"] and r["is_preprint"]  # published version wins
                if True in (old["peer_reviewed"], r["peer_reviewed"]):
                    merged[k]["peer_reviewed"] = True
            else:
                merged[k] = r
    return {"results": list(merged.values()), "errors": errors, "counts": counts}
