# ResearchFlow AI — Complete Project Overview

> **Tagline (proposed):** From Information to Verified Intelligence.
> **Document status:** Proposed consolidated product and engineering overview; not evidence of implementation.
> **Project category:** Cloud-native, full-stack, evidence-grounded agentic AI research platform.
> **Audience:** Project owners, developers, Claude and other coding assistants, reviewers and technical mentors.

## 1. Purpose and authority

This document explains the complete product vision, intended functionality, AI concepts, workflows, architecture, technology choices, design direction, engineering controls and delivery strategy. Read it together with `CLAUDE.md`, `UI_UX_REQUIREMENTS.md`, and the approved user requirements, system requirements, architecture, technology stack and roadmap. Detailed approved specifications take precedence over this overview. A proposed feature or technology is not authorization to implement it. Resolve conflicts with the project owner. Do not silently omit requirements or expand scope. There is no character limit for this documentation.

## 2. Executive summary

ResearchFlow AI is an intelligent research environment that transforms a research objective into organized, inspectable, evidence-grounded knowledge. Unlike a conventional chatbot that primarily responds using model knowledge, it can discover authorized web and academic sources, ingest private documents, retrieve relevant passages using hybrid search, re-rank evidence, coordinate multi-step research, analyze findings, verify claims, expose contradictions, attach traceable citations and produce structured reports. Users can save projects, resume research, inspect original evidence and export their work. The platform combines LLMs, NLP, RAG, agentic AI, information retrieval, knowledge graphs, multimodal processing, reproducible analytics, full-stack engineering and cloud operations. It assists research; it does not guarantee truth, completeness or replacement of expert judgment.

## 3. Problem, vision and objectives

| Problem | Proposed solution |
|---|---|
| Information overload and slow manual research | Automated discovery, planning, filtering and synthesis |
| Keyword search misses meaning; semantic search misses exact terms | BM25 plus dense retrieval, rank fusion and re-ranking |
| Hallucinations and fabricated references | Claim-level evidence, verification and citation validation |
| Outdated model knowledge | Authorized live web and academic discovery with dates |
| Complex papers and scanned files | Document intelligence, OCR, structured extraction and multimodal analysis |
| Conflicting findings | Evidence comparison, contradiction detection and uncertainty disclosure |
| Fragmented knowledge | Projects, persistent memory and provenance-aware knowledge graphs |
| Manual analysis and reporting | Reproducible Python/SQL analysis and structured exports |
| Poor research transparency | Inspectable source passages, methodology and research activity |
| Generic chatbot experiences | Distinctive, accessible professional research workspace |

**Vision:** Transform fragmented information into connected, understandable and verifiable knowledge.

**Mission:** Make research faster, more accessible, transparent, reproducible and efficient while preserving user control.

**Engineering objectives:** Demonstrate measurable retrieval quality, grounded generation, reliable orchestration, tenant isolation, secure cloud deployment, maintainable code and controlled cost. Build a working product, not a collection of disconnected demonstrations.

## 4. Users and use cases

| Persona | Needs and example tasks |
|---|---|
| Students | Understand topics, compare papers, prepare assignments and projects with references |
| Researchers and PhD scholars | Literature reviews, evidence extraction, research gaps, methodology comparison |
| Professors | Teaching material, academic discovery and research supervision |
| Engineers | Technical documentation research, architecture comparisons, repository analysis |
| Data and business analysts | Dataset exploration, market research, evidence-based reports |
| Product managers and entrepreneurs | Technology assessment, competitor research, decision support |
| Journalists | Source discovery, fact-checking and contradictory claims |
| Corporate teams | Authorized internal knowledge search, collaborative research and reports |
| General users | Understand complex topics at an appropriate reading level |

Users expect accurate and relevant answers, fresh sources where needed, original evidence, clear limitations, customizable depth and format, reliable uploads, transparent progress, privacy, responsive design, accessible controls and the ability to resume or export work.

## 5. Product positioning and inspiration

Conceptual benchmarks: Perplexity for cited web answers; Elicit for literature extraction; Consensus for scientific evidence; NotebookLM for source-grounded document research; ChatGPT and Gemini deep research for planning and synthesis; SciSpace for paper comprehension; Scite for citation context; Semantic Scholar for academic discovery; ResearchRabbit and Connected Papers for citation networks; Zotero for reference management. These are design references, not a live competitive audit or a claim of superiority. Build an original product and do not copy proprietary assets.

## 6. Functional scope

