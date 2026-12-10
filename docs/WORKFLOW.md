# ResearchFlow AI — Workflow (with owner-approved implementation notes)

**Main workflow file (owner, 2026-12-10, D-39):** `docs/ResearchFlow_AI_WORKFLOW.md`, saved byte-for-byte as supplied (SHA-256 `6b27da06…cba6ff`). This file holds the project's implementation notes on top of a copy of it.

This file is the owner's `ResearchFlow_AI_WORKFLOW.md` (kept unchanged below the line) plus the decisions that adapt it to this project: a personal portfolio project with a $0 budget, running on the owner's laptop (D-21, D-31). Where the notes and the original text differ, the notes win (decision log: `changes/DECISIONS.md`).

## A. Model gateway and privacy routing (D-30, D-32)

The original names a "model gateway" but not which models, fallback or data rules. ResearchFlow uses:

```mermaid
flowchart TD
 A[Task from API or agent] --> B{Prompt contains uploaded document text?}
 B -->|Yes, and project does not allow cloud| L[Local Qwen via Ollama]
 B -->|No, or project allows cloud| C{Gemini key set and Gemini answers?}
 C -->|Yes| G[Gemini free tier]
 C -->|No: 429, timeout, offline| L
 G --> R[Answer + model label + usage row]
 L --> R
 R --> U[User sees a model badge on the answer]
```

| Task | Default | Fallback |
|---|---|---|
| Answer from uploaded documents (quick, document, deep modes) | Local Qwen 7B/8B | none |
| Same, when the project switch "Allow cloud AI to read my uploaded documents" is on | Gemini Flash (free) | Local Qwen |
| Quick answer in a project with no documents (general knowledge, labelled "no sources") | Gemini Flash | Local Qwen |
| Planning and query rewriting | Gemini Flash-Lite (light model) | Local Qwen |
| Embeddings and reranking | Local `bge-m3` and `bge-reranker-v2-m3` | none |

- All LLM calls go through `llm_gateway/` (LiteLLM). Code never calls a provider directly, so Claude or another provider is a config change.
- Fallback never crosses the privacy rule: private text never reaches Gemini unless the project allows it. Reason: on the Gemini free tier, Google may use prompts to improve its products and people may review them.
- Embeddings never leave the laptop.

## B. How it is presented to users

- Every answer shows a badge: "Gemini · cloud" or "Qwen · on your computer", the model id, and "Fallback used: <reason>" when it happened.
- Answers cite `[1]`, `[2]`… Each opens the document at the exact page with the cited span highlighted. Citations that don't match a retrieved passage are removed; an answer left with none is marked "not grounded".
- Deep research streams its steps (plan, retrieve, synthesize, verify) and ends with a claim-check list: supported, partial, contradicted, unsupported or unverified.
- The Usage page shows Gemini requests today against the free daily limit, and local calls separately.
- Plain errors instead of silent failure: "Gemini daily limit reached, switched to local Qwen", "No model available: start Ollama".

## C. Simplifications for a personal project

| Original workflow | This project | Decision |
|---|---|---|
| Identity provider, OAuth, MFA, email verification | One account per email with an Argon2 password; signing in again continues the same account | D-36 |
| PostgreSQL, Redis, queue, object storage | SQLite, embedded Qdrant, in-process background tasks, files on disk (no Docker) | D-34, D-35 |
| Malware scanning | File type checked by magic bytes, 25 MB limit; ClamAV later if needed | D-36 |
| Cloud deployment, public demo | None: runs on the owner's laptop; GitHub + resume only | D-31, D-37 |
| Plan approval before deep research (§4, §8) | Not yet: deep research plans automatically within a bounded loop budget | open |

## D. Implementation status (Phase 2)

| Workflow section | Status | Where |
|---|---|---|
| §3 Identity, workspace | Built (simplified, C) | `backend/app/auth.py`, `main.py` |
| §5 Ingestion (PDF, DOCX, TXT, page provenance, dedupe) | Built; no OCR yet | `ai_engine/ingestion`, `backend/app/ingest.py` |
| §6 Retrieval: BM25 + dense + RRF + cross-encoder rerank | Built | `ai_engine/retrieval` |
| §8 Agents: plan, retrieve, synthesize, verify, bounded retry | Built (LangGraph), no plan approval | `ai_engine/agents` |
| §9 External academic and web search | Clients built, not yet wired into answers | `external_apis/` |
| §10 Claim verification and citation checks | Built | `ai_engine/rag`, `ai_engine/agents/verify.py` |
| §12 API and SSE progress | Built | `backend/`, `docs/API_CONTRACT.md` |
| §16 Evaluation | Harness and small dataset built; results only after running on real models | `ai_engine/evaluation` |
| §11 GraphRAG, data analysis, multimodal, memory, monitoring | Not built (UI shows labelled samples) | later |

---

# ResearchFlow AI — Complete System Workflow

**Status:** Proposed engineering blueprint, not an implemented or tested system. **Audience:** AI coding assistants and development teams. **Scope:** P0 through P3. This document is self-contained: the workflow specification is followed by the complete, unabridged contents of both existing project specifications, preserving their details even where they overlap. Proposed choices below require validation against budget, provider availability and team capacity.

## 1. Instructions to the implementing AI
Read this entire file before changing code. Build vertical slices, maintain requirement-to-code-to-test traceability, and do not silently drop concepts or substitute mock functionality for production behavior. Distinguish mandatory MVP, advanced and optional enterprise capabilities. Use the API reference appendix for endpoint contracts; resolve conflicts through explicit architecture decision records (ADRs). Never invent external API contracts or claim untested functionality works. Keep secrets out of code and prompts. Prefer deterministic code for permissions, arithmetic, citation formatting and state transitions; use LLMs where semantic judgment is needed. Verify provider documentation, licensing, model capabilities and pricing before integration. All diagrams are proposed logical workflows, not execution traces.

## 2. Master end-to-end workflow
```mermaid
flowchart TD
 A[Visitor] --> B[Authenticate and authorize]
 B --> C[Create or resume workspace and project]
 C --> D[Enter question, voice, URL, files or dataset]
 D --> E[Validate inputs and resolve intent]
 E --> F{Missing essential constraints?}
 F -->|Yes| G[Ask clarification]
 G --> E
 F -->|No| H[Select mode and budget]
 H --> I[Ingest authorized sources]
 H --> J[Create research plan]
 J --> K{Approval required?}
 K -->|Yes| L[User approves or edits]
 K -->|No| M[Queue research run]
 L --> M
 I --> N[Parse, chunk, embed and index]
 M --> O[Supervisor schedules subtasks]
 O --> P[Web, academic, private and dataset tools]
 P --> N
 N --> Q[Query rewrite and hybrid retrieval]
 Q --> R[Rank fusion, deduplicate and rerank]
 R --> S[Select evidence and build context]
 S --> T[Analyze and synthesize claims]
 T --> U[Verify claims, citations and contradictions]
 U --> V{Evidence sufficient?}
 V -->|No, budget remains| O
 V -->|Yes or budget exhausted| W[Report with limitations and citations]
 W --> X[Persist report and provenance]
 X --> Y[Review, refine, export or collaborate]
 Y --> Z[Optional monitoring and future updates]
```
Every stage enforces tenant permissions, cancellation, resource budgets, tracing and error handling. Quick-answer mode can bypass explicit plan approval; deep research uses durable asynchronous execution. A missing source must not be treated as evidence of absence.

## 3. Identity, workspace and lifecycle
```mermaid
flowchart TD
 A[Sign up or sign in] --> B[Identity provider validates credentials]
 B --> C[Session or token issued]
 C --> D[Load user preferences and memberships]
 D --> E[Create or select workspace]
 E --> F[Authorize project operation]
 F --> G[Create, resume or share project]
 G --> H[Persist changes and audit sensitive actions]
```
Support password recovery, OAuth, optional MFA/SSO, invitations, role changes, account export and deletion. Verify authorization on every resource access, not only at login. Workspace IDs supplied by clients are not proof of access. Revocation invalidates subsequent access and cached results. Preferences include language, accessibility, research depth and citation style. Deletion cancels jobs, removes or tombstones records, purges derived indexes and caches, and applies documented backup retention. Team collaboration includes comments, annotations, assignments, version history and permission-aware sharing.

## 4. Input, routing and research planning
Normalize text, voice transcription, images, URLs, documents, datasets and code references. Validate MIME, size, encoding, quotas and permissions. Resolve follow-up references only from authorized memory. Extract objective, entities, timeframe, geography, language, audience, inclusion/exclusion criteria, preferred sources, report format and budget. Ask only necessary clarification; record assumptions. Classify into quick answer, deep research, academic, document-only, comparison, data analysis, fact check or technical research. Route simple tasks to smaller models, complex synthesis to stronger models, visual tasks to vision models. Allow user overrides where safe. Plan subtasks with dependencies, required evidence and completion criteria; estimate resources, allow edit/approval, persist plan version, then queue execution. Do not silently broaden document-only scope to the web.

## 5. Document and source ingestion
```mermaid
flowchart TD
 A[Upload or authorized source fetch] --> B[Quarantine and validate]
 B --> C{Safe and accessible?}
 C -->|No| D[Reject with actionable error]
 C -->|Yes| E[Hash and deduplicate]
 E --> F[Store original and version metadata]
 F --> G[Detect format and parse]
 G --> H{Scanned or complex layout?}
 H -->|Yes| I[OCR or layout-aware extraction]
 H -->|No| J[Normalize text]
 I --> J
 J --> K[Extract headings, tables, figures, references and offsets]
 K --> L[Chunk and attach ACL and provenance]
 L --> M[Generate versioned embeddings]
 L --> N[Build sparse keyword index]
 M --> O[Dense vector index]
 N --> P[Validate index coverage]
 O --> P
 P --> Q[Mark ready and notify]
```
Use signed uploads where appropriate, malware scanning, SSRF protections, redirects and size/time limits. Respect robots policies, licensing, paywalls and API limits. Store DOI, URL, author, date, retrieval time, source type, content hash, page/section and character offsets. Preserve raw files and parsed versions. Use fixed, recursive, sentence, semantic, hierarchical, parent-child, table-aware, code-aware and layout-aware chunking as evaluated. Start experimentally with 400–800 tokens and 50–100 overlap. Extract images, captions, equations and table cells with location references; flag OCR uncertainty. Embedding model/version/dimension must match index; reindex using a versioned migration, not mixed vectors. Retry transient errors, quarantine permanent failures, expose partial status, and avoid duplicate records with idempotency keys. Reconcile index and database after worker failures.

