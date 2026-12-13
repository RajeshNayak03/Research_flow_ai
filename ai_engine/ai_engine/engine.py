"""Public entry points the backend calls. One process-wide Store (embedded Qdrant allows one client)."""
import threading
from typing import Callable, Iterator

from . import config, routing
from .agents import evidence as checks, graph as kg
from .agents import budget as budgets
from .agents import review as lit
from .agents.verify import verify_claims
from .agents.research import MAX_EVIDENCE, Cancelled, build_graph, propose_plan, report
from .ingestion import IngestError, chunk_code, chunk_pages, parse
from .ingestion.parse import CODE_EXT
from .rag.answer import generate, relevant
from .rag.citations import label
from .rag.rewrite import rewrite_query, standalone
from .retrieval.hybrid import hybrid_search

_store = _reranker = _saver = None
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
    if Path(path).suffix.lower() in CODE_EXT:
        n = _engine()[0].add(project_id, doc_id, title or Path(path).name, chunk_code(pages))
        return {"doc_id": doc_id, "pages": len(pages), "chunks": n}
    return ingest_pages(project_id, doc_id, title or Path(path).name, pages)


def ingest_pages(project_id: str, doc_id: str, title: str, pages: list) -> dict:
    """Index already-extracted pages (fetched papers and web results from source discovery)."""
    n = _engine()[0].add(project_id, doc_id, title, chunk_pages(pages))
    return {"doc_id": doc_id, "pages": len(pages), "chunks": n}


def delete_document(project_id: str, doc_id: str) -> None:
    _engine()[0].delete(project_id, doc_id)


def _public(p: dict) -> dict:
    keep = ("evidence_id", "doc_id", "title", "page", "text", "char_start", "char_end", "score", "ocr_confidence")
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
                  doc_ids: list[str] | None = None, history: list[dict] | None = None, graph=None,
                  facts: list[str] | None = None) -> Iterator[dict]:
    """Event generator for SSE: standalone, evidence, model, delta, done. history: earlier turns of this project's
    conversation; a follow-up is first rewritten into a standalone question, which is what gets searched and answered."""
    store, reranker = _engine()
    asked = question
    question = standalone(question, history or [], allow_cloud, facts)
    if question != asked:
        yield {"type": "standalone", "question": question}
    evidence = label(relevant(hybrid_search(store, reranker, project_id, rewrite_query(question),
                                            doc_ids=doc_ids, graph=graph)))
    yield {"type": "evidence", "items": [_public(e) for e in evidence]}
    result = generate(question, evidence, allow_cloud)
    yield {"type": "model", **(result["model"] or {})}
    # shortcut: the answer is sent as one delta after citation checks, so no unchecked citation
    # ever reaches the screen. Token streaming would need checking markers as they arrive.
    if result["answer"]:
        yield {"type": "delta", "text": result["answer"]}
    yield {"type": "done", **result, "standalone": question if question != asked else None}


def plan_research(question: str, mode: str = "deep") -> list[str]:
    """Proposed sub-questions for the user to review before run_research(subquestions=...)."""
    return propose_plan(question, mode)


def route_question(question: str, has_documents: bool) -> dict:
    """Which research mode fits the question (workflow §4); the user can override it."""
    return routing.route(question, has_documents)


def _checkpointer():
    """One SQLite checkpoint store next to the index, shared by all runs (SqliteSaver locks internally)."""
    global _saver
    with _init_lock:
        if _saver is None:
            import sqlite3

            from langgraph.checkpoint.sqlite import SqliteSaver

            config.DATA_DIR.mkdir(parents=True, exist_ok=True)
            _saver = SqliteSaver(sqlite3.connect(config.DATA_DIR / "checkpoints.sqlite", check_same_thread=False))
    return _saver


