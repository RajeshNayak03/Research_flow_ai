# ResearchFlow AI — Proposed Phase Plan

| Field | Value |
|---|---|
| Change record | CR-0003 |
| Date | 2026-12-10 |
| Status | PROPOSED — AWAITING OWNER APPROVAL (D-01, D-02, D-05) |
| Based on | Owner's chat instructions; `PROJECT_OVERVIEW.md` §24; Master Spec §34–35, §45; gap analysis CR-0001 |

## 1. The owner's request and what it leaves open

The owner asked for: **Phase 1 frontend; Phase 2 backend + LLM API integration; Phase 3 agentic AI, RAG and advanced retrieval; Phase 4 deployment.** The owner said "3 phases" but listed four. This plan assumes **four phases** (D-01).

Both project documents put the first vertical slice (upload PDF → parse → chunk → embed → retrieve → answer with page citations) at the very start, and both list basic cloud deployment in the P0 MVP. The plan below keeps the owner's order and fills the gaps:

- **Basic RAG moves into Phase 2**, so Phase 2 ends with a grounded, cited answer instead of a plain chatbot (C-07).
- **Phase 3 is split into 3A and 3B**, so the advanced work has an approval gate halfway through (C-09).
- **Phase 2 ends with a local `docker-compose` deployment**, which satisfies "deployable foundation"; public hosting and hardening stay in Phase 4 (C-06).
- **Evaluation starts in Phase 3A**, because hybrid search and re-ranking must be justified by measurements (C-08).
- **P3 enterprise features are written down as deferred**, not dropped (D-05).

Security, accessibility, tests and documentation run through every phase (overview §24: "build security, UI foundations and tests throughout").

## 2. Phase 0 — Planning and approval (now)

| Deliverable | Status |
|---|---|
| Gap analysis (CR-0001) | Done, awaiting review |
| Requirements inventory (CR-0002) | Done, awaiting review |
| This phase plan (CR-0003) | Done, awaiting review |
| Decision log (`DECISIONS.md`) | Awaiting owner decisions |
| File organization (CR-0004) | See `CHANGELOG.md` |
| `CLAUDE.md`, `UI_UX_REQUIREMENTS.md` | **Missing — owner to supply (D-04)** |

**Exit gate:** D-01 to D-05 approved; `CLAUDE.md` and `UI_UX_REQUIREMENTS.md` supplied or drafting approved.

## 3. Phase 1 — Frontend

**Goal:** A complete, original, accessible frontend for the P0 experience, running on typed mock data that follows a written API contract.

**Planning documents written first (each logged in `changes/`):**
`UI_UX_REQUIREMENTS.md` (reconciled), `API_SPECIFICATION.md` draft (OpenAPI, including the SSE event schema), `TECH_STACK.md` (frontend section), `ACCEPTANCE_CRITERIA.md` (Phase 1), `TESTING_STRATEGY.md` (frontend), `REQUIREMENT_TRACEABILITY.md`.

**Build scope:**

- Project scaffold: Next.js (App Router) + TypeScript + Tailwind + approved component library (D-11).
- Design system: approved tokens (D-12), typography, light/dark/system themes, text-size control, Lucide icons, motion primitives, reduced-motion path.
- State components for every UI state in UI-17 (empty, loading, processing, partial success, error, offline, permission denied, rate limited, cancelled, timeout, retry, unsupported device).
- Marketing: landing with the "Research Observatory" 3D hero (lazy WebGL over a static poster that is the LCP element), features, how it works, use cases, about.
- Auth screens: login, register, recovery, verification, onboarding (mocked).
- App shell: three-pane workspace (collapsible nav with MS §24 items, centre content, resizable evidence panel), mobile navigation and evidence drawers.
- Dashboard, projects, research composer with mode selection (unavailable modes visibly marked as later), results view with inline citations, evidence inspector, PDF evidence viewer with passage highlight, source/document library, plan editor and execution timeline driven by **mock SSE events labelled as mock**, report editor shell, profile/preferences/privacy.
- Mock layer generated from the OpenAPI draft so Phase 2 replaces mocks without changing components.

**Out of scope for Phase 1:** screens for 3A/3B/deferred features (citation manager, academic search, literature review, comparisons, contradiction/gap views, knowledge graph, data analysis, usage, collaboration, monitoring, admin). They are built with their backend.

**Exit gate:** Phase 1 acceptance criteria met; Playwright E2E and accessibility checks pass; Core Web Vitals measured on landing and workspace and recorded honestly.

## 4. Phase 2 — Backend, LLM integration and basic RAG (P0 MVP)