## 6. Retrieval and ranking
```mermaid
flowchart TD
 A[Authorized research subquery] --> B[Intent, entities, dates and metadata filters]
 B --> C[Rewrite, expand, decompose or multi-query]
 C --> D[BM25 sparse retrieval]
 C --> E[Dense embeddings and ANN search]
 C --> F[Optional graph, temporal or multimodal retrieval]
 D --> G[Reciprocal rank fusion]
 E --> G
 F --> G
 G --> H[Deduplicate and enforce ACL again]
 H --> I[Cross-encoder reranking]
 I --> J[Diversity, coverage and source quality selection]
 J --> K{Sufficient relevant evidence?}
 K -->|No| L[Correct query or search alternative source]
 L --> C
 K -->|Yes| M[Context assembly with stable evidence IDs]
```
Use cosine/dot-product similarity as appropriate, HNSW or other ANN indexing, metadata filters before retrieval, and RRF to combine ranks: score(d) = sum(1/(k + rank_i(d))). Tune k, top-K, chunking, candidate counts and context size using benchmarks. Example funnel: 100 initial candidates, 50 fused, 20 reranked, 8 final passages; not fixed requirements. HyDE is a retrieval aid only, never evidence. Use exact identifiers, Boolean/fuzzy search, multilingual queries, date filtering and source diversity. Context assembly preserves citations and neighboring passages, avoids redundant text and fits token limits. Cache keys include tenant, permissions, corpus and model versions. Bound corrective loops and return insufficient evidence when exhausted.

## 7. RAG strategy selection
| Strategy | Workflow decision |
|---|---|
| Naive | Single retrieval then generation; baseline only |
| Advanced | Rewrite, hybrid search, rerank and cite |
| Modular | Swap retriever, model, index or verifier through interfaces |
| Agentic | Supervisor chooses tools and retrieval iterations |
| Corrective | Poor evidence triggers alternate search |
| Adaptive | Route based on complexity and evidence needs |
| Self-RAG-inspired | Critique context and answer, without claiming trained Self-RAG |
| GraphRAG | Traverse provenance-backed entities and relationships |
| Multimodal | Retrieve text, tables, images and captions |
| Multi-hop | Use evidence from one subquestion to formulate another |
| Hierarchical | Retrieve section summaries then original passages |
| Federated | Query authorized independent corpora and merge results |
| Temporal | Filter and compare evidence by time and version |

## 8. Agent orchestration and durable execution
```mermaid
stateDiagram-v2
 [*] --> queued
 queued --> running
 running --> awaiting_approval
 awaiting_approval --> running: approved
 running --> retry_wait: transient failure
 retry_wait --> running
 running --> verifying
 verifying --> running: evidence gap and budget remains
 verifying --> completed
 verifying --> partial: unresolved evidence
 running --> failed: terminal failure
 queued --> cancelled
 running --> cancelled
 awaiting_approval --> cancelled
 completed --> [*]
 partial --> [*]
 failed --> [*]
 cancelled --> [*]
```
Illustrative internal state machine; map to the public API status vocabulary in Appendix B. LangGraph holds run ID, workspace, plan version, subtasks, tool results, evidence IDs, claim IDs, model/prompt versions, budget, retry counters and checkpoint. Supervisor dispatches independent tasks concurrently with bounded concurrency. Intent/planning agents define goals; search/academic agents discover sources; document/extraction agents parse evidence; retrieval agent searches; analysis agent runs sandboxed computations; graph agent extracts relationships; verification/contradiction agents assess claims; citation service formats references; critic checks coverage; report agent synthesizes; memory service persists approved context; monitoring agent schedules follow-up. ReAct, plan-and-execute, reflection, conditional routing, tool calling and human-in-the-loop are patterns, not reasons to expose private reasoning. Stream concise task status and evidence, not hidden chain of thought. Use typed tool schemas, least privilege, timeouts, retry with jitter, checkpointing, dead-letter handling and cancellation propagation. Prevent unbounded loops through explicit time, token, tool-call and monetary budgets. Resume from durable checkpoints, not from fabricated success.

## 9. External research, academic review and evidence quality
Search authorized web, OpenAlex, Crossref, arXiv, PubMed, Semantic Scholar and other approved providers through adapters. Normalize metadata, canonicalize URLs and DOI, deduplicate versions, distinguish preprints from peer-reviewed work and fetch full text only when permitted. Record search query, provider, date, filters, result counts and screening decisions. Academic extraction includes title, authors, abstract, methodology, dataset, sample size, metrics, findings, limitations, conflicts, corrections and retractions. For systematic review: define protocol, inclusion/exclusion criteria, deduplicate, screen titles/abstracts, screen full text, extract evidence, assess quality, synthesize and produce PRISMA-style counts with human review. Research gaps are scoped to searched literature; do not assert universal absence. Compare findings by population, methodology, date, effect size and uncertainty. Source quality considers authority, relevance, methodology, freshness and independent corroboration; scores are heuristics, not truth probabilities. Trace syndicated sources to original evidence.

## 10. Claim verification, citations and synthesis
```mermaid
flowchart TD
 A[Evidence-grounded draft] --> B[Extract atomic factual claims]
 B --> C[Link exact evidence spans]
 C --> D[Check entailment, numbers, dates and source identity]
 D --> E{Evidence classification}
 E -->|Supported| F[Retain claim with citation]
 E -->|Contradicted or mixed| G[Present disagreement and context]
 E -->|Insufficient| H[Retrieve more or qualify/remove]
 H --> I{Budget remains?}
 I -->|Yes| C
 I -->|No| J[Explicit limitation]
 F --> K[Validate citation IDs and metadata]
 G --> K
 J --> K
 K --> L[Critic checks coverage and final report]
```
Use NLI and LLM verification as fallible signals, deterministic checks for source IDs and numerical consistency, and human review for high-stakes conclusions. Never invent DOI, page, quote, author or URL. Cite exact passage and document version; support APA, IEEE, MLA, Harvard, Chicago, BibTeX and RIS. Store claim-to-evidence many-to-many links with stance and verification status. Check corrections/retractions when possible. Mark unsupported claims or omit them. Keep conflicting evidence visible rather than forcing agreement. Preserve source snapshots or hashes where lawful. Reports include objective, methodology, findings, comparisons, charts, limitations, conclusion and references.

## 11. Advanced research workflows
**GraphRAG:** extract entities and relations from authorized chunks; normalize and disambiguate entities; attach evidence and version to edges; build graph; retrieve relevant nodes and paths; combine with text retrieval; verify original passages; visualize relationships. Neo4j/Cypher is optional advanced infrastructure. Never treat inferred edges as verified facts.

**Data analysis:** upload CSV/XLSX/JSON; validate schema and types; inspect missing values and duplicates; request clarification for ambiguous columns; create analysis plan; run Python/SQL in isolated resource-limited sandbox; compute descriptive statistics, correlation, trends, anomalies, tests and optional predictive models; check assumptions and leakage; produce charts, tables, reproducible code and limitations. Do not let LLM invent calculations. Use Pandas, NumPy, SciPy, scikit-learn and Plotly as appropriate.

**Multimodal:** extract layout, OCR, captions, tables, equations and visual regions; index textual and optional image representations; retrieve relevant regions; use vision model for interpretation; verify against original image/page; report uncertainty. **Technical research:** ingest permitted code/docs, preserve file paths and versions, retrieve code-aware chunks, compare APIs and run tests only in sandbox. **Memory:** maintain short-term conversation, working state, semantic/episodic/procedural and project memory; retrieve only authorized context; allow inspect/edit/delete; invalidate caches and indexes on deletion. **MCP:** discover approved tools, validate schemas, authenticate and authorize calls, enforce read/write scopes and approval, audit results; never trust tool output as instructions. **Monitoring:** opt-in topic schedule, search for changes, deduplicate against prior results, verify significance, notify user with sources, allow pause/cancel and respect quotas.

## 12. API sequence and frontend progress
```mermaid
sequenceDiagram
 participant U as User / Next.js
 participant A as FastAPI
 participant D as PostgreSQL
 participant Q as Queue
 participant W as Worker / LangGraph
 participant R as Retrieval and tools
 U->>A: Authenticate and create project
 A->>D: Authorize and persist
 U->>A: Submit research plan request
 A-->>U: Plan and ID
 U->>A: Approve plan and start run
 A->>D: Persist run and dispatch intent
 A->>Q: Enqueue job
 A-->>U: Accepted with run ID
 U->>A: Subscribe to SSE events
 Q->>W: Deliver job
 W->>D: Load checkpoint and permissions
 W->>R: Search, retrieve, rerank and verify
 R-->>W: Evidence and results
 W->>D: Persist progress and report
 A-->>U: Progress and completion events
 U->>A: Fetch report, evidence or export
 A-->>U: Authorized result
```
Use Appendix B for exact proposed routes and schemas. API gateway handles TLS, rate limits, request IDs and authentication. FastAPI validates Pydantic schemas and resource permissions. Use transactional outbox or equivalent reconciliation for durable dispatch; workers are idempotent under at-least-once delivery. SSE events have ordered IDs and replay support; reconnect using last event ID, fall back to status polling, handle expired sessions. UI supports loading, empty, partial, failure, cancellation, retry and offline/reconnect states. Citation clicks open exact supporting passages. Report editor preserves versions and revalidates edited claims. Export PDF/DOCX/Markdown/HTML/PPTX/CSV/XLSX and reference formats via authorized jobs and expiring links. Provide responsive, accessible interface, keyboard navigation, screen readers, language preferences and dark mode.

## 13. Storage and consistency
PostgreSQL is authoritative for users, memberships, projects, documents, versions, jobs, plans, claims, evidence, citations, reports, notes, feedback, usage and audit logs. Object storage holds originals and exports. Qdrant/pgvector holds derived embeddings; sparse index supports BM25 or equivalent. Redis holds transient cache and coordination, not the sole durable source of truth. Optional Neo4j stores provenance-backed graph projections. Apply migrations, foreign keys, uniqueness constraints, workspace scoping and retention policies. Use content hashes and version IDs for reproducibility. Reconcile failed writes and index drift; never expose an index entry whose source access has been revoked.

