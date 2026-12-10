# CR-0008 — Phase 2 proposal: backend + AI APIs (awaiting owner approval)

| Field | Value |
|---|---|
| Date | 2026-12-10 |
| Status | **PROPOSED — nothing built, nothing pushed until the owner approves** |
| Based on | `ResearchFlow_AI_WORKFLOW.md` (owner upload), CR-0003 phase plan, D-30 (Gemini + local Qwen + BGE via LiteLLM) |

To approve: reply **"approve all"**, or name the D-numbers you want changed and what you want instead.

## 1. What the workflow doc is missing

The workflow doc names "a model gateway" and "GPT/Claude/Gemini" in general terms, but it does not say:

- which model answers which task,
- what happens when the Gemini free quota runs out or the internet is down,
- where private uploaded documents are allowed to go,
- how the user sees which model answered.

These matter now because of one fact checked today: **on the Gemini free tier, Google may use prompts and responses to improve its products, and human reviewers may read them** (paid tier excluded). So a user's private PDF should not go to Gemini by default.

## 2. Proposed changes to the workflow (to be written into `docs/WORKFLOW.md`)

### 2.1 New section: Model gateway and privacy routing

```mermaid
flowchart TD
 A[Task from API or worker] --> B{Does the prompt contain private uploaded text?}
 B -->|Yes, cloud not allowed for this project| L[Local Qwen via Ollama]
 B -->|No, or owner allowed cloud| C{Gemini available and under quota?}
 C -->|Yes| G[Gemini Flash free tier]
 C -->|No: 429, timeout, offline| L
 G --> R[Answer + model label + token usage]
 L --> R
 R --> U[Shown to user with a model badge]
```

- One gateway (LiteLLM) for every LLM call. Code never calls Gemini or Ollama directly, so Claude or another provider can be added later by config.
- Fallback never crosses the privacy rule: if private text is in the prompt and cloud is not allowed, the call goes to Qwen or fails with a clear message; it never silently goes to Gemini.
- Embeddings (`bge-m3`) always run locally, so document text is never sent out just to be indexed.
- Every answer records model, provider, tokens, latency and whether fallback happened (feeds the Usage page and later evaluation).

### 2.2 Task-to-model table (Phase 2)

| Task | Default model | Fallback |
|---|---|---|
| Answer from uploaded documents (document mode) | Local Qwen 7B/8B | none (error if Ollama is off) |
| Quick answer with no private text | Gemini Flash (free) | Local Qwen |
| Chat title / short summaries | Gemini Flash-Lite (free) | Local Qwen |
| Embeddings | Local `bge-m3` | none |
| Reranking | not in Phase 2 (moves to 3A with hybrid search) | — |

Exact Gemini model IDs and rate limits are read from Google AI Studio on the day we wire it up, because they change often.

### 2.3 How it looks to users

- A small **model badge** on every answer: "Gemini · cloud" or "Qwen · on your device", plus "fallback used" when it happened.
- A per-project setting: **"Allow cloud AI to read my uploaded documents"**, off by default, with a one-line warning about the free-tier data terms.
- The Usage page shows today's Gemini requests used against the free daily limit, and local calls separately.
- Clear messages instead of silent failure: "Gemini daily limit reached, switched to local Qwen (slower)", "Local model is not running, start Ollama".

## 3. Proposed Phase 2 scope

**In Phase 2 (first real vertical slice):**
1. FastAPI backend in `backend/`, with Pydantic models and OpenAPI generated from real routes.
2. Accounts: register, login, logout with secure cookies (Argon2 passwords). One personal workspace per user.
3. Projects CRUD.
4. Upload PDF, DOCX, TXT → validate type and size → parse with page numbers → chunk (about 500 tokens, 80 overlap) → embed with `bge-m3` → store in Qdrant with a user filter.
5. Ask a question in quick or document mode → retrieve top passages → answer with citations that point to the exact page and passage. Citations can only reference retrieved chunk IDs.
6. Live progress over SSE for uploads and answers, replacing the Phase 1 mock events.
7. Model gateway exactly as in section 2.
8. Frontend switched from mock data to the real API for these screens (login, projects, sources, composer, answer + evidence viewer, usage).
9. Tests: unit, API, cross-user access, privacy-routing tests (private text never reaches the Gemini adapter), a retrieval smoke test.

**Moved to Phase 3A (with agents and advanced retrieval):** plan approval, deep/academic/comparative modes, web and academic search, BM25 + hybrid + reranking, claim verification, reports and exports.

## 4. Decisions needing your answer

| ID | Question | Options | Recommendation | Why |
|---|---|---|---|---|
| D-31 | Who will use ResearchFlow? | (a) mainly you on your laptop, plus a public demo for recruiters later; (b) many real users from day one | **(a)** | Keeps auth and tenancy simple but real; matches $0 |
| D-32 | Private uploaded documents | (a) local Qwen only, with an opt-in per project to allow Gemini; (b) always local; (c) Gemini allowed by default | **(a)** | Free-tier data may be reviewed by Google; opt-in keeps the choice with the user |
| D-33 | Phase 2 scope | (a) section 3 as written; (b) also include web search and plan approval now | **(a)** | One solid slice first; agents belong to Phase 3 as you listed |
| D-34 | Local infrastructure | (a) Docker Desktop running PostgreSQL + Qdrant + Redis; (b) no Docker: SQLite + Qdrant embedded mode, switch to Postgres later | **(a) if Docker Desktop is installed or you're OK installing it**, otherwise **(b)** | Docker matches the spec and Phase 4; (b) gets you running fastest on Windows |
| D-35 | Background jobs in Phase 2 | (a) simple database-backed job table run by one worker process; Celery + Redis arrive in 3A for long agent runs; (b) Celery + Redis now (D-09) | **(a)** | Phase 2 jobs are short (parse, embed); Celery on Windows needs extra work |
| D-36 | Deferred safety extras | Postpone to Phase 4: ClamAV virus scan, email verification and password reset (Mailpit), Google/GitHub login. Phase 2 keeps type, size and magic-byte checks | **Postpone** | ClamAV is heavy on Windows; none of these change the core product |
| D-37 | Public demo and local models | Free hosts cannot run Qwen. (a) The public demo uses Gemini only, with sample public documents and no private uploads; your laptop keeps the full local setup; (b) decide in Phase 4 | **(a), confirmed in Phase 4** | Honest and $0; affects how the demo is presented to recruiters |
| D-38 | Workflow doc | Save your workflow as `docs/WORKFLOW.md` with section 2 added and a Phase 2 status column; original text kept | **Yes** | You asked for the workflow to be filled in |

## 5. What you need to do (only when we start building)

1. Get a free key from Google AI Studio and put it in `backend/.env` as `GEMINI_API_KEY=...` (never in chat or git).
2. Confirm Ollama is running and tell me the exact Qwen model name (`ollama list`).
3. Tell me whether Docker Desktop is installed (D-34).
