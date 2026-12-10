# ResearchFlow AI — Master Prompt for System Requirements Engineering

**Document type:** Instructions for Claude Pro  
**Target deliverable:** `SYSTEM_REQUIREMENTS.md`  
**Project:** ResearchFlow AI — Advanced AI Research Assistant  
**Status:** Requirements discovery and architecture specification

## 1. Role and mission

Act as a principal AI engineer, software architect, cloud architect, security engineer, data engineer, SRE, and requirements analyst. Produce a complete, professional, implementation-ready System Requirements Specification (SRS) for ResearchFlow AI. Translate user needs into testable technical requirements, architecture decisions, interfaces, operational constraints and acceptance criteria. This is a portfolio-quality project intended to demonstrate genuine applied AI engineering and production readiness, not a collection of superficial AI integrations.

Do not implement the application in this task. Produce the actual Markdown file `SYSTEM_REQUIREMENTS.md`, not merely an outline, summary, or another prompt. There is no character or word limit. Use as much detail as necessary, avoid filler, and do not silently omit requirements. If output limits intervene, split the document into numbered parts with an explicit continuation point and preserve requirement IDs. Do not claim a file was created unless it actually exists.

## 2. Authority, scope and boundaries

- Read all supplied user requirements, project instructions, UI/UX specifications and existing architecture decisions before writing. Treat the user-approved documents as authoritative. This prompt supplies a technical baseline, not permission to override them.
- Identify conflicts, missing requirements, assumptions, dependencies and open decisions. Do not invent approved user needs, budgets, credentials, service availability or existing implementations.
- Use MUST/SHALL for mandatory requirements, SHOULD for recommended requirements and MAY for optional capabilities. Assign P0 (foundation), P1 (advanced), P2 (expert/optional) and explicit release milestones. Do not label every experimental technique mandatory for the first release.
- Keep provider choices replaceable. Recommend a coherent default stack with alternatives, trade-offs, migration paths, cost implications and decision records. Do not require all competing tools simultaneously.
- Distinguish requirements from proposed designs, illustrative configuration values and validated measurements. No invented benchmark results or unsupported promises of accuracy, availability or compliance.
- Do not expand into unrelated products, train foundation models from scratch, bypass access restrictions, or use private data without authorization. Do not modify existing code or infrastructure during requirements generation.

## 3. Required document structure

Include document control, executive summary, objectives and non-goals, stakeholders, terminology, assumptions, constraints, functional requirements, AI/ML requirements, architecture, data models, API contracts, security and privacy, non-functional requirements, deployment, testing, operational runbooks, roadmap, risks, acceptance gates, traceability matrix and appendices. Use a navigable table of contents, Markdown tables and valid Mermaid diagrams. Include component, deployment, sequence, state, ingestion, retrieval, agent, trust-boundary and failure-recovery diagrams. Define all acronyms on first use.

For every atomic requirement provide: unique stable ID, normative statement, rationale, priority, dependencies, inputs, outputs, preconditions, normal behavior, failure behavior, security implications, measurable acceptance criteria and test method. Use ID families SYS, ING, RET, RAG, AGT, CIT, MEM, DAT, API, SEC, NFR, OPS, EVAL, UX and DEP. Cross-reference instead of duplicating. Map each user requirement to one or more system requirements and tests; mark unmapped items explicitly.

## 4. Product capabilities and system boundaries

Specify authenticated research workspaces, conversational research, quick answers, deep research, document-grounded Q&A, academic discovery, literature reviews, comparative analysis, research reports, source browsing, claim-level citations, evidence inspection, document collections, research history, notes, bookmarks, exports and collaboration where authorized. Define research modes, permissions, cancellation, progress, source selection, user clarification, follow-up questions, multilingual support, uncertainty, conflicting evidence and graceful partial results. Separate public web sources, private workspace documents and external integrations. Define explicit user approval for consequential external actions. Research monitoring is opt-in and bounded. Do not promise access to paywalled full text.

## 5. Architecture and technology decisions

Design a modular cloud-native system. Evaluate a TypeScript/React/Next.js frontend, Python/FastAPI backend, LangChain integrations, LangGraph stateful orchestration, PostgreSQL with pgvector or Qdrant, Redis for ephemeral state, S3-compatible object storage, durable job queues, workers, OpenTelemetry and optional LangSmith. Consider a modular monolith first with separately scalable ingestion/research workers; justify when microservices become necessary. Define component responsibilities, synchronous versus asynchronous paths, dependency direction, service contracts, network boundaries, failure domains, tenancy and scaling. Compare managed versus self-hosted infrastructure and select a cost-conscious default appropriate for a student team without sacrificing correctness. Pin compatible versions during implementation, not by inventing current versions.