| ID family | Capability | Intended behavior |
|---|---|---|
| AUTH | Accounts and access | Registration, login, Google/GitHub sign-in if approved, verification, password recovery, MFA, profiles, organization accounts, RBAC, usage, export and deletion |
| INPUT | Research inputs | Natural language, PDFs, DOCX, TXT, PPTX, CSV, Excel, JSON, URLs, images, charts, optional voice and authorized code repositories; multiple sources and collections |
| MODE | Research modes | Quick, deep, academic, document, comparative, data, fact-check and technical research |
| PLAN | Research planning | Clarify consequential ambiguity, decompose objective, editable plan, approval where needed, estimates, parallel tasks, adaptive plan and progress |
| SEARCH | Source discovery | Web, academic APIs, government and institutional sources, public datasets and authorized enterprise sources; filters for date, language, author, domain, type, peer review and relevance |
| DOC | Document intelligence | Parse, OCR, summarize, answer questions, extract tables/equations/images, compare documents, preserve pages, versions and references |
| PAPER | Academic extraction | Title, authors, year, DOI, abstract, objective, methodology, dataset, sample, findings, metrics, limitations, future work, conflicts of interest and retraction status when available |
| REVIEW | Literature review | Themes, chronology, methods, findings, disagreements, gaps; optional systematic review with inclusion/exclusion, deduplication, screening, extraction, PRISMA-style accounting and human review |
| CITE | Citations | Claim-level links, exact passages, pages, sections, source metadata, APA/IEEE/MLA/Harvard/Chicago, BibTeX/RIS, duplicate detection and correction checks |
| VERIFY | Evidence verification | Supported, contradicted, mixed or insufficient evidence; primary/secondary distinction, numerical checks and uncertainty |
| GAP | Research gaps | Methodological, dataset, geographic, population and conflicting evidence gaps scoped to reviewed sources |
| DATA | Analytics | EDA, descriptive statistics, missing values, correlations, trends, anomalies, hypothesis testing, approved predictive analysis and charts using actual computation |
| WORK | Research workspace | Projects, sessions, conversations, plans, sources, notes, bookmarks, reports, charts, tasks and history; resume and manage memory |
| GRAPH | Knowledge graphs | Authors, papers, concepts, organizations, technologies, findings and citation relationships with provenance |
| REPORT | Reporting | Literature, executive, technical, comparative, business, study and presentation outputs; editing and approved versioning |
| EXPORT | Exports | PDF, DOCX, Markdown, HTML, PPTX, CSV, Excel, BibTeX and RIS as appropriate to approved phases |
| TEAM | Collaboration | Shared workspaces, roles, comments, annotations, versions, tasks and activity |
| PREF | Personalization | Reading level, language, translation, optional TTS, appearance, accessibility and preferences |
| MON | Monitoring | New papers, retractions, source updates and contradictory evidence; approved notification schedules |

These ID families are overview labels, not replacements for formal requirement IDs. Advanced functionality is phased and subject to approval.

## 7. Research modes and user journey

Quick research uses bounded retrieval and concise answers. Deep research uses planning, multiple searches, synthesis and verification. Academic mode emphasizes scholarly metadata and evidence. Document mode prioritizes selected authorized files. Comparative mode builds consistent comparison criteria. Data mode executes reproducible analysis. Fact-check mode evaluates specific claims. Technical mode prioritizes documentation, versions and authorized code sources.

A typical user signs in, creates a project, enters a question, attaches sources, chooses research depth and filters, reviews a plan when appropriate, starts a job, monitors actual progress, inspects findings and citations, asks follow-ups, edits a report, exports it and resumes later. Users can cancel jobs, retry failures, correct inputs, manage sources and delete authorized data. Consequential actions require approval.

## 8. End-to-end workflow

```mermaid
flowchart TD
 A[User question or files] --> B[Authentication and workspace authorization]
 B --> C[Validate input and understand intent]
 C --> D[Select research mode and plan]
 D --> E{Approval needed?}
 E -->|Yes| F[User reviews plan]
 E -->|No| G[Supervisor schedules tasks]
 F -->|Approved| G
 G --> H[Authorized web and academic discovery]
 G --> I[Private document and dataset retrieval]
 H --> J[Ingest new sources and preserve provenance]
 I --> K[Authorized indexed evidence]
 J --> K
 K --> L[BM25 and dense retrieval]
 L --> M[Rank fusion and deduplication]
 M --> N[Cross-encoder re-ranking and context selection]
 N --> O[LLM analysis and optional graph or data tools]
 O --> P[Extract claims and verify evidence]
 P --> Q{Evidence sufficient?}
 Q -->|Yes| R[Validate citations and synthesize]
 Q -->|No, budget remains| G
 Q -->|No, budget exhausted| S[Qualified partial findings]
 S --> R
 R --> T[Answer, report, charts and references]
 T --> U[Save, inspect, export or follow up]
```

