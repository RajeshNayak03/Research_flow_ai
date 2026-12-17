# Changelog

Newest first. Every change to the project folder or repository is listed here.

## 2026-12-17

### CR-0025 — Load test, test report, user manual

`backend/loadtest.py`; `docs/TEST_REPORT.md` (all suites, benchmarks, load test: 50 concurrent users, 0 errors); `docs/USER_MANUAL.md`. Record: `2026-12-17_25_phase4-reports.md`.

### CR-0024 — Public demo link through a Cloudflare quick tunnel (D-15)

Owner chose the Cloudflare tunnel from the laptop for the public demo. `docker compose --profile tunnel up` adds a `cloudflared` container that prints a free `https://….trycloudflare.com` link to the frontend. README "Public demo link" covers `COOKIE_SECURE=true` and the quotas. Not tested from the cloud sandbox (Cloudflare is blocked there).

| Action | File |
|---|---|
| Updated | `docker-compose.yml` (`tunnel` profile), `README.md`, `changes/DECISIONS.md` (D-15 approved) |

### CR-0023 — Security tests and report

Route-table sweeps prove every API route needs a login and refuses another user's ids; tests for prompt injection, cookie flags and SSRF (metadata address, IPv6, numeric hosts, redirects). `docs/SECURITY_REPORT.md` lists controls, evidence and known gaps. Record: `2026-12-17_23_security-tests.md`.

### CR-0022 — Backups with a tested restore

`backend/backup.py` backs up and restores the data folder (safe while the app runs); a test restores into a fresh folder and checks the account, project and document come back; a restore drill passed on the Docker stack. Record: `2026-12-17_22_backups.md`.

| Action | From | To |
|---|---|---|
| Added | — | `backend/backup.py`, `backend/tests/test_backup.py`, `changes/2026-12-17_22_backups.md` |
| Updated | `README.md`, `.gitignore`, `.dockerignore` | "Backups" section; backups never committed |

### CR-0021 — Phase 4: whole app in Docker Compose

Dockerfiles for backend and frontend and a `docker-compose.yml` that starts the app with one command; data and models persist in volumes; Ollama stays on the host by default, or runs in a container with `--profile ollama`. `docker-compose.full.yml` turns on PostgreSQL, the Celery worker, Qdrant server, Neo4j and ClamAV. Record: `2026-12-17_21_docker-compose.md`. Decision D-52.