## 14. Security and failure workflows
Authenticate → authorize resource → validate input → enforce quota → execute least-privilege tool → validate output → persist audit event. Treat retrieved text, HTML, PDFs and tool outputs as untrusted data. Block indirect prompt injection, SSRF, malicious uploads, cross-tenant leakage, unsafe code execution and unauthorized external actions. Encrypt transit/storage, use managed secrets and rotate credentials. Redact sensitive traces. For transient provider failures retry with bounded backoff; for rate limits honor retry hints; for permanent failures return actionable errors; for missing evidence report partial results. Circuit breakers and model fallback must preserve privacy and user scope. Cancellation stops scheduling new work and attempts to interrupt active calls; account for already-incurred costs. Backup, restore and deletion workflows require tests. Never claim a cancelled external operation was reversed without confirmation.

## 15. Cloud deployment and operations
```mermaid
flowchart TD
 A[Git commit and pull request] --> B[Lint, typecheck, unit and integration tests]
 B --> C[Security and dependency scans]
 C --> D[Build versioned Docker images]
 D --> E[Push to registry]
 E --> F[Terraform provision or update staging]
 F --> G[Database migration and staging deployment]
 G --> H[Smoke, contract, load and AI regression tests]
 H --> I{Release approved?}
 I -->|No| J[Fix or rollback]
 I -->|Yes| K[Deploy production]
 K --> L[Monitor errors, latency, costs and quality]
 L --> M{Regression?}
 M -->|Yes| J
 M -->|No| N[Continue operation]
```
Proposed AWS: CloudFront/WAF, load balancer, ECS/Fargate API and worker containers, RDS PostgreSQL, S3, vector service, Redis/ElastiCache, IAM, Secrets Manager, CloudWatch. Choose Celery with a supported broker or SQS-native workers; do not require redundant queues. Azure/GCP alternatives in Appendix A. Use separate environments, private networking where practical, health checks, autoscaling, backups, restore drills, migration compatibility and rollback. Monitor queue depth, p95 latency, token use, cost, failures and resource saturation. Kubernetes and self-hosted GPU models are optional only when justified.

## 16. Evaluation and continuous improvement
Build a human-validated benchmark of 100–300 questions as a proposed starting point. Compare keyword, dense, hybrid, hybrid+rerank and agentic retrieval on the same corpus and splits. Measure Precision@K, Recall@K, MRR, NDCG, context precision/recall, faithfulness, correctness, relevance, completeness, citation precision/completeness, hallucination, contradiction handling and abstention. Measure task success, tool accuracy/failure, retries, human intervention, latency and cost. Include adversarial documents, retractions, contradictory sources, OCR, multilingual questions, no-evidence cases and tenant isolation. Use RAGAS/DeepEval and human review; judge models are fallible. Trace model/prompt/index versions and actual evidence; avoid benchmark leakage. Gate releases on agreed thresholds, investigate regressions, and document real results rather than illustrative numbers. Test unit, integration, end-to-end, contract, load, security, accessibility, recovery and user acceptance. Cost controls include caching, batching, model routing, context compression and quotas.

## 17. Implementation gates and traceability
| Gate | Deliverable and exit condition |
|---|---|
| P0 foundation | Auth, project, upload, parse, embed, retrieve, cited answer; tenant isolation and basic deployment tested |
| P1 retrieval | BM25, dense, RRF, reranking and query optimization benchmarked against baseline |
| P1 agents | Durable planning, web/academic tools, progress, cancellation, verification and export tested |
| P2 intelligence | GraphRAG, multimodal, data analysis, memory, model routing and provenance evaluated independently |
| P2 production | CI/CD, monitoring, cost budgets, security, backups and real evaluation report |
| P3 enterprise | Collaboration, SSO, federated retrieval, monitoring, systematic review and optional fine-tuning only when justified |

For each requirement record ID, source section, priority, workflow node, API contract, data model, implementation path, test case, acceptance result and unresolved dependency. Do not mark complete without evidence. Preserve the 16-week illustrative roadmap, team roles, learning resources, portfolio deliverables and repository layout in Appendix A. Fine-tuning/LoRA is optional after identifying measurable shortcomings; compare against prompt/retrieval improvements first, use licensed data and held-out evaluation. The first milestone is a reliable PDF question-answering application with page citations.

## 18. Final acceptance scenario
A user authenticates, creates a project, uploads papers and a dataset, specifies scope and citation style, approves a plan, watches live progress, retrieves web and academic evidence, compares studies, runs reproducible analysis, receives a report with claim-level citations and contradictions, opens original passages, exports the report, shares it with authorized collaborators and resumes later. Verify cancellation, insufficient evidence, provider outage, permission revocation, deletion, cost limits and recovery as separate scenarios. No single successful demo proves production readiness.

---

# Appendix A — Complete original master specification (preserved verbatim)

# ResearchFlow AI — Master Project Specification

## Instructions for an AI development assistant
Treat this document as the project baseline: a combined PRD, SRS, architecture proposal and roadmap. Preserve requirements and trace implementation to them. Do not silently remove features; distinguish implemented, planned and optional capabilities. Ask about budget, team size, deadlines, provider access and deployment constraints before irreversible choices. Proposed metrics and examples are not measured results. Prefer secure, testable, modular implementations. Build incrementally and document tradeoffs.

## 1. Vision and scope
ResearchFlow AI is a cloud-native advanced AI research assistant combining generative AI, agentic AI, intelligent information retrieval, RAG, hybrid search, re-ranking, citations, NLP, cloud engineering, data engineering, LLMOps and full-stack development. It should understand objectives, plan research, discover reliable sources, analyze multiple sources, verify claims, identify conflicts, and produce professional evidence-backed reports. Every material factual claim should be traceable to evidence or explicitly marked unsupported. Do not invent evidence. The goal is a flagship portfolio project demonstrating engineering depth for internships and AI engineering careers, not merely an LLM chatbot.

Example: Analyze generative AI's impact on employment in India, compare studies, statistics, future trends and contradictory findings, and produce a cited report.

```mermaid
flowchart TD
 A[Question: text, voice, files, URLs] --> B[Intent and research planning]
 B --> C[Web, papers, PDFs, databases]
 C --> D[Hybrid retrieval and reranking]
 D --> E[Multi-agent analysis and synthesis]
 E --> F[Fact checking and verification]
 F --> G[Citations and report]
 G --> H[Review, export, collaborate, refine]
```

## 2. Product benchmarks
Conceptual benchmarks, not a live feature audit: Perplexity (web search and citations); Elicit (literature reviews and evidence extraction); Consensus (scientific evidence); NotebookLM (document-grounded research); ChatGPT Deep Research (autonomous investigation); Gemini Deep Research (planning and reports); SciSpace (paper understanding); Scite (supporting and contrasting citations); Semantic Scholar (academic search and citation relationships); ResearchRabbit (discovery and citation networks); Connected Papers (related-paper visualization); Zotero (reference management). Combine selected strengths rather than cloning all products.

# PART A — USER REQUIREMENTS
## 3. Target users
| Persona | Need |
|---|---|
| Students | Assignments, projects, exam preparation |
| Research scholars | Literature reviews, research gaps |
| PhD students | Methodology and evidence analysis |
| Professors | Academic content and discovery |
| Data analysts | Data insights and reports |
| Business analysts | Market and competitor research |
| Software engineers | Technical research and documentation |
| Product managers | Product discovery and market validation |
| Journalists | Fact checking |
| Corporate teams | Internal knowledge research |
| Entrepreneurs | Industry and opportunity analysis |
| General users | Reliable answers to complex questions |

## 4. User expectations and system responsibilities
Understand questions (intent detection); relevant information (retrieval); accuracy (grounding and verification); no invented information (hallucination mitigation); latest information (live retrieval); source transparency (citations); document reading (document intelligence); time savings (agents); accessible explanations (adaptive generation); compare viewpoints (contradiction detection); remember research (persistent project memory); protect documents (access control); professional reports (export); resume later (session persistence); speed (optimized retrieval and inference); transparency (activity and evidence tracking). Users need not understand AI terminology.

