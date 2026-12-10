# ResearchFlow AI — Planning Gap Analysis

| Field | Value |
|---|---|
| Change record | CR-0001 |
| Date | 2026-12-10 |
| Type | Planning (no application code written) |
| Status | AWAITING OWNER APPROVAL |
| Inputs reviewed | `PROJECT_OVERVIEW.md` (uploaded, 418 lines, read in full); `ResearchFlow_AI_Master_Specification.md` (was in `research_/`, now `research_/docs/`; 279 lines, read in full; byte-identical to the uploaded copy, SHA-256 `ac32c58a…a3a4a3`) |
| Inputs referenced but not found | `CLAUDE.md`, `UI_UX_REQUIREMENTS.md`, and all 21 files of the planned `docs/` set (see §2) |
| Related records | `2026-12-10_02_requirements-inventory.md`, `2026-12-10_03_proposed-phase-plan.md`, `DECISIONS.md` |

This record is the result of reading both available project documents end to end and cross-referencing them against each other and against the owner's instructions given in the project chat. Nothing here authorizes implementation. Every recommendation is a proposal until the owner marks the matching decision APPROVED in `DECISIONS.md`.

Owner context taken into account (from the project chat, 2026-12-10):

- This is a personal resume/portfolio project, not a client project. Paid services and budget are not a concern to plan around; free and local tools are preferred.
- Requested work organization: Phase 1 frontend; Phase 2 backend plus LLM API integration; Phase 3 agentic AI, RAG and advanced retrieval; Phase 4 deployment. The owner said "3 phases" but listed four (see D-01).
- A GitHub repository will be shared later. Pushes, branches and merge-conflict handling are expected from then on.
- The LLM provider and API key are not known yet.
- A separate folder must store all changes. This record lives in that folder (`research_/changes/`).

---

## 1. Summary of findings

1. **The two governing documents named everywhere are missing.** `PROJECT_OVERVIEW.md` says to "follow `CLAUDE.md`" (§26) and that "detailed design authority is `UI_UX_REQUIREMENTS.md`" (§18). Neither file exists in `research_/`. The overview itself says (§30) that it was consolidated from "available `CLAUDE.md` and `UI_UX_REQUIREMENTS.md`", so these files existed somewhere when the overview was written. Development cannot be "strictly compliant with CLAUDE.md" until the file is supplied. They are listed as missing; they have not been invented.
2. **No document is marked approved.** The overview calls itself "Proposed" and says "detailed approved specifications take precedence over this overview". The master spec calls itself the "project baseline" but also says the full scope is "aspirational" and must be validated. Neither carries an approval mark, so there is currently no approved specification to take precedence. An authority order needs the owner's sign-off (D-03).
3. **The owner's 4-phase plan conflicts with both documents' roadmaps.** The overview has 9 phases with the full-stack workspace at phase 7 and deployment at phase 8; the master spec has a 16-week plan with frontend in weeks 1–2 and auth/cloud in weeks 13–14. The owner's plan puts frontend first and deployment last, and does not say where basic RAG, evaluation, GraphRAG, multimodal, data analysis, collaboration or monitoring go. A mapping is proposed in `2026-12-10_03_proposed-phase-plan.md` (D-01, D-02).
4. **The scope was written for a five-person student team over 16+ weeks; it is now a solo project.** Both documents assume five roles. The full feature set (19 capability families, 13 RAG variants, 12 agent roles, collaboration, monitoring, SSO, fine-tuning) is far beyond one person plus an assistant. Without an explicit MVP line and a written deferral list, the "do not skip any approved feature" rule and the "do not overengineer / YAGNI" rule pull in opposite directions (D-05).
5. **The documents assume AWS and paid managed services; the owner wants free/local.** ECS Fargate, RDS, ElastiCache, CloudFront/WAF, SQS, Secrets Manager and Bedrock are not free. The deployment target, the LLM provider and the web-search provider must be chosen with that preference in mind (D-06, D-13, D-15).
6. **Many capabilities have no tool chosen at all.** Email delivery, malware scanning, the code-execution sandbox, the NLI model for verification, the web search API, the PDF viewer, the rich-text report editor, graph visualization, export libraries and the retraction data source are required by the requirements but appear in neither stack table (§5).
7. **A licensing issue is hidden in the stack.** PyMuPDF is AGPL-3.0 and Neo4j Community is GPL-3.0. That is fine for a public open-source portfolio repository, but it constrains the project's own licence and any closed deployment (D-17).
8. **The proposed design tokens contradict the design goal.** The palette (`#F8FAFC`, `#FFFFFF`, `#4338CA`, `#0F172A`, `#0B1120`, `#111827`, `#A5B4FC`, `#F1F5F9`) is essentially Tailwind's default slate/indigo scale, and Inter is the most common SaaS typeface. The overview simultaneously demands "not a generic AI-generated SaaS template" and "editorial typography". This needs a design decision, ideally from the missing `UI_UX_REQUIREMENTS.md` (D-12).
9. **Frontend-first needs a contract-first approach.** Building Phase 1 UI before the backend is fine, but only if the API contract and event schema are written first and the UI runs on clearly labelled mock data. Otherwise Phase 2 will force rework, and "progress reflects actual backend events, never fake percentages" cannot be honoured.