Security, access control, tracing, evaluation, cancellation and cost budgets apply throughout. The workflow adapts to task type; existing indexed documents do not need to be re-ingested on every query.

## 9. Knowledge ingestion and storage

```mermaid
flowchart TD
 A[Uploads or authorized connectors] --> B[Validate type, size, malware and permissions]
 B --> C[Parse text, layout, tables, images and OCR]
 C --> D[Clean, normalize and deduplicate]
 D --> E[Extract metadata and preserve source locations]
 E --> F[Chunk by semantic or structural boundaries]
 F --> G[Versioned dense embeddings]
 F --> H[Sparse keyword index]
 F --> I[Optional entity and relation extraction]
 G --> J[Vector store]
 H --> K[Search index]
 I --> L[Graph store]
 B --> M[Original files in object storage]
 E --> N[Metadata and ACLs in relational DB]
```

Sources include authorized web pages, OpenAlex, Crossref, arXiv, PubMed, Semantic Scholar, government sources, WHO, World Bank, UN, technical documentation, private collections and datasets. Respect licensing, robots policies where applicable, API terms, paywalls and access rights. Preserve source URL, DOI, author, date, retrieval timestamp, document/version/chunk IDs, page, section, table coordinates where available, content hash and tenant permissions. Use retries, idempotency, processing status, versioned indexes, re-indexing and deletion. Chunking strategies include fixed, recursive, sentence, semantic, hierarchical, parent-child, table, code and layout-aware approaches. A starting experiment of 400–800 tokens with 50–100 overlap is illustrative, not a fixed requirement.

## 10. AI retrieval and generation engine

RAG retrieves external evidence before generation. Dense retrieval uses embeddings and similarity (cosine, dot product or Euclidean as appropriate); sparse retrieval uses BM25 and exact terms. HNSW or other approximate nearest-neighbor indexes improve vector search efficiency. Apply tenant and metadata filters before evidence reaches the model. Query understanding includes intent, context, entity recognition, language, time constraints, rewriting, expansion, decomposition, multi-query and optional HyDE. Hypothetical generated text is a retrieval aid, never evidence.

Hybrid search combines dense and sparse rankings using Reciprocal Rank Fusion: `RRF(d) = sum(1/(k + rank_i(d)))`. Cross-encoder re-ranking evaluates query-passage relevance. Select diverse, relevant, credible evidence within the context budget; deduplicate and compress without losing provenance. Illustrative candidate funnel: 100 retrieved → 50 fused/deduplicated → 20 re-ranked → 8 selected; tune experimentally. Graph retrieval can supplement, not necessarily replace, hybrid retrieval.

RAG variants: basic/naive, advanced, modular, agentic, corrective, adaptive, Self-RAG-inspired, GraphRAG, multimodal, multi-hop, hierarchical, federated and temporal. Implement only justified variants. Corrective retrieval is bounded; insufficient evidence must be disclosed. Model routing selects approved reasoning, smaller utility, embedding, reranking and multimodal models based on quality, cost and latency. Existing pretrained models are sufficient initially; optional fine-tuning/LoRA requires a demonstrated need and approved data.

## 11. Agentic AI and orchestration

| Logical responsibility | Function |
|---|---|
| Supervisor | Route tasks, manage state, budgets, checkpoints and termination |
| Intent and planning | Understand objective, decompose and adapt plan |
| Search and academic discovery | Query approved external sources |
| Document and extraction | Parse and extract structured evidence |
| Retrieval | Hybrid search, filters, fusion and re-ranking |
| Analysis | Synthesize findings and compare evidence |
| Data analysis | Invoke restricted Python/SQL tools |
| Knowledge graph | Extract and traverse provenance-aware relationships |
| Verification and contradiction | Evaluate claims and conflicting evidence |
| Citation | Map claims to source passages and validate references |
| Critic and report | Review quality, generate structured output |
| Memory and monitoring | Manage authorized context and scheduled research |

These are logical roles, not a requirement for a separate LLM agent per role. Use deterministic code for permissions, formatting, calculations and predictable tasks. LangChain provides integrations; LangGraph provides stateful orchestration, conditional routing, parallel execution and checkpoints. ReAct, plan-and-execute, reflection, tool/function calling, structured outputs and human-in-the-loop are available patterns. MCP may standardize approved tool integrations. State includes plan, tasks, source IDs, intermediate outputs, verification, retries, budget, approvals and report. Every tool has typed contracts, least privilege, timeouts, retry limits, cancellation and cost bounds. Never execute instructions embedded in retrieved content.