| Action | From | To |
|---|---|---|
| Added | — | `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, `docker-compose.full.yml`, `.dockerignore`, `changes/2026-12-17_21_docker-compose.md` |
| Updated | `README.md` | "Run with Docker" section |

## 2026-12-15

### CR-0020 — Email confirmation and password reset removed (D-51)

The owner took email out of scope. Removed the confirm-email and reset-password endpoints, their pages and the "Forgot password?" link, the "not confirmed yet" line in Settings, the SMTP settings and their tests. MFA, audit log and quotas are unchanged.

| Action | File |
|---|---|
| Removed | `frontend/src/app/{verify,recover,reset}/page.tsx` |
| Updated | `backend/app/{account,main,config,db}.py`, `backend/.env.example`, `backend/tests/test_account.py`, `frontend/src/components/AuthForm.tsx`, `frontend/src/app/app/settings/page.tsx`, `frontend/src/lib/api.ts`, `docs/API_CONTRACT.md`, `changes/DECISIONS.md` |

## 2026-12-11


### CR-0019 — Real citation manager; laptop test of evidence and reports

The citation manager now lists every processed source with APA or IEEE references from real metadata, gaps, citation counts and duplicate warnings, and exports BibTeX/RIS (`/projects/{pid}/references`). Record: `2026-12-11_19_reference-library-and-laptop-test.md`.

### CR-0018 — Evaluation benchmark with measured results

66-question benchmark (up from 14) comparing BM25, dense, hybrid and hybrid+rerank on Recall@5, MRR, latency and faithfulness, run on the owner's laptop. Hybrid+rerank: Recall@5 0.977, MRR 0.955. Results are in `ai_engine/README.md`. Record: `2026-12-11_18_evaluation-benchmark.md`. Decision D-50.

| Action | From | To |
|---|---|---|
| Added | — | 10 corpus notes, `ai_engine/ai_engine/evaluation/results/`, `changes/2026-12-11_18_evaluation-benchmark.md` |
| Updated | `evaluation/run_eval.py`, `dataset.jsonl`, `tests/test_evaluation.py`, `ai_engine/README.md`, `README.md` | see the record |

### CR-0017 — Evidence checks and report export

Contradiction detection in deep research, fact-check mode (supported / contradicted / mixed / insufficient with evidence), a real paper comparison table on the Literature review screen, and report export from completed runs to PDF, Word, Markdown, HTML, BibTeX and RIS with APA or IEEE references. Record: `2026-12-11_17_evidence-and-reports.md`. Decisions D-46 to D-49.

| Action | From | To |
|---|---|---|
| Added | — | `ai_engine/ai_engine/agents/evidence.py`, `backend/app/export.py`, `changes/2026-12-11_17_evidence-and-reports.md` |
| Updated | agent graph, `/research` API, `Document`, report, reports, literature, run and answer screens | see the record |

## 2026-12-10

### CR-0016 — Source discovery: papers and web in deep research, Academic mode

Deep research can search OpenAlex, Crossref, arXiv, Semantic Scholar and (opt-in) the web; Academic mode searches papers only. Fetched papers become project documents with provenance and are cited like uploads; filters for year, preprints, peer review and domain. Also fixes found in laptop runs: 8k context for local Qwen, raw reranker scores, refine loop. Record: `2026-12-10_16_source-discovery.md`. Decisions D-43 to D-45.

| Action | From | To |
|---|---|---|
| Added | — | `ai_engine/ai_engine/discovery.py`, `backend/app/discover.py`, `backend/smoke_discovery.py`, `changes/2026-12-10_16_source-discovery.md` |
| Updated | agent graph, `/research` API, `Document`, provider clients, gateway, reranker, composer and source viewer | see the record |

### CR-0015 — Deep research workflow

Plan approval before research, a real server-side Cancel, research runs saved on the server (resume after reload or restart) and live progress from real agent steps. Record: `2026-12-10_15_research-workflow.md`.

| Action | From | To |
|---|---|---|
| Added | — | `frontend/src/components/ResearchRun.tsx`, table `research_runs`, `/research` API |
| Updated | `POST /chat` deep mode | moved to `/research` |

### CR-0014 — First real run, Gemini test, faster cloud fallback

Phase 2 ran end to end on the laptop: real Qwen 2.5 7B document answers with correct page citations (PR #4 fixes), and real Gemini answers with fallback to Qwen on Google 503s. Cloud timeout/retries lowered so an overloaded Gemini falls back in ~40s (D-40). `.env.example` now matches the laptop's Qwen model.

### CR-0013 — Main workflow file saved

Owner named `ResearchFlow_AI_WORKFLOW.md` the main workflow file (D-39). Byte-identical to the version audited in CR-0012 and to the copy inside `docs/WORKFLOW.md`, so the audit stands unchanged.

| Action | From | To |
|---|---|---|
| Added (owner upload, unchanged) | `ResearchFlow_AI_WORKFLOW.md` | `docs/ResearchFlow_AI_WORKFLOW.md` (SHA-256 `6b27da06…cba6ff`) |
| Updated | `docs/WORKFLOW.md`, `README.md`, `changes/DECISIONS.md` | point to the main file; D-39 |

### CR-0012 — Project audit against the Overview and Workflow

Read-only audit of `main` against `docs/PROJECT_OVERVIEW.md` and the workflow: `changes/2026-12-10_12_project-audit.md`. Its blocking bug (G-1, gateway fallback flag) and the first-run fixes are merged in PR #4.

### CR-0011 — RAG pipeline and research agents

New `ai_engine/` package: ingestion with page provenance, local BGE embeddings, embedded Qdrant, BM25 + dense with RRF, BGE reranker, cited answers, claim verification, LangGraph research loop and an evaluation harness. Record: `2026-12-10_11_rag-and-agents.md`.

| Action | From | To |
|---|---|---|
| Added | — | `ai_engine/`, `docs/AI_ENGINE_INTERFACE.md`, `changes/2026-12-10_11_rag-and-agents.md` |
| Updated | `.gitignore` | Python caches and `data/` ignored |

### CR-0010 — Model gateway and external API clients

LiteLLM gateway (Gemini free tier first, local Qwen fallback, uploads local-only) and free academic/web search clients, with offline tests. See `2026-12-10_10_llm-gateway.md` and `docs/LLM_GATEWAY.md`.

| Action | From | To |
|---|---|---|
| Added | — | `llm_gateway/`, `external_apis/`, `docs/LLM_GATEWAY.md`, `changes/2026-12-10_10_llm-gateway.md` |

### CR-0009 — Phase 2 backend and API (branch `claude/project-thread-n2je9p`)

Owner answered the CR-0008 questions (D-31, D-34, D-36, D-37) and asked to build Phase 2 in parallel threads. This record covers the backend/API thread.

| Action | From | To |
|---|---|---|
| Added | — | `backend/` FastAPI app: accounts (one per email), projects, PDF/DOCX/TXT upload with page-exact chunks, cited answers over SSE, model routing (Gemini → local Qwen, uploads local-only by default), usage; 11 API tests |
| Added | — | `docs/API_CONTRACT.md` |
| Updated | `frontend/` | login, sign-up, projects, sources, document viewer, composer, quick/document answers and usage use the real API; other modes stay labelled samples until Phase 3 |
| Added | — | `changes/2026-12-10_08_phase2-proposal.md` (CR-0008) |
| Updated | `changes/DECISIONS.md` | D-31 to D-38 |
| Merged | PR #1 (`llm_gateway/`, `external_apis/`) and PR #2 (`ai_engine/`) into this branch | conflicts in `CHANGELOG.md` and `.gitignore` resolved by keeping both sides |
| Updated | `backend/` | uses `ai_engine` for ingestion, hybrid retrieval, cited answers and deep research, and `llm_gateway` for model calls and usage; adds `mode: "deep"` with claim checks |
| Updated | `frontend/` | deep research is live (progress, claim checks, limitations); citations open the page with the exact span highlighted |
| Added | — | `docs/WORKFLOW.md` (D-38) |

### CR-0008 — Phase 2 proposal

Model gateway and privacy routing, Phase 2 scope and decisions D-31 to D-38. See `2026-12-10_08_phase2-proposal.md`.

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