---

## 2. Missing documents

### 2.1 Governing documents referenced by the overview

| Document | Referenced in | Role stated | Status | Impact |
|---|---|---|---|---|
| `CLAUDE.md` | Overview §1, §26, §30; owner's instruction | Development rules Claude must follow strictly | **MISSING** | Blocks "strict compliance". Until supplied, the governance rules in overview §26 and §25 are the only working rules. |
| `UI_UX_REQUIREMENTS.md` | Overview §1, §18, §30 | "Detailed design authority" | **MISSING** | Blocks a fully specified Phase 1 (frontend). Only the summary in overview §18 and master §24 is available. |
| `PROJECT_OVERVIEW.md` | Owner's message | Central overview | Uploaded, but was not in `research_/` | A copy has been placed in `research_/docs/` so the folder is self-contained (CR-0004 in `CHANGELOG.md`). |

### 2.2 Planned documentation set (overview §25)

None of these exist. They are the expected outputs of planning, not inputs. The master spec currently stands in for the first three as a combined PRD/SRS/architecture.

| File | Exists | Partial source today | Needed before |
|---|---|---|---|
| `docs/USER_REQUIREMENTS.md` | No | Master Part A | Phase 1 |
| `docs/SYSTEM_REQUIREMENTS.md` | No | Master Part B | Phase 2 |
| `docs/UI_UX_REQUIREMENTS.md` | No | Overview §18, master §24 | Phase 1 |
| `docs/PROJECT_RULES.md` | No | Overview §26 | Phase 1 |
| `docs/ARCHITECTURE.md` | No | Overview §15, master §7 | Phase 2 |
| `docs/TECH_STACK.md` | No | Overview §16, master §21, §44 | Phase 1 (frontend part), Phase 2 (rest) |
| `docs/DEVELOPMENT_ROADMAP.md` | No | Overview §24, master §34 (conflicting) | Phase 1 |
| `docs/AI_WORKFLOW.md` | No | Overview §8, §11 | Phase 3 |
| `docs/RAG_PIPELINE.md` | No | Overview §9–10, master §9–14 | Phase 2 (basic) / Phase 3 |
| `docs/AGENT_ARCHITECTURE.md` | No | Overview §11, master §15–16 | Phase 3 |
| `docs/DATABASE_SCHEMA.md` | No | Overview §17, master §22 (entity list only) | Phase 2 |
| `docs/API_SPECIFICATION.md` | No | Overview §17, master §23 (route list only) | **Phase 1** (mocks depend on it) |
| `docs/SECURITY_POLICY.md` | No | Overview §20, master §27 | Phase 2 |
| `docs/TESTING_STRATEGY.md` | No | Overview §22, master §31 | Phase 1 |
| `docs/EVALUATION_METRICS.md` | No | Overview §22, master §29–30 | Phase 3 |
| `docs/ACCEPTANCE_CRITERIA.md` | No | None (no criteria exist anywhere) | Each phase start |
| `docs/REQUIREMENT_TRACEABILITY.md` | No | `2026-12-10_02_requirements-inventory.md` is a first draft | Phase 1 |
| `docs/PROJECT_STATUS.md` | No | None | Phase 1 |
| `docs/DECISIONS.md` | No | `changes/DECISIONS.md` (this folder) | Now |
| `docs/CHANGELOG.md` | No | `changes/CHANGELOG.md` (this folder) | Now |
| `README.md` | No | None | Repository creation |

**Observation:** No acceptance criteria exist anywhere in either document. The overview's definition of done (§29) requires "approved acceptance criteria are met", so every feature currently has no way to be "done". Acceptance criteria must be written per phase before that phase's coding starts.

---

## 3. Contradictions and inconsistencies between documents

Each item names both sources, the conflict and a proposed resolution. "OV" is `PROJECT_OVERVIEW.md`; "MS" is the master specification; "Owner" is the owner's chat instructions.

### 3.1 Authority and status

| # | Conflict | Sources | Proposed resolution |
|---|---|---|---|
| C-01 | OV says approved detailed specs take precedence over it; MS says it is the baseline; neither is marked approved. | OV §1, OV header; MS preamble, MS provenance | Adopt the authority order in D-03 and mark MS as the approved requirements baseline once the owner signs off on the inventory. |
| C-02 | OV claims to consolidate `CLAUDE.md` and `UI_UX_REQUIREMENTS.md`, but those files are not available, so OV cannot be verified against them. | OV §30 | Owner supplies both files (D-04). Until then, treat OV §18 and §26 as the provisional versions of their content. |

### 3.2 Phasing, roadmap and priorities

