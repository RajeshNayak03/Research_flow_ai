# ResearchFlow AI

Evidence-grounded agentic AI research platform (personal portfolio project).
**Status:** Phases 1 to 3 built and merged (frontend, backend, model gateway, RAG, research agent, literature review, knowledge graph, data analysis). Phase 4 (CI and Docker) is in review. What's still left against the workflow is listed in `changes/`.

## Folder layout

```text
Research_flow_ai/   (local folder: research_/)
  README.md                  this file
  docs/                      all specification documents (.md); main workflow: docs/ResearchFlow_AI_WORKFLOW.md
    PROJECT_OVERVIEW.md
    ResearchFlow_AI_Master_Specification.md
    UI_UX_REQUIREMENTS.md     design authority
    prompts/                  owner's prompts for the formal documents (baseline content)
      TECH_STACK_PROMPT.md
      SYSTEM_REQUIREMENTS_PROMPT.md
      USER_REQUIREMENTS_PROMPT.md
  frontend/                  Next.js application (see frontend/README.md)
  backend/                   FastAPI API (see backend/README.md; contract in docs/API_CONTRACT.md)
  ai_engine/                 ingestion, OCR, hybrid retrieval, RAG, research agent, evaluation (see ai_engine/README.md)
  llm_gateway/               Gemini with local Qwen fallback; document text stays local unless allowed
  external_apis/             OpenAlex, Crossref, arXiv, Semantic Scholar, web search, retraction checks
  changes/                   every change, decision and planning record
    README.md  CHANGELOG.md  DECISIONS.md
    2026-12-10_01_gap-analysis.md
    2026-12-10_02_requirements-inventory.md
    2026-12-10_03_proposed-phase-plan.md
    2026-12-10_05_phase1-frontend.md
    2026-12-10_06_llm-recommendation.md
    screenshots/
```

## Evaluation

Measured on 152 questions, 26 of them with no answer in the notes (RTX 3050 laptop, 2026-12-13). Hybrid + BGE reranker reaches Recall@5 0.980, MRR 0.972 and NDCG@5 0.962, against MRR 0.869 for BM25 and 0.890 for dense alone. Full table, set-up and limits: [`ai_engine/README.md`](ai_engine/README.md#evaluation-results).

## Run with Docker (whole app)

Needs Docker Desktop (Windows: WSL 2 backend). From the repository root:

```bash
cp backend/.env.example backend/.env   # optional: add GEMINI_API_KEY and your Qwen model name
docker compose up --build
```

Open http://localhost:3000. The backend talks to the Ollama already running on your computer
(`host.docker.internal:11434`). To run Ollama in a container instead: `OLLAMA_BASE=http://ollama:11434 docker compose --profile ollama up --build`,
then `docker compose exec ollama ollama pull qwen2.5:7b`.

With the production switches on (PostgreSQL, a Celery worker with Redis, a Qdrant server, Neo4j and ClamAV virus scanning):
`docker compose -f docker-compose.yml -f docker-compose.full.yml up --build`. Put `POSTGRES_PASSWORD` and `NEO4J_PASSWORD`
in a `.env` file next to `docker-compose.yml`; the built-in defaults are for a local demo only.

Data (database, index, uploads) and the BGE models (~3 GB, downloaded on first upload) live in Docker volumes, so they
survive restarts; `docker compose down -v` deletes them. The image uses CPU PyTorch; GPU in Docker is not set up yet,
so run the backend natively (below) when you need the RTX 3050.

## Public demo link (Cloudflare Tunnel)

Gives the app a free public HTTPS address while your laptop runs it (decision D-15; no Cloudflare account needed):

```bash
docker compose --profile tunnel up --build -d
docker compose --profile tunnel logs tunnel   # look for https://<random-words>.trycloudflare.com
```

Before sharing the link, set `COOKIE_SECURE=true` in `backend/.env` (the link is HTTPS) and restart. Anyone with the
link can sign up and use your Gemini quota and laptop; per-user daily quotas (`QUOTA_*` in `.env.example`) limit that.
The address changes on every start and works only while the laptop and Docker are on. Stop it with
`docker compose --profile tunnel stop tunnel`.

## Backups

`backend/backup.py` copies the whole data folder (database, uploads, datasets, search index, research checkpoints) into
one `.tar.gz`. It is safe while the app runs. Restoring is tested in `backend/tests/test_backup.py`.

With Docker, from the folder with `docker-compose.yml` (PowerShell or bash):

```bash
# back up (app may keep running)
docker compose run --rm --no-deps -v ${PWD}:/backup backend python backup.py create /backup/researchflow-backup.tar.gz
# restore (replaces the current data)
docker compose stop backend
docker compose run --rm --no-deps -v ${PWD}:/backup backend python backup.py restore /backup/researchflow-backup.tar.gz --force
docker compose start backend
```

Without Docker: `cd backend` then `python backup.py create ../researchflow-backup.tar.gz` (restore: stop uvicorn first).

Full stack (`docker-compose.full.yml`): the database lives in PostgreSQL and the index in the Qdrant server, so back up
those too: `docker compose -f docker-compose.yml -f docker-compose.full.yml exec -T postgres pg_dump -U researchflow -Fc researchflow -f /tmp/db.dump`
then `docker compose ... cp postgres:/tmp/db.dump .`, and copy the `qdrant` volume while the stack is stopped. Neo4j is a
projection of the database and needs no backup.

## Run the backend

See `backend/README.md` (Python 3.11+, Ollama for local models; no Docker needed).

## Run the frontend

Needs Node.js 20.9+.

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:3000.

GitHub: https://github.com/RajeshNayak03/Research_flow_ai.