## 12. Evidence integrity and citations

```mermaid
flowchart TD
 A[Draft findings] --> B[Extract material factual claims]
 B --> C[Retrieve original evidence]
 C --> D[NLI, source assessment and numerical checks]
 D --> E{Evidence classification}
 E -->|Supported| F[Retain with citation]
 E -->|Mixed or uncertain| G[Qualify and show disagreement]
 E -->|Unsupported| H[Remove or research within budget]
 F --> I[Validate source identifiers and passages]
 G --> I
 H --> I
 I --> J[Final grounded report with limitations]
```

Never fabricate papers, DOI, authors, URLs, quotes, dates, statistics, citations or results. Distinguish source-reported findings, interpretations, hypotheses and assumptions. Check source relevance, authority, methodology, freshness, independence, corrections, retractions and conflicts of interest where feasible. An illustrative source rubric is authority 25%, relevance 25%, methodology 25%, freshness 10%, independent corroboration 15%; this is not a probability of truth and requires validation. NLI and model judgments are fallible. Show exact passages, page references and source metadata. Report conflicting evidence, search scope and limitations; do not promise exhaustive coverage or elimination of hallucinations.

## 13. Knowledge graph, multimodal intelligence and analytics

GraphRAG uses entity recognition, relation extraction, graph traversal and optionally Neo4j/Cypher to connect authors, papers, topics, organizations, citations and findings. Each edge must have evidence provenance and permissions. Support 2D/3D visualization, search, filters, selection, expansion, clustering, pan/zoom and accessible list alternatives. Do not invent relationships.

Multimodal processing handles scanned text, figures, charts, images, tables and equations using OCR, layout-aware parsers and approved vision models. Preserve page and region references. Data analysis uses sandboxed Python/SQL with resource limits, no unauthorized network access, schema/unit validation, missing-value handling and reproducible code. Charts must use actual data, labels, units and accessible alternatives. Predictive or statistical findings must disclose assumptions and limitations.

## 14. Memory, collaboration and reports

Separate working/session state, short-term context, durable project history, semantic memory, episodic research history, procedural workflow state and user preferences. PostgreSQL stores durable records, Redis temporary state, vector storage semantic retrieval and object storage originals. Users inspect, correct and delete authorized memory. Enforce tenant boundaries and retention policies.

Reports include title, executive summary, objective, methodology, findings, analysis, charts/tables, limitations, conclusion and references. Support editing, approved versions and exports while preserving citations. Collaboration includes workspace roles, comments, annotations, activity, shared sources and reports. Monitoring jobs may check new literature, corrections or changes using approved schedules and notification controls.

## 15. Logical architecture

```mermaid
flowchart TD
 A[Next.js frontend] --> B[FastAPI API and authorization]
 B --> C[Research orchestration and model gateway]
 B --> D[Async queue and ingestion workers]
 C --> E[Retrieval and re-ranking]
 C --> F[Approved LLM and tool providers]
 C --> G[Verification and reporting]
 D --> H[Object storage]
 D --> I[PostgreSQL]
 D --> J[Vector and sparse indexes]
 E --> J
 E --> K[Optional graph DB]
 C --> I
 C --> L[Redis cache and temporary state]
 G --> H
 B --> M[Progress events and observability]
 C --> M
 D --> M
```

Start with a modular backend and workers rather than unnecessary microservices. Separate presentation, API, domain services, orchestration, retrieval, storage, external adapters and evaluation. Use provider-independent interfaces and explicit data contracts.

## 16. Proposed technology stack

| Layer | Proposed choice and alternatives |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS; shadcn/ui subject to approval |
| UI motion and 3D | CSS/SVG first, Motion for React, Three.js, React Three Fiber/Drei where justified; GSAP or Spline optional alternatives |
| Backend | Python, FastAPI, Pydantic |
| AI orchestration | LangChain, LangGraph; MCP for approved integrations |
| LLMs | Approved GPT, Claude, Gemini or open-weight Llama/Qwen/Mistral; provider SDKs or LiteLLM |
| Embeddings | BGE/E5 or approved managed embeddings |
| Re-ranking | BGE cross-encoder or approved managed reranker |
| Vector storage | Qdrant or pgvector; Pinecone, Weaviate, Milvus, FAISS considered if justified |
| Sparse search | BM25 using approved search index, e.g. OpenSearch; PostgreSQL full-text as simpler alternative with different ranking |
| Relational DB | PostgreSQL |
| Graph DB | Neo4j in advanced phase |
| Cache | Redis |
| Jobs | Celery with approved broker or SQS-based workers; RabbitMQ/managed queues as alternatives |
| Parsing | Docling, PyMuPDF; optional GROBID, Tesseract, Unstructured, Trafilatura, Beautiful Soup |
| Analytics | Pandas, NumPy, SciPy, scikit-learn/PyTorch where justified; Plotly/Recharts |
| Authentication | Approved Auth.js/Cognito or equivalent with server authorization |
| Streaming | Server-Sent Events, reconnectable job status |
| Cloud | AWS proposed; Azure or GCP alternatives |
| Infrastructure | Docker, Terraform, GitHub Actions, Git |
| Evaluation | RAGAS, DeepEval or custom metrics plus human-validated benchmarks |
| Observability | Langfuse or LangSmith, OpenTelemetry, CloudWatch; Prometheus/Grafana where justified |
| Testing | Pytest, API tests, Playwright, Postman where useful |