| # | Conflict | Sources | Proposed resolution |
|---|---|---|---|
| C-03 | Number of phases: owner said "3 phases" but listed 4; OV has 9; MS has 8 two-week blocks. | Owner; OV §24; MS §34 | Confirm 4 phases (D-01). |
| C-04 | Frontend timing: Owner = Phase 1; OV = "full-stack workspace, reports, premium design and 3D" in phase 7 of 9; MS = "frontend" in weeks 1–2 but "reports" in weeks 11–12. | Owner; OV §24; MS §34 | Phase 1 builds the design system, layout shell, all P0 screens and the 3D landing on mocks; screens for later features are built in the phase that delivers their backend (D-02). |
| C-05 | Authentication timing: OV phase 1 includes an "authentication baseline"; MS puts auth in weeks 13–14; Owner's plan does not mention auth; P0 MVP in both lists auth. | OV §24; MS §34, §35 | Auth UI in Phase 1 (mocked), real auth in Phase 2. |
| C-06 | Deployment timing: Owner puts deployment last (Phase 4); both P0 MVP lists include "basic cloud deployment" / "deployable foundation"; OV says "build security… throughout". | Owner; OV §24; MS §35 | Phase 2 ends with a reproducible local `docker-compose` deployment (satisfies "deployable foundation"); public hosting and CI/CD hardening in Phase 4 (D-02). |
| C-07 | Where basic RAG lives: Owner's Phase 2 is "backend + LLM API"; Phase 3 is "RAG and advanced retrieval". But the first vertical slice in both documents (upload PDF → parse → chunk → embed → retrieve → answer with page citations) is P0. A Phase 2 that ends with an ungrounded LLM chat would contradict "not merely an LLM chatbot" (MS §1). | Owner; OV §24; MS §45 | Basic RAG with page citations goes in Phase 2; Phase 3 is hybrid/reranking/agents/verification and beyond (D-02). |
| C-08 | Evaluation timing: OV puts evaluation and LLMOps in phase 9 (last); MS puts evaluation in weeks 5–6 alongside hybrid search. Owner's plan does not mention it. Hybrid search and reranking cannot be justified without a benchmark. | OV §24; MS §34 | Evaluation harness starts in Phase 3 together with hybrid retrieval. |
| C-09 | Unassigned features: Owner's 4 phases do not mention GraphRAG, multimodal, data analysis, memory, collaboration, monitoring, MCP, multilingual, SSO, fine-tuning. | Owner; OV §24 P2/P3; MS §35 | Split Phase 3 into 3A (retrieval + agents + verification) and 3B (P2 differentiators); P3 enterprise features recorded as DEFERRED WITH APPROVAL (D-02, D-05). |
| C-10 | Team assumption: both docs assume five members and a 16-week student schedule; the project is solo. | OV §24; MS §36 | Drop team-role planning; record "solo + Claude" in `DECISIONS.md`. |

### 3.3 Functional scope

| # | Conflict | Sources | Proposed resolution |
|---|---|---|---|
| C-11 | Subscription management: MS lists it under accounts; OV omits it. A personal project has no billing. | MS §5.1; OV §6 AUTH | Drop (D-24). Keep per-user usage statistics and quotas. |
| C-12 | MFA: OV lists MFA in the base AUTH family; MS lists MFA as "advanced". Email verification appears only in OV. | OV §6; MS §5.1 | Email verification + password reset in Phase 2; TOTP MFA in Phase 3B. |
| C-13 | Collaborative editing: MS §5.16 includes "collaborative editing"; OV TEAM omits it (shared workspaces, roles, comments, annotations, versions, tasks, activity only). Real-time co-editing needs CRDT infrastructure. | MS §5.16; OV §6 | Follow OV: no real-time co-editing; keep version history and comments as P3 (D-23). |
| C-14 | Export formats: OV EXPORT includes RIS; MS §5.15 export list omits RIS (though MS §5.9 mentions BibTeX/RIS). OV §30 says supported formats need confirmation. | OV §6; MS §5.9, §5.15 | Per-phase format list in D-20. |
| C-15 | Voice input: MS lists voice as a normal input; OV says "optional voice". TTS optional in both. | MS §5.2; OV §6 | Treat voice and TTS as optional, Phase 3B or later. |
| C-16 | Input collections: OV mentions "multiple sources and collections" and "authorized code repositories"; MS says "code/repositories". Neither defines a collection or how repository access is authorized. | OV §6; MS §5.2 | Define "collection" in the data model; repository ingestion deferred (P3) unless approved. |
| C-17 | Report structure: OV lists the same sections as MS; OV adds "approved versioning". Consistent; recorded so it is not lost. | OV §14; MS §5.15 | No conflict. |
| C-18 | Screen inventory: MS §24 lists 16 screens; OV §18 lists ~40, including landing/marketing/legal pages, onboarding, contradiction and gap views, paper comparison, monitoring, privacy. 3D appears only in OV. | MS §24; OV §18 | OV list is the superset; phase each screen (see inventory). 3D scope confirmed in D-11/D-12. |
| C-19 | Dashboard sidebar: MS gives a fixed sidebar (new research, home, projects, documents, library, graph, analytics, settings). OV describes a three-pane workspace (collapsible nav, centre content, resizable evidence panel) without a nav list. | MS §24; OV §18 | Use MS sidebar items inside OV three-pane layout, subject to `UI_UX_REQUIREMENTS.md`. |

