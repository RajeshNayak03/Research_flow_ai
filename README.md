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