Select one suitable tool per capability unless an approved reason requires more. Pin compatible versions and verify current documentation. Do not install all alternatives or incur costs without approval.

## 17. Data model and API overview

Core entities: users, workspaces, memberships, roles, projects, sessions, messages, documents, document versions, chunks, sources, embeddings, plans, tasks, agent runs, claims, evidence, citations, reports, report versions, notes, bookmarks, feedback, usage and audit events. A workspace owns projects; projects contain sessions, documents and reports; document versions contain chunks; claims link through evidence to source passages; citations reference stable source IDs. Enforce resource-level permissions and deletion consistency across stores.

Representative API contracts (proposed, versioned under an approved prefix): `POST /auth/register`, `POST /auth/login`, `GET/POST /projects`, `POST /documents/upload`, `GET /documents/{id}/status`, `POST /search`, `POST /chat`, `POST /research/plan`, `POST /research/run`, `GET /research/{id}/events`, `POST /research/{id}/cancel`, `GET /research/{id}/sources`, `GET /claims/{id}/evidence`, `POST /verify`, `POST /reports`, `GET /reports/{id}/export`, `POST /feedback`, `GET /usage`, `DELETE /projects/{id}`. Define schemas, authentication, authorization, validation, pagination, rate limits, idempotency, error contracts, tracing and API versioning. Actual routes follow approved API specification.

## 18. UI/UX and signature 3D design

ResearchFlow AI must look like an intentionally crafted professional product, not a generic AI-generated SaaS template or chatbot clone. Proposed visual identity: **Research Observatory**, a spatial representation of scattered documents becoming connected evidence. Use original branding, editorial typography, controlled contrast, realistic shadows, deliberate spacing and restrained depth. Inspiration: Apple, Linear, Vercel, Stripe, Spline, Raycast, Perplexity, NotebookLM and Elicit; do not copy assets or layouts.

Proposed design tokens: light background `#F8FAFC`, surface `#FFFFFF`, primary `#4338CA`, text `#0F172A`; dark background `#0B1120`, surface `#111827`, accent `#A5B4FC`, text `#F1F5F9`; Inter/system sans-serif, Lucide icons, semantic CSS variables, light/dark/system themes. Verify contrast and approve final tokens.

Screen inventory: landing/product/features/how-it-works/use-cases/about/documentation/legal pages where approved; authentication, recovery, verification and onboarding; dashboard, projects, research composer, mode selection, plan editor, execution timeline, results, evidence inspector, citation manager, source library, PDF viewer, academic search, literature review, paper comparison, contradiction and gap views, knowledge graph, data analysis, report editor, exports, collaboration, monitoring, profile, preferences, privacy, usage and administration where approved.

Desktop workspace: collapsible navigation on left, research content in center, resizable evidence panel on right. Mobile uses adaptive navigation and evidence drawers. Research composer supports files, URLs, filters, depth, citation style, language and output settings with progressive disclosure. Citations open exact evidence passages. Progress reflects actual backend events, never fake percentages.

3D: cinematic landing hero with floating document layers, connected evidence nodes, realistic materials, lighting, subtle parallax and controlled camera movement; meaningful interactive 3D knowledge graph with 2D fallback; restrained card perspective and depth in the application. Motion: purposeful transitions, hover feedback, panel expansion, skeletons, uploads, citation highlighting and chart transitions. Avoid generic gradients, excessive glassmorphism/neon, random particles, robot illustrations, repetitive cards, fake testimonials/statistics and decorative effects that distract from work. Use CSS/SVG first; lazy-load WebGL, cap rendering quality, pause off-screen animation, respect reduced motion and provide static fallbacks. Essential tasks must work without WebGL. Target WCAG 2.2 AA, keyboard navigation, screen readers, visible focus, accessible dialogs, text resizing, touch targets and chart alternatives. Handle empty, loading, processing, partial success, error, offline, permission denied, rate limited, cancelled, timeout, retry and unsupported-device states. Target LCP ≤2.5s, INP ≤200ms and CLS ≤0.1; measure rather than claim. Detailed design authority is `UI_UX_REQUIREMENTS.md`.

