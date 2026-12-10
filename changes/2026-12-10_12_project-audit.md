# ResearchFlow AI — Project audit against the Overview and the Workflow

| Field | Value |
|---|---|
| Change record | CR-0012 |
| Date | 2026-12-10 |
| Type | Read-only audit (no code changed) |
| Compared against | `docs/PROJECT_OVERVIEW.md`, `docs/WORKFLOW.md` (owner's workflow + approved notes), `changes/DECISIONS.md` |
| Code audited | Local folder `research_/` and GitHub `main` (PRs #1, #2, #3 were merged at 14:27 UTC on 2026-12-10, during this audit) |
| Status words | **Implemented** = works in code and has tests · **Partial** = some of it is built · **Sample UI** = screen exists on labelled fixture data, no backend · **Missing** = not built and not deferred · **Deferred (owner)** = left out by an approved owner decision, not a gap |

## 1. Summary

The P0 vertical slice in the Overview (§24) and the Workflow (§17) is built: sign in, project, upload a PDF, parse with page numbers, chunk, embed, index, hybrid search, rerank, and answer with page citations that open the exact passage. Deep research (plan, retrieve, synthesize, verify, bounded retry) runs as a LangGraph loop. The Gemini → local Qwen gateway with the privacy rule is built. All 52 automated tests pass on `main`.

**But nothing has run against a real model yet, and one bug will stop it the first time it does** (gap G-1 below). The tests use fake models, so they don't catch it.

**Owner action needed now:** you're installing "Qwen 7B". The backend's default is `ollama/qwen3:8b`. Set `LOCAL_MODEL` in `backend/.env` to the exact name `ollama list` shows (for example `ollama/qwen2.5:7b`). Otherwise every local call fails with "Local model not reachable".

### Tests run for this audit (fresh clone of `main`, 2026-12-10)

| Suite | Command | Result |
|---|---|---|
| ai_engine | `cd ai_engine && pytest -q` | 19 passed |
| backend | `cd backend && pytest -q` | 12 passed |
| llm_gateway + external_apis | `pytest -q llm_gateway/tests external_apis/tests` | 12 passed |
| frontend unit | `npm test` (vitest) | 9 passed |
| frontend types | `npx tsc --noEmit` | no errors |
| Real Gemini / Qwen / BGE models | — | **Not run** (no models in the audit environment) |
| Frontend production build, Playwright, accessibility | — | Not run in this audit |

## 2. Top gaps by priority

### P0: blocks the first real run

| ID | Gap | Evidence | Fix size |
|---|---|---|---|
| **G-1** | **Every real LLM call made by `ai_engine` crashes.** `ai_engine/ai_engine/llm.py:22` reads `c.fallback_used`, but the gateway's `Completion` has `fallback` (`llm_gateway/gateway.py`, class `Completion`). The model answers, then Python raises `AttributeError`. Reproduced on `main` with a stubbed model: `AttributeError: 'Completion' object has no attribute 'fallback_used'`. What the user would see: quick/document answers and deep research fail with "Something went wrong while answering"; query rewrite and planning fail silently (fall back to the raw question); claim checks all come back "unverified". | `ai_engine/ai_engine/llm.py:22`; tests swap in `set_llm(...)` fakes, so `_gateway()` is never exercised (`ai_engine/tests/conftest.py`, `backend/tests/conftest.py`) | One word: `c.fallback`. Add one test that calls `_gateway` with a stubbed `litellm.acompletion`. **Update: fixed with a test in PR #4 (open, not merged yet)** |
| **G-2** | **Default local model name doesn't match what's being installed.** `.env.example` and `llm_gateway/config.py` default to `ollama/qwen3:8b`. | `backend/.env.example`, `llm_gateway/config.py:15` | Config only: set `LOCAL_MODEL` |
| **G-3** | **Nothing has run on real models**, so retrieval quality, citation quality, latency and VRAM fit are unknown. On a 6 GB RTX 3050, Qwen 7B (4-bit, about 4.5–5 GB) plus `bge-m3` and `bge-reranker-v2-m3` in fp16 (about 1 GB each) likely exceeds VRAM. Ollama then moves layers to the CPU and gets slow. These sizes are estimates, not measurements. | `ai_engine/ai_engine/retrieval/models.py` (both BGE models load on CUDA when present) | Run once; if slow, try `RF_DEVICE=cpu` for the BGE models and compare |

**Suggested first-run order:** fix G-1 → set G-2 → `python llm_gateway/smoke.py` → upload one PDF and ask a document question → `python -m ai_engine.evaluation.run_eval` → record the real numbers in `changes/`.

### P1: workflow steps that are missing

| ID | Gap | Workflow / Overview reference | Evidence |
|---|---|---|---|
| G-4 | **Plan approval before deep research** (known). The real deep mode plans and runs straight away. A plan editor with "Approve and start research" exists, but only on the sample (non-live) path. | Workflow §2 node K, §4, §8 `awaiting_approval`, §12 "Approve plan and start run"; Overview §7, §8 | `frontend/.../research/[runId]/page.tsx:86` (sample only, `!live`); `ai_engine/agents/research.py` has no interrupt; `WORKFLOW.md` §C marks it "open" |
| G-5 | **Cancel stops only the browser.** The Cancel button aborts the fetch; the backend deep-research thread and any upload keep running and still spend model calls. No cancel endpoint. | Workflow §2 ("every stage enforces cancellation"), §8, §14; Overview `POST /research/{id}/cancel` | `components/LiveAnswer.tsx:73`; `backend/app/main.py` `_deep` starts a daemon thread with no stop flag |
| G-6 | **Research runs and plans aren't saved on the server.** Only the final messages are saved. Run status, plan, steps and claims live in the browser's local storage, so another browser or a cleared cache loses them, and a server restart mid-run loses the run. No durable checkpoint. | Workflow §8 (durable execution, checkpoints), §12, §13; Overview §11, §14 | `backend/app/db.py` has no run/plan/claim tables; `frontend/src/lib/store.ts` keeps sessions |
| G-7 | **Academic and web search aren't wired in.** OpenAlex, Crossref, arXiv, Semantic Scholar and web clients exist and are tested offline, but no answer path or agent calls them. Deep research only searches uploaded documents. | Workflow §2 node P, §9; Overview §8 node H, P1 checklist "Academic/web search" | `external_apis/academic.py`; no import of `external_apis` in `backend/` or `ai_engine/` |
| G-8 | **No export or report for real answers.** The report editor and Markdown/PDF export work only on sample data. A real answer can be copied, not exported. No reports API. | Workflow §10, §12; Overview REPORT/EXPORT, P1 "Report export" | `reports/[reportId]/page.tsx:20` ("Sample report"); `LiveAnswer.tsx` has Copy only; no `/reports` route in `main.py` |
| G-9 | **Benchmark not run, and the dataset is small.** The harness compares BM25, dense, hybrid and hybrid+rerank (good), but the dataset is 14 developer-written questions over 4 short notes. No numbers recorded yet. NDCG and Precision@K aren't computed. | Workflow §16, §17 gate "P1 retrieval benchmarked against baseline"; Overview §22; D-26 | `ai_engine/evaluation/dataset.jsonl` (14 lines), `metrics.py` (Recall@K, MRR, faithfulness only) |
| G-10 | **Follow-up questions have no conversation memory.** Each `/chat` call sends only the new message; earlier turns aren't used, so "what about the second paper?" won't resolve. | Workflow §4 ("resolve follow-up references from authorized memory"), §11 Memory; Overview §7 "asks follow-ups" | `backend/app/main.py` `chat()` → `answer_stream(pid, body.message, ...)` |

### P2: quality and hardening

| ID | Gap | Evidence |
|---|---|---|
| G-11 | No CI. Tests only run when someone runs them by hand. | no `.github/workflows/` on `main` |
| G-12 | The question text goes to Gemini for query rewrite and planning even when the project is local-only. This follows D-32 (which protects uploaded document text, not the user's question), but you may not expect it. Document text never goes. | `ai_engine/rag/rewrite.py`, `agents/research.py` `plan()` call `complete(...)` with default `private=False` |
| G-13 | No SSE replay. Events have ids, but the server ignores `Last-Event-ID`, so a dropped connection loses the answer in progress. | `backend/app/main.py` `sse()`; Workflow §12 |
| G-14 | Scanned PDFs are rejected (no OCR); DOCX cites everything as page 1. | `ai_engine/ingestion/parse.py` (marked `shortcut:`) |
| G-15 | No login rate limit and no per-user quotas. Low risk while it only runs on your laptop. | `backend/app/main.py` `login()` |
| G-16 | The Gemini counter on the Usage page also counts failed attempts, so it may show more than Google does. | `backend/app/main.py` `usage()` doesn't filter `Usage.ok` |
| G-17 | Planning documents the Overview and phase plan expect are missing: `CLAUDE.md`, `ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `SECURITY_POLICY.md`, `TESTING_STRATEGY.md`, `REQUIREMENT_TRACEABILITY.md`, `ACCEPTANCE_CRITERIA.md`. `docs/API_CONTRACT.md` and `AI_ENGINE_INTERFACE.md` partly cover the first two. | Overview §25; Workflow §17 traceability; README marks `CLAUDE.md` missing |
| G-18 | Stray file `ai_engine_bundle.tgz` in the local folder (not on GitHub). Safe to delete once you've checked you don't need it. | `research_/ai_engine_bundle.tgz` |

## 3. Feature matrix: Overview §6 capability families

| Family | Status | What exists | What's missing | Evidence |
|---|---|---|---|---|
| AUTH accounts | **Partial** (rest deferred) | Register, login, logout, `/me`, Argon2 hashes, hashed session tokens in httpOnly cookies, per-user ownership checks (404 for others' data), cross-user test | Account export and deletion, profile edit. OAuth, email verification, password-reset email, MFA, organizations and RBAC are **Deferred (owner, D-36, D-31)** | `backend/app/auth.py`, `main.py`; `test_users_cannot_see_each_others_data` |
| INPUT research inputs | **Partial** | Text questions; PDF, DOCX, TXT/MD upload, magic-byte check, 25 MB limit, SHA-256 dedupe | URLs, PPTX, CSV, Excel, JSON, images. Voice and code repos are deferred (P3) | `backend/app/ingest.py`, `ai_engine/ingestion/parse.py` |
| MODE research modes | **Partial** | Quick, document and deep are live | Academic, comparative, data, fact-check and technical are **Sample UI** | `frontend/.../[runId]/page.tsx:276` (`live` list), `lib/modes.ts` |
| PLAN research planning | **Partial** | LLM breaks the question into 2–4 sub-questions; progress streamed | Clarifying questions, editable plan, approval (G-4), estimates, saved plan versions | `ai_engine/agents/research.py` `plan()` |
| SEARCH source discovery | **Partial** | Clients for OpenAlex, Crossref, arXiv, Semantic Scholar and web, with offline tests | Not wired into answers (G-7); filters (date, peer review…) | `external_apis/academic.py` |
| DOC document intelligence | **Partial** | Page-exact parsing, chunk offsets, passage highlight in the viewer, Q&A over documents | OCR, tables/figures/equations, summaries, document comparison | `ai_engine/ingestion/`, `sources/[docId]/page.tsx` |
| PAPER academic extraction | **Sample UI** | Literature table on fixtures | Real metadata/method/findings extraction | `app/app/literature/page.tsx` (mock-data) |
| REVIEW literature review | **Sample UI** | Literature screen on fixtures | Themes, gaps, real reviews. Systematic review/PRISMA is deferred (P3) | same |
| CITE citations | **Partial** | Claim-level `[n]` citations, invalid ones stripped, exact page + span, "not grounded" status; APA/IEEE/MLA/Harvard/Chicago formatter in the frontend | BibTeX/RIS, duplicate detection, DOI checks, styles applied to real sources | `ai_engine/rag/citations.py`, `backend/app/rag.py`, `frontend/src/lib/citations.ts` |
| VERIFY evidence verification | **Implemented** (basic) | Number check (deterministic) + one LLM verdict per claim: supported, partial, contradicted, unsupported, unverified; unsupported claims removed and listed as limitations; bounded retry for weak claims | NLI model, primary/secondary source distinction, contradiction detection *across* sources | `ai_engine/agents/verify.py`, `research.py` `report()` |
| GAP research gaps | **Missing** | — | Everything | — |
| DATA analytics | **Sample UI** | Pearson/describe computed in the browser from a fixed sample dataset | Upload, sandboxed Python/SQL, real charts | `app/app/data/page.tsx`, `lib/stats.ts` |
| WORK workspace | **Partial** | Projects, documents, saved messages | Sessions/runs on the server (G-6), notes, bookmarks, memory management | `backend/app/db.py` |
| GRAPH knowledge graph | **Sample UI** | Interactive graph on fixtures | Entity/relation extraction, GraphRAG | `app/app/graph/page.tsx` |
| REPORT / EXPORT | **Sample UI** | Report editor and Markdown/print-PDF export on samples | Real reports, versions, DOCX/BibTeX… (G-8) | `reports/[reportId]/page.tsx` |
| TEAM collaboration | **Deferred (owner)** | — | P3; D-31 personal project | — |
| PREF personalization | **Partial** | Light/dark/system theme, text size, citation style picker (stored in the browser) | Language, reading level, server-side preferences | `app/app/settings/page.tsx`, `lib/store.ts` |
| MON monitoring | **Deferred** | — | P3 | — |

## 4. Feature matrix: Workflow sections

| Workflow § | Status | Notes and deviations | Evidence |
|---|---|---|---|
| §2 Master flow | **Partial** | Built: B→C→D→H→I→N→Q→R→S→T→U→V→W. Missing: clarification (F/G), plan approval (K/L), external tools in P, persisted report (X), export (Y) | — |
| §3 Identity | **Partial / Deferred** | Authorization is checked on every resource (good, matches "not only at login"). OAuth, MFA and the identity provider are deferred (D-36). Account export/deletion missing | `main.py` `own_project`, `own_doc` |
| §4 Input and planning | **Partial** | Mode chosen by the user, not classified automatically. Light model for plan/rewrite (matches "smaller model for simple tasks"). Document-only scope is never broadened to the web (matches) | `llm_gateway/gateway.py` `LIGHT_PURPOSES` |
| §5 Ingestion | **Implemented** (core) | Validate → hash/dedupe → store original → parse → chunk (400 words, 60 overlap, inside the 400–800 range) → embed → index → ready; status streamed over SSE. One collection per embedding model, so vectors never mix (matches). Deviation: in-process tasks, and interrupted uploads are marked failed on restart, not resumed (D-35). No OCR, no malware scan (D-36) | `ai_engine/ingestion/`, `retrieval/store.py`, `backend/app/ingest.py` |
| §6 Retrieval | **Implemented** | Query rewrite (multi-query) → BM25 + dense → RRF (k=60) → BGE cross-encoder → threshold filter → stable evidence ids. Funnel 50 → 20 → 8 (Workflow example: 100 → 50 → 20 → 8; tunable via env). Project filter before retrieval (matches). Deviation: BM25 is an in-memory index rebuilt per project (fine for a laptop, marked `shortcut:`). No date/metadata filters, no HyDE | `ai_engine/retrieval/hybrid.py`, `fusion.py`, `store.py`, `rag/rewrite.py` |
| §7 RAG strategies | **Partial** | Advanced, modular (injectable store/reranker/LLM), corrective (bounded refine loop), Self-RAG-inspired critique (claim check). Not built: GraphRAG, multimodal, hierarchical, temporal, federated | — |
| §8 Agent orchestration | **Partial** | LangGraph plan → retrieve → synthesize → verify → refine, bounded by `max_loops=2` and the recursion limit; concise status streamed, no hidden reasoning (matches). Missing: `awaiting_approval`, cancellation, checkpoints/resume, token/time budgets, parallel sub-tasks | `ai_engine/agents/research.py`, `engine.py` `run_research` |
| §9 External research | **Partial** | Clients and dedupe exist; not used by agents (G-7) | `external_apis/academic.py` |
| §10 Verification and citations | **Implemented** (basic) | Atomic sentence claims → linked evidence ids → number check + LLM verdict → keep/qualify/remove → citation ids validated. Never invents citations: invalid markers are stripped (matches). Missing: critic coverage step, claim–evidence table in the database, BibTeX/RIS | `ai_engine/agents/verify.py`, `rag/citations.py`, `rag/answer.py` |
| §11 Advanced (GraphRAG, data, multimodal, memory, MCP, monitoring) | **Sample UI / Missing** | Phase 3B, as the phase plan says | — |
| §12 API and progress | **Partial** | SSE with ordered ids; real progress events (no fake percentages, matches Overview §18); citations open the exact passage. Deviation: one `POST /chat` stream instead of plan → approve → run → subscribe; no replay (G-13); no cancel endpoint (G-5) | `backend/app/main.py`, `docs/API_CONTRACT.md` |
| §13 Storage | **Deviation (approved)** | SQLite + embedded Qdrant + files on disk instead of PostgreSQL/Redis/object storage (D-34). Foreign keys with cascade on; deleting a project or document also removes vectors and files (matches the deletion rule). No migrations (`create_all`, marked `shortcut:`) | `backend/app/db.py` |
| §14 Security and failure | **Partial** | Retrieved text goes into the prompt as evidence only; the privacy rule holds through fallback (tested); retries with backoff on Gemini, then local; plain error messages. Missing: rate limits/quotas, audit log, explicit prompt-injection test | `llm_gateway/gateway.py`, `test_cloud_allowed_routes_document_prompts_to_gemini_first` |
| §15 Cloud deployment | **Deferred (owner)** | No Docker, no public demo, deployment is Phase 4 (D-31, D-34, D-37). CI/CD is part of Phase 4 too, but a basic test workflow costs nothing now (G-11) | — |
| §16 Evaluation | **Partial** | Harness compares the 4 retrieval methods + faithfulness; honest labelling ("smoke benchmark, not human-validated"). Not run; dataset small (G-9) | `ai_engine/evaluation/` |
| §17 Gates | P0 gate: **Met in code, not proven on real models**; "basic deployment tested" deferred. P1 retrieval gate: built, **not benchmarked**. P1 agents gate: **not met** (planning not durable, no web/academic tools, no cancel, no export) | — |
| Notes §A Gateway and privacy routing | **Implemented** | Matches the table: documents → local unless the project allows cloud; no-document quick → Gemini then Qwen; plan/rewrite → light model; embeddings local; usage recorded; model badge and fallback reason shown | `llm_gateway/`, `backend/app/llm.py`, `LiveAnswer.tsx` |
| Notes §B Presentation | **Implemented** | Badge, `[n]` citations to highlighted span, "not grounded" status, claim-check list, Usage page with the Gemini daily count, plain errors | `LiveAnswer.tsx`, `app/app/usage/page.tsx` |

## 5. Overview P0–P2 checklist

| Item | Status |
|---|---|
| P0 Authentication and workspace | Implemented (simplified, D-36) |
| P0 PDF upload and parsing | Implemented |
| P0 Chunking and embeddings | Implemented (not run on real BGE yet) |
| P0 Vector database | Implemented (embedded Qdrant) |
| P0 Basic RAG QA | Implemented in code; **blocked by G-1 on real models** |
| P0 Citations and original passages | Implemented |
| P0 Research chat UI | Implemented |
| P0 Basic cloud deployment | Deferred (owner, Phase 4) |
| P1 BM25 and hybrid search | Implemented |
| P1 Cross-encoder reranking | Implemented |
| P1 Query rewriting/decomposition | Implemented (rewrite + sub-questions) |
| P1 Academic/web search | Partial (clients only, G-7) |
| P1 LangGraph planning | Partial (no approval, no checkpoint) |
| P1 Agentic RAG | Partial (fixed graph, bounded loop) |
| P1 Fact checking/contradictions | Partial (claim check yes; cross-source contradiction no) |
| P1 Literature reviews | Sample UI |
| P1 Report export | Sample UI (G-8) |
| P1 Retrieval/generation evaluation | Partial (harness built, not run, G-9) |
| P2 GraphRAG, multimodal, Python/SQL analysis, persistent memory, retraction checks | Sample UI or missing (Phase 3B) |
| P2 Model routing | Implemented (cloud/local + light model) |
| P2 Live agent progress | Implemented (real SSE steps) |
| P2 LLMOps/cost monitoring | Partial (usage table + page; no tracing) |
| P2 Secure cloud CI/CD | Deferred (Phase 4); CI missing (G-11) |

## 6. What follows the workflow well

- Honest labelling everywhere: sample screens say "sample", the benchmark says "not human-validated", and grounded answers with no valid citation are marked "not grounded".
- Deterministic code for the things the workflow says should be deterministic: ownership checks, citation id validation, number checks, RRF.
- The privacy rule is enforced in one place (`llm_gateway.targets`) and tested, including through fallback.
- Every `shortcut:` is commented with its limit and when to upgrade it.
- Deleting a project or document cleans up vectors and files too, not just database rows.

## 7. How strong the project is (honest assessment)

Checked against `docs/ResearchFlow_AI_WORKFLOW.md`, the main workflow file (D-39). It is byte-identical to the version this audit used.

### Technically

| Area | Strength | Why |
|---|---|---|
| Retrieval (§6) | **Strong** | Real BM25 + dense + RRF + cross-encoder rerank, query rewrite, evidence threshold, per-model collections. This is the part most "RAG projects" fake, and here it is real code with tests |
| Grounding and citations (§10) | **Strong** | Invented citations are stripped, answers without a valid citation are marked "not grounded", every citation opens the exact span on the page, claims are checked with a number check + LLM verdict |
| Model gateway and privacy (notes §A) | **Strong** | One place decides cloud vs local, fallback never leaks document text, usage recorded. A clear design story for interviews |
| Code quality | **Good** | Small modules, clear boundaries (backend / ai_engine / llm_gateway), 52 tests, every shortcut commented. Weak spot: tests fake the model, which is how G-1 slipped through |
| Agents (§8) | **Medium** | A real LangGraph loop with bounded retry, but a fixed graph: no plan approval, no cancel, no checkpoint/resume, no budgets, no external tools |
| Product breadth (§9, §11, reports, export) | **Weak** | About a third of the screens are labelled samples. Literature review, graph, data analysis and reports have no backend yet |
| Evaluation (§16) | **Weak today** | The harness is the right design, but there are no measured numbers. Without numbers, the "hybrid + rerank beats dense" claim can't go on a resume |
| Operations (§15) | **Deferred** | No CI, no Docker, no deployment, by owner decision. A free GitHub Actions test run would close the cheapest gap |

Against the workflow's own gates (§17): **P0 is met in code but not yet proven on real models.** P1 retrieval is built but not benchmarked. P1 agents are not met. P2 and P3 are mostly sample UI or deferred. That is normal for one day of work on a P0–P3 spec, and the order is right: the hard core (retrieval and grounding) came first.

### For a resume

Today it is a **strong, honest P0 + half of P1**. It is not yet a "full agentic research platform", and a reviewer who opens the repo will see the sample screens labelled as samples.

What you can claim once it runs on real models (after PR #4 and the Qwen setup):
- Built a hybrid retrieval pipeline (BM25 + BGE-M3 dense, RRF fusion, BGE cross-encoder reranking) with page-level citations that link to the exact source passage.
- Built a privacy-aware model gateway (Gemini free tier with local Qwen fallback via LiteLLM) that never sends uploaded documents to the cloud unless the project allows it.
- Built a LangGraph deep-research loop with claim-level verification and bounded corrective retrieval.

What you can't claim yet: any accuracy or speed numbers, web/academic research, GraphRAG, data analysis, deployment.

### What moves it from good to strong, in order of value for effort

1. Run it on Qwen + BGE, then run `run_eval` and **put the real numbers in the README**: the biggest single upgrade for a resume.
2. Grow the benchmark to about 50–100 questions on real papers (D-26 suggests public sets such as QASPER or SciFact; check their licences).
3. Plan approval + server-side cancel + saved runs (G-4, G-5, G-6): this completes the workflow's central deep-research path.
4. Wire OpenAlex/arXiv into deep research (G-7): the code is already there.
5. Markdown export of real answers (G-8) and a GitHub Actions test workflow (G-11): both small.
6. A 2-minute demo video, since there is no public demo (D-31).

## 8. Limitations of this audit

- No code was run against Gemini, Ollama/Qwen or the BGE models; G-1 was reproduced with a stubbed model.
- Frontend production build, Playwright and accessibility checks were not run here; Phase 1 records say the build passed on the owner's laptop.
- Screens were checked by reading code, not by clicking through them.
- VRAM figures in G-3 are estimates.
