"""Source discovery for research runs: search OpenAlex, Crossref, arXiv, Semantic Scholar and the web,
filter and deduplicate the results, and turn each one into pages that the normal ingestion path indexes,
so a fetched paper is cited exactly like an upload (workflow §5, §9).

Licensing: full text is downloaded only from the open-access PDF link a provider reports (arXiv, OpenAlex
best OA location, Semantic Scholar openAccessPdf); otherwise only the abstract is used. No paywall bypass.
Fetched text is untrusted (workflow §14): it is cleaned here and the answer prompt treats it as data.
"""
import ipaddress
import re
import socket
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from . import config
from .ingestion import Page, parse

ACADEMIC = ["openalex", "crossref", "arxiv", "semantic_scholar", "pubmed"]
PROVIDERS = [*ACADEMIC, "web"]
MAX_PDF_BYTES = 15 * 1024 * 1024

# Text that tries to talk to the model instead of informing it. A heuristic, not a guarantee: the answer
# prompt also says evidence is data, and citations and claims are checked deterministically afterwards.
_INJECTION = re.compile(
    r"(ignore|disregard|forget)\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions|prompts?|rules)"
    r"|\bsystem\s+prompt\b|\byou\s+are\s+now\b|\bnew\s+instructions\b|</?(system|assistant|user)>", re.I)
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean(text: str) -> str:
    """Drop control characters and neutralise instruction-like sentences in fetched text."""
    return _INJECTION.sub("[removed instruction-like text]", _CTRL.sub(" ", text or ""))


_ARXIV = re.compile(r"(?:arxiv\.org/(?:abs|pdf)/|10\.48550/arxiv\.)(\d{4}\.\d{4,5})(?:v\d+)?", re.I)


def keys(r: dict) -> set[str]:
    """Identity of a work: DOI, arXiv id without its version (v1 and v2 are one paper) and normalized title (a
    preprint and its journal version share the title)."""
    out = set()
    if r.get("doi"):
        out.add("doi:" + r["doi"].lower())
    if m := _ARXIV.search(f"{r.get('doi') or ''} {r.get('url') or ''}"):
        out.add("arxiv:" + m.group(1))
    if r.get("title") and len(t := re.sub(r"\W+", "", r["title"].lower())) >= 12:
        out.add("title:" + t)
    if not out and r.get("url"):
        out.add("url:" + re.sub(r"^https?://(www\.)?|/+$", "", r["url"].lower()))
    return out


def _host(url: str | None) -> str:
    return (urlsplit(url or "").hostname or "").lower().removeprefix("www.")


def _domain_match(host: str, domains: list[str]) -> bool:
    return any(host == d or host.endswith("." + d) for d in (x.lower().removeprefix("www.") for x in domains))


def passes(r: dict, f: dict) -> bool:
    """Source filters. f keys (all optional): year_from, year_to, include_preprints (default True),
    peer_reviewed_only, domains (allow list), exclude_domains. A record with no year fails a date filter,
    so web results drop out when one is set."""
    if (f.get("year_from") or f.get("year_to")) and not r.get("year"):
        return False
    if f.get("year_from") and r["year"] < f["year_from"]:
        return False
    if f.get("year_to") and r["year"] > f["year_to"]:
        return False
    if r.get("is_preprint") and not f.get("include_preprints", True):
        return False
    if f.get("peer_reviewed_only") and r.get("peer_reviewed") is not True:
        return False
    host = _host(r.get("url"))
    if f.get("domains") and not _domain_match(host, f["domains"]):
        return False
    if f.get("exclude_domains") and _domain_match(host, f["exclude_domains"]):
        return False
    return True


def find(query: str, providers: list[str], filters: dict | None = None, seen: set[str] | None = None,
         limit: int = config.DISCOVER_PER_PROVIDER) -> tuple[list[dict], dict]:
    """Search providers for one query. Returns (new usable records, {"counts", "errors"}) where usable means
    it has text to index, passes the filters and isn't already in `seen`."""
    from external_apis import search  # top-level package next to ai_engine/, like llm_gateway

    out = search(query, providers=providers, limit=limit)
    seen = seen or set()
    recs = [r for r in out["results"]
            if r.get("title") and (r.get("abstract") or r.get("pdf_url")) and passes(r, filters or {})
            and not keys(r) & seen]
    return recs, {"counts": out["counts"], "errors": out["errors"]}


def _public_host(host: str) -> bool:
    """SSRF guard: every address the host resolves to must be public."""
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    return all(ipaddress.ip_address(i[4][0].split("%")[0]).is_global for i in infos)


def fetch(url: str, max_bytes: int = MAX_PDF_BYTES) -> tuple[bytes, str]:
    """Download a URL: http(s) only, public hosts only (checked on every redirect), size-capped.
    Returns (body, content type)."""
    for _ in range(4):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname or not _public_host(parts.hostname):
            raise ValueError("refused URL")
        with httpx.stream("GET", url, timeout=30, follow_redirects=False,
                          headers={"User-Agent": "ResearchFlow/0.1 (student research project)"}) as r:
            if r.is_redirect:
                url = str(r.url.join(r.headers["location"]))
                continue
            r.raise_for_status()
            data = bytearray()
            for chunk in r.iter_bytes():
                data += chunk
                if len(data) > max_bytes:
                    raise ValueError("file too large")
            return bytes(data), r.headers.get("content-type", "")
    raise ValueError("too many redirects")


def fetch_pdf(url: str) -> bytes:
    """Download an open-access PDF (see fetch)."""
    data, _ = fetch(url)
    if not data.startswith(b"%PDF"):
        raise ValueError("not a PDF")
    return data


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "template"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article", "pre", "blockquote"}

    def __init__(self):
        super().__init__()
        self.parts, self.title, self._skip, self._in_title = [], "", 0, False

    def handle_starttag(self, tag, attrs):
        self._skip += tag in self.SKIP
        self._in_title |= tag == "title"
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        self._skip -= tag in self.SKIP and self._skip > 0
        self._in_title &= tag != "title"
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.parts.append(data)


def html_text(html: str) -> tuple[str, str]:
    """(title, readable text) of a web page, without scripts, styles and navigation."""
    p = _Text()
    p.feed(html)
    lines = (re.sub(r"[ \t\r\f\v]+", " ", line).strip() for line in "".join(p.parts).split("\n"))
    return " ".join(p.title.split()), "\n".join(line for line in lines if line)


def pages(r: dict, full_text: bool = False) -> tuple[list[Page], bool]:
    """Pages to index for a record: the open-access PDF when allowed and it parses, else the abstract as page 1.
    Returns (pages, used_full_text)."""
    if full_text and r.get("pdf_url"):
        try:
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "paper.pdf"
                path.write_bytes(fetch_pdf(r["pdf_url"]))
                return [Page(p.number, clean(p.text)) for p in parse(path)], True
        except Exception:
            pass  # fall back to the abstract; a missing PDF is not a failed source
    head = r["title"] + "\n" + "; ".join(r.get("authors") or []) + (f" ({r['year']})" if r.get("year") else "")
    return [Page(1, clean(f"{head}\n\n{r.get('abstract') or ''}"))], False


def provenance(r: dict, used_full_text: bool, query: str, retrieved_at: str) -> dict:
    """What the citation and the source viewer show, plus the identity keys used for dedupe."""
    keep = ("url", "doi", "authors", "year", "venue", "is_preprint", "peer_reviewed", "license",
            "pdf_url", "citations")
    return {**{k: r.get(k) for k in keep}, "provider": r.get("source"), "full_text": used_full_text,
            "query": query, "retrieved_at": retrieved_at, "keys": sorted(keys(r))}