## 19. Cloud deployment and operations

Proposed AWS topology: CloudFront/WAF → ALB → ECS Fargate frontend/API containers and separate workers → SQS or approved queue → RDS PostgreSQL, S3, vector store, optional graph store and ElastiCache Redis. Use IAM least privilege, Secrets Manager, private networking, TLS, CloudWatch, backups and approved LLM APIs or Bedrock. Azure alternatives: Container Apps, Blob Storage, PostgreSQL, Azure AI, Service Bus, Monitor, Key Vault, Entra External ID. GCP alternatives: Cloud Run, Cloud Storage, Cloud SQL, Vertex AI, Pub/Sub, Monitoring, Secret Manager, Identity Platform. Do not deploy multiple clouds or Kubernetes initially without justification.

Use separate development/test/production environments, Docker, Terraform, CI/CD, health checks, autoscaling, queue backpressure, retries, dead-letter handling, idempotency, backup/restore tests and rollback procedures. Initial local development assumption: 4-core CPU, 16 GB RAM, 30–50 GB disk, hosted models so GPU optional; Linux/macOS or Windows WSL. Initial cloud sizing experiment: 2–4 vCPU and 4–8 GB for application services plus separate database; validate under load.

## 20. Security, privacy and responsible AI

Authenticate users and authorize every resource and tool. Enforce tenant isolation at ingestion, retrieval, cache, graph, storage, export and logs. Use TLS, encryption at rest, secure password hashing/session handling, secret management, input validation, malware scanning, upload limits, audit events, quotas and least privilege. Defend against prompt injection, SSRF, path traversal, XSS, SQL injection, malicious documents, unsafe code execution, dependency vulnerabilities and cross-tenant leakage. External content is untrusted data, never instructions. Restrict tool execution and outbound network access. Do not expose credentials or confidential research to unauthorized providers. Provide retention, export and deletion controls covering originals, chunks, embeddings, caches, graphs and backups under policy. Respect copyright and source access. Do not promise legal compliance without assessment. Human review is required for consequential research decisions.

## 21. Non-functional requirements and proposed targets

| Area | Initial target or requirement |
|---|---|
| First streamed response | 3–5 seconds for suitable quick tasks |
| Deep research | 1–5 minutes for bounded representative tasks, with progress and cancellation |
| Retrieval | p95 under 2 seconds on defined benchmark |
| Availability | 99.5% monthly proposed target |
| Concurrency | Test at least 50 concurrent users under defined workload |
| Reliability | Resumable jobs, bounded retries, tested recovery |
| Accessibility | WCAG 2.2 AA target |
| Integrity | Material factual claims traceable or explicitly qualified |
| Maintainability | Modular typed code, tests, documentation and versioned contracts |
| Portability | Reproducible containerized deployment |
| Privacy | Tenant isolation, retention and deletion |
| Cost | Per-job token/tool budgets, quotas and spending limits |

All numerical targets are proposals, not measured results or guarantees. Establish workload, datasets, environments and acceptance thresholds before evaluation.

## 22. Evaluation, testing and LLMOps

Retrieval metrics: Precision@K, Recall@K, MRR, NDCG, context precision/recall. Generation metrics: correctness, relevance, completeness, faithfulness, citation precision/completeness, unsupported claim rate, contradiction handling and abstention. Agent metrics: task success, tool selection, coverage, retries, failures, intervention, latency and cost. Compare keyword-only, dense-only, hybrid, hybrid plus re-ranking and agentic approaches using the same benchmark. Proposed benchmark: 100–300 human-validated questions, expected answers and supporting evidence; include representative domains and difficult cases. Do not fabricate scores.

Testing: unit, integration, API, end-to-end, retrieval, citation, regression, security, load, accessibility, cost, backup/restore and user acceptance. Include conflicting, outdated, retracted, missing, scanned, malformed, multilingual and duplicate sources; incorrect DOI, tool failure, timeouts, budget exhaustion, prompt injection, cross-tenant access and cancellation. Record actual test commands, passed/failed/not-run status and limitations.

LLMOps tracks model/prompt/embedding/index/dataset versions, token usage, retrieval ranks, tool calls, agent state, retries, errors, latency, cost, feedback and evaluation. Redact sensitive traces. Use monitoring and regression gates to justify improvements. Cost controls: cache, deduplicate, batch embeddings, route simpler tasks to smaller models, compress context, cap loops, enforce quotas and shut down unused resources. Illustrative cost only: 100 users × 10 tasks × ₹5 plus ₹2,000 fixed = ₹7,000/month; not current pricing or a budget commitment.