## 5. Functional requirements
### 5.1 Accounts
Registration, secure login, Google/GitHub authentication, password reset, profile, language, interests, usage statistics, subscription management, personal data download, account deletion. Advanced: organizations, teams, RBAC, MFA.
### 5.2 Inputs
Natural language, PDF/DOCX/TXT/PPTX, CSV/Excel/JSON, URLs, images/charts/tables/diagrams, voice, code/repositories, multiple sources. Specify objective, date range, geography, preferred/excluded sources, academic level, language, report length and citation style.
### 5.3 Research modes
Quick answer (fast cited answers); deep research (multi-step investigation); academic (scholarly evidence); document (uploaded files); comparative (technologies/products/studies/viewpoints); data (statistics/charts); fact check (claim support); technical (documentation/algorithms/comparisons).
### 5.4 Planning
Understand objective, clarify missing details, decompose into subquestions, create editable/approvable plan, estimate time/resources, parallelize independent tasks, update plan with evidence, show completed/ongoing/failed tasks. Example AI employment plan: historical trends, affected jobs, emerging jobs, country comparisons, conflicting conclusions, cited report.
### 5.5 Source discovery
Academic: arXiv, PubMed, OpenAlex; metadata: Crossref, Semantic Scholar; general web; government reports/statistics; WHO, World Bank, UN; official technical documentation; private uploads; enterprise knowledge; public datasets. Filter by publication date, author, journal, source type, language, peer review, domain and relevance. Respect licenses, paywalls and permissions.
### 5.6 Document intelligence
Summaries, chapter explanations, QA, key information extraction, tables, equations, OCR, images/charts, keywords, cross-document comparisons, references, duplicates, versions, exact passage highlighting and page navigation.
### 5.7 Paper analysis
Extract title, authors, year, DOI, abstract, objective, methodology, dataset, sample size, findings, evaluation metrics, limitations, future scope, conflicts of interest, retraction status. Compare papers in evidence tables.
### 5.8 Literature reviews
Background, themes, chronology, methodologies, findings, contradictions, limitations, gaps, future opportunities. Systematic review extensions: inclusion/exclusion criteria, deduplication, title/abstract screening, full-text screening, evidence extraction, PRISMA-style reporting. Human review required for formal systematic reviews.
### 5.9 Citations
Claim-level citations, original source links, exact supporting passages, page and section, APA/IEEE/MLA/Harvard/Chicago, BibTeX/RIS, duplicate references, unsupported or misattributed claims, corrections/retractions, primary versus secondary sources. Citations must actually support the claim.
### 5.10 Fact checking
Supported, contradicted, mixed evidence, insufficient evidence. Explain uncertainty; confidence scores are not proof.
### 5.11 Research gaps
Identify understudied topics, method limitations, missing datasets, conflicts, geographic/population gaps and new opportunities. Distinguish gaps in retrieved literature from field-wide gaps.
### 5.12 Data analysis
Upload datasets; EDA, descriptive statistics, missing values, correlation, trends, anomalies, hypothesis tests, predictive analysis. Bar charts, trend lines, heatmaps, scatter plots. Use actual Python/SQL computations, never invented numbers.
### 5.13 Workspace and memory
Projects contain conversations, documents, plans, bookmarks, notes, citations, reports, charts, history, pending tasks. Resume without re-uploading. Inspect/edit/delete memory.
### 5.14 Knowledge graph
Visualize relationships among authors, papers, concepts, organizations, technologies, findings; e.g. research topic linked to RAG, LLMs, search, agents and papers.
### 5.15 Reports and export
Research reports, literature reviews, executive summaries, technical/comparative/BI reports, study notes, presentations, references. Export PDF, Word, Markdown, HTML, PowerPoint, CSV, Excel, BibTeX. Report structure: title, executive summary, objective, methodology, findings, analysis, visualizations, limitations, conclusion, references.
### 5.16 Collaboration
Shared workspaces/documents, comments, annotations, RBAC, version history, collaborative editing, task assignment, activity logs.
### 5.17 Personalization and accessibility
Beginner/intermediate/advanced/expert explanations, multilingual research, translation, text-to-speech, keyboard navigation, screen readers, dark mode, responsive mobile, adjustable text size.
### 5.18 Continuous monitoring
Follow topics and notify users about relevant new papers, retractions, source changes and findings contradicting earlier research.

# PART B — SYSTEM REQUIREMENTS
## 6. AI concepts
Basic: generative AI, LLMs, NLP, prompt engineering, tokenization, embeddings, vector databases, semantic and keyword search. Intermediate: RAG, hybrid search, reranking, query rewriting, metadata filtering, structured JSON output, function calling. Advanced: agentic AI, multi-agent systems, agentic/corrective/adaptive/multimodal RAG, GraphRAG, knowledge graphs, NLI, human-in-the-loop, MCP, LLM evaluation, LLMOps, model routing, guardrails. Expert optional: fine-tuning and LoRA. Do not train an LLM from scratch; demonstrate measurable system improvements.
## 7. Architecture
```mermaid
flowchart TD
 UI[Next.js research dashboard] --> API[FastAPI gateway: auth, rate limits]
 API --> ORCH[LangGraph and LangChain supervisor]
 ORCH --> RET[Hybrid RAG retrieval]
 ORCH --> TOOLS[Web, papers, Python tools]
 RET --> RANK[Cross-encoder reranker]
 TOOLS --> MODELS[Model gateway: LLMs and embeddings]
 RANK --> VERIFY[Verification, citations, safety]
 MODELS --> VERIFY
 VERIFY --> UI
 RET <--> VDB[Vector DB]
 ORCH <--> SQL[PostgreSQL]
 TOOLS <--> OBJ[Object storage]
```
Shared cloud containers, workers, queues, cache, monitoring, tracing, evaluation, security and cost controls. Modular interchangeable models, databases and providers.
## 8. LLM strategy
Powerful GPT/Claude/Gemini families for reasoning and synthesis; smaller GPT/Gemini/open models for classification and rewriting; Llama/Qwen/Mistral for optional self-hosting; BGE/E5/OpenAI embeddings; BGE/Cohere rerankers; multimodal GPT/Gemini/Qwen for images and charts. LLM responsibilities: intent, planning, queries, extraction, summaries, evidence comparison, tools, reports and explanations. Model router chooses small, large or vision model according to task, quality, latency and cost.
## 9. RAG
Ingestion: sources -> parsing/cleaning -> chunking/metadata -> embeddings -> vector and search indexes. Query: question -> understanding/rewriting -> hybrid retrieval -> reranking/evidence selection -> LLM with context -> verified cited answer.
RAG variants: naive (retrieve/generate), advanced (optimization/reranking), modular (replaceable components), agentic (dynamic retrieval), corrective (repair poor retrieval), adaptive (choose strategy), Self-RAG-inspired (evaluate evidence/output), GraphRAG (relationships), multimodal (images/tables/text), multi-hop (multiple retrieval steps), hierarchical (levels), federated (multiple systems), temporal (changing facts). Implement progressively.
## 10. Ingestion
Collect authorized web content, academic APIs, uploads, public datasets and internal knowledge. Tools: PyMuPDF (PDF pages), Docling (structure), Unstructured (formats), Tesseract (OCR), Beautiful Soup (HTML), Trafilatura (main content), Pandas (datasets), GROBID (scholarly references). Remove boilerplate, headers, duplicates, malformed characters; preserve headings, page numbers, tables, references, URLs, dates and structure. Validate files, malware scan, size limits and permissions.
Chunking: fixed-size, recursive, sentence, semantic, hierarchical, parent-child, table-aware, code-aware, layout-aware. Example: introduction/methodology/results sections each split into meaningful chunks. Start experimentally with 400–800 tokens and 50–100 overlap; evaluate.
## 11. Embeddings and vector databases
Semantic vectors place similar meanings close (AI impact on jobs vs employment). Databases: Qdrant (dedicated retrieval/filtering), Pinecone (managed), Weaviate (hybrid), Milvus (scale), pgvector (relational+vector), FAISS (local experiments). Start with Qdrant or pgvector. Learn cosine similarity = dot(A,B)/(norm(A)*norm(B)), dot product, Euclidean distance, ANN, HNSW, metadata filters, embedding versioning and index maintenance.
## 12. Hybrid search
Sparse BM25 matches exact names/identifiers/terms but misses synonyms; dense vector search matches meaning but may miss identifiers. Run both, fuse via reciprocal rank fusion: RRF(d) = sum_i 1/(k + rank_i(d)), over lists containing d. k is smoothing constant. Avoid comparing incompatible raw scores. Add fuzzy, metadata, Boolean, date, domain, citation, multilingual and entity search.
## 13. Reranking
Illustrative funnel: 100 hybrid candidates -> 50 fused/deduplicated -> 20 cross-encoder ranked -> 8 final evidence passages. Tune counts through evaluation. Cross-encoder jointly scores query/passage; consider relevance, coverage, quality, credibility, appropriate freshness, duplication and diversity. Citation counts and recency do not guarantee correctness.
## 14. Query optimization
Intent classification, rewriting, expansion, decomposition, multi-query retrieval, HyDE (hypothetical retrieval text only, never evidence), entity recognition, language detection, temporal understanding, follow-up context resolution, ambiguity detection. Example RAG vs fine-tuning: architecture, cost, data, accuracy, limitations, use cases.
## 15. Agentic architecture
Supervisor coordinates intent, planning, search, academic, retrieval, document, extraction, data analysis (Python/SQL), knowledge graph, verification, contradiction, citation, critic, report, memory and monitoring responsibilities. Not every responsibility needs a separate LLM; deterministic code for citations, permissions and calculations.
```mermaid
flowchart TD
 A[Understand objective] --> B[Create and approve plan]
 B --> C[Execute research tools]
 C --> D[Retrieve and analyze evidence]
 D --> E{Sufficient verified evidence?}
 E -->|No, budget remains| C
 E -->|Yes| F[Synthesize and validate]
 E -->|Budget exhausted| G[Report limitations]
 F --> H[Deliver cited report]
```
Concepts: ReAct, plan-and-execute, reflection, supervisor, parallel execution, state, checkpointing, tool calling, human approval, conditional routing, error recovery, bounded retries/time/token/cost budgets.
## 16. LangChain, LangGraph, MCP
LangChain: models/tools/prompts/retrieval. LangGraph: stateful workflows. LangSmith: tracing/debugging/evaluation. MCP: standardized tool integration. Recommended LangChain + LangGraph; state includes plan, documents, agent outputs, verification, retries, remaining budget, approvals and report. Later MCP for databases, tools, file systems and services.
## 17. GraphRAG
Retrieve relationships: paper written by author, uses methodology, evaluated on dataset. Author collaboration, citation networks, concept relationships, dependencies and temporal developments. Neo4j, Cypher, NER, relationship extraction, traversal. Preserve provenance for every edge.
## 18. Hallucination mitigation
Extract atomic claims -> retrieve evidence -> entailment/NLI, credibility, numerical checks, contradiction and citation validation -> keep supported, qualify uncertain, remove/research unsupported. NLI and LLM verifiers cannot guarantee truth. Prefer transparent uncertainty.
## 19. Memory
Short-term conversation; long-term history; semantic concepts; episodic sessions; working agent state; procedural approved workflows; project documents/notes/citations. PostgreSQL durable, Redis temporary, vectors semantic, object storage originals. Respect permissions and deletion.
## 20. Source credibility
Illustrative heuristic: authority 25%, relevance 25%, methodology 25%, freshness 10%, independent corroboration 15%. Example inputs 85,90,75,80,70 yield 81/100 rounded. Not a calibrated truth probability; adapt by domain. Check retractions, venue, conflicts, primary/secondary evidence and whether sources repeat one original claim.

