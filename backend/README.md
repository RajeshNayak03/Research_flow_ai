# ResearchFlow backend (Phase 2)

FastAPI + SQLite. Retrieval and answers come from `../ai_engine`, every model call goes through `../llm_gateway`.
No Docker needed. API contract: `../docs/API_CONTRACT.md`. Workflow: `../docs/WORKFLOW.md`.

## Run (Windows, PowerShell)
```powershell
cd backend
python -m venv .venv; .venv\Scripts\Activate.ps1
# GPU (RTX 3050): install PyTorch with CUDA first, using the command from https://pytorch.org/get-started/locally/
pip install -r requirements.txt
copy .env.example .env      # add GEMINI_API_KEY (optional) and your Qwen model name from `ollama list`
uvicorn app.main:app --port 8000
```
Keep Ollama running. The first upload downloads the BGE embedding and reranker models (about 3 GB) from Hugging Face.
If Windows Smart App Control blocks a package's DLL ("An Application Control policy has blocked this file"), install an
older version of just that package in the venv. On the dev laptop these worked: `sqlalchemy==2.0.36 pymupdf==1.24.14
scikit-learn==1.5.2 litellm==1.65.0`. If the GPU runs out of memory with Qwen loaded, set `RF_DEVICE=cpu` in `.env`.
Then run the frontend (`cd ..\frontend; npm run dev`) and open http://localhost:3000.

## Production switches (off by default)

Each part of the production stack (workflow §14) is used only when its variable is set; see the end of `.env.example`.
With none set, the app runs as before: SQLite, background threads, no scanning or tracing.

- **PostgreSQL**: `DATABASE_URL=postgresql+psycopg://…`. On start the app runs the Alembic migrations in
  `backend/migrations` instead of `create_all`. The backend tests pass against PostgreSQL 16. After changing a model
  in `app/db.py`, add a migration: `cd backend && alembic revision --autogenerate -m "what changed"`. The test
  `test_migrations_build_exactly_the_models` fails until you do.
- **Job queue**: `RF_QUEUE=celery` plus `REDIS_URL` sends ingestion, planning, research runs, graph builds, screening
  and reviews to a worker (`cd backend && celery -A app.worker worker --concurrency 2`). Only registered job
  functions can run, and a research run on a worker sees a cancel through the database within 2 s. The worker and the
  API must share a Qdrant server (`RF_QDRANT_URL`), because embedded Qdrant locks its folder to one process.
- **Neo4j**: `NEO4J_URL` (+ user and password) keeps a copy of each project's graph in Neo4j, replaced after every
  build and document or project delete. The API still reads the graph from the database.
- **ClamAV**: `CLAMAV_HOST=host[:port]` scans every document and dataset upload with clamd before it is stored.
  Infected files get 422; while the scanner can't be reached, uploads get 503 instead of going through unscanned.
- **Langfuse**: `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` send one event per model call with the model, purpose,
  token counts, latency, fallback and errors. Prompts, documents and answers are never sent.

## Test
```powershell
python -m pytest -q
```
Tests use fake models, so they need neither Ollama, the BGE models nor a Gemini key.

Data (SQLite DB, Qdrant index, uploaded files) lives in `backend/data/`, which is git-ignored. Run a single server
process: embedded Qdrant locks its folder.