def run_research(project_id: str, question: str, on_event: Callable[[dict], None] | None = None,
                 max_loops: int = 2, allow_cloud: bool = False, doc_ids: list[str] | None = None,
                 subquestions: list[str] | None = None, cancel=None,
                 discover: Callable[[str], dict] | None = None, mode: str = "deep",
                 run_id: str | None = None, resume: bool = False, budget: dict | None = None, graph=None) -> dict:
    """Deep research (mode deep | academic | comparative | technical) run by the supervisor graph in agents/research.py.

    run_id: checkpoint thread. With it, every finished step is saved to DATA_DIR/checkpoints.sqlite, and
    resume=True continues that thread from its last checkpoint (after a restart or a transient failure); without a
    checkpoint to resume, the run starts from the beginning. Without run_id, checkpoints are kept in memory only.
    budget: {max_seconds, max_model_calls, max_search_calls} overrides; when one runs out the result is a partial
    report from the last checkpoint, never a fabricated success. cancel: a threading.Event; raises Cancelled once set.
    discover(query) -> {"doc_ids", "titles", "counts", "errors"}: optional source-discovery tool that ingests
    papers/web results for a query into this project before retrieval (see backend/app/discover.py)."""
    import uuid

    from langgraph.checkpoint.memory import InMemorySaver

    store, reranker = _engine()
    emit = on_event or (lambda e: None)
    flow = build_graph(store, reranker, emit, cancel, discover, graph).compile(
        checkpointer=_checkpointer() if run_id else InMemorySaver())
    # recursion_limit backs up max_loops: 5 supersteps per loop plus slack.
    cfg = {"configurable": {"thread_id": run_id or str(uuid.uuid4())}, "recursion_limit": 7 * (max_loops + 2),
           "max_concurrency": config.SUBTASK_CONCURRENCY}
    b = budgets.Budget(**{k: v for k, v in (budget or {}).items() if v is not None})
    token = budgets.current.set(b)
    exhausted = None
    try:
        if resume and flow.get_state(cfg).next:
            emit({"type": "status", "step": "resume", "message": f"Resuming from the last checkpoint ({', '.join(flow.get_state(cfg).next)})"})
            flow.invoke(None, cfg)
        else:
            flow.invoke({"project_id": project_id, "question": question, "doc_ids": doc_ids, "allow_cloud": allow_cloud,
                          "max_loops": max_loops, "subquestions": subquestions, "mode": mode}, cfg)
    except budgets.BudgetExceeded as e:
        exhausted = str(e)
        emit({"type": "status", "step": "budget", "message": f"Stopped early: {exhausted}"})
    finally:
        budgets.current.reset(token)
    if exhausted is None and b.model_calls >= b.max_model_calls:
        # Every allowed call was used, so a step may have been skipped or cut short even though no call was refused
        # (seen with Qwen: 5 of 5 calls, then "not enough evidence" with no word about the budget).
        exhausted = f"the limit of {b.max_model_calls} model calls was reached"
        emit({"type": "status", "step": "budget", "message": f"Stopped early: {exhausted}"})
    state = flow.get_state(cfg).values
    if not state.get("question"):  # stopped before the first step finished
        state = {"question": question, "mode": mode}
    result = report(state, exhausted) | {"budget": b.usage(), "budget_exhausted": exhausted}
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
    stats: dict = {}
    entities, rels = kg.extract(store.passages(project_id, doc_ids), allow_cloud, on_progress, stats)
    keep = ("id", "doc_id", "title", "page", "text", "char_start", "char_end")
    return {"entities": entities, "relations": [{**{k: r[k] for k in ("source", "target", "label")},
                                                  "passage": {k: r["passage"].get(k) for k in keep}} for r in rels],
            **stats}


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


THEME_QUERY = "main findings results conclusions we show"
SCREEN_QUERY = "abstract objective aim study design participants population setting method"


def review_themes(project_id: str, doc_ids: list[str], allow_cloud: bool = False, per_doc: int = 3) -> dict:
    """Themes across the given documents and the gaps between them (workflow §9). Representative passages come
    from each document's own top hits, so one long document can't crowd out the rest."""
    store, reranker = _engine()
    passages = [p for d in doc_ids for p in hybrid_search(store, reranker, project_id, [THEME_QUERY], per_doc, [d])]
    evidence = label(passages)
    found = lit.themes(evidence, store.embedder.embed([e["text"] for e in evidence]), allow_cloud) if evidence else []
    used = {i for t in found for i in t["evidence_ids"]}
    return {"themes": found, "gaps": lit.gaps(found, len(doc_ids), allow_cloud),
            "evidence": [_public(e) for e in evidence if e["evidence_id"] in used], "sources": len(doc_ids)}


def screen_document(project_id: str, doc_id: str, title: str, inclusion: list[str], exclusion: list[str],
                    allow_cloud: bool = False) -> dict:
    """Include / exclude / unsure for one document against the review's criteria, with the passage it rests on."""
    store, reranker = _engine()
    evidence = label(hybrid_search(store, reranker, project_id, [SCREEN_QUERY, " ".join(inclusion + exclusion)], 4, [doc_id]))
    out = lit.screen(title, evidence, inclusion, exclusion, allow_cloud)
    by_id = {e["evidence_id"]: e for e in evidence}
    return {**{k: v for k, v in out.items() if k != "evidence_id"},
            "evidence": _public(by_id[out["evidence_id"]]) if out["evidence_id"] else None}


__all__ = ["verify_claims", "route_question", "build_knowledge_graph", "check_fact", "review_themes", "screen_document", "extract_paper", "Cancelled", "IngestError", "configure", "ingest_document", "ingest_pages", "delete_document", "search", "answer",
           "answer_stream", "plan_research", "run_research"]