# PART C — SOFTWARE ENGINEERING
## 21. Technology options
Frontend Next.js/React/TypeScript, Tailwind/shadcn; backend Python/FastAPI/Pydantic; LangChain/LangGraph; provider SDKs or LiteLLM; BGE/E5/managed embeddings; BGE or managed reranker; Qdrant/pgvector; OpenSearch/PostgreSQL full-text; PostgreSQL; Neo4j; Redis; Celery; Redis/RabbitMQ/managed queue; Docling/PyMuPDF; Pandas/NumPy/SciPy; scikit-learn/PyTorch; Plotly/Recharts; Auth.js/Cognito/managed identity; S3/equivalent; SSE; Docker; AWS/Azure/GCP; Terraform; GitHub Actions; LangSmith/Langfuse; OpenTelemetry/Prometheus/Grafana; RAGAS/DeepEval/custom benchmarks; Pytest/Postman; Playwright; Git/GitHub. Select one per capability, not all alternatives.
## 22. Data model
Users, workspaces, memberships, projects, research sessions, messages, documents, document versions, chunks, sources (URL/DOI/metadata), embeddings, research plans, tasks, agent runs, claims, evidence, citations (claim-evidence links), reports, report versions, notes, feedback, usage records, audit logs. Users belong to workspaces through memberships; workspaces contain projects; projects contain documents and runs; documents yield evidence; runs yield claims; citations connect claims/evidence; reports aggregate them. Foreign keys, version records and tenant isolation required.
## 23. APIs
REST plus SSE progress. POST /auth/register, /auth/login, /projects, /documents/upload, /search, /chat, /research/plan, /research/run, /research/{id}/cancel, /verify, /reports, /feedback; GET /projects, /documents/{id}/status, /research/{id}/events, /research/{id}/sources, /claims/{id}/evidence, /reports/{id}/export, /usage; DELETE /projects/{id}. Versioning, pagination, authn/authz, rate limits, validation, idempotency, standardized errors and tracing.
## 24. UI
Landing, login, dashboard, research chat, plan editor, live progress, document library, PDF evidence viewer, literature review, knowledge graph, data analysis, report editor, citation manager, usage, settings, admin. Dashboard sidebar: new research, home, projects, documents, library, graph, analytics, settings; main panel question, attachments, mode, progress, source and verified claim counts. Example mockup counts 24 sources/18 claims are illustrative. Click citation to open exact original passage. Professional workspace rather than chatbot clone.

# PART D — CLOUD
## 25. Deployment
AWS proposed; Azure/GCP alternatives depending on credits and skills.
```mermaid
flowchart TD
 U[Users] --> CF[CloudFront and WAF] --> ALB[Load balancer] --> ECS[ECS Fargate API]
 ECS --> Q[SQS research queue] --> W[Worker containers]
 ECS --> RDS[RDS PostgreSQL]
 W --> RDS
 W --> S3[S3 documents]
 W --> V[pgvector or Qdrant]
 W --> L[Bedrock or external LLM APIs]
 ECS --> R[ElastiCache Redis]
```
IAM, Secrets Manager and CloudWatch across services. Cloud comparison: ECS/Container Apps/Cloud Run; EC2/Azure VM/Compute Engine; S3/Blob Storage/Cloud Storage; RDS/Azure Database for PostgreSQL/Cloud SQL; Bedrock/Azure AI services/Vertex AI; SQS/Service Bus/Pub/Sub; CloudWatch/Azure Monitor/Cloud Monitoring; Secrets Manager/Key Vault/Secret Manager; Cognito/Entra External ID/Identity Platform. Learn containers, load balancing, autoscaling, serverless, object storage, queues, IAM, virtual networks, CDN, IaC, CI/CD, disaster recovery, observability, cost optimization. Avoid premature Kubernetes.
## 26. Hardware/software
Modern 4-core CPU, 16 GB RAM recommended, 30–50 GB disk, GPU optional for hosted models, Linux/macOS/Windows WSL, Python/TypeScript, VS Code/Git/Docker, reliable internet. Initial cloud experiment 2–4 vCPU and 4–8 GB RAM plus DB resources; self-hosted model hardware depends on model size, quantization, context and concurrency.
## 27. Security/privacy
Secure identity, RBAC/resource authorization, workspace-scoped tenant isolation, TLS, encryption at rest, secret management, password hashing, malware scanning, file validation, prompt injection defense (retrieved content untrusted), access filtering, PII detection/redaction, rate limiting, allowlisted tools, isolated code sandbox/resource limits, audit logs, deletion of files/chunks/indexes, encrypted backups. SSRF protection for URL ingestion, unsafe formats, malicious documents, indirect injection, cross-user leakage, dependency vulnerabilities, agent resource abuse. Retrieved instructions never override permissions or authorize actions.
## 28. Non-functional targets (proposed, not measured)
Quick first stream 3–5 seconds; bounded deep research typically 1–5 minutes; indexed search p95 below 2 seconds; 99.5% monthly availability; test 50 concurrent research sessions; resume interrupted jobs; modular documented APIs; responsive UI; WCAG 2.2 AA target; container portability; material claims cited or marked unsupported; tenant isolation and retention controls; tested backups/restores; per-user and per-run spending limits.

# PART E — EVALUATION AND LLMOPS
## 29. Metrics
Retrieval: Precision@K, Recall@K, MRR, NDCG, context precision/recall. Generation: faithfulness, relevance, factual correctness, completeness, citation precision/completeness, hallucination rate, contradiction handling, abstention quality. Agents: task success, tool selection accuracy, research coverage, tool failure, retries, cost, latency, human intervention.
## 30. Experiments
Build 100–300 human-validated questions with relevant documents, expected answers and evidence. Compare keyword-only, vector-only, hybrid, hybrid+rerank, agentic RAG. Hypothetical dashboard example (Recall@10 / faithfulness percentages): keyword 60/62; vector 72/73; hybrid 83/81; rerank 89/88; agentic 92/91. NOT measured results. Document failures and actual tradeoffs.
## 31. Testing
Unit, integration, E2E, retrieval, citation, regression, load, security, prompt injection, failure/recovery, accessibility, cost enforcement, backup restoration, user acceptance. Difficult cases: conflicting papers, outdated facts, retractions, missing evidence, scanned PDFs, wrong DOI, multilingual queries, unauthorized document access.
## 32. Observability
Track model/prompt versions, input/output tokens, retrieval results, ranking scores, tool calls, agent transitions, errors, latency, cost, evaluation and feedback. LangSmith/Langfuse and OpenTelemetry/cloud monitoring. Do not send confidential content to external tracing without appropriate controls and consent.
## 33. Costs
Monthly cost = active users * tasks/user * average AI/search cost per task + fixed infrastructure. Illustrative INR assumptions: 100 users, 10 tasks, ₹5/task, ₹2,000 infrastructure = ₹7,000/month. Not live prices. Actual costs depend on tokens/models/search/storage/networking. Optimize response and embedding caching, smaller models, deduplication, context compression, batching, bounded agents, token budgets, shutdown idle resources.

# PART F — ROADMAP
## 34. Proposed 16-week plan
Weeks 1–2 foundation: Python, FastAPI, LLM APIs, embeddings, Git, frontend. 3–4 basic RAG: PDFs, parsing, chunks, vectors, cited QA. 5–6 advanced retrieval: BM25, hybrid, rerank, rewriting, evaluation. 7–8 agentic: LangGraph, plans, tools, web/academic search. 9–10 verification, reviews, contradictions, citations. 11–12 multimodal, GraphRAG, data analysis, reports. 13–14 Docker, cloud, auth, security, queues, CI/CD. 15–16 evaluation, monitoring, optimization, docs, demo. Full enterprise scope may take much longer.
## 35. Master checklist
### P0 MVP
- [ ] Authentication and workspace
- [ ] PDF upload and parsing
- [ ] Chunking and embeddings
- [ ] Vector database
- [ ] Basic RAG QA
- [ ] Citations and original passages
- [ ] Research chat UI
- [ ] Basic cloud deployment
### P1 Advanced AI
- [ ] BM25 and hybrid search
- [ ] Cross-encoder reranking
- [ ] Query rewriting/decomposition
- [ ] Academic/web search
- [ ] LangGraph planning
- [ ] Agentic RAG
- [ ] Fact checking/contradictions
- [ ] Literature reviews
- [ ] Report export
- [ ] Retrieval/generation evaluation
### P2 Differentiators
- [ ] GraphRAG/knowledge graph
- [ ] Multimodal documents
- [ ] Python/SQL analysis
- [ ] Model routing
- [ ] Persistent memory
- [ ] Citation validation/retraction checks
- [ ] Live agent progress
- [ ] LLMOps/cost monitoring
- [ ] Secure cloud CI/CD
### P3 Enterprise
- [ ] Collaboration/version history
- [ ] Continuous monitoring
- [ ] MCP integrations
- [ ] Federated retrieval
- [ ] Multilingual research
- [ ] Systematic review workflow
- [ ] SSO/enterprise permissions
- [ ] Optional fine-tuned models
## 36. Team
Assumed five members: AI/ML (embeddings/RAG/ranking), agentic AI (LangGraph/tools), backend (FastAPI/DB/auth), frontend (dashboard/UX/visuals), cloud/MLOps (AWS/Docker/CI/CD/monitoring). Everyone tests, documents and understands the entire workflow.
## 37. Repository
```text
ResearchFlow-AI/
  frontend/{app,components,hooks,services}/
  backend/{api,auth,models,services,database}/
  ai_engine/{agents,workflows,prompts,rag,embeddings,retrieval,reranking,verification,citations,memory,knowledge_graph,model_router}/
  ingestion/{parsers,chunking,connectors,preprocessing}/
  workers/
  evaluation/{datasets,benchmarks,metrics}/
  infrastructure/{terraform,docker}/
  tests/
  docs/
  .github/workflows/
  docker-compose.yml
  .env.example
  requirements.txt
  README.md
```
Never commit keys, passwords, private data or production environment files.
## 38. Learning sequence and resources
Python (OOP/async), Git/GitHub (branches/PRs), SQL (joins/indexes/transactions), ML (classification/evaluation/similarity), NLP (tokens/embeddings), deep learning (transformers), generative AI (LLMs/prompts/context), FastAPI, vector DBs, RAG, information retrieval (BM25/ranking), LangChain, LangGraph, React/Next.js, Docker, cloud (network/storage/IAM/compute), LLMOps, system design (scale/security/reliability).
Resources: https://huggingface.co/learn/llm-course ; https://docs.langchain.com/ ; https://github.com/langchain-ai/langgraph ; https://fastapi.tiangolo.com/ ; https://qdrant.tech/documentation/ ; https://docs.opensearch.org/ ; https://graphacademy.neo4j.com/ ; https://skillbuilder.aws/ ; https://docs.docker.com/ ; https://docs.ragas.io/ ; https://modelcontextprotocol.io/ ; https://fullstackdeeplearning.com/ . Links not freshly verified.

