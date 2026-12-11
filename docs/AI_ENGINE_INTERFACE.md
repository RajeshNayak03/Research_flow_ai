# AI engine interface (`ai_engine/`)

Contract between the backend (`backend/`) and the RAG + agents package (`ai_engine/`). The backend owns users, projects, uploads and authorization; `ai_engine` owns parsing, chunking, embeddings, the vector index, retrieval, cited answers and the research agents. LLM calls go through `llm_gateway.complete_with_meta` (gateway thread, see `docs/LLM_GATEWAY.md`).

## Rules

- **Authorization stays in the backend.** Every `ai_engine` call is filtered by `project_id`, but the backend must check that the signed-in user owns the project before calling.
- **One process owns the index.** Embedded Qdrant locks `RF_DATA_DIR/qdrant` to one process. Import `ai_engine` in the API process only (or a single worker), never in two processes at once.
- **Privacy.** Any prompt that contains uploaded text is sent with `private=True`, so it goes to local Qwen unless the project allows cloud (`allow_cloud=True`).
- **Citations.** Answers cite `[E#]` ids. Each id maps to one passage with `doc_id`, `page` (1-based), and `char_start`/`char_end` inside that page's text. Ids the model invents are removed and reported in `invalid_citations`; they are never returned as citations.
- All functions are synchronous. Run ingestion in a background task and iterate `answer_stream` in a threadpool.

## Functions

```python
import ai_engine

ai_engine.ingest_document(project_id, doc_id, path, title=None)
# -> {"doc_id", "pages", "chunks"}; PDF, DOCX, TXT, MD; raises ai_engine.IngestError(user-facing message)
# Re-ingesting the same doc_id replaces its chunks (idempotent).

ai_engine.delete_document(project_id, doc_id)

ai_engine.search(project_id, query, k=8, doc_ids=None, rewrite=False)
# -> [Evidence]

ai_engine.answer(project_id, question, allow_cloud=False, doc_ids=None)
# -> {"answer", "citations": [Evidence], "status", "model", "invalid_citations"}
# status: "answered" | "uncited" (model gave no valid citation; do not show as grounded) | "insufficient_evidence"
# model: {"provider", "model", "fallback", "fallback_reason"} or None when no LLM call was made

ai_engine.answer_stream(project_id, question, allow_cloud=False, doc_ids=None)
# generator of events:
#   {"type": "evidence", "items": [Evidence]}
#   {"type": "model", "provider", "model", "fallback", "fallback_reason"}
#   {"type": "delta", "text"}          # whole checked answer in one delta (no unchecked citation reaches the UI)
#   {"type": "done", ...same fields as answer()}

ai_engine.plan_research(question) -> list[str]   # 0-4 proposed sub-questions for the user to review ([] if no model answered)

ai_engine.run_research(project_id, question, on_event=None, max_loops=2, allow_cloud=False, doc_ids=None,
                       subquestions=None, cancel=None)
# subquestions: the approved plan (the planner is skipped); None = plan automatically.
# cancel: a threading.Event; once set, ai_engine.Cancelled is raised before the next step (a running model call finishes first).
# -> {"question", "status", "answer", "claims", "citations", "limitations", "loops", "model"}
# status: "completed" | "partial" (some claims removed or unverified) | "insufficient_evidence"
# on_event(dict) receives: {"type":"status","step":"plan|retrieve|synthesize|verify|refine","message"},
#   {"type":"plan","subquestions"}, {"type":"search","query"}, {"type":"evidence","count"}, {"type":"verification","supported","total"},
#   {"type":"done","status"}
```

`Evidence` = `{"evidence_id", "doc_id", "title", "page", "text", "char_start", "char_end", "score"}`.

Each claim in `run_research` = `{"text", "evidence_ids", "verdict", "reason"}`, verdict one of `supported`, `partial`, `contradicted`, `unsupported`, `unverified` (verifier unavailable).

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `RF_DATA_DIR` | `./data` | Qdrant files live in `RF_DATA_DIR/qdrant` |
| `RF_EMBED_MODEL` | `BAAI/bge-m3` | Changing it creates a new collection; re-ingest documents |
| `RF_RERANK_MODEL` | `BAAI/bge-reranker-v2-m3` | Cross-encoder |
| `RF_DEVICE` | auto | `cuda` or `cpu` |
| `RF_CHUNK_TOKENS` / `RF_CHUNK_OVERLAP` | 400 / 60 | Words per chunk and overlap |
| `RF_CANDIDATES` / `RF_RERANK_TOP` / `RF_FINAL_K` | 50 / 20 / 8 | Retrieval funnel |
| `RF_MIN_RERANK_SCORE` | -2.0 | Reranker logit below which a passage is ignored |

## Source discovery (CR-0016)

```python
ai_engine.ingest_pages(project_id, doc_id, title, pages)   # index already-extracted ai_engine.ingestion.Page list

ai_engine.run_research(..., discover=None)
# discover(query) -> {"doc_ids", "titles", "counts", "errors"}: a tool the caller supplies (backend/app/discover.py).
# Graph: plan -> discover -> retrieve -> synthesize -> verify -> (refine -> discover -> retrieve ...).
# The discover node calls it once per query (cancel is checked between queries), adds the new doc ids to a
# doc_ids-limited run, and emits {"type":"status","step":"discover"} and {"type":"sources",...} events.

from ai_engine import discovery
discovery.find(query, providers, filters, seen)   # -> (new usable records, {"counts", "errors"})
discovery.pages(record, full_text=False)          # -> (pages, used_full_text): open-access PDF if allowed, else abstract
discovery.provenance(record, used_full_text, query, retrieved_at)
discovery.keys(record)                            # dedupe identity: DOI and normalized title
```

Fetched text is cleaned (`discovery.clean`: control characters, instruction-like sentences) and the answer and verify prompts
tell the model that evidence is quoted data. PDFs come only from a provider's open-access link, over http(s) to public hosts
(checked on every redirect), ≤ 15 MB. Settings: `RF_DISCOVER_PER_PROVIDER` (5), `RF_DISCOVER_NEW_PER_QUERY` (4),
`RF_FULLTEXT_PER_RUN` (3).

## Evidence checks (CR-0017)

```python
ai_engine.run_research(...)
# Graph now ends: ... verify -> contradictions -> END. Result adds "contradictions": [{"topic", "sides": [{"evidence_id", "position"}]}]
# and its "citations" include the passages a contradiction points at.

ai_engine.check_fact(project_id, claim, on_event=None, allow_cloud=False, doc_ids=None, cancel=None, discover=None)
# -> {"question", "status": "completed", "verdict": "supported|contradicted|mixed|insufficient",
#     "evidence": [{"evidence_id", "relation": "supports|contradicts", "rationale"}], "citations": [Evidence], "limitations", "model"}

ai_engine.extract_paper(project_id, doc_id, title, allow_cloud=False)
# -> {"method"|"dataset"|"sample_size"|"results"|"limitations": {"value", "evidence": Evidence} | None}
```

All three ask the model once with `private=True` (passages may come from uploads) and check its answer in code
(`agents/evidence.py`): every evidence id must be a passage that was shown; a contradiction needs two different documents; a
fact-check passage counts as support only if every number in the claim appears in it; an extracted value is dropped if its
numbers are not in its passage. The fact-check label is computed by fixed rules: supports and contradicts → mixed, only
supports → supported, only contradicts → contradicted, neither → insufficient. If the model does not answer, the verdict is
insufficient and the limitation says the verifier failed.