### 3.4 Technology

| # | Conflict | Sources | Proposed resolution |
|---|---|---|---|
| C-20 | Vector store: MS §44 recommends Qdrant; OV leaves "Qdrant or pgvector"; MS deployment diagram says "pgvector or Qdrant". | MS §11, §25, §44; OV §16 | Qdrant (D-08). |
| C-21 | Sparse/BM25 index: OV proposes OpenSearch with PostgreSQL full-text as a simpler alternative "with different ranking"; MS §44 says only "BM25+dense+RRF". PostgreSQL `ts_rank` is not BM25. | OV §16; MS §12, §44 | Use Qdrant sparse vectors with IDF weighting for BM25-style scoring, so one store serves both dense and sparse; verify against current Qdrant docs before Phase 3. OpenSearch only if that proves inadequate (D-08). |
| C-22 | Job queue: OV says "Celery with approved broker or SQS-based workers"; MS §44 says "Redis/Celery" but also "choose compatible queue architecture (Celery broker or SQS worker pattern) during implementation"; MS deployment diagram uses SQS. Celery does not run natively on Windows. | OV §16; MS §21, §25, §44 | Celery + Redis broker, run in Docker/WSL (D-09). |
| C-23 | Authentication library: "Auth.js/Cognito or equivalent with server authorization". Auth.js lives in Next.js; the authorization authority is FastAPI. Splitting session ownership across two stacks is a known source of bugs. | OV §16; MS §21 | Backend-owned auth in FastAPI, httpOnly cookie sessions/JWT, Argon2 hashing; Next.js consumes it (D-10). |
| C-24 | Observability: "Langfuse or LangSmith" in both. LangSmith is a hosted SaaS; Langfuse can be self-hosted. OV §20 and MS §32 forbid sending confidential content to external tracing without consent. | OV §16, §20; MS §32 | Langfuse self-hosted (D-16). |
| C-25 | Charts: "Plotly/Recharts" in both. | OV §16; MS §21 | One library (D-11). |
| C-26 | Cloud: both propose AWS. Owner prefers free/local. | OV §19; MS §25; Owner | D-15. |
| C-27 | LLM: both list GPT/Claude/Gemini/open models "approved". Provider unknown. Owner prefers free. | OV §16; MS §8; Owner | Provider-independent gateway (LiteLLM) with a local default (D-06). |
| C-28 | Embeddings: "BGE/E5 or managed"; MS §8 also lists OpenAI embeddings. | OV §16; MS §8 | Local BGE via sentence-transformers (D-07). |
| C-29 | Graph DB: OV says "Neo4j in advanced phase"; MS §44 "Neo4j later". Consistent; timing to confirm. | OV §16; MS §44 | Phase 3B (D-14). |

### 3.5 Design

| # | Conflict | Sources | Proposed resolution |
|---|---|---|---|
| C-30 | Tokens vs. originality: proposed tokens are effectively Tailwind's default slate/indigo; Inter is the default SaaS typeface; OV forbids looking like a generic SaaS template and asks for editorial typography. | OV §18 | D-12. |
| C-31 | 3D hero vs. performance: a "cinematic" WebGL hero must coexist with LCP ≤ 2.5 s, essential tasks without WebGL, reduced-motion support. Not a contradiction if the hero is lazy-loaded with a static poster that is the LCP element; recorded as a constraint. | OV §18 | Static poster image/SVG as LCP element; WebGL hydrated after idle. |

### 3.6 Non-functional targets vs. owner context

| # | Conflict | Sources | Proposed resolution |
|---|---|---|---|
| C-32 | 99.5 % monthly availability and 50 concurrent users assume paid, always-on infrastructure. Free hosting tiers typically sleep idle services, and a local CPU LLM cannot serve 50 concurrent research sessions. | OV §21; MS §28 | Restate NFRs as "measured on the defined demo environment" with the environment named (D-25). |
| C-33 | Cost budgets (₹7,000/month example) and per-user spending limits are framed in money; with free/local models the binding limit is time/tokens/compute, not rupees. Budgets are still needed to bound agent loops. | OV §22; MS §33 | Keep token/time/step budgets per job; drop money budgets unless a paid key is added. |

---

## 4. Dependencies

### 4.1 Document and decision dependencies (blocking order)

