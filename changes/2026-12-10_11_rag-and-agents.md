# CR-0011 — RAG pipeline and research agents (`ai_engine/`)

- **Date:** 2026-12-10
- **Type:** Feature (Phase 2/3A backend AI)
- **Status:** In review (pull request, branch `claude/project-thread-v4e8iw`)
- **Inputs:** `ResearchFlow_AI_WORKFLOW.md` sections 5–10 and 16; D-07, D-08, D-30; owner messages of 2026-12-10 (free stack, no Docker, Qwen fallback)

## What changed

New Python package `ai_engine/` with ingestion, local BGE embeddings, embedded Qdrant, BM25 + dense retrieval fused with RRF, BGE cross-encoder reranking, query rewriting, cited answers with exact page and character offsets, claim verification, a LangGraph research workflow with bounded retry loops, and a small evaluation harness (Recall@k, MRR, faithfulness). Interface for the backend in `docs/AI_ENGINE_INTERFACE.md`.

## Decisions taken while building (owner can change any of them)

| Topic | Choice | Why |
|---|---|---|
| Vector store | Embedded Qdrant (`QdrantClient(path=…)`) | No Docker on the laptop; same API as Qdrant server later |
| Sparse search | `rank-bm25` rebuilt in memory per project | Simplest real BM25; Qdrant sparse vectors are the upgrade path for large projects |
| Embedding / reranker | `BAAI/bge-m3`, `BAAI/bge-reranker-v2-m3` in fp16 on GPU | D-30; free; multilingual |
| Chunking | 400 words, 60 overlap, never across a page | Starting values from the workflow doc; page-exact citations |
| Parsing | PyMuPDF for PDF, python-docx for DOCX (page 1), TXT/MD as page 1 | Backend accepts DOCX; Docling and OCR left for later |
| Privacy | Prompts with uploaded text use `private=True` | Backend decision D-32 (local Qwen unless project allows cloud) |
| Streaming | Checked answer sent as one delta | No unverified citation ever reaches the screen |
| Verification | Deterministic citation-id and number checks, then one batched LLM judgement | Fallible LLM signal kept cheap for the Gemini free tier |

## Files

| Action | Path |
|---|---|
| Added | `ai_engine/` (package, `pyproject.toml`, `README.md`, `tests/`) |
| Added | `ai_engine/ai_engine/evaluation/corpus/*.md`, `dataset.jsonl` (14 questions, developer-written) |
| Added | `docs/AI_ENGINE_INTERFACE.md` |
| Updated | `.gitignore` (Python caches, `data/`) |

## Tests run

- `pytest ai_engine/tests`: **19 passed** (Linux container, Python 3.13), with fake embedder, reranker and LLM.
- Not run: the real BGE models and the LLM gateway. The build container cannot download PyTorch or model weights, and the gateway is on another branch. Real retrieval and faithfulness numbers must come from `python -m ai_engine.evaluation.run_eval --llm` on the owner's laptop; none are claimed here.

## Limitations

- No OCR for scanned PDFs (clear error instead); no table/figure extraction; no Docling yet.
- BM25 index lives in memory and is rebuilt after each change to a project.
- Reranker scores from different sub-questions are compared directly when choosing research evidence.
- Evaluation set is a 14-question smoke test, not the 100–300 question human-validated benchmark (D-26).
- PyMuPDF is AGPL-3.0 (D-17 still pending).