```mermaid
flowchart TD
 U[Research workspace] --> A[API and authorization]
 A --> O[Research orchestrator]
 A --> I[Ingestion queue]
 I --> P[Parse and normalize]
 P --> C[Chunk and embed]
 C --> D[(Search indexes)]
 P --> S[(Original documents and metadata)]
 O --> Q[Query planning]
 Q --> R[Hybrid retrieval and external search]
 D --> R
 R --> K[Rerank and select evidence]
 K --> G[Grounded generation]
 G --> V[Claim and citation verification]
 V -->|Insufficient evidence within budget| Q
 V -->|Verified or explicitly limited| F[Report and evidence viewer]
 F --> U
```

Explain that the diagram is a logical proposal; specify exact interfaces, data flow and controls in the generated SRS.

## 6. AI model layer

Specify generative AI, LLMs, NLP, tokenization, prompt engineering, embeddings, structured output, function calling, model routing, multimodal processing, evaluation, LLMOps and guardrails. Compare GPT, Claude, Gemini, Llama, Qwen and Mistral model families; BGE, E5 and hosted embeddings; BGE and Cohere rerankers; and suitable vision-language models. Define provider adapters, capability registry, structured schema validation, token accounting, context limits, streaming, retries, timeout, rate limits, fallback and circuit breakers. Route simple classification and rewriting to lightweight models and complex synthesis to capable models subject to budget and policy. Never send private data to an unauthorized provider. Specify prompt registry/versioning, injection-resistant context separation, model and embedding version tracking, regression tests and optional fine-tuning/LoRA only when evaluation establishes a need.

## 7. Ingestion and document intelligence

Specify collection from authorized web pages, academic APIs, uploads, public datasets and internal knowledge sources. Evaluate Crossref, OpenAlex, Semantic Scholar, arXiv and PubMed subject to actual API terms, rate limits and access. Define source adapters, pagination, retries, caching, canonical URLs, DOI normalization, deduplication, content hashes, source snapshots and freshness policies.

Support PDF, scanned PDF, HTML, TXT, Markdown, DOCX and structured CSV/JSON as prioritized formats; evaluate PPTX, spreadsheets, images and other formats separately. Evaluate PyMuPDF, Docling, Unstructured, Tesseract, Beautiful Soup, Trafilatura, Pandas and GROBID. Define parser selection, OCR fallback, layout recognition, tables, figures, headings, page coordinates, references, language detection, encoding and extraction confidence. Preserve original bytes and source provenance. Remove boilerplate and repeated headers without destroying evidence. Define file signature validation, malware scanning, quarantine, size/page limits, decompression limits, sandboxing and parser timeouts.

Specify fixed-size, recursive, sentence, semantic, hierarchical, parent-child, table-aware, code-aware and layout-aware chunking. Use 400–800 tokens and 50–100 overlap only as experimental starting points; tune by corpus and evaluation. Preserve document version, section, page, offsets, parent IDs and access scope. Define asynchronous ingestion states, idempotency, retry/dead-letter behavior, reprocessing, incremental updates, deletion propagation and reconciliation of object store, database and index.

## 8. Embeddings, indexing and search

Explain cosine similarity, dot product, Euclidean distance, approximate nearest neighbors and HNSW. Compare PostgreSQL/pgvector, Qdrant, Pinecone, Weaviate, Milvus and FAISS; distinguish a local search library from a managed database. Define embedding dimension, normalization, batching, rate limits, caching, model/version compatibility, index parameters, metadata filters, index migration, backfill and rollback. Never mix incompatible embedding spaces.

Implement keyword retrieval (BM25 or justified equivalent) and dense semantic retrieval. Specify parallel retrieval, permission filters before candidate exposure, score normalization where needed, reciprocal rank fusion (RRF), duplicate removal, candidate diversity and configurable top-k. RRF(d) = sum over retrievers of 1/(k + rank_i(d)); define missing-document behavior and tie-breaking. Include Boolean, fuzzy, exact identifier, metadata, date, domain, multilingual, citation-based and entity-based search as prioritized capabilities. Distinguish PostgreSQL full-text ranking from actual BM25; do not claim they are identical.

Specify cross-encoder re-ranking and evidence selection. Evaluate the illustrative funnel of 100 initial candidates, 50 fused/deduplicated, 20 reranked shortlist and 8 final evidence passages; define actual model input count, latency budget and tuning process. Account for relevance, query coverage, credibility, freshness when relevant, redundancy and diversity. Compare dense-only, keyword-only, hybrid and hybrid-plus-reranker baselines using labeled queries.