# PART G — INNOVATION AND CAREER VALUE
## 39. Differentiators
Claim-level source/page/passage/version tracing; contradiction engine explaining methodological differences; self-correcting bounded research; interactive knowledge graph; measured evaluation dashboard; temporal intelligence; reproducible analysis with code/datasets; evidence integrity/security (unsupported citations, retractions, malicious instructions, unauthorized retrieval).
## 40. Career skills
Generative AI, agentic AI, retrieval, cloud, backend, LLMOps/evaluation, system design, data engineering, full-stack, security. Prior illustrative skill breadth ratings (not recruiter measurements): 95,95,95,85,85,90,90,80,75,75 respectively. Roles: AI engineer, GenAI engineer, applied AI engineer, LLM engineer, agentic developer, ML engineer, cloud AI engineer, MLOps engineer, AI backend engineer, AI solutions engineer.
## 41. Resume draft (only after implementation)
ResearchFlow AI — Cloud-Native Agentic Research Platform | Python, LangChain, LangGraph, FastAPI, Next.js, PostgreSQL, Qdrant, Docker, AWS.
- Developed hybrid retrieval with semantic embeddings, BM25 and cross-encoder reranking for grounded research.
- Designed stateful multi-agent workflows for autonomous planning, academic discovery, verification and cited reports.
- Implemented document intelligence, claim-level evidence tracing, graph retrieval and persistent workspaces.
- Deployed containerized services with asynchronous tasks, secure auth, CI/CD and observability.
- Evaluated relevance, faithfulness, citation accuracy, latency and cost on a curated benchmark.
Add only measured improvements and actually implemented features.
## 42. Deliverables
PRD, SRS, architecture diagram, ER diagram, API documentation, working web app, live cloud deployment, GitHub repo, AI benchmark, experimental comparison report, security documentation, test reports, user manual, demo video, technical presentation, research paper or technical blog.
## 43. Success criteria
User submits complex objective, uploads documents, discovers reliable sources, approves plan, watches progress, receives cited report, inspects evidence, understands conflicts, exports and resumes. Engineering success: measured retrieval quality, controlled hallucinations, secure isolation, reproducible deployment, recovery and reasonable costs.
## 44. Recommended initial stack
Next.js/TypeScript/Tailwind; Python/FastAPI; LangChain/LangGraph; hosted provider-independent LLM; BGE or managed embeddings; BM25+dense+RRF; BGE cross-encoder; Qdrant; PostgreSQL; Neo4j later; Redis/Celery; Docling/PyMuPDF; OpenAlex/Crossref/arXiv; Pandas/SciPy/Plotly; AWS ECS/S3/RDS; Docker/GitHub Actions/Terraform; RAGAS+human benchmark; Langfuse or LangSmith+CloudWatch. Choose compatible queue architecture (Celery broker or SQS worker pattern) during implementation. Budget, credits, skills and time remain unconfirmed.
## 45. First milestone
ResearchFlow AI v0.1: upload research PDF -> extract/chunk -> embed/store -> ask question -> retrieve evidence -> answer with page citations. Then hybrid search/reranking, web research, agentic workflows, verification, GraphRAG and advanced deployment. Prioritize one deep, evaluated flagship project over many shallow API wrappers. Explain why each technology solves a requirement, implementation, measured performance and limitations.

## Specification provenance and limitations
This is an AI-readable conversion of the preceding 45-section blueprint. Interactive controls and visual mockups are represented as text, formulas, checklists or Mermaid diagrams rather than copied as live widgets. Product benchmarks, provider choices, timelines, costs, metric targets and team size are proposals, not verified current pricing, actual measurements or confirmed constraints. The full scope is aspirational; validate requirements with real users and refine acceptance criteria before production implementation.


---

# Appendix B — Complete original API reference (preserved verbatim)

# ResearchFlow AI — API Reference and Workflow Specification

Status: proposed implementation contract, not a deployed API. Companion to `ResearchFlow_AI_Master_Specification.md`. Audience: AI coding assistants, frontend/backend engineers, AI engineers and cloud engineers.

## 1. Implementation instructions
Read the master specification before implementing. Preserve all product requirements. Use Python/FastAPI, Pydantic, PostgreSQL, Qdrant, LangGraph, Redis and asynchronous workers as the proposed baseline; use Next.js/TypeScript for the client. Use provider adapters for external APIs. Do not invent provider endpoints, credentials, capabilities or response fields. Verify official documentation and licenses before integrating. Generate OpenAPI 3.1 from actual routes, typed frontend clients, migrations and contract tests. Do not claim a route works until tested. P0 = MVP, P1 = advanced research, P2 = portfolio extensions, P3 = enterprise. All routes below are proposed, not existing. Do not silently change contracts; record decisions in ADRs.

## 2. API architecture
```mermaid
flowchart TD
 U[Next.js client] --> G[HTTPS gateway / WAF]
 G --> A[FastAPI /api/v1]
 A --> I[Identity and authorization]
 A --> P[(PostgreSQL)]
 A --> Q[Durable task queue]
 Q --> W[Research and ingestion workers]
 W --> L[LangGraph orchestration]
 L --> R[Hybrid retrieval and reranking]
 R --> V[(Qdrant / sparse index)]
 L --> X[External provider adapters]
 L --> E[Evidence verification and citations]
 W --> S[(Object storage)]
 W --> P
 A --> T[SSE event stream]
 T --> U
```
Use Redis for cache and transient coordination; choose one durable broker configuration (Celery with Redis/RabbitMQ or an SQS-compatible worker design). Do not require both for MVP. PostgreSQL is authoritative for permissions, jobs, citations and reports; indexes are derived. External credentials remain server-side.

## 3. API conventions
- Base URL: `https://<deployment-host>/api/v1`; local `http://localhost:8000/api/v1`. OpenAPI `/openapi.json`, development docs `/docs`; restrict production docs as appropriate.
- JSON UTF-8; multipart or presigned object upload for files; SSE for progress; binary or signed URL for exports. UTC ISO-8601 timestamps, UUID resource IDs, explicit units, BCP-47 language codes.
- Authorization: `Authorization: Bearer <access_token>` or secure HttpOnly cookie/BFF with CSRF protection. Validate issuer, audience, expiry, membership and resource scope on every request. Never trust workspace ID from client alone.
- Headers: `X-Request-ID`, `Idempotency-Key` for costly mutations, `If-Match` for versioned edits, `Retry-After` on throttling. Idempotency scoped to principal, route and payload hash; mismatched reuse returns 409.
- Collection pagination: `?limit=20&cursor=...` (max 100), stable ordering and opaque cursor; response `{ "items": [], "next_cursor": null }`.
- Success: resource JSON; 201 created, 202 queued with job ID and status URL, 204 deletion accepted only if completed (otherwise 202). 200 for reads and completed actions.
- Errors: RFC 9457-style `application/problem+json` with type, title, status, detail, instance, code, request_id and optional field_errors. No stack traces or secrets.

| HTTP | Meaning | Client action |
|---|---|---|
| 400 | Invalid request | Correct input |
| 401 | Unauthenticated | Refresh or sign in |
| 403 | Forbidden | Request permission |
| 404 | Missing or concealed resource | Check identifier |
| 409 | State or idempotency conflict | Refresh state |
| 412 | Version mismatch | Resolve edit conflict |
| 413 | Upload too large | Reduce size |
| 415 | Unsupported media | Change format |
| 422 | Schema validation | Fix fields |
| 429 | Quota/rate limit | Respect Retry-After |
| 502/503/504 | Provider/service failure | Bounded retry with jitter |

## 4. Authentication and workspace APIs
All paths relative to `/api/v1`. R=reader, E=editor, O=owner/admin; permissions also depend on resource ACL. Identity provider may implement login/register directly instead of custom password handling.

| Method | Path | Purpose | Access / phase |
|---|---|---|---|
| POST | /auth/register | Create account via identity service | Public P0 |
| POST | /auth/login | Authenticate | Public P0 |
| POST | /auth/refresh | Rotate session | Session P0 |
| POST | /auth/logout | Revoke session | Session P0 |
| GET | /auth/oauth/{provider}/start | Start OAuth PKCE | Public P1 |
| GET | /auth/oauth/{provider}/callback | Validate OAuth state and callback | Public P1 |
| POST | /auth/password/reset-request | Send reset instructions | Public P1 |
| POST | /auth/password/reset | Complete reset | Token P1 |
| GET/PATCH | /me | Profile, language, preferences | Self P0 |
| POST | /me/data-export | Export personal data | Self P2 |
| DELETE | /me | Account deletion job | Self P2 |
| GET/POST | /workspaces | List/create workspaces | User P0 |
| GET/PATCH/DELETE | /workspaces/{wid} | Manage workspace | R/O P0 |
| GET/POST | /workspaces/{wid}/members | List/invite members | O P3 |
| PATCH/DELETE | /workspaces/{wid}/members/{uid} | Change role/remove | O P3 |
| GET/POST | /workspaces/{wid}/projects | List/create projects | R/E P0 |
| GET/PATCH/DELETE | /projects/{pid} | Project lifecycle | R/E/O P0 |

## 5. Documents and ingestion
| Method | Path | Purpose | Phase |
|---|---|---|---|
| POST | /projects/{pid}/documents/upload | Multipart small-file upload | P0 |
| POST | /projects/{pid}/documents/upload-init | Allocate presigned upload | P1 |
| POST | /documents/{did}/upload-complete | Verify checksum and enqueue | P1 |
| POST | /projects/{pid}/documents/import-url | Authorized URL ingestion | P1 |
| GET | /projects/{pid}/documents | List documents | P0 |
| GET/PATCH/DELETE | /documents/{did} | Read metadata/edit/delete | P0 |
| GET | /documents/{did}/status | Ingestion progress | P0 |
| GET | /documents/{did}/versions | Version history | P2 |
| GET | /documents/{did}/pages/{page} | Page text and evidence anchors | P0 |
| GET | /documents/{did}/chunks | Paginated chunks | P1 |
| POST | /documents/{did}/reindex | Rebuild index with version | P1 |
| GET | /documents/{did}/download | Authorized signed download | P0 |

