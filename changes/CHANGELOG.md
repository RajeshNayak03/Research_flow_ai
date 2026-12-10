# Changelog

Newest first. Every change to the project folder or repository is listed here.

## 2026-12-10

### CR-0011 — RAG pipeline and research agents

New `ai_engine/` package: ingestion with page provenance, local BGE embeddings, embedded Qdrant, BM25 + dense with RRF, BGE reranker, cited answers, claim verification, LangGraph research loop and an evaluation harness. Record: `2026-12-10_11_rag-and-agents.md`.

| Action | From | To |
|---|---|---|
| Added | — | `ai_engine/`, `docs/AI_ENGINE_INTERFACE.md`, `changes/2026-12-10_11_rag-and-agents.md` |
| Updated | `.gitignore` | Python caches and `data/` ignored |

### CR-0007 — LLM decision changed to the Gemini free tier

The owner chose the Google Gemini API (free tier) as the main LLM because the budget is $0. Local Qwen 7B/8B via Ollama stays as the fallback, and BGE embeddings and reranker run locally, all behind LiteLLM.

| Action | From | To |
|---|---|---|
| Updated | `changes/DECISIONS.md` | D-06 marked SUPERSEDED; new D-30 (Gemini free tier + local Qwen + BGE) APPROVED |
| Updated | `changes/2026-12-10_06_llm-recommendation.md` | rewritten for the Gemini decision; the Claude plan kept as an optional later option |

### CR-0006 — Phase 1 closed and pushed to GitHub; hardware and LLM recommendation

Owner said Phase 1 is complete and asked for the code to be pushed to GitHub. They supplied laptop specs and asked which LLM models to use.

| Action | From | To |
|---|---|---|
| Pushed | `research_/` (without `node_modules`, `.next`, `.env*`) | `RajeshNayak03/Research_flow_ai`, branch `main` |
| Added | — | root `.gitignore` |
| Added | — | `changes/2026-12-10_06_llm-recommendation.md` |
| Updated | `changes/DECISIONS.md` | D-21 answered; D-28 and D-29 approved; D-06 revised recommendation |
| Updated | `README.md` | GitHub status |

Phase 1 ran on the owner's laptop (portable Node 24.24.0): 8/8 tests passed, the production build succeeded (23 routes), and the dev server answered on http://localhost:3000.

### CR-0005 — Phase 1 interactive frontend + new specification files

Owner asked to build Phase 1 now and supplied four specification files.

| Action | From | To |
|---|---|---|
| Added (owner upload, unchanged) | `UI_UX_REQUIREMENTS.md` | `research_/docs/UI_UX_REQUIREMENTS.md` — resolves the missing design authority (D-04, D-12) |
| Added (owner upload, unchanged; renamed for clarity and spelling) | `tech_stack.md` | `research_/docs/prompts/TECH_STACK_PROMPT.md` |
| Added (same) | `system reqirements.md` | `research_/docs/prompts/SYSTEM_REQUIREMENTS_PROMPT.md` |
| Added (same) | `user reqirements.md` | `research_/docs/prompts/USER_REQUIREMENTS_PROMPT.md` |
| Added | — | `research_/frontend/` (Next.js app, see `2026-12-10_05_phase1-frontend.md`) |
| Added | — | `research_/changes/2026-12-10_05_phase1-frontend.md` and `research_/changes/screenshots/` |
| Updated | `research_/README.md` | folder layout and how to run |
| Updated | `changes/DECISIONS.md` | D-04, D-12, D-27 status; new D-29 (dependencies) |

The three `*_PROMPT.md` files are prompts for writing `USER_REQUIREMENTS.md`, `SYSTEM_REQUIREMENTS.md` and `TECH_STACK.md`; they contain the owner's baseline content but are not the finished documents. Their baseline Part A/B matches the master specification.

Still missing: `CLAUDE.md`.

### CR-0004 — File organization (owner request: "every file need to be arranged properly")

Layout applied in `research_/` (no file deleted; one file moved, one copied in, new files added):

| Action | From | To |
|---|---|---|
| Moved | `research_/ResearchFlow_AI_Master_Specification.md` | `research_/docs/ResearchFlow_AI_Master_Specification.md` (content unchanged, SHA-256 `ac32c58a…a3a4a3`) |
| Added (copy of the owner's upload) | uploaded `PROJECT_OVERVIEW.md` | `research_/docs/PROJECT_OVERVIEW.md` (content unchanged, SHA-256 `71549185…e7e5d`) |
| Added | — | `research_/README.md` (folder index) |
| Added | — | `research_/changes/` (this folder and its files) |

Not created, because they must come from the owner: `CLAUDE.md`, `docs/UI_UX_REQUIREMENTS.md` (see D-04).
GitHub repository `RajeshNayak03/Research_flow_ai` checked: it is empty (no commits). Nothing pushed (D-28).

### CR-0003 — Proposed phase plan
Added `2026-12-10_03_proposed-phase-plan.md`. Status: proposed.

### CR-0002 — Requirements inventory
Added `2026-12-10_02_requirements-inventory.md`. Status: draft.

### CR-0001 — Gap analysis
Added `2026-12-10_01_gap-analysis.md` and `DECISIONS.md` (D-01 to D-28). Status: awaiting owner approval.