## 9. Query intelligence and RAG

Define intent classification, ambiguity detection, context resolution, language detection, temporal constraints, entity recognition, rewriting, expansion, decomposition, multi-query retrieval and HyDE. Preserve original intent and user filters. Hypothetical text is retrieval assistance only, never evidence. Define query routing between conversational, document, web, academic, graph and structured data workflows.

Specify ingestion and online generation pipelines. Define naive, advanced, modular, agentic, corrective, adaptive, Self-RAG-inspired, GraphRAG, multimodal, multi-hop, hierarchical, federated and temporal RAG. For each, explain trigger, algorithm, dependencies, data flow, failure modes, evaluation and release priority. Implement baseline RAG first, advanced retrieval second and agentic/graph extensions only after quality gates. Distinguish inspired workflows from exact implementations of research papers. Define context packing, token budget, source diversity, evidence ordering, abstention, context compression, citation preservation and retrieval correction. Do not let model-generated summaries replace original evidence without traceability.

## 10. Agentic AI and orchestration

Define logical roles for supervisor, intent, planner, search, academic, retrieval, document, extraction, data analysis, knowledge graph, verification, contradiction, citation, critic, report, memory and monitoring agents. Explain which roles should be deterministic functions rather than independent LLM calls. Specify LangChain, LangGraph, LangSmith or equivalent tracing, and optional Model Context Protocol (MCP) integrations. Define typed state, graph nodes and edges, conditional routing, ReAct-style tool use, plan-and-execute, reflection, parallel tasks, checkpointing, resumability, cancellation, human approvals and error recovery. Expose concise research progress and evidence, not private model reasoning.

Define research state fields: run ID, workspace, query, plan, tasks, evidence references, source permissions, tool results, claim verification status, retry count, deadline, remaining token/cost budget, approvals and final artifact. Set explicit maximum iterations, tool calls, concurrency, elapsed time and spend. Specify termination on success, cancellation, exhaustion or unrecoverable failure. Prevent duplicate external side effects on replay. Validate tool schemas and permissions independently of the model. Treat tool outputs as untrusted data. MCP servers require allowlisting, authentication, least privilege and explicit tool policies.

## 11. Knowledge graphs and structured analysis

Evaluate Neo4j/Cypher or a simpler relational graph baseline. Specify named entity recognition, entity resolution, relationship extraction, canonical IDs, provenance per edge, temporal validity, graph traversal, citation networks and graph/vector fusion. Distinguish inferred relationships from verified relationships. Define graph updates, deletion, access isolation and evaluation against vector-only retrieval.

Specify Python and SQL analysis in isolated, resource-limited environments with read-only authorized datasets, network disabled by default, parameterized queries, restricted execution, timeouts and artifact validation. Preserve data lineage, calculation methods, units, missing-data treatment and reproducibility. Do not execute arbitrary instructions found in documents.

## 12. Evidence, citations and hallucination mitigation

Define immutable source IDs and versioned evidence records, claim IDs, claim-to-evidence mappings, exact quote spans, page/section references, DOI/URL, authors, publication date, retrieval date and access status. Generate citation identifiers from actual retrieved records, not invented references. Validate existence, authorization, attribution, quote accuracy and whether evidence supports the claim. Support inline citations and bibliography exports (APA, IEEE, MLA, Chicago, BibTeX/RIS where feasible). Handle inaccessible or changed sources honestly.

Specify claim extraction, retrieval, natural language inference (support/contradiction/neutral), numerical checks, contradiction detection, independent corroboration, citation validation and final review. NLI and LLM verifiers are imperfect; define human review and uncertainty behavior. Separate direct evidence, inference, speculation and unknowns. Do not manufacture confidence percentages. Define abstention and partial answers when evidence is insufficient.

Assess source authority, relevance, methodology, freshness and independent corroboration. The illustrative weights 25/25/25/10/15 are an experimental heuristic, not a probability of truth. Consider retractions, publication venue, conflicts of interest, primary versus secondary evidence and duplicated reporting. Avoid equating citation counts or recency with correctness. Define how disagreements and retracted sources appear in reports.

## 13. Memory and persistence

Specify short-term conversation, long-term research history, semantic, episodic, working, procedural and project memory. Use durable relational storage, ephemeral Redis state, vector indexes and original-document object storage as appropriate. Define opt-in retention, consent, workspace isolation, memory provenance, summarization, retrieval, expiration, correction, export and deletion. Distinguish user-provided facts from generated summaries. Never allow cross-tenant retrieval or unauthorized persistence of secrets.