**Planning documents first:** `SYSTEM_REQUIREMENTS.md`, `ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `API_SPECIFICATION.md` (final for P0), `SECURITY_POLICY.md`, `RAG_PIPELINE.md` (basic), `ACCEPTANCE_CRITERIA.md` (Phase 2).

**Build scope:**

- FastAPI + Pydantic modular backend (presentation/API, domain services, storage, adapters separated).
- PostgreSQL schema with workspace-scoped tenancy, migrations; Redis; object storage (MinIO or filesystem behind an interface).
- Backend-owned authentication (D-10): register, login, logout, sessions, Argon2 hashing, email verification and password reset via Mailpit (D-22), optional Google/GitHub OAuth.
- Projects, sessions, messages, notes, bookmarks, feedback, audit events; basic account deletion.
- LLM gateway (LiteLLM) with the approved provider (D-06); streaming responses; prompt files versioned in the repo.
- Upload pipeline: type/size validation, ClamAV scan, PDF/DOCX/TXT parsing with page provenance, content-hash deduplication, document versions, processing status.
- URL ingestion through an SSRF-safe fetcher.
- Chunking (one default strategy), local embeddings (D-07), Qdrant dense index (D-08) with mandatory tenant filter.
- Quick and document modes: retrieve → answer with claim-level citations to exact passages and pages; citations only reference retrieved chunk IDs.
- Celery + Redis job queue (D-09) with real SSE progress events replacing Phase 1 mocks; cancellation.
- Rate limiting and quotas.
- `docker-compose.yml` bringing up the whole stack locally.
- Tests: unit, API, retrieval smoke tests, cross-tenant access tests, injection and SSRF tests.

**Exit gate:** first vertical slice works end to end in the browser; P0 acceptance criteria met; first-response latency measured.

## 5. Phase 3A — Advanced retrieval, agents and verification (P1)

- Evaluation harness and benchmark dataset (D-26); baseline numbers for dense-only first.
- BM25 sparse retrieval (D-08), hybrid search with RRF, cross-encoder re-ranking, tuned candidate funnel; measured comparison keyword vs dense vs hybrid vs hybrid + rerank.
- Query understanding: intent, rewriting, expansion, decomposition, multi-query, HyDE (retrieval aid only), temporal constraints, follow-up resolution.
- LangGraph supervisor with typed tools, PostgreSQL checkpointer, budgets (steps/tokens/time), cancellation, resumable jobs, plan generation, editable plan and approval.
- Web search (D-13) and academic adapters: OpenAlex, Crossref, arXiv, PubMed, Semantic Scholar; caching and polite rate limits.
- Deep, academic, comparative, fact-check and technical modes.
- Claim extraction, NLI verification, numerical checks, credibility rubric, contradiction detection, uncertainty disclosure; bounded corrective loop.
- Paper metadata extraction, evidence tables, literature review, gap analysis.
- Citation styles (CSL), BibTeX, duplicate references, citation validation.
- Reports with full structure, editing and versions; exports Markdown, PDF, BibTeX (D-20).
- Tracing with Langfuse (D-16); token/latency/cost tracking.
- Screens: citation manager, academic search, literature review, paper comparison, contradiction and gap views, usage.

**Exit gate:** measured benchmark comparison published in the repo; P1 acceptance criteria met; agentic run bounded and cancellable.

## 6. Phase 3B — Differentiators (P2)

- Knowledge graph: entity/relation extraction with provenance, Neo4j (D-14), GraphRAG retrieval, 3D graph with 2D and list fallbacks.
- Multimodal: OCR, tables, figures, equations with page/region references; PPTX, CSV/Excel, JSON inputs.
- Data mode: sandboxed Python/SQL, EDA, statistics, charts from real computation.
- Model routing; semantic/episodic memory with inspect/correct/delete; full cross-store deletion; account data export.
- Retraction and correction checks; source-independence checks; PII redaction.
- MFA (TOTP); exports DOCX, RIS, HTML, PPTX, CSV, Excel.
- Evaluation dashboard.

**Exit gate:** P2 acceptance criteria met; regression benchmark not worse than 3A.

## 7. Phase 4 — Deployment and hardening

- Hosting target per D-15; container images for every service; secrets management; TLS.
- GitHub Actions: lint, type check, tests, dependency scanning, image build; regression gate on the benchmark.
- Separate dev/test/prod configuration; health checks; backups with a tested restore; rollback procedure.
- Load test on the named environment with restated NFRs (D-25); Core Web Vitals re-measured.
- Documentation pages, legal pages (no compliance claims), user manual, security and test reports, demo video, presentation.
- Terraform for the chosen target if approved.

**Exit gate:** reproducible deployment from a clean clone; all reports reflect measured results only.

## 8. Deferred with approval (P3 / optional)

Organizations, teams and full RBAC; SSO; collaboration (shared workspaces, comments, annotations, task assignment, activity); continuous monitoring and notifications; MCP integrations; federated retrieval; multilingual research and translation; systematic review workflow (PRISMA); voice input and TTS; repository ingestion; enterprise sources; fine-tuning/LoRA; technical article. These stay in the requirements inventory and can be pulled into any phase by an owner decision.

## 9. Proposed for removal (needs approval)

- Subscription management (AUTH-11): no billing in a personal project (D-24).
- Real-time collaborative editing (TEAM-05): the overview already omits it (D-23).

## 10. Mapping to the source roadmaps

| This plan | Overview §24 phases | Master Spec §34 weeks | Priority |
|---|---|---|---|
| 1 Frontend | 7 (part), "UI foundations throughout" | 1–2 (frontend) | P0 UI |
| 2 Backend + LLM + basic RAG | 1, 2 | 1–4, 13–14 (auth, queues) | P0 |
| 3A Retrieval, agents, verification | 3, 4, 5, 9 (evaluation) | 5–10, 15–16 (evaluation) | P1 |
| 3B Differentiators | 6, 7 (reports/3D graph) | 11–12 | P2 |
| 4 Deployment | 8, 9 (docs/demo) | 13–16 | P0 deploy + P2 CI/CD |
| Deferred | P3 | — | P3 |