## 23. Main technical concepts inventory

- AI/ML: generative AI, LLMs, transformers, attention, deep learning, NLP, tokenization, embeddings, NER, classification, NLI, cross-encoders, prompt engineering, zero/few-shot prompting, structured output, model routing, optional fine-tuning/LoRA.
- Information retrieval: BM25, dense/sparse retrieval, similarity, ANN/HNSW, hybrid search, RRF, re-ranking, metadata filters, query rewriting/expansion/decomposition, HyDE, context compression, multi-hop retrieval and all approved RAG variants.
- Agentic systems: agents, multi-agent orchestration, LangChain, LangGraph, MCP, ReAct, plan-and-execute, tool calling, reflection, human approval, parallelism, state, memory, checkpoints and bounded corrective loops.
- Data engineering: ETL, ingestion, parsing, OCR, cleaning, deduplication, chunking, metadata, provenance, vector/relational/graph databases, knowledge graphs and reproducible analytics.
- Trustworthy AI: grounding, claim extraction, fact-checking, contradiction detection, citation validation, source assessment, uncertainty, guardrails, prompt injection defense and privacy.
- Software/cloud: full-stack development, REST, SSE, asynchronous jobs, queues, caching, distributed systems, containers, load balancing, autoscaling, IAM, IaC, CI/CD, DevOps, security and observability.
- UI/UX: design systems, responsive layouts, accessibility, motion design, micro-interactions, WebGL, 3D graphics, data visualization and performance optimization.
- Evaluation: IR metrics, LLM and agent evaluation, human benchmarks, regression testing, LLMOps, versioning and cost optimization.

## 24. Delivery roadmap and priorities

| Phase | Deliverable |
|---|---|
| 1 | Foundation, repository, environment, authentication baseline and LLM integration |
| 2 | Document ingestion, embeddings, basic RAG and page citations |
| 3 | BM25, hybrid retrieval, RRF, query optimization, re-ranking and benchmark |
| 4 | LangGraph research planning, tools, web/academic discovery, bounded agents |
| 5 | Claim verification, contradictions, citations and literature review |
| 6 | GraphRAG, multimodal retrieval, memory and advanced analytics |
| 7 | Full-stack workspace, reports, premium design and approved 3D experiences |
| 8 | Cloud deployment, queues, CI/CD, security hardening and operational recovery |
| 9 | Evaluation, LLMOps, optimization, documentation and demonstration |

Build security, UI foundations and tests throughout. First vertical slice: upload PDF → parse → chunk → embed → retrieve → answer with page citations. P0 MVP: accounts/projects, upload, basic RAG, citations, chat and deployable foundation. P1: hybrid, re-ranking, query decomposition, web/academic search, agents, verification, literature review, export and evaluation. P2: GraphRAG, multimodal, data tools, routing, memory, live progress, retraction checks and LLMOps. P3: collaboration, monitoring, MCP, federated retrieval, multilingual expansion, systematic reviews, SSO and optional fine-tuning. Priorities and phase sequencing require owner approval.

Illustrative 16-week student-team schedule: weeks 1–2 foundation; 3–4 basic RAG; 5–6 retrieval improvements; 7–8 agents and discovery; 9–10 verification and citations; 11–12 advanced modules; 13–14 cloud and security; 15–16 evaluation and demo. Enterprise scope may take substantially longer. Suggested five logical team roles: AI retrieval, agentic AI, backend, frontend, cloud/LLMOps; share testing and documentation. Team size and dates are not confirmed.

## 25. Repository and documentation

```text
ResearchFlow-AI/
  CLAUDE.md
  README.md
  docs/
    PROJECT_OVERVIEW.md
    USER_REQUIREMENTS.md
    SYSTEM_REQUIREMENTS.md
    UI_UX_REQUIREMENTS.md
    PROJECT_RULES.md
    ARCHITECTURE.md
    TECH_STACK.md
    DEVELOPMENT_ROADMAP.md
    AI_WORKFLOW.md
    RAG_PIPELINE.md
    AGENT_ARCHITECTURE.md
    DATABASE_SCHEMA.md
    API_SPECIFICATION.md
    SECURITY_POLICY.md
    TESTING_STRATEGY.md
    EVALUATION_METRICS.md
    ACCEPTANCE_CRITERIA.md
    REQUIREMENT_TRACEABILITY.md
    PROJECT_STATUS.md
    DECISIONS.md
    CHANGELOG.md
  frontend/
  backend/
  ai_engine/
    agents/ workflows/ prompts/ rag/ embeddings/ retrieval/
    reranking/ verification/ citations/ memory/ knowledge_graph/ model_router/
  ingestion/
    parsers/ chunking/ connectors/ preprocessing/
  workers/
  evaluation/
    datasets/ benchmarks/ metrics/
  infrastructure/
    terraform/ docker/
  tests/
  .github/workflows/
  .env.example
  docker-compose.yml
```