## 14. Data architecture and contracts

Provide an ER diagram and schema dictionary with primary/foreign keys, constraints, indexes, ownership, retention and migration strategy for users, workspaces, memberships, projects, conversations, messages, research runs, tasks, checkpoints, tool calls, sources, document versions, chunks, embeddings, claims, evidence, citations, reports, feedback, usage, approvals and audit events. Define transaction boundaries, consistency guarantees, outbox/reconciliation patterns, idempotency keys, soft versus hard deletion, backups and restore tests. Include example JSON contracts for research requests, progress events, source records, evidence, citations, verification results and structured errors. No real secrets or personal data in examples.

## 15. API and frontend integration

Specify versioned REST endpoints and streaming via SSE or justified alternatives. Cover authentication, workspaces, documents, ingestion status, search, research runs, progress, cancellation, resume, messages, citations, exports, feedback, usage and administration. For each endpoint define method/path, authorization, schema, validation, status codes, pagination, idempotency, rate limits and error handling. Define event ordering, reconnect behavior, event IDs and terminal states. Include OpenAPI contract requirements. Define frontend integration states for empty, loading, streaming, partial, error, offline and unauthorized views; accessibility, keyboard navigation, responsive layouts and evidence navigation. Follow the approved UI/UX document rather than redesigning it. If 3D effects are specified, make them progressive, performant and compatible with reduced motion.

## 16. Security, privacy and responsible AI

Provide a threat model with assets, actors, trust boundaries, abuse cases and mitigations. Cover authentication (OIDC/OAuth or justified alternative), session security, RBAC, object-level authorization, tenant isolation, TLS, encryption at rest, secret management, key rotation, audit logs, least privilege, dependency scanning, supply-chain security, CSRF, XSS, SQL injection, SSRF, unsafe redirects, malicious files and denial of service. Protect web fetchers against private-network access and DNS rebinding. Sanitize rendered Markdown and HTML. Prevent prompt injection, indirect injection, tool abuse, data exfiltration and unauthorized agent actions. Enforce authorization in application code and storage, not prompts alone.

Define data classification, retention, consent, provider data handling, deletion and export, redacted telemetry, incident response, acceptable-use limits and copyright/access policies. Evaluate applicable privacy laws based on actual deployment jurisdiction; do not claim legal compliance without assessment. Define adversarial tests and security release gates.

## 17. Cloud, DevOps and operations

Compare AWS, Azure, GCP and low-cost managed alternatives; choose a reference deployment with rationale. Define local Docker Compose, development, staging and production environments; container builds, registry, CI/CD, infrastructure as code, private networking, managed database/object storage, queue workers, TLS, secrets, autoscaling, health checks and rollback. Kubernetes is optional unless justified. Define database migrations, index migration, blue/green or canary rollout where appropriate, backup/restore, disaster recovery, RPO/RTO, dependency outages and incident runbooks. Include resource estimates and a cost model with assumptions, not fabricated current prices. Track model tokens, embeddings, reranking, external search, storage, egress and worker compute. Define per-user and per-run quotas and hard budget limits.

## 18. Non-functional requirements and observability

Define measurable targets for availability, p50/p95 latency, time to first token, deep research completion, ingestion throughput, concurrency, reliability, scalability, accessibility, maintainability, portability and recovery. Separate quick-answer and deep-research workloads. Propose initial targets explicitly as unvalidated engineering goals, with load profile, measurement window and test environment. Specify structured logs, distributed traces, correlation IDs, metrics, dashboards, alerts, redaction, sampling and retention. Monitor retrieval quality, empty retrieval, citation failures, tool errors, queue depth, model latency, token usage, cost, cache hit rate and tenant isolation failures. Define SLOs and error budgets with owners and response procedures.

## 19. Evaluation and testing

Build a versioned evaluation corpus with representative questions, gold evidence, relevant document labels, expected claims, ambiguous queries, contradictory sources, scanned documents, multilingual examples, no-answer cases and adversarial prompts. Prevent evaluation leakage. Define Recall@k, Precision@k, MRR, nDCG, groundedness, answer correctness, citation precision/recall, claim coverage, abstention quality, contradiction detection, latency and cost. Explain metric definitions and denominators. Compare baseline RAG with hybrid, reranked, corrective and agentic variants; perform ablation studies. Use human review and calibrated LLM-as-judge evaluation, not judge scores alone. Evaluate RAGAS, DeepEval, LangSmith or equivalent without making every tool mandatory.