```mermaid
flowchart TD
 A[D-03 authority order] --> B[D-04 CLAUDE.md + UI_UX supplied]
 B --> C[UI_UX_REQUIREMENTS + D-12 tokens]
 A --> D[D-01/D-02 phase plan]
 D --> E[D-05 MVP scope line]
 E --> F[API_SPECIFICATION draft + event schema]
 C --> G[Phase 1 frontend]
 F --> G
 E --> H[DATABASE_SCHEMA]
 H --> I[Phase 2 backend]
 F --> I
 J[D-06 LLM provider] --> I
 K[D-07/D-08 embeddings + stores] --> I
 L[D-10 auth] --> I
 I --> M[Phase 3A retrieval/agents]
 N[D-13 web search] --> M
 O[Evaluation dataset D-26] --> M
 M --> P[Phase 3B differentiators]
 Q[D-15 hosting + GitHub repo] --> R[Phase 4 deployment]
 P --> R
```

### 4.2 Feature dependencies (technical)

| Feature | Depends on |
|---|---|
| Research composer UI | Mode list, filter schema, API contract for `/research/plan` and `/research/run` |
| Live progress timeline | SSE event schema (event types, payload, reconnection with `Last-Event-ID`), job state machine |
| Evidence inspector / PDF viewer | Stable chunk IDs with page + bounding-box/offset provenance from the parser |
| Basic RAG answer with page citations | Parser (Docling/PyMuPDF) → chunker → embedding model → vector store → LLM gateway → citation mapper |
| Hybrid retrieval | Sparse index, benchmark dataset, RRF implementation |
| Re-ranking | Cross-encoder model, candidate funnel sizes tuned on benchmark |
| Agentic research | Retrieval as a typed tool, web/academic search adapters, LangGraph state + checkpointer (needs PostgreSQL or Redis), budgets, cancellation |
| Claim verification | Claim extraction prompt + schema, NLI model, evidence store, citation validator |
| Retraction checks | A retraction data source (e.g. Crossref metadata) — to verify |
| Literature review | Paper metadata extraction, agent workflow, report generator |
| Knowledge graph | Entity/relation extraction, graph store, provenance on every edge, graph UI with 2D fallback |
| Data analysis | Sandboxed Python execution environment, dataset upload, chart rendering |
| Exports | Report model, citation formatter (CSL styles), export libraries |
| Memory inspect/delete | Deletion that cascades across PostgreSQL, Qdrant, Redis, object storage, graph and traces |
| Monitoring | Scheduler (Celery beat), notification channel (email/in-app), follow-topic model |
| Collaboration | Workspace membership + RBAC, comments/annotations model, activity log |
| Deployment | Containers for every service, secrets management, hosting target, domain/TLS, GitHub repo + Actions |

### 4.3 External dependencies

| Dependency | Needed for | Notes |
|---|---|---|
| GitHub repository | All pushes, CI, PR workflow | Shared 2026-12-10: `RajeshNayak03/Research_flow_ai`. Checked: it is **empty** (no commits, no branches), so there is nothing to reconcile with `research_/`. It will be seeded from `research_/` after approval (D-28). |
| LLM provider / key | Phase 2 onward | Unknown. Local model is the fallback. |
| Academic APIs: OpenAlex, Crossref, arXiv, PubMed, Semantic Scholar | Phase 3A | Free; some ask for a contact email or an API key for higher rate limits. The owner's contact detail would be sent to these services only with explicit approval. |
| Web search API | Phase 3A | None chosen (D-13). |
| OAuth apps (Google, GitHub) | Social sign-in | Free to register; requires owner accounts. |
| Docker Desktop with WSL2 | Local stack on Windows | Owner's machine is Windows (`C:\Users\Shiva\…`). Celery, Redis, Qdrant, Neo4j, ClamAV all run best in Docker/WSL. |
| Owner hardware | Local LLM/embeddings | RAM/GPU not known (D-21). |

---

## 5. Missing requirements and unspecified details

### 5.1 Capabilities required but with no tool or design chosen

