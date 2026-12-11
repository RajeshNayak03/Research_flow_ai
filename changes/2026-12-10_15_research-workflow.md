# CR-0015 — Deep research workflow: plan approval, Cancel, saved runs, live steps

- **Date:** 2026-12-10
- **Type:** Feature (Phase 3, workstream 1: research workflow)
- **Status:** In review (branch `claude/project-thread-36mrgk`)
- **Inputs:** `docs/ResearchFlow_AI_WORKFLOW.md` (plan approval, task progress, cancel); audit CR-0012; owner message of 2026-12-10 ("lets build the research workflow (agents)")

## What changed

| Area | Change |
|---|---|
| Plan approval | Deep research now stops after planning. The agent proposes 2-4 sub-questions; the user edits, reorders, removes or adds them (up to 8), then approves or cancels. The approved plan replaces the planner's (`run_research(subquestions=...)`); the main question is always searched too |
| Cancel | `POST /research/{id}/cancel` marks the run cancelled at once and sets a `threading.Event`; the agent checks it before every step and between searches, raises `Cancelled`, and its result is discarded |
| Saved runs | New table `research_runs` (question, documents, status, plan, events, result, error). Runs open from any browser; the project page lists them from the server |
| Resume | Reload or a second tab replays saved events, then follows live ones (SSE with `Last-Event-ID`). After a server restart a running run goes back to plan review with its plan kept; cancelled or failed runs can run their plan again |
| Live progress | Real agent events (plan, each search query, evidence count, writing, claim checks, re-search rounds) shown as steps; no percentages, no scripted fixture |
| Local model JSON | `LOCAL_MODEL` now uses litellm's `ollama_chat/` route. With `ollama/`, every JSON request to Qwen (fallback planning, query rewriting, claim checks, re-search queries) failed with `KeyError: 'name'` inside litellm, so every claim showed "verifier unavailable". The gateway's error now shows the real exception instead of "not reachable" |
| API | `/research` endpoints (see `docs/API_CONTRACT.md`); `POST /chat` keeps quick and document modes only |

## Decisions taken while building (owner can change any of them)

| Topic | Choice | Why |
|---|---|---|
| Pause point | Plan saved in SQLite; approval starts the agent with that plan | Survives restarts with no new dependency. LangGraph's own interrupt + checkpointer needs `langgraph-checkpoint-sqlite`, whose newer versions pull a native extension that Smart App Control may block. Cost: a run cut off mid-way restarts from its approved plan, not from the last step |
| Cancel granularity | Between steps | A model call already running (up to a minute on local Qwen) can't be interrupted; the UI shows Cancelled at once and the result is thrown away |
| Workers | In-process threads (D-35) | No Redis/Celery without Docker; one user |
| Other modes | Academic, comparative, technical, data keep their labelled sample screens | Their backends are later workstreams |

## Files

| Action | Path |
|---|---|
| Updated | `ai_engine/ai_engine/agents/research.py`, `engine.py`, `__init__.py`, `tests/test_agents.py` |
| Updated | `llm_gateway/config.py`, `llm_gateway/gateway.py`, `backend/.env.example`, `docs/LLM_GATEWAY.md`; laptop `backend/.env` (backup kept) |
| Updated | `backend/app/db.py`, `backend/app/main.py`, `backend/tests/test_api.py` |
| Added | `frontend/src/components/ResearchRun.tsx` (plan editor, live steps, result) |
| Updated | `frontend/src/lib/api.ts`, `lib/modes.ts`, `components/LiveAnswer.tsx`, `app/app/research/new/page.tsx`, `app/app/projects/[id]/page.tsx`, `app/app/projects/[id]/research/[runId]/page.tsx` |
| Updated | `docs/API_CONTRACT.md`, `docs/AI_ENGINE_INTERFACE.md` |

## Tests (actual results)

- Container: ai_engine 22 passed; llm_gateway 8 passed; backend 15 passed; frontend 9 passed, `tsc` clean, `next build` OK.
- Laptop (real models, before the `ollama_chat/` fix): backend 15 passed, ai_engine 21 passed. Live run: Gemini proposed the plan in 2.1 s; after approval with an edited plan the run finished in 144 s on local `qwen2.5:7b` (no fallback). Cancel answered in 0.05 s and the run stayed cancelled with no result saved. Killing the server mid-run and restarting returned the run to plan review with its 3 sub-questions. In the browser the project page listed both runs from the server and the run page replayed all saved steps, the answer, claim checks and sources.
- That live run showed every claim as "verifier unavailable" and spent two extra search rounds on it. A probe found the cause: litellm's `ollama/` route fails on every JSON request. Calling Qwen through `ollama_chat/` returned valid "supported" verdicts 3 times out of 3.
- Laptop after the fix (owner approved editing `backend/.env`; `.bak-before-ollama-chat` backups kept): same live test finished in 65.7 s instead of 144.2 s, claim verdict `supported`, answer status `completed`, no re-search rounds; Cancel answered in 0.03 s; backend 15 passed.

- Taking screenshots in the browser showed the live steps list stuck at "Starting" while the server had 9 events: the Next.js proxy gzip-buffered the event stream. SSE responses now send `Cache-Control: no-cache, no-transform`, which the proxy's compression skips.
- Screenshot of the plan review: `screenshots/20-plan-review.jpg`.

## Limitations

- Re-search rounds still use the whole weak claim, including its `[E1]` marker, as the query, and a verifier failure ("unverified") also triggers a re-search. Both are in `agents/research.py`, which the source-discovery thread is now editing; left to that branch to avoid conflicts.
- Elapsed time and cost estimates are not shown.
