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