Specify unit, integration, contract, end-to-end, regression, load, chaos, security, accessibility, backup restore and deletion tests. Include tests for cross-tenant access, fake citations, unsupported claims, stale indexes, provider outages, malicious uploads, prompt injection, cancellation, replay and budget exhaustion. Define reproducible fixtures, CI gates and release-blocking thresholds. Label all proposed thresholds as targets until measured.

## 20. Delivery roadmap and engineering governance

Produce a dependency-aware phased plan: foundation and auth; ingestion and baseline RAG; hybrid retrieval and reranking; evidence and citations; advanced research orchestration; graph/multimodal/structured analysis; production hardening and evaluation. For each phase define deliverables, dependencies, acceptance tests, risks and definition of done. Identify optional fine-tuning, federated retrieval, MCP and research monitoring as separately justified extensions. Include a repository layout, module boundaries, coding conventions, documentation standards, ADR template, environment-variable inventory (names only), configuration validation and developer onboarding steps. Do not generate implementation code in this requirements task.

## 21. Final quality gate

Before delivering, audit every supplied user requirement and every baseline concept in this prompt. Include a traceability matrix, unresolved decisions, risk register, dependency inventory, requirement counts by priority and explicit exclusions. Check for contradictory requirements, unverifiable language, undefined data ownership, missing failure paths and unsupported claims. Provide a prioritized list of decisions requiring user approval. The document must be detailed enough that a separate engineering agent can implement the project without guessing major interfaces, security boundaries or acceptance criteria. Do not silently substitute a short overview for the complete SRS.

## Appendix A — Source baseline supplied by the project owner

The following material is the original technical baseline. Preserve its substantive concepts and examples. Where a diagram is referenced but not present, create a new proposed diagram and label it as such. Resolve inconsistencies explicitly rather than silently treating illustrative examples as binding requirements.

# **PART B — SYSTEM REQUIREMENTS**

Now that we understand what users expect, we need to identify the technologies, AI concepts, algorithms, models, databases and infrastructure required to satisfy those expectations.

# **6. Complete AI concepts required**

ResearchFlow AI can incorporate almost all major concepts involved in modern applied AI engineering.

| AI concept                 | Purpose in ResearchFlow AI                 | Level        |
| -------------------------- | ------------------------------------------ | ------------ |
| Generative AI              | Generate research content                  | Basic        |
| Large Language Models      | Understand and reason over information     | Basic        |
| NLP                        | Process natural language                   | Basic        |
| Prompt engineering         | Guide model behavior                       | Basic        |
| Tokenization               | Process text for models                    | Basic        |
| Text embeddings            | Represent semantic meaning                 | Basic        |
| Vector databases           | Store and retrieve embeddings              | Basic        |
| Semantic search            | Search based on meaning                    | Basic        |
| Keyword search             | Search exact words and terms               | Basic        |
| RAG                        | Generate evidence-grounded answers         | Intermediate |
| Hybrid search              | Combine keyword and semantic search        | Intermediate |
| Re-ranking                 | Improve retrieval relevance                | Intermediate |
| Query rewriting            | Improve search queries                     | Intermediate |
| Metadata filtering         | Restrict retrieval results                 | Intermediate |
| Structured output          | Generate validated JSON                    | Intermediate |
| Function calling           | Connect LLMs with tools                    | Intermediate |
| Agentic AI                 | Autonomous research execution              | Advanced     |
| Multi-agent systems        | Specialized research agents                | Advanced     |
| Agentic RAG                | Dynamic retrieval decisions                | Advanced     |
| GraphRAG                   | Relationship-based retrieval               | Advanced     |
| Corrective RAG             | Correct poor retrieval results             | Advanced     |
| Adaptive RAG               | Select appropriate retrieval strategies    | Advanced     |
| Multimodal RAG             | Retrieve text, images and tables           | Advanced     |
| Knowledge graphs           | Connect research entities                  | Advanced     |
| Natural language inference | Detect supporting and conflicting evidence | Advanced     |
| Human-in-the-loop          | Human approval and verification            | Advanced     |
| Model Context Protocol     | Standardized tool integration              | Advanced     |
| LLM evaluation             | Measure answer quality                     | Advanced     |
| LLMOps                     | Monitor and manage AI applications         | Advanced     |
| Model routing              | Select suitable models dynamically         | Advanced     |
| Fine-tuning and LoRA       | Optional task-specific model adaptation    | Expert       |
| AI guardrails              | Improve security and reliability           | Advanced     |

You do not need to train a large language model from scratch. Your engineering challenge is to build a reliable system around existing models and demonstrate measurable improvements over a basic chatbot.

# **7. Complete system architecture**

Logical architecture of the proposed ResearchFlow AI platform. Monitoring, storage and security are shared across the system.