| Requirement | Where required | What is missing | Proposed default (free/local) |
|---|---|---|---|
| Email verification, password reset, notifications | OV §6 AUTH, MON; MS §5.1, §5.18 | No email provider | Mailpit (local SMTP catcher) in dev; real SMTP decided at Phase 4 |
| Malware scanning of uploads | OV §9, §20; MS §10, §27 | No scanner | ClamAV container |
| Sandboxed Python/SQL execution | OV §13; MS §5.12, §27 | No sandbox technology | Separate locked-down Docker container: no network, CPU/memory/time limits, read-only dataset mount |
| NLI/entailment for verification | OV §12; MS §18 | No model | Local DeBERTa-family NLI cross-encoder (to benchmark) with LLM-judge fallback |
| General web search | OV §6 SEARCH; MS §5.5 | No search API | Self-hosted SearXNG (D-13) |
| Web page extraction | OV §16; MS §10 | Chosen (Trafilatura/Beautiful Soup) but SSRF-safe fetcher not designed | Fetcher with allowlisted schemes, DNS-resolution check against private ranges, size/time limits |
| PDF viewer with passage highlight | OV §18; MS §5.6, §24 | No library | PDF.js (via react-pdf) |
| Report editor | OV §6 REPORT; MS §24 | No editor | TipTap or Lexical (choose in Phase 1) |
| Citation styles | OV §6 CITE; MS §5.9 | No formatter | CSL styles via citeproc (JS or Python) |
| Exports (PDF/DOCX/PPTX/XLSX) | OV §6 EXPORT; MS §5.15 | No libraries | Playwright or WeasyPrint for PDF, python-docx, python-pptx, openpyxl |
| Graph visualization (3D + 2D fallback + list) | OV §13, §18 | No library | react-force-graph (3D/2D) or Cytoscape.js for 2D; accessible table view |
| Retraction status | OV §6 PAPER, MON; MS §5.7, §5.9 | No data source | Crossref metadata (retraction notices) — verify current coverage before Phase 3B |
| Scheduler for monitoring | OV §6 MON | No scheduler | Celery beat |
| Rate limiting | OV §17; MS §7, §23 | No mechanism | Redis-backed limiter in FastAPI |
| PII detection/redaction | MS §27 (absent from OV) | No tool; OV omits this requirement | Microsoft Presidio (local) — confirm scope (P2) |
| Translation / multilingual | OV §6 PREF; MS §5.17 | No tool | LLM-based translation; P3 |
| Text-to-speech | OV §6 PREF; MS §5.17 | No tool | Browser Web Speech API (free, client-side); optional |
| Voice input | MS §5.2 | No tool | Browser speech recognition or local Whisper; optional |
| Object storage locally | OV §9, §14 | Not specified for local dev | MinIO (S3-compatible) container, or local filesystem behind an interface |
| LangGraph checkpointer | OV §11 | Not specified | PostgreSQL checkpointer |

### 5.2 Requirements that are stated but not specified enough to build or test

1. **Acceptance criteria** — none exist for any feature (see §2.2).
2. **Upload limits** — "upload limits" and "size limits" required; no numbers (max file size, pages, files per project, total storage per user).
3. **Supported file types per phase** — OV/MS list ~12 types; which are in Phase 2 (likely PDF, TXT, DOCX) versus later is undecided.
4. **Research budgets** — "per-job token/tool budgets", "bounded retries", "budget exhausted" appear throughout but no default values (max steps, max searches, max tokens, wall-clock limit).
5. **Plan approval rules** — "approval where needed" / "Approval needed?" in the workflow; no rule says which modes or conditions require plan approval.
6. **Research mode definitions** — eight modes are named; their differences in retrieval depth, sources, output format and budgets are described in one sentence each. No per-mode spec.
7. **Clarification policy** — "clarify consequential ambiguity"; no definition of consequential.
8. **Evidence classification thresholds** — supported/contradicted/mixed/insufficient; no rule for how NLI scores map to classes.
9. **Source credibility rubric** — weights given as illustrative; no definition of how each sub-score is computed.
10. **Retention policy** — "retention policies" required; no durations for documents, traces, logs, backups, deleted-account grace period.
11. **Tenancy model** — "workspace-scoped tenant isolation" required; it is not stated whether a personal workspace is auto-created per user, or whether organizations are in scope for the MVP.
12. **Roles** — RBAC required; no role list (e.g., owner, editor, viewer, admin) or permission matrix.
13. **Admin screens** — "administration where approved"; no admin capability list.
14. **SSE event schema** — required for live progress; no event types defined.
15. **API conventions** — "approved prefix", error contract, pagination style, idempotency keys: all required, none specified.
16. **Data model detail** — entity names only; no fields, keys, cardinality or deletion rules. Several entities implied by features are missing from both lists (§5.3).
17. **Chunking strategy** — nine strategies listed; the starting choice is "illustrative". Needs a Phase 2 default and a Phase 3 experiment plan.
18. **Benchmark dataset** — 100–300 human-validated questions; no domain, no source corpus, no annotation process. For a solo project this is a large effort (D-26).
19. **Browser/device support matrix** — "unsupported-device states" are required; no supported browsers or minimum viewport listed.
20. **Localization of the UI** — "language" preference exists; whether the interface itself is translated is unstated.
21. **Legal pages** — terms/privacy pages "where approved"; content source not defined. Must not claim legal compliance (OV §20).
22. **Analytics/telemetry on the product UI** — not mentioned; needs an explicit "none" or a privacy-preserving choice.
23. **Backups locally** — backup/restore tests required; no backup approach for the local/free deployment.
24. **Model routing rules** — router required; no routing policy.
25. **Prompt management** — prompts and prompt versions must be tracked (LLMOps); no storage convention (files in repo vs. database).

### 5.3 Data entities implied by features but absent from both entity lists

Collections (OV INPUT); annotations and comments (TEAM); team tasks/assignments (TEAM); activity events distinct from audit events (TEAM); monitored topics/follows and notifications (MON); user preferences (PREF); OAuth accounts and MFA secrets (AUTH); sessions/refresh tokens (AUTH); API/provider settings per user (model choice, keys if user-supplied); prompt versions and model versions (LLMOps); evaluation datasets/runs/results (Evaluation); graph entities and relations with provenance if mirrored in PostgreSQL (GRAPH); data analysis runs with code, inputs and outputs (DATA reproducibility); export jobs; deletion jobs/tombstones for cross-store deletion; uploads scan status; job/budget records for research runs; citations-style preferences.

