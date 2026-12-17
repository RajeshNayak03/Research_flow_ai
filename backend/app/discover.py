"""Source-discovery tool for research runs: the agent calls it per query; it searches papers/web through
ai_engine.discovery and saves each new result as a Document (kind paper|web) with its provenance, so the
evidence viewer, citations and delete work exactly as for uploads."""
import hashlib
import threading

import ai_engine
from ai_engine import config as engine_config, discovery

from .db import Chunk, Document, SessionLocal, now


def make(project_id: str, user_id: str, providers: list[str], filters: dict | None):
    """Returns discover(query) -> {"doc_ids", "titles", "counts", "errors"} for ai_engine.run_research."""
    with SessionLocal() as s:
        seen = {k for (src,) in s.query(Document.source).filter(Document.project_id == project_id,
                                                                 Document.status != "failed")
                if src for k in src.get("keys", [])}
    full_text_left = [engine_config.FULLTEXT_PER_RUN]
    lock = threading.Lock()  # the agent runs sub-questions in parallel; claim each work and full-text slot once

    def discover(query: str) -> dict:
        with lock:
            known = set(seen)
        recs, report = discovery.find(query, providers, filters, known)  # network: outside the lock
        added, titles = [], []
        for r in recs:
            if len(added) >= engine_config.DISCOVER_NEW_PER_QUERY:
                break
            with lock:
                if discovery.keys(r) & seen:  # same work as an earlier result of this or a parallel query
                    continue
                seen.update(discovery.keys(r))
                want_full = full_text_left[0] > 0 and bool(r.get("pdf_url"))
                full_text_left[0] -= want_full
            if doc_id := _save(project_id, user_id, r, query, want_full):
                added.append(doc_id)
                titles.append(r["title"])
        return {"doc_ids": added, "titles": titles, **report}

    return discover


def _save(project_id: str, user_id: str, r: dict, query: str, full_text: bool) -> str | None:
    pages, used_full = discovery.pages(r, full_text)
    key = sorted(discovery.keys(r))[0]
    with SessionLocal() as s:
        d = Document(project_id=project_id, user_id=user_id, filename=r["title"][:255],
                     kind="web" if r["source"] == "web" else "paper", size=sum(len(p.text) for p in pages),
                     sha256=hashlib.sha256(key.encode()).hexdigest(), status="embedding",
                     source=discovery.provenance(r, used_full, query, now().isoformat()))
        s.add(d)
        s.flush()  # assigns d.id
        s.add_all(Chunk(document_id=d.id, page=p.number, idx=0, text=p.text) for p in pages)
        s.commit()
        try:
            res = ai_engine.ingest_pages(project_id, d.id, d.filename, pages)
        except Exception:
            s.delete(d); s.commit()  # one bad source must not sink the run
            return None
        d.status, d.pages, d.chunks = "ready", max(p.number for p in pages), res["chunks"]
        s.commit()
        return d.id