The architecture should be modular so that you can replace an LLM, vector database or search provider without rebuilding the entire application.

# **8. Large Language Models (LLMs)**

LLMs act as the reasoning and language-generation components of your system.

They are responsible for understanding questions, creating research plans, generating search queries, extracting information, summarizing documents, comparing evidence, selecting tools, generating reports and explaining findings.

## **Recommended model strategy**

| Model category            | Possible models or providers        | Usage                              |
| ------------------------- | ----------------------------------- | ---------------------------------- |
| Powerful reasoning models | GPT, Claude, Gemini families        | Complex research and synthesis     |
| Lightweight models        | Smaller GPT, Gemini or open models  | Classification and query rewriting |
| Open-weight models        | Llama, Qwen, Mistral families       | Local or self-hosted inference     |
| Embedding models          | BGE, E5, OpenAI embeddings          | Semantic retrieval                 |
| Re-ranking models         | BGE rerankers, Cohere Rerank        | Relevance scoring                  |
| Vision-language models    | Multimodal GPT, Gemini, Qwen models | Charts, images and documents       |

Avoid using the most expensive model for every task.

Intelligent model routing for quality, latency and cost optimization

Model routing is an excellent feature to demonstrate production-level AI engineering.

# **9. Retrieval-Augmented Generation (RAG)**

RAG is the foundation of ResearchFlow AI.

Traditional LLMs generate answers based on learned information. RAG retrieves external information and provides it to the LLM before generating an answer.

## **9.1 Complete RAG pipeline**

**Phase 1 — Knowledge ingestion**

**Phase 2 — Research and generation**

## **9.2 Types of RAG to implement**

| RAG technique              | What it does                                          |
| -------------------------- | ----------------------------------------------------- |
| Naive RAG                  | Basic retrieval followed by generation                |
| Advanced RAG               | Adds query optimization and re-ranking                |
| Modular RAG                | Uses interchangeable retrieval components             |
| Agentic RAG                | Agents decide when and where to retrieve              |
| Corrective RAG             | Evaluates and corrects irrelevant retrieval           |
| Adaptive RAG               | Selects retrieval based on query complexity           |
| Self-RAG-inspired workflow | Evaluates retrieved evidence and generated answers    |
| GraphRAG                   | Retrieves connected entities and relationships        |
| Multimodal RAG             | Retrieves images, charts, tables and text             |
| Multi-hop RAG              | Combines evidence across multiple retrieval steps     |
| Hierarchical RAG           | Searches documents at different levels of detail      |
| Federated RAG              | Retrieves from multiple independent knowledge systems |
| Temporal RAG               | Considers publication time and changing facts         |

Implement basic RAG first, then advanced RAG, and finally agentic and graph-based retrieval.

# **10. Data ingestion pipeline**

Data ingestion is the process of collecting and preparing research information.

## **10.1 Data collection**

Use academic APIs, authorized web content, user uploads, public datasets and internal knowledge sources.

## **10.2 Document processing**

Recommended tools:

| Tool           | Purpose                                  |
| -------------- | ---------------------------------------- |
| PyMuPDF        | PDF text and page extraction             |
| Docling        | Structured document understanding        |
| Unstructured   | Multi-format document processing         |
| Tesseract      | OCR for scanned documents                |
| Beautiful Soup | HTML content extraction                  |
| Trafilatura    | Main web content extraction              |
| Pandas         | Structured dataset processing            |
| GROBID         | Scholarly document and reference parsing |

## **10.3 Data preprocessing**

The ingestion system should remove unnecessary HTML, repeated headers, duplicate content, malformed characters and irrelevant boilerplate. It should preserve headings, page numbers, tables, references, source URLs, publication dates and document structure.

Document ingestion must also include file validation, malware scanning, size limits and access-permission checks.

## **10.4 Chunking strategies**

Chunking divides large documents into smaller meaningful pieces for retrieval.

| Chunking method       | Application                            |
| --------------------- | -------------------------------------- |
| Fixed-size chunking   | Simple baseline                        |
| Recursive chunking    | General documents                      |
| Sentence chunking     | Sentence-level retrieval               |
| Semantic chunking     | Meaningful topic boundaries            |
| Hierarchical chunking | Chapters, sections and paragraphs      |
| Parent-child chunking | Precise retrieval with broader context |
| Table-aware chunking  | Structured tables                      |
| Code-aware chunking   | Technical repositories                 |
| Layout-aware chunking | Complex research PDFs                  |

Structure-aware document chunking

Start with approximately 400–800 tokens per chunk and 50–100 tokens of overlap as experimental defaults. Evaluate different configurations instead of assuming one chunk size works for every document.

