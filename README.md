# ResearchFlow AI

Evidence-grounded agentic AI research platform (personal portfolio project).
**Status:** Phase 1 (frontend) complete; Phase 2 (backend, model gateway, basic RAG) in progress.

## Folder layout

```text
Research_flow_ai/   (local folder: research_/)
  README.md                  this file
  CLAUDE.md                  MISSING — owner to supply (development rules)
  docs/                      all specification documents (.md); main workflow: docs/ResearchFlow_AI_WORKFLOW.md
    PROJECT_OVERVIEW.md
    ResearchFlow_AI_Master_Specification.md
    UI_UX_REQUIREMENTS.md     design authority
    prompts/                  owner's prompts for the formal documents (baseline content)
      TECH_STACK_PROMPT.md
      SYSTEM_REQUIREMENTS_PROMPT.md
      USER_REQUIREMENTS_PROMPT.md
  frontend/                  Next.js application (see frontend/README.md)
  backend/                   Phase 2 FastAPI API (see backend/README.md; contract in docs/API_CONTRACT.md)
  changes/                   every change, decision and planning record
    README.md  CHANGELOG.md  DECISIONS.md
    2026-12-10_01_gap-analysis.md
    2026-12-10_02_requirements-inventory.md
    2026-12-10_03_proposed-phase-plan.md
    2026-12-10_05_phase1-frontend.md
    2026-12-10_06_llm-recommendation.md
    screenshots/
```

Later phases add `backend/`, `ai_engine/`, `ingestion/`, `workers/`, `evaluation/`, `infrastructure/` and `tests/` when approved (layout from `docs/PROJECT_OVERVIEW.md` §25).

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

GitHub: https://github.com/RajeshNayak03/Research_flow_ai (Phase 1 pushed 2026-12-10).
