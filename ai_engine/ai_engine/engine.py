"""Public entry points the backend calls. One process-wide Store (embedded Qdrant allows one client)."""
import threading
from typing import Callable, Iterator

from . import config
from .agents import evidence as checks, graph as kg
from .agents.research import MAX_EVIDENCE, Cancelled, build_graph, propose_plan, report
from .ingestion import IngestError, chunk_pages, parse
from .rag.answer import generate, relevant
from .rag.citations import label
from .rag.rewrite import rewrite_query
from .retrieval.hybrid import hybrid_search

_store = _reranker = None
_init_lock = threading.Lock()


def configure(store=None, reranker=None) -> None:
    """Inject a store/reranker (tests, evaluation). Without this, BGE models + on-disk Qdrant are used."""
    global _store, _reranker
    _store, _reranker = store, reranker


def _engine():
    global _store, _reranker
    with _init_lock:
        if _store is None:
            from .retrieval.models import BGEEmbedder, BGEReranker
            from .retrieval.store import Store

            config.DATA_DIR.mkdir(parents=True, exist_ok=True)
            _store, _reranker = Store(BGEEmbedder()), BGEReranker()
    return _store, _reranker


def ingest_document(project_id: str, doc_id: str, path: str, title: str | None = None) -> dict:
    """Parse, chunk, embed and index one file. Re-ingesting the same doc_id replaces it."""
    from pathlib import Path

    pages = parse(path)
    return ingest_pages(project_id, doc_id, title or Path(path).name, pages)


def ingest_pages(project_id: str, doc_id: str, title: str, pages: list) -> dict:
    """Index already-extracted pages (fetched papers and web results from source discovery)."""
    n = _engine()[0].add(project_id, doc_id, title, chunk_pages(pages))
    return {"doc_id": doc_id, "pages": len(pages), "chunks": n}


def delete_document(project_id: str, doc_id: str) -> None:
    _engine()[0].delete(project_id, doc_id)


def _public(p: dict) -> dict:
    keep = ("evidence_id", "doc_id", "title", "page", "text", "char_start", "char_end", "score")
    return {k: p.get(k) for k in keep if k in p}


def search(project_id: str, query: str, k: int = config.FINAL_K, doc_ids: list[str] | None = None,
           rewrite: bool = False) -> list[dict]:
    store, reranker = _engine()
    queries = rewrite_query(query) if rewrite else [query]
    return [_public(p) for p in label(hybrid_search(store, reranker, project_id, queries, k, doc_ids))]


def answer(project_id: str, question: str, allow_cloud: bool = False,
           doc_ids: list[str] | None = None) -> dict:
    """Quick answer: rewrite -> hybrid search -> rerank -> cited answer. status: answered | uncited | insufficient_evidence."""
    store, reranker = _engine()
    evidence = label(relevant(hybrid_search(store, reranker, project_id, rewrite_query(question),
                                            doc_ids=doc_ids)))
    return generate(question, evidence, allow_cloud)


def answer_stream(project_id: str, question: str, allow_cloud: bool = False,
                  doc_ids: list[str] | None = None, graph=None) -> Iterator[dict]:
    """Event generator for SSE: evidence, model, delta, done."""
    store, reranker = _engine()
    evidence = label(relevant(hybrid_search(store, reranker, project_id, rewrite_query(question),
                                            doc_ids=doc_ids, graph=graph)))
    yield {"type": "evidence", "items": [_public(e) for e in evidence]}
    result = generate(question, evidence, allow_cloud)
    yield {"type": "model", **(result["model"] or {})}
    # shortcut: the answer is sent as one delta after citation checks, so no unchecked citation
    # ever reaches the screen. Token streaming would need checking markers as they arrive.
    if result["answer"]:
        yield {"type": "delta", "text": result["answer"]}
    yield {"type": "done", **result}


def plan_research(question: str) -> list[str]:
    """Proposed sub-questions for the user to review before run_research(subquestions=...)."""
    return propose_plan(question)


