# ResearchFlow backend (Phase 2)

FastAPI + SQLite + embedded Qdrant + LiteLLM. No Docker needed. API contract: `../docs/API_CONTRACT.md`.

## Run (Windows, PowerShell)
```powershell
cd backend
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then add GEMINI_API_KEY (optional) and your Qwen model name
ollama pull bge-m3          # local embeddings
uvicorn app.main:app --reload --port 8000
```
Run the frontend (`cd ../frontend; npm run dev`) and open http://localhost:3000.

## Test
```powershell
python -m pytest -q
```
Tests use fake models, so they need neither Ollama nor a Gemini key.

Data (SQLite DB, Qdrant index, uploaded files) lives in `backend/data/`, which is git-ignored. Run one server process only:
embedded Qdrant locks its folder.