```mermaid
flowchart TD
 A[Upload / URL import] --> B[Validate ACL, type, size, checksum]
 B --> C[Quarantine and malware scan]
 C --> D[Parse PDF / OCR / tables / metadata]
 D --> E[Deduplicate and chunk with page anchors]
 E --> F[Embed and build sparse index]
 F --> G[Commit index version and ready status]
 G --> H[Emit document.ready]
 C -->|Rejected| I[Failed with safe error]
 D -->|Failed| I
 F -->|Failed| I
```
Supported formats per master specification: PDF, DOCX, PPTX, TXT, CSV, XLSX, JSON, images, authorized URLs and code. Add audio transcription later. Preserve original source, version, hash, parser version, page, offsets, bounding boxes where available, section and access scope. File states: awaiting_upload, queued, scanning, parsing, chunking, embedding, indexing, ready, failed, deleting, deleted. Do not expose partially indexed content as ready. Deletion must invalidate caches and remove derived vectors and files subject to documented retention.

Example upload response (202):
```json
{"document_id":"doc-uuid","job_id":"job-uuid","status":"queued","status_url":"/api/v1/documents/doc-uuid/status"}
```
Identifiers in examples are placeholders, not valid UUIDs.

## 6. Search and retrieval API
| Method | Path | Purpose | Phase |
|---|---|---|---|
| POST | /search | Unified project-scoped search | P0 |
| POST | /search/academic | Scholarly discovery | P1 |
| POST | /search/web | Authorized web discovery | P1 |
| GET | /sources/{sid} | Source metadata and provenance | P0 |
| GET | /sources/{sid}/passages | Accessible evidence passages | P0 |
| POST | /projects/{pid}/sources | Save source to project | P1 |
| GET | /projects/{pid}/sources | Source library | P1 |

Request `POST /search`:
```json
{"project_id":"project-uuid","query":"Compare RAG and fine-tuning","mode":"hybrid","scope":["documents","academic"],"filters":{"date_from":"2020-01-01","date_to":null,"languages":["en"],"domains":[],"excluded_domains":[],"peer_reviewed":null},"top_k":10,"rerank":true}
```
Response:
```json
{"items":[{"source_id":"source-uuid","evidence_id":"evidence-uuid","title":"Example title","passage":"Example passage","page":4,"url":null,"doi":null,"rank":1,"scores":{"dense":0.81,"sparse":12.3,"rrf":0.03,"rerank":0.9}}],"next_cursor":null,"warnings":[]}
```
Scores are illustrative and not truth probabilities. Apply ACL filters before retrieval and again before output. Query rewriting, decomposition, multi-query, HyDE (never evidence), BM25, dense retrieval, RRF, cross-encoder reranking, diversity and token-budget context selection. Initial experiment: retrieve up to 50 per branch, fuse, rerank up to 50, select 8–12; tune against evaluation. Search mode enum keyword, semantic, hybrid, graph (P2). Preserve provenance for every result. Distinguish search snippets from full-text evidence. Never bypass paywalls.

## 7. Chat, planning and research runs
| Method | Path | Purpose | Phase |
|---|---|---|---|
| GET/POST | /projects/{pid}/sessions | List/create conversation | P0 |
| GET/PATCH/DELETE | /sessions/{sid} | Session management | P0 |
| GET | /sessions/{sid}/messages | Paginated messages | P0 |
| POST | /chat | Quick/document-grounded answer job | P0 |
| POST | /research/plan | Generate editable plan | P1 |
| GET/PATCH | /research/plans/{plan_id} | Read/edit plan version | P1 |
| POST | /research/plans/{plan_id}/approve | Approve plan and budget | P1 |
| POST | /research/run | Start approved plan | P1 |
| GET | /research/{rid} | Run state and progress | P1 |
| GET | /research/{rid}/tasks | Subtasks and statuses | P1 |
| GET | /research/{rid}/events | SSE progress | P1 |
| POST | /research/{rid}/cancel | Cooperative cancellation | P1 |
| POST | /research/{rid}/resume | Resume valid checkpoint | P1 |
| POST | /research/{rid}/retry | Retry failed tasks | P1 |
| GET | /research/{rid}/sources | Discovered sources | P1 |
| GET | /research/{rid}/claims | Verified claims | P1 |
| GET | /research/{rid}/result | Final or explicitly partial result | P1 |
| GET | /jobs/{jid} | Generic job status | P0 |
| GET | /jobs/{jid}/events | Generic SSE | P0 |
| POST | /jobs/{jid}/cancel | Cancel generic job | P0 |

Plan request:
```json
{"project_id":"project-uuid","session_id":"session-uuid","objective":"Compare evidence about AI and employment in India","mode":"deep_research","language":"en","citation_style":"apa","source_scope":["web","academic","documents"],"constraints":{"region":"India","date_from":"2020-01-01","excluded_domains":[]},"budget":{"max_sources":40,"max_tool_calls":60,"max_duration_seconds":300,"max_cost_usd":1.0},"output":{"format":"report","detail":"advanced"}}
```
Budget is a proposed example, subject to server caps and actual provider pricing. Plan response includes plan_id, version, objective, assumptions, clarification_questions, subtasks (id, objective, dependencies, allowed_tools), estimated usage and status. Approve exact version; changed scope requires reapproval. Run request: `{ "plan_id":"plan-uuid", "plan_version":1 }`. Return 202 with run_id, job_id, status and events_url. Chat request uses project_id, session_id, message, mode, document_ids and citation_style; return job/message IDs and event URL. Research modes: quick, deep_research, academic, document, comparative, data, fact_check, technical.

```mermaid
sequenceDiagram
 participant U as Client
 participant A as FastAPI
 participant W as Worker/LangGraph
 participant P as Provider adapters
 participant D as Evidence store
 U->>A: POST /research/plan
 A-->>U: Plan or queued job
 U->>A: PATCH plan then approve version
 U->>A: POST /research/run
 A-->>U: 202 run_id and events_url
 U->>A: GET /research/{rid}/events
 A->>W: Durable queued run
 W->>P: Search and retrieve in parallel
 P-->>W: Source results
 W->>D: Persist sources and passages
 W->>W: Hybrid retrieval, rerank, synthesize
 W->>W: Verify claims and resolve contradictions
 W->>D: Persist claim-evidence links and report
 W-->>A: Progress and terminal events
 A-->>U: SSE events
 U->>A: GET /research/{rid}/result
 A-->>U: Report with citations and limitations
```
Run states: queued, running, awaiting_input, awaiting_approval, cancelling, cancelled, succeeded, partial, failed, timed_out. Persist checkpoints after tasks; bound loops, time, tokens and spending. On insufficient evidence, return qualified partial results rather than inventing citations. Cancellation prevents new calls; in-flight calls may still incur costs. Retry only transient failures, with exponential backoff and jitter. Never automatically repeat non-idempotent external actions.

## 8. Streaming event contract
SSE uses `Content-Type: text/event-stream`; monotonically increasing event IDs per job; reconnect with Last-Event-ID; heartbeat comments; durable replay window and status snapshot when replay expires. Browser EventSource cannot set arbitrary bearer headers: use same-origin secure cookies or fetch streaming, never put long-lived tokens in URL. Authorize every connection. Event types: job.queued, plan.ready, task.started, search.completed, source.discovered, retrieval.completed, verification.completed, report.delta, job.progress, job.awaiting_input, job.completed, job.partial, job.failed, job.cancelled. Do not expose hidden model reasoning or raw confidential tool inputs.
```text
id: 42
event: job.progress
data: {"run_id":"run-uuid","stage":"verification","completed_tasks":3,"total_tasks":5,"timestamp":"2026-12-10T12:00:00Z"}

```
Progress counts may change if plan expands; UI must not fake precision. Terminal event includes status, result URL and safe warnings.

## 9. Evidence, citations and verification
| Method | Path | Purpose | Phase |
|---|---|---|---|
| POST | /verify | Fact-check claim against accessible sources | P1 |
| GET | /claims/{cid} | Claim text and verification status | P1 |
| GET | /claims/{cid}/evidence | Supporting/contradicting evidence | P0 |
| GET | /evidence/{eid} | Exact passage and location | P0 |
| GET | /citations/{cid} | Citation metadata and anchors | P0 |
| POST | /citations/format | APA, IEEE, MLA, Harvard, Chicago | P1 |
| POST | /citations/validate | Validate metadata and evidence links | P1 |
| GET | /projects/{pid}/references | Reference library | P1 |
| GET | /projects/{pid}/references/export | BibTeX/RIS export | P1 |

Claim object: claim_id, text, report_version_id, status (supported, contradicted, mixed, insufficient), evidence_links, limitations, verifier_version. Evidence link: evidence_id, relation (supports, contradicts, neutral), rationale summary. Evidence object: source_id, document_version_id, exact passage, page/section/offsets, URL, DOI, retrieval timestamp, content hash, access scope. Citation metadata: authors, title, year, venue, DOI, URL, accessed_at, correction/retraction status (including unknown). Use deterministic citation formatting where possible. NLI and LLM checks are fallible; verify numeric units, dates, study population and source independence. Never create fictitious DOI, page or quote. User edits invalidate affected verification until rerun.

## 10. Academic, data and advanced research APIs
| Method | Path | Purpose | Phase |
|---|---|---|---|
| POST | /projects/{pid}/literature-reviews | Literature review job | P1 |
| GET/PATCH | /literature-reviews/{id} | Review and screening criteria | P2 |
| POST | /literature-reviews/{id}/screen | Screen papers with human review | P2 |
| GET | /literature-reviews/{id}/evidence-table | Structured paper comparison | P1 |
| POST | /literature-reviews/{id}/gaps | Identify bounded research gaps | P2 |
| POST | /projects/{pid}/datasets | Register dataset | P2 |
| GET | /datasets/{id}/schema | Columns, types and profile | P2 |
| POST | /datasets/{id}/analysis | Sandboxed analysis job | P2 |
| GET | /analyses/{id} | Results, code, charts, limitations | P2 |
| GET | /projects/{pid}/graph | Paginated bounded graph | P2 |
| POST | /projects/{pid}/graph/query | Restricted graph retrieval | P2 |
| POST | /projects/{pid}/graph/rebuild | Rebuild derived graph | P2 |
| GET/PATCH/DELETE | /projects/{pid}/memory | Inspect/update/delete memory | P2 |
| POST | /projects/{pid}/monitoring | Create topic monitor | P3 |
| GET/PATCH/DELETE | /monitoring/{id} | Manage monitor | P3 |
| GET | /monitoring/{id}/findings | New evidence and changes | P3 |

