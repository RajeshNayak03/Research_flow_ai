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

## Test
```powershell
python -m pytest -q
```
Tests use fake models, so they need neither Ollama, the BGE models nor a Gemini key.

Data (SQLite DB, Qdrant index, uploaded files) lives in `backend/data/`, which is git-ignored. Run a single server
process: embedded Qdrant locks its folder.