### 5.4 API routes implied by features but absent from both route lists

Both lists contain 19 routes. Missing routes needed by approved features include: logout, token refresh, email verification, password reset request/confirm, OAuth callback, MFA enrol/verify; current user/profile; account data export; account deletion; project get/update; document list/get/delete, document versions, document chunks/passage fetch for the evidence viewer; sources list/add/remove; plan get/update/approve; research list/get/retry; reports get/update/versions; notes and bookmarks CRUD; memory list/edit/delete; collections; graph query; data analysis run/results; monitoring topics and notifications; preferences; workspaces/memberships/roles; comments/annotations; admin endpoints; health/readiness. The list in OV §17 is labelled "representative", so these gaps are expected but must be closed in `API_SPECIFICATION.md`.

### 5.5 Governance and process gaps

1. `CLAUDE.md` is absent, so working rules are not authoritative yet.
2. No branching, review or merge policy for the coming GitHub repository (D-19).
3. No project licence and no decision on public vs. private repository (D-17).
4. No definition of how the `changes/` folder relates to the planned `docs/DECISIONS.md` and `docs/CHANGELOG.md` (D-18).
5. No versioning scheme for releases (OV mentions "v0.1" in MS §45 only).
6. No coding standards (formatter, linter, type checking) named; OV only says "modular typed code".

---

## 6. Risks

Scored informally: L = likelihood, I = impact (H/M/L).

| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| R-01 | Scope far exceeds a solo project; work spreads thin and nothing reaches "done". | H | H | Hard MVP line (D-05), P3 written down as deferred, one evaluated vertical slice before breadth (OV §29, MS §45). |
| R-02 | Missing `CLAUDE.md` / `UI_UX_REQUIREMENTS.md` lead to rules or designs being guessed and later contradicted. | H | H | Block Phase 1 coding on D-04; do not invent these files without approval. |
| R-03 | Frontend-first produces UI that does not match the eventual API, causing rework. | M | M | Write `API_SPECIFICATION.md` and SSE event schema before Phase 1 coding; generate typed client/mocks from an OpenAPI file. |
| R-04 | Local LLMs on a CPU laptop are slow and lower quality; agentic loops become impractically slow. | H | M | LiteLLM gateway so a hosted free-tier or paid key can be swapped in; small models for utility tasks; tight budgets. Confirm hardware (D-21). |
| R-05 | Free-tier hosting sleeps or limits resources; the demo is unreliable for recruiters. | M | M | Keep the reproducible `docker-compose` deployment as the primary artifact; record a demo video; restate NFRs (D-25). |
| R-06 | AGPL (PyMuPDF) / GPL (Neo4j Community) obligations conflict with the chosen project licence. | M | M | Decide licence first (D-17); public AGPL-compatible repo, or swap PyMuPDF for a permissive parser. |
| R-07 | Prompt injection via retrieved web pages or uploaded documents triggers unintended tool use. | M | H | Treat retrieved text as data; tool allowlists; no tool can act on instructions from content; injection test cases from Phase 3A. |
| R-08 | SSRF through URL ingestion. | M | H | SSRF-safe fetcher (§5.1) in Phase 2 when URL input is enabled. |
| R-09 | Unsafe code execution in data mode. | M | H | Isolated sandbox container with no network; only Phase 3B. |
| R-10 | Cross-tenant leakage through vector search filters, caches or traces. | M | H | Mandatory tenant filter in the retrieval interface (not per call site); tests for cross-tenant access from Phase 2. |
| R-11 | Hallucinated citations undermine the core promise. | M | H | Citation mapper only cites retrieved chunk IDs; validator rejects citations not in context; unsupported claims flagged. |
| R-12 | Academic/web API rate limits or terms block discovery. | M | M | Caching, polite rate limiting, multiple sources, explicit limitation messages. |
| R-13 | LangChain/LangGraph APIs change quickly; examples go stale. | H | M | Pin versions; verify docs at implementation time; keep orchestration behind own interfaces. |
| R-14 | 3D landing and graph hurt performance and accessibility. | M | M | Static LCP poster, lazy WebGL, reduced-motion path, 2D/list fallbacks, measured Core Web Vitals. |
| R-15 | Evaluation dataset effort is underestimated; benchmark numbers become unreliable or are fabricated. | H | H | Start with public datasets (D-26); never report numbers that were not measured. |
| R-16 | Windows tooling friction (Celery, OCR binaries, file paths). | H | L | Docker/WSL2 for all services; document setup. |
| R-17 | Merge conflicts once the repo exists, especially in shared docs and lockfiles. | M | L | Branch-per-change workflow, rebase on `main`, one owner per doc section, regenerate lockfiles rather than hand-merge (D-19). |
| R-18 | Documentation drift: three overlapping sources (overview, master spec, future `docs/`) disagree over time. | H | M | Authority order (D-03); every change logged in `changes/`; requirement IDs in one traceability file. |
| R-19 | Resume claims outrun what was built or measured. | M | H | Resume text written only from `PROJECT_STATUS.md` with TESTED status and measured results (OV §29, MS §41). |
| R-20 | Private documents sent to an external LLM provider without the user realizing. | M | M | Provider disclosure in settings; local model default; consent before sending private documents externally. |
| R-21 | Deletion is incomplete across six stores (PostgreSQL, Qdrant, Redis, object storage, Neo4j, traces). | M | M | Single deletion service with tombstones and tests per store. |