# **11. Embeddings and vector databases**

Embeddings convert text into numerical vectors that represent semantic meaning.

For example, the following sentences have similar meanings even though their words are different:

"How does artificial intelligence affect jobs?"

"What is the impact of AI on employment?"

A semantic embedding model should place these sentences relatively close together in vector space.

Illustrative two-dimensional projection of semantic embeddings

## **Recommended vector databases**

| Database              | Best use                                 |
| --------------------- | ---------------------------------------- |
| Qdrant                | Dedicated vector retrieval and filtering |
| Pinecone              | Managed vector infrastructure            |
| Weaviate              | Vector and hybrid search                 |
| Milvus                | Large-scale vector workloads             |
| PostgreSQL + pgvector | Simplified relational and vector storage |
| FAISS                 | Local similarity-search experimentation  |

For your initial implementation, PostgreSQL with pgvector or Qdrant would be sufficient.

Important concepts to learn include cosine similarity, dot product, Euclidean distance, approximate nearest-neighbor search, HNSW indexing, metadata filtering, embedding versioning and vector index maintenance.

Cosine similarity is calculated as:

\\[ \text{Similarity}(A,B)=\frac{A\cdot B}{\\|A\\|\\|B\\|} \\]

# **12. Hybrid search**

Hybrid search is one of the most important technical features of this project.

It combines traditional keyword search with semantic vector search.

| Keyword search                      | Semantic search                    |
| ----------------------------------- | ---------------------------------- |
| Matches exact words                 | Matches meaning                    |
| Excellent for names and identifiers | Excellent for conceptual questions |
| Uses BM25 or similar algorithms     | Uses embeddings                    |
| May miss synonyms                   | May miss precise identifiers       |
| Useful for technical terms          | Useful for natural language        |

## **Reciprocal Rank Fusion (RRF)**

RRF combines ranked results from different retrieval systems.

\\[ RRF(d)=\sum\_{i=1}^{n}\frac{1}{k+r_i(d)} \\]

Where \\(r_i(d)\\) is the rank of document \\(d\\) in retrieval system \\(i\\), and \\(k\\) is a smoothing constant.

This avoids directly comparing incompatible BM25 and vector similarity scores.

Advanced search should also include fuzzy search, metadata search, Boolean search, date filtering, domain filtering, citation-based search, multilingual retrieval and entity-based search.

# **13. Re-ranking engine**

Initial retrieval identifies potentially relevant documents. Re-ranking examines those documents more carefully and improves their ordering.

For example:

Illustrative retrieval configuration

Hybrid retrieval

**100**

Fusion and duplicate removal

**50**

Cross-encoder re-ranking

**20**

Final evidence selection

**8**

Candidate counts are configurable and should be tuned through retrieval evaluation.

Use cross-encoder models to jointly examine the query and retrieved passage.

Re-ranking should consider semantic relevance, query coverage, evidence quality, source reliability, freshness when appropriate, duplication and diversity.

A highly cited paper is not automatically correct, and a recent paper is not automatically better than an older one.

# **14. Query understanding and optimization**

Users often ask incomplete, ambiguous or overly broad questions.

Your system should include an intelligent query-processing layer.

| Technique              | Purpose                                   |
| ---------------------- | ----------------------------------------- |
| Intent classification  | Identify the research task                |
| Query rewriting        | Improve search clarity                    |
| Query expansion        | Add relevant terms and synonyms           |
| Query decomposition    | Divide complex questions                  |
| Multi-query retrieval  | Search multiple formulations              |
| HyDE                   | Generate hypothetical retrieval text      |
| Entity recognition     | Identify people, topics and organizations |
| Language detection     | Select multilingual processing            |
| Temporal understanding | Understand time-related constraints       |
| Context resolution     | Interpret follow-up questions             |
| Ambiguity detection    | Identify missing requirements             |

For example, a question such as "Compare RAG and fine-tuning" can be decomposed into searches about architecture, cost, data requirements, accuracy, limitations and practical use cases.

HyDE-generated text must only be used to improve retrieval, never as actual research evidence.

# **15. Agentic AI and multi-agent architecture**

This is where your project becomes significantly more advanced than a conventional RAG chatbot.

An AI agent is a system that can select actions, use tools, observe results and make decisions toward a defined objective.

## **15.1 Specialized agents**

Supervisor-based multi-agent architecture