def run_research(project_id: str, question: str, on_event: Callable[[dict], None] | None = None,
                 max_loops: int = 2, allow_cloud: bool = False, doc_ids: list[str] | None = None,
                 subquestions: list[str] | None = None, cancel=None,
                 discover: Callable[[str], dict] | None = None, graph=None) -> dict:
    """Deep research: plan (or use the approved subquestions), retrieve per sub-question, synthesize,
    verify claims, retry weak claims (bounded). cancel: a threading.Event; raises Cancelled once set.
    discover(query) -> {"doc_ids", "titles", "counts", "errors"}: optional source-discovery tool that ingests
    papers/web results for a query into this project before retrieval (see backend/app/discover.py)."""
    store, reranker = _engine()
    emit = on_event or (lambda e: None)
    flow = build_graph(store, reranker, emit, cancel, discover, graph)
    # recursion_limit backs up max_loops: 6 nodes per loop plus slack.
    state = flow.invoke({"project_id": project_id, "question": question, "doc_ids": doc_ids,
                          "allow_cloud": allow_cloud, "max_loops": max_loops, "subquestions": subquestions},
                         {"recursion_limit": 7 * (max_loops + 2)})
    result = report(state)
    emit({"type": "done", "status": result["status"]})
    return result


def check_fact(project_id: str, claim: str, on_event: Callable[[dict], None] | None = None,
               allow_cloud: bool = False, doc_ids: list[str] | None = None, cancel=None,
               discover: Callable[[str], dict] | None = None) -> dict:
    """Fact-check mode (MS §5.10): find evidence for and against a claim and label it supported | contradicted |
    mixed | insufficient. Same discover tool and cancel event as run_research."""
    store, reranker = _engine()
    emit = on_event or (lambda e: None)

    def check():
        if cancel is not None and cancel.is_set():
            raise Cancelled()

    queries = rewrite_query(claim)
    if discover is not None:
        for q in queries:
            check()
            emit({"type": "status", "step": "discover", "message": f"Searching papers and the web for \"{q[:80]}\""})
            found = discover(q)
            emit({"type": "sources", "query": q, "added": len(found["doc_ids"]), "titles": found["titles"][:5],
                  "counts": found["counts"], "errors": found["errors"]})
            if doc_ids:
                doc_ids = [*doc_ids, *found["doc_ids"]]
    check()
    emit({"type": "status", "step": "retrieve", "message": "Searching for evidence for and against the claim"})
    evidence = label(relevant(hybrid_search(store, reranker, project_id, queries, MAX_EVIDENCE, doc_ids)))
    emit({"type": "evidence", "count": len(evidence)})
    check()
    emit({"type": "status", "step": "verify", "message": "Judging each passage against the claim"})
    fc = checks.fact_check(claim, evidence, allow_cloud)
    used = {l["evidence_id"] for l in fc["evidence"] if l["relation"] != "neutral"}
    limitations = ["The verifier model did not answer, so no passage was judged."] if fc.get("verifier_failed") else \
        ["No passage in the searched sources addresses this claim. That is not evidence that it is false."] \
        if fc["verdict"] == "insufficient" else []
    emit({"type": "done", "status": "completed"})
    return {"question": claim, "status": "completed", "verdict": fc["verdict"],
            "evidence": [l for l in fc["evidence"] if l["evidence_id"] in used],
            "citations": [_public(e) for e in evidence if e["evidence_id"] in used],
            "limitations": limitations, "model": fc.get("model")}


def build_knowledge_graph(project_id: str, allow_cloud: bool = False, doc_ids: list[str] | None = None,
                          on_progress: Callable[[int, int], None] | None = None) -> dict:
    """Entities and relations from the project's passages (agents/graph.py). Each relation carries its passage."""
    store, _ = _engine()
    entities, rels = kg.extract(store.passages(project_id, doc_ids), allow_cloud, on_progress)
    keep = ("id", "doc_id", "title", "page", "text", "char_start", "char_end")
    return {"entities": entities, "relations": [{**{k: r[k] for k in ("source", "target", "label")},
                                                  "passage": {k: r["passage"].get(k) for k in keep}} for r in rels]}


def extract_paper(project_id: str, doc_id: str, title: str, allow_cloud: bool = False) -> dict:
    """Comparison-table row for one indexed document: field -> {value, evidence passage} or None."""
    store, reranker = _engine()
    seen, passages = set(), []
    for q in checks.FIELDS.values():
        for p in hybrid_search(store, reranker, project_id, [q], 2, [doc_id]):
            if p["id"] not in seen:
                seen.add(p["id"])
                passages.append(p)
    evidence = label(passages)
    by_id = {e["evidence_id"]: e for e in evidence}
    row = checks.extract_paper(title, evidence, allow_cloud)
    return {f: v and {"value": v["value"], "evidence": _public(by_id[v["evidence_id"]])} for f, v in row.items()}


__all__ = ["build_knowledge_graph", "check_fact", "extract_paper", "Cancelled", "IngestError", "configure", "ingest_document", "ingest_pages", "delete_document", "search", "answer",
           "answer_stream", "plan_research", "run_research"]