---

## 7. Decisions requiring the owner's approval

The full list with options, recommendations and status is in `DECISIONS.md`. In short:

| ID | Decision | Recommendation |
|---|---|---|
| D-01 | 3 or 4 phases | 4 phases, as listed by the owner |
| D-02 | What goes in each phase | Mapping in `2026-12-10_03_proposed-phase-plan.md` (basic RAG in Phase 2; Phase 3 split into 3A/3B) |
| D-03 | Document authority order | Owner decisions > `CLAUDE.md` > `UI_UX_REQUIREMENTS.md` (design) > Master Spec (requirements) > Project Overview |
| D-04 | Supply `CLAUDE.md` and `UI_UX_REQUIREMENTS.md`, or authorize drafting them | Owner supplies; if lost, Claude drafts from OV §18/§26 for approval |
| D-05 | MVP scope line and deferral list | P0 + P1 core + selected P2; P3 deferred |
| D-06 | LLM provider | LiteLLM gateway; local Ollama model by default; hosted key optional later |
| D-07 | Embeddings and reranker | Local BGE embeddings + BGE cross-encoder |
| D-08 | Vector + sparse store | Qdrant for dense and sparse; PostgreSQL for records |
| D-09 | Queue | Celery + Redis in Docker |
| D-10 | Authentication ownership | FastAPI-owned auth; Google/GitHub OAuth in Phase 2 if wanted |
| D-11 | Frontend libraries | Next.js App Router, TS, Tailwind, shadcn/ui, Motion, React Three Fiber (lazy), Recharts |
| D-12 | Design tokens and typography | Revise tokens toward an original palette and an editorial display face; or approve as proposed |
| D-13 | Web search provider | Self-hosted SearXNG |
| D-14 | Graph store timing | Neo4j Community in Phase 3B |
| D-15 | Deployment target | Docker Compose as reproducible deployment + free-tier demo host; AWS Terraform optional |
| D-16 | Observability | Langfuse self-hosted |
| D-17 | Project licence / repo visibility | Public repo, AGPL-3.0 (compatible with PyMuPDF) or MIT with PyMuPDF swapped out |
| D-18 | Change-record folder | `changes/` at project root, kept in the repo |
| D-19 | Git workflow | `main` protected; feature branches; PRs; rebase to resolve conflicts; no force-push to `main` |
| D-20 | Export formats per phase | Markdown + PDF + BibTeX first; DOCX/RIS next; PPTX/XLSX/CSV/HTML later |
| D-21 | Hardware | Owner confirms RAM / GPU |
| D-22 | Email | Mailpit locally; real provider at deployment |
| D-23 | Real-time collaborative editing | Drop (follow overview) |
| D-24 | Subscription management | Drop |
| D-25 | NFR targets | Restate as measured on the named demo environment |
| D-26 | Evaluation dataset | Public datasets (e.g. SciFact, QASPER — verify licences) + a smaller owner-validated set |

---

## 8. What happens next

1. Owner reviews `DECISIONS.md` and either approves all recommendations or lists changes.
2. Owner supplies `CLAUDE.md` and `UI_UX_REQUIREMENTS.md` (or approves drafting them).
3. Claude writes the Phase 1 planning set: `API_SPECIFICATION.md` (draft, including SSE events), `UI_UX_REQUIREMENTS.md` reconciliation, `TECH_STACK.md` (frontend), `ACCEPTANCE_CRITERIA.md` for Phase 1, `TESTING_STRATEGY.md` (frontend), and the requirement traceability file. Each is logged in `changes/`.
4. Phase 1 coding starts only after the Phase 1 acceptance criteria are approved.
5. When the GitHub repository is shared, `changes/` and the documentation set are committed as the first commit on a planning branch.

## 9. Limitations of this analysis

- Only two documents were available. Any requirement that exists only in the missing `CLAUDE.md`, `UI_UX_REQUIREMENTS.md` or other unseen files is not represented here.
- Statements about third-party tools (licences, Qdrant sparse/IDF support, Crossref retraction coverage, free-tier terms) are from general knowledge and must be verified against current documentation at the time each decision is implemented.
- No code, benchmark, deployment or security assessment was performed.