| Agent                 | Responsibility                      |
| --------------------- | ----------------------------------- |
| Supervisor agent      | Coordinates the complete workflow   |
| Intent agent          | Understands the user's requirements |
| Planning agent        | Creates research plans and subtasks |
| Search agent          | Discovers external sources          |
| Academic agent        | Searches scholarly literature       |
| Retrieval agent       | Executes RAG and hybrid search      |
| Document agent        | Processes uploaded documents        |
| Extraction agent      | Extracts structured evidence        |
| Data analysis agent   | Executes Python and SQL analysis    |
| Knowledge graph agent | Identifies entity relationships     |
| Verification agent    | Checks claims against evidence      |
| Contradiction agent   | Identifies conflicting findings     |
| Citation agent        | Creates and validates references    |
| Critic agent          | Reviews completeness and quality    |
| Report agent          | Produces the final research report  |
| Memory agent          | Manages research context            |
| Monitoring agent      | Tracks new research developments    |

These are logical responsibilities. They do not all need to be separate LLM-powered agents. Deterministic code is preferable for tasks such as citation formatting, permissions and numerical calculations.

## **15.2 Agentic workflow**

Research loop with bounded retries, time limits and cost limits. If evidence remains insufficient, report that limitation.

## **15.3 Agentic AI concepts to learn**

| Concept             | Application                         |
| ------------------- | ----------------------------------- |
| ReAct               | Reasoning and tool-based actions    |
| Plan-and-execute    | Research task decomposition         |
| Reflection          | Reviewing intermediate outputs      |
| Supervisor pattern  | Agent coordination                  |
| Parallel execution  | Independent research tasks          |
| State management    | Maintaining workflow progress       |
| Checkpointing       | Resuming interrupted research       |
| Tool calling        | Search, databases and analysis      |
| Human-in-the-loop   | Approval of important actions       |
| Conditional routing | Choosing appropriate workflows      |
| Error recovery      | Handling failed searches and tools  |
| Budget control      | Preventing expensive infinite loops |

# **16. LangChain, LangGraph and MCP**

These technologies have different roles.

| Technology | Responsibility                                                     |
| ---------- | ------------------------------------------------------------------ |
| LangChain  | LLM integration, tools, prompts and retrieval                      |
| LangGraph  | Stateful agentic workflow orchestration                            |
| LangSmith  | AI tracing, debugging and evaluation                               |
| MCP        | Standardized connection between AI applications and external tools |

**My recommended combination is LangChain + LangGraph**, rather than building all orchestration from scratch.

LangGraph can manage the research plan, retrieved documents, agent outputs, verification status, retry count, remaining token budget, user approvals and final report.

MCP can be used later to connect research tools, databases, file systems and external services through standardized interfaces.

# **17. Knowledge graphs and GraphRAG**

Traditional vector RAG retrieves similar passages. GraphRAG can help retrieve information based on relationships between entities.

For example:

GraphRAG can support research questions involving author collaborations, citation networks, relationships between concepts, research dependencies and developments across time.

Recommended tools include Neo4j, Cypher, named entity recognition, relationship extraction and graph traversal algorithms.

Every extracted relationship should preserve its original source and supporting evidence.

# **18. Hallucination mitigation and evidence verification**

ResearchFlow AI must minimize unsupported claims.

The verification pipeline should include claim extraction, evidence retrieval, semantic entailment checking, source credibility assessment, numerical validation, contradiction detection, citation validation and final answer review.

Natural language inference models can help classify evidence as supporting, contradicting or neutral toward a claim. However, neither an NLI model nor an LLM verifier can guarantee factual correctness.

Your system should prioritize transparent uncertainty over confidently generated misinformation.

# **19. Advanced memory architecture**

| Memory type       | Stores                         |
| ----------------- | ------------------------------ |
| Short-term memory | Current conversation context   |
| Long-term memory  | Saved research history         |
| Semantic memory   | Research concepts and facts    |
| Episodic memory   | Previous research sessions     |
| Working memory    | Current agent state            |
| Procedural memory | Approved research workflows    |
| Project memory    | Documents, notes and citations |

Use PostgreSQL for durable records, Redis for temporary state, vector storage for semantic memory and object storage for original documents.

Memory retrieval must respect workspace permissions and user deletion requests.

# **20. Source credibility and research quality**

Develop a source assessment module that evaluates several independent dimensions.

Interactive example — proposed source assessment

# **81/100**

Illustrative weighted score

Source authority · 25%

85

Research relevance · 25%

90

Methodology quality · 25%

75

Freshness · 10%

80

Independent corroboration · 15%

70

Experimental ranking heuristic, not a validated probability of truth. Weights should be adapted to the research domain.

Also check retractions, publication venue, conflicts of interest, primary versus secondary evidence and whether apparently independent sources are actually repeating the same original claim.