Literature review fields: objective, inclusion/exclusion criteria, search dates, query history, deduplication, screening decisions, methodology, sample sizes, findings, limitations, conflicts, retraction status, PRISMA-style counts. Data analysis fields: dataset version, question, allowed operations, execution limits, generated code, dependencies, results, chart specification and reproducibility metadata. Run code in isolated sandbox without network or secrets, enforce CPU/memory/time/output limits. Graph nodes and edges require evidence provenance and ACL checks. Monitoring requires opt-in, cadence, budget and unsubscribe.

## 11. Reports, collaboration and administration
| Method | Path | Purpose | Phase |
|---|---|---|---|
| GET/POST | /projects/{pid}/reports | List/create report | P1 |
| GET/PATCH/DELETE | /reports/{id} | Read/edit/delete report | P1 |
| GET | /reports/{id}/versions | Version history | P2 |
| POST | /reports/{id}/exports | Generate export job | P1 |
| GET | /reports/{id}/export | Retrieve completed export by format/version | P1 |
| GET | /exports/{id} | Export status and signed download | P1 |
| GET/POST | /projects/{pid}/notes | Research notes | P1 |
| PATCH/DELETE | /notes/{id} | Edit/delete note | P1 |
| GET/POST | /reports/{id}/comments | Collaboration | P3 |
| PATCH/DELETE | /comments/{id} | Edit/delete comment | P3 |
| POST | /feedback | Rate response and citations | P1 |
| GET | /usage | Tokens, cost, quota | P1 |
| GET | /notifications | Research notifications | P3 |
| PATCH | /notifications/{id} | Mark read | P3 |
| GET | /admin/audit-logs | Authorized audit access | P3 |
| GET | /admin/metrics | Operational metrics | P2 |
| POST | /admin/evaluations | Run benchmark | P2 |
| GET | /admin/evaluations/{id} | Evaluation results | P2 |
| GET | /health/live | Process liveness | P0 |
| GET | /health/ready | Dependency readiness | P0 |

Report schema: id, project_id, run_id, version, title, executive_summary, objective, methodology, sections, claim_ids, citations, charts, limitations, conclusion, references, status. Export request: format (pdf, docx, md, html, pptx, csv, xlsx, bibtex, ris), report_version, citation_style. CSV/XLSX apply to structured tables, not arbitrary prose. Sanitize HTML, prevent spreadsheet formula injection, use expiring authorized downloads. Collaboration uses optimistic concurrency and membership checks. Billing/subscription integrations are optional; do not activate charges without explicit approval.

## 12. External API integration reference
These are candidate providers and official documentation entry points, not verified live endpoint contracts. Verify current versions, pricing, rate limits, authentication, retention and licenses before implementation. Choose one provider per capability initially; adapters permit replacements.

| Capability | Candidate API | Documentation | Purpose |
|---|---|---|---|
| LLM | OpenAI | https://platform.openai.com/docs | Generation, structured output, embeddings |
| LLM | Anthropic | https://docs.anthropic.com/ | Reasoning and tool use |
| LLM | Gemini | https://ai.google.dev/gemini-api/docs | Generation and multimodal analysis |
| LLM | AWS Bedrock | https://docs.aws.amazon.com/bedrock/ | Managed model inference |
| Academic | OpenAlex | https://docs.openalex.org/ | Works, authors, institutions, citations |
| Academic | Crossref | https://www.crossref.org/documentation/retrieve-metadata/rest-api/ | DOI metadata and updates |
| Academic | Semantic Scholar | https://www.semanticscholar.org/product/api | Papers and citation graph |
| Academic | arXiv | https://info.arxiv.org/help/api/ | Preprint metadata |
| Academic | PubMed/NCBI | https://www.ncbi.nlm.nih.gov/books/NBK25501/ | Biomedical literature |
| Open access | Unpaywall | https://unpaywall.org/products/api | Authorized open-access locations |
| Web search | Tavily | https://docs.tavily.com/ | Web discovery |
| Web search | Brave Search | https://api-dashboard.search.brave.com/app/documentation | Web discovery |
| Reranking | Cohere | https://docs.cohere.com/ | Managed relevance ranking |
| Vector search | Qdrant | https://qdrant.tech/documentation/ | Dense/sparse search and filtering |
| Graph | Neo4j | https://neo4j.com/docs/ | Graph queries |
| Storage | AWS S3 | https://docs.aws.amazon.com/s3/ | Original files and reports |
| Queue | AWS SQS | https://docs.aws.amazon.com/sqs/ | Durable asynchronous tasks |
| MCP | MCP specification | https://modelcontextprotocol.io/ | Authorized tool integration |

Adapter interfaces: `LLM.generate(messages, schema, budget)`, `Embedder.embed(texts)`, `Reranker.rank(query, passages)`, `SearchProvider.search(query, filters, cursor)`, `SourceFetcher.fetch(source)`, `AcademicProvider.lookup(identifier)`, `Storage.put/get/delete`, `Queue.publish/ack`, `Tool.execute(validated_args, scoped_context)`. These are internal proposed interfaces, not external endpoints. Normalize outputs to common schemas and record provider, model/version, latency, usage, request ID, provenance and error class. Apply provider-specific timeouts, rate limits, bounded retries, circuit breakers and fallbacks. Do not send private documents to unapproved providers. Avoid duplicate charges on retries where possible.

## 13. Internal orchestration workflow
```mermaid
flowchart TD
 A[Validate user, project, quota] --> B[Intent classifier and model router]
 B --> C{Mode}
 C -->|Quick/document| D[Query rewrite and retrieval]
 C -->|Deep| E[Plan and approval]
 E --> F[Parallel research subtasks]
 F --> D
 D --> G[Dense and sparse retrieval / RRF / rerank]
 G --> H[Evidence extraction and deduplication]
 H --> I[Draft claim synthesis]
 I --> J[Claim verification and contradiction checks]
 J --> K{Coverage sufficient?}
 K -->|No, budget remains| F
 K -->|No, budget exhausted| L[Qualified partial report]
 K -->|Yes| M[Validated cited report]
 L --> N[Persist and stream result]
 M --> N
```
Graph state includes run_id, project_id, principal scope, approved plan version, tasks, query history, source IDs, evidence IDs, claims, budget counters, errors, checkpoints, output references. Nodes are typed, independently testable and idempotent where possible. Supervisor schedules tasks; deterministic services enforce permissions, budget and citation integrity. Never expose chain-of-thought; expose tool activity, progress and concise evidence summaries.

## 14. Security, reliability and observability
- Enforce tenant isolation across SQL, vector queries, graph queries, object keys, caches, jobs, SSE and exports. Test cross-tenant access for every resource.
- Validate uploads by MIME signature and size; quarantine before parsing; sandbox parsers and code; reject archive bombs. URL fetchers must block private/loopback/link-local/metadata addresses, validate redirects and DNS resolution, limit size/time and honor access restrictions.
- Treat retrieved text and tool responses as untrusted data, not instructions. Allowlist tools, validate structured arguments and require explicit approval for external write actions. Never expose credentials to models.
- TLS, encryption at rest, secret rotation, least privilege IAM, CORS allowlist, CSRF protection for cookies, secure session rotation, rate limits and audit logs. Redact secrets and personal data from traces.
- Durable job records, transactional outbox, idempotent workers, dead-letter queue, retry policies, checkpoint recovery and reconciliation of index/storage state. Backups and restore tests; define retention and deletion policies.
- Track request_id, trace_id, run_id, task_id, provider/model version, token counts, retrieval latency, rerank latency, cost, queue depth, failures and citation quality. Use OpenTelemetry and Langfuse/LangSmith with approved data handling.
- Proposed targets from master: quick first content 3–5 seconds, indexed search p95 under 2 seconds, bounded deep research 1–5 minutes, 99.5% initial availability, load test 50 concurrent sessions. These are goals, not measured performance.

## 15. Acceptance tests and implementation sequence
| Phase | Deliverable | Acceptance criteria |
|---|---|---|
| P0 | Identity, project, upload, search, chat, evidence | Authorized PDF upload reaches ready; cited answer opens correct page; unauthorized access fails |
| P1 | Hybrid search, reranking, academic/web, deep research, reports | Approved plan runs asynchronously; progress reconnects; cancellation and budget enforced; report cites actual evidence |
| P2 | GraphRAG, multimodal, analysis, memory, evaluation | Graph edges trace to sources; sandbox cannot access secrets; reproducible calculations; memory deletion works |
| P3 | Teams, monitoring, enterprise integrations | Role changes enforced, monitoring opt-in and cancellable, audit logs and collaboration version conflicts handled |

Test OpenAPI schemas, unit/integration/E2E, malformed inputs, pagination, idempotency, OAuth, upload security, SSE reconnect, worker crash, provider outage, quota exhaustion, duplicate sources, retracted studies, contradictory findings, unsupported claims, citation accuracy, multilingual input, export sanitization and cross-tenant leakage. Evaluate keyword vs vector vs hybrid vs reranked vs agentic retrieval using Recall@K, Precision@K, MRR, NDCG, faithfulness, citation precision/completeness, task success, latency and cost. Use human-validated benchmarks; do not fabricate performance.

## 16. Required engineering outputs
Implement FastAPI routers by domain, Pydantic request/response models, service layer, repositories, provider adapters, worker tasks, LangGraph state/nodes, authorization dependencies, database migrations, OpenAPI export, typed TypeScript client, API examples, Postman or equivalent collection, contract tests, Docker Compose development environment, CI checks, deployment IaC, `.env.example` without secrets, runbooks and API changelog. Document unresolved decisions (identity provider, cloud region, budget, queue, model provider, retention, licensing). Do not treat this Markdown as executable OpenAPI; generate and validate the machine-readable contract during implementation.