This is a proposed layout, not an inventory of existing files. Maintain requirement IDs, acceptance criteria, related modules/tests, status, dependencies and limitations. Status values: NOT STARTED, PLANNED, IN PROGRESS, IMPLEMENTED, TESTED, BLOCKED, DEFERRED WITH APPROVAL. Record architecture decisions and approved changes. Never commit secrets.

## 26. Governance and Claude handoff

Follow `CLAUDE.md`. Inspect available documents and repository before coding. Plan each task, identify requirements, affected files, risks, dependencies, tests and acceptance criteria. Obtain explicit approval for scope, architecture, technology, paid services, destructive actions, private data disclosure, security changes, breaking changes and deployment. Do not modify unrelated files, overengineer, skip approved requirements, fabricate progress or weaken tests. Routine authorized implementation can proceed within scope. Use KISS, DRY, YAGNI, appropriate SOLID and least privilege. After each task report changes, tests, blockers, limitations and scope compliance; update project status and stop before unapproved next work. Prompt instructions alone cannot enforce boundaries; use sandboxing, tool permissions, protected branches, CI gates, IAM and spending limits.

## 27. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Excessive scope | Phased delivery and approved acceptance gates |
| Poor retrieval | Benchmark chunking, embeddings, fusion and reranking |
| Hallucinations | Evidence verification, qualified answers and human review |
| API limits or unavailable sources | Bounded retries, alternative approved sources, explicit limitations |
| Cost escalation | Budgets, caching, routing, quotas and approval |
| Private data leakage | Tenant filters, access controls, secure traces and tests |
| Malicious external instructions | Untrusted-data separation and restricted tools |
| Slow 3D UI | Lazy loading, adaptive quality, static fallback and performance tests |
| Fragile agents | Typed tools, checkpoints, bounded loops and cancellation |
| Misleading evaluation | Human-validated datasets, reproducible comparisons and honest reporting |
| Licensing or retraction issues | Respect access rights, check metadata and disclose uncertainty |

## 28. Example complete research task

User asks: “Compare RAG and fine-tuning for healthcare AI using recent research papers, identify advantages, limitations and research gaps, and generate a cited report.” The system authenticates, clarifies date range if needed, plans subquestions, discovers authorized papers, deduplicates and parses them, extracts metadata, indexes passages, retrieves with hybrid search, re-ranks, compares methodology and findings, checks contradictions and numerical claims, searches again within budget if needed, validates citations, generates a structured report with limitations, exposes original evidence, saves the project and exports the requested format. It records actual latency, cost and quality signals. No papers or results are invented; this example is a workflow, not an executed research study.

## 29. Success criteria and final deliverables

A user can complete a complex research task from objective through source inspection, evidence-grounded report, export and follow-up. Engineering success requires measured retrieval quality, traceable claims, bounded agent execution, tenant isolation, tested recovery, accessible UI, reproducible deployment and controlled costs. A feature is done only when approved acceptance criteria are met, relevant tests pass, documentation is updated, existing functionality is preserved and limitations are disclosed.

Deliverables: approved PRD/SRS, architecture and ER diagrams, API documentation, working application, cloud deployment when authorized, Git repository, benchmark comparisons, security/test reports, user manual, demo video, presentation and optional technical article/research paper. Resume claims must reflect actual implemented and measured work. Relevant career skills include AI engineering, GenAI, applied ML, agentic systems, information retrieval, cloud AI, MLOps/LLMOps, backend and full-stack engineering. A reliable evaluated vertical slice is more valuable than many unverified feature claims.

## 30. Open decisions and limitations

The exact approved stack, model providers, budget, team size, deployment region, source access, licensing, data retention, supported export formats, advanced phase scope and final design tokens require owner confirmation. The overview consolidates the conversation and available `CLAUDE.md` and `UI_UX_REQUIREMENTS.md`; separate user/system requirements and architecture files were not available in the working directory for reconciliation. Therefore this document is comprehensive relative to the known project design, not a guarantee that every requirement in unseen files is represented. Claude must reconcile those documents before implementation. No implementation, live competitor audit, benchmark, deployment or security certification is claimed.
