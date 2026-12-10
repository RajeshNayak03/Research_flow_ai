# ResearchFlow AI — Requirements Inventory (draft traceability baseline)

| Field | Value |
|---|---|
| Change record | CR-0002 |
| Date | 2026-12-10 |
| Status | DRAFT — AWAITING OWNER APPROVAL |
| Purpose | List every feature, technical concept, workflow, security requirement and design requirement found in `PROJECT_OVERVIEW.md` (OV) and `ResearchFlow_AI_Master_Specification.md` (MS), so nothing is silently skipped. |

## How to read this file

- **ID** is a proposed formal requirement ID. The overview says its ID families are "labels, not replacements for formal requirement IDs"; these IDs are proposed to become the formal ones once approved.
- **Source** gives the section(s) in OV and MS. "OV only" or "MS only" marks requirements present in just one document; those are the ones most at risk of being lost.
- **Phase** is the proposed phase from `2026-12-10_03_proposed-phase-plan.md`: `1` frontend, `2` backend + LLM + basic RAG, `3A` advanced retrieval + agents + verification, `3B` differentiators, `4` deployment and hardening, `DEF` deferred with approval (P3 enterprise or optional), `DROP` proposed for removal (needs approval), `X` cross-cutting (applies in every phase).
- **UI** marks where the user interface for a backend feature is built. Screens for P0 features are built in Phase 1 on mock data; screens for later features are built in the phase that delivers their backend, so no screen is built against an API that does not exist yet.
- **Status** for every row is `PLANNED` (proposal). Nothing is implemented.

---

## 1. Accounts and access (AUTH)

| ID | Requirement | Source | Phase | Notes |
|---|---|---|---|---|
| AUTH-01 | Registration | OV §6; MS §5.1 | UI 1, API 2 | |
| AUTH-02 | Secure login, session handling | OV §6, §20; MS §5.1, §27 | UI 1, API 2 | |
| AUTH-03 | Google sign-in | OV §6 ("if approved"); MS §5.1 | 2 or DEF | Needs D-10 |
| AUTH-04 | GitHub sign-in | OV §6 ("if approved"); MS §5.1 | 2 or DEF | Needs D-10 |
| AUTH-05 | Email verification | OV only §6 | 2 | Needs email (D-22) |
| AUTH-06 | Password reset / recovery | OV §6; MS §5.1 | UI 1, API 2 | Needs email |
| AUTH-07 | MFA | OV §6; MS §5.1 (advanced) | 3B | TOTP proposed |
| AUTH-08 | Profile | OV §6; MS §5.1 | UI 1, API 2 | |
| AUTH-09 | Language and interests on profile | MS only §5.1 | 2 | |
| AUTH-10 | Usage statistics | OV §6; MS §5.1 | 3A | |
| AUTH-11 | Subscription management | MS only §5.1 | DROP | D-24, no billing in a personal project |
| AUTH-12 | Personal data download (export account data) | OV §6; MS §5.1 | 3B | |
| AUTH-13 | Account deletion (cascading across all stores) | OV §6, §20; MS §5.1, §27 | 2 (basic), 3B (full cross-store) | |
| AUTH-14 | Organization accounts | OV §6; MS §5.1 (advanced) | DEF | Schema keeps workspace tenancy so this can be added |
| AUTH-15 | Teams | MS §5.1 (advanced) | DEF | |
| AUTH-16 | RBAC | OV §6; MS §5.1, §5.16, §27 | 2 (owner-only roles), DEF (full) | Role list missing (gap §5.2.12) |
| AUTH-17 | SSO / enterprise permissions | OV §24 P3; MS §35 P3 | DEF | |

## 2. Research inputs (INPUT)

| ID | Requirement | Source | Phase | Notes |
|---|---|---|---|---|
| INPUT-01 | Natural-language question | OV §6; MS §5.2 | UI 1, API 2 | |
| INPUT-02 | PDF upload | OV §6; MS §5.2 | UI 1, API 2 | First vertical slice |
| INPUT-03 | DOCX upload | OV §6; MS §5.2 | 2 | |
| INPUT-04 | TXT upload | OV §6; MS §5.2 | 2 | |
| INPUT-05 | PPTX upload | OV §6; MS §5.2 | 3B | |
| INPUT-06 | CSV / Excel upload | OV §6; MS §5.2 | 3B (with data mode) | |
| INPUT-07 | JSON upload | OV §6; MS §5.2 | 3B | |
| INPUT-08 | URL input (with SSRF protection) | OV §6; MS §5.2, §27 | 2 | |
| INPUT-09 | Images, charts, tables, diagrams | OV §6; MS §5.2 | 3B (multimodal) | |
| INPUT-10 | Voice input | OV §6 (optional); MS §5.2 | DEF (optional) | C-15 |
| INPUT-11 | Code / authorized repositories | OV §6; MS §5.2 | DEF | |
| INPUT-12 | Multiple sources per question | OV §6; MS §5.2 | 2 | |
| INPUT-13 | Collections | OV only §6 | 3A | Entity undefined (gap §5.3) |
| INPUT-14 | Research parameters: objective, date range, geography, preferred/excluded sources, academic level, language, report length, citation style | MS §5.2; OV §18 (composer) | UI 1, API 2–3A | |

## 3. Research modes (MODE)

| ID | Requirement | Source | Phase | Notes |
|---|---|---|---|---|
| MODE-01 | Quick research (bounded retrieval, concise cited answer) | OV §6, §7; MS §5.3 | 2 | |
| MODE-02 | Document mode (selected files) | OV §6, §7; MS §5.3 | 2 | |
| MODE-03 | Deep research (plan, multiple searches, synthesis, verification) | OV §6, §7; MS §5.3 | 3A | |
| MODE-04 | Academic mode | OV §6, §7; MS §5.3 | 3A | |
| MODE-05 | Comparative mode (consistent criteria) | OV §6, §7; MS §5.3 | 3A | |
| MODE-06 | Fact-check mode | OV §6, §7; MS §5.3 | 3A | |
| MODE-07 | Technical mode | OV §6, §7; MS §5.3 | 3A | |
| MODE-08 | Data mode (reproducible analysis) | OV §6, §7; MS §5.3 | 3B | |
| MODE-09 | Mode selection UI | OV §18; MS §24 | 1 | All eight shown; unavailable ones marked "coming in a later phase" |

## 4. Planning (PLAN)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| PLAN-01 | Understand objective / intent | OV §6, §11; MS §4, §5.4 | 3A |
| PLAN-02 | Clarify consequential ambiguity | OV §6, §28; MS §5.4 | 3A |
| PLAN-03 | Decompose into subquestions | OV §6; MS §5.4 | 3A |
| PLAN-04 | Editable plan | OV §6, §18; MS §5.4, §24 | UI 1 (mock), 3A |
| PLAN-05 | Plan approval (human-in-the-loop) | OV §6, §8; MS §5.4, §15 | 3A |
| PLAN-06 | Time/resource estimates | OV §6; MS §5.4 | 3A |
| PLAN-07 | Parallel independent tasks | OV §6, §11; MS §5.4, §15 | 3A |
| PLAN-08 | Adaptive plan updated with evidence | OV §6; MS §5.4 | 3A |
| PLAN-09 | Show completed / ongoing / failed tasks (actual progress) | OV §6, §18; MS §5.4 | UI 1 (mock), 2 (job events), 3A |

## 5. Source discovery (SEARCH)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| SEARCH-01 | General web search | OV §6; MS §5.5 | 3A (D-13) |
| SEARCH-02 | arXiv | OV §9; MS §5.5 | 3A |
| SEARCH-03 | PubMed | OV §9; MS §5.5 | 3A |
| SEARCH-04 | OpenAlex | OV §9; MS §5.5 | 3A |
| SEARCH-05 | Crossref metadata | OV §9; MS §5.5 | 3A |
| SEARCH-06 | Semantic Scholar | OV §9; MS §5.5 | 3A |
| SEARCH-07 | Government / institutional sources, WHO, World Bank, UN | OV §6, §9; MS §5.5 | 3B |
| SEARCH-08 | Official technical documentation | OV §9; MS §5.5 | 3A (via web search) |
| SEARCH-09 | Public datasets | OV §6; MS §5.5 | 3B |
| SEARCH-10 | Enterprise / internal knowledge sources | OV §6; MS §5.5 | DEF |
| SEARCH-11 | Filters: date, language, author, journal, domain, source type, peer review, relevance | OV §6; MS §5.5 | UI 1, API 3A |
| SEARCH-12 | Respect licences, robots, API terms, paywalls, permissions | OV §9; MS §5.5 | X |

## 6. Document intelligence (DOC)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| DOC-01 | Parse documents preserving pages and structure | OV §6, §9; MS §5.6, §10 | 2 |
| DOC-02 | OCR for scanned files | OV §6, §13; MS §5.6, §10 | 3B |
| DOC-03 | Summaries and chapter explanations | OV §6; MS §5.6 | 2 |
| DOC-04 | Question answering over documents | OV §6; MS §5.6 | 2 |
| DOC-05 | Key information / keyword extraction | MS §5.6 | 3A |
| DOC-06 | Table extraction | OV §6; MS §5.6 | 3B |
| DOC-07 | Equation extraction | OV §6; MS §5.6 | 3B |
| DOC-08 | Image / chart extraction | OV §6; MS §5.6 | 3B |
| DOC-09 | Cross-document comparison | OV §6; MS §5.6 | 3A |
| DOC-10 | Reference extraction | OV §6; MS §5.6, §10 (GROBID) | 3A |
| DOC-11 | Duplicate detection | OV §9; MS §5.6 | 2 (content hash) |
| DOC-12 | Document versions | OV §6, §17; MS §5.6, §22 | 2 |
| DOC-13 | Exact passage highlighting and page navigation | OV §18; MS §5.6, §24 | UI 1, API 2 |

## 7. Academic paper extraction (PAPER)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| PAPER-01 | Title, authors, year, DOI, abstract | OV §6; MS §5.7 | 3A |
| PAPER-02 | Objective, methodology, dataset, sample size | OV §6; MS §5.7 | 3A |
| PAPER-03 | Findings, metrics, limitations, future work | OV §6; MS §5.7 | 3A |
| PAPER-04 | Conflicts of interest | OV §6; MS §5.7 | 3B |
| PAPER-05 | Retraction status | OV §6; MS §5.7 | 3B |
| PAPER-06 | Evidence tables comparing papers | MS §5.7; OV §18 (paper comparison) | 3A |

## 8. Literature review (REVIEW)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| REVIEW-01 | Background, themes, chronology | OV §6; MS §5.8 | 3A |
| REVIEW-02 | Methodologies, findings, contradictions | OV §6; MS §5.8 | 3A |
| REVIEW-03 | Limitations, gaps, future opportunities | OV §6; MS §5.8 | 3A |
| REVIEW-04 | Systematic review: inclusion/exclusion, deduplication, title/abstract screening, full-text screening, extraction, PRISMA-style accounting, mandatory human review | OV §6; MS §5.8, §35 P3 | DEF |

## 9. Citations (CITE)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| CITE-01 | Claim-level citations | OV §6, §12; MS §5.9 | 2 |
| CITE-02 | Exact supporting passage, page, section | OV §6, §12; MS §5.9 | 2 |
| CITE-03 | Original source links and metadata | OV §6; MS §5.9 | 2 |
| CITE-04 | Citation styles APA, IEEE, MLA, Harvard, Chicago | OV §6; MS §5.9 | 3A |
| CITE-05 | BibTeX / RIS | OV §6; MS §5.9 | 3A |
| CITE-06 | Duplicate reference detection | OV §6; MS §5.9 | 3A |
| CITE-07 | Unsupported / misattributed claim detection | MS §5.9; OV §12 | 3A |
| CITE-08 | Corrections / retractions | OV §12; MS §5.9 | 3B |
| CITE-09 | Primary vs secondary source distinction | OV §6, §12; MS §5.9 | 3A |
| CITE-10 | Citation validation (identifier and passage actually exist and support the claim) | OV §12; MS §5.9, §35 P2 | 2 (passage exists), 3A (support) |
| CITE-11 | Citation manager screen | OV §18; MS §24 | 3A |

## 10. Verification and fact-checking (VERIFY)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| VERIFY-01 | Atomic claim extraction | OV §12; MS §18 | 3A |
| VERIFY-02 | Classification: supported / contradicted / mixed / insufficient | OV §6; MS §5.10 | 3A |
| VERIFY-03 | NLI / entailment checks | OV §12; MS §18 | 3A |
| VERIFY-04 | Numerical checks | OV §6, §12; MS §18 | 3A |
| VERIFY-05 | Source credibility assessment (rubric illustrative) | OV §12; MS §20 | 3A |
| VERIFY-06 | Contradiction detection and explanation | OV §3, §12; MS §4, §39 | 3A |
| VERIFY-07 | Uncertainty disclosure; confidence is not proof | OV §12; MS §5.10 | 3A |
| VERIFY-08 | Remove or re-research unsupported claims within budget | OV §12; MS §18 | 3A |
| VERIFY-09 | Distinguish findings, interpretations, hypotheses, assumptions | OV only §12 | 3A |
| VERIFY-10 | Detect sources repeating one original claim (independence) | MS §20; OV §12 | 3B |
| VERIFY-11 | Contradiction view and gap view screens | OV only §18 | 3A |

## 11. Research gaps (GAP)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| GAP-01 | Methodological, dataset, geographic, population and conflicting-evidence gaps | OV §6; MS §5.11 | 3A |
| GAP-02 | Distinguish gaps in retrieved literature from field-wide gaps | OV §6; MS §5.11 | 3A |

## 12. Data analysis (DATA)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| DATA-01 | Dataset upload | MS §5.12; OV §6 | 3B |
| DATA-02 | EDA, descriptive statistics, missing values | OV §6; MS §5.12 | 3B |
| DATA-03 | Correlations, trends, anomalies | OV §6; MS §5.12 | 3B |
| DATA-04 | Hypothesis testing | OV §6; MS §5.12 | 3B |
| DATA-05 | Predictive analysis (approved) | OV §6; MS §5.12 | 3B |
| DATA-06 | Bar, trend, heatmap, scatter charts from actual data with labels, units and accessible alternatives | OV §13; MS §5.12 | 3B |
| DATA-07 | Sandboxed Python/SQL, no network, resource limits, reproducible code | OV §13; MS §27 | 3B |
| DATA-08 | Disclose statistical assumptions and limitations | OV only §13 | 3B |

## 13. Workspace and memory (WORK / MEM)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| WORK-01 | Projects | OV §6; MS §5.13 | UI 1, API 2 |
| WORK-02 | Sessions and conversations | OV §6; MS §5.13 | UI 1, API 2 |
| WORK-03 | Plans, sources, notes, bookmarks | OV §6; MS §5.13 | UI 1, API 2 (notes/bookmarks), 3A (plans) |
| WORK-04 | Reports, charts, tasks, history | OV §6; MS §5.13 | 2–3B |
| WORK-05 | Resume without re-uploading | OV §6; MS §5.13 | 2 |
| WORK-06 | Pending tasks list | MS §5.13 | 3A |
| MEM-01 | Short-term / working / session state | OV §14; MS §19 | 2 |
| MEM-02 | Durable project history | OV §14; MS §19 | 2 |
| MEM-03 | Semantic memory | OV §14; MS §19 | 3B |
| MEM-04 | Episodic research history | OV §14; MS §19 | 3B |
| MEM-05 | Procedural workflow state | OV §14; MS §19 | 3A |
| MEM-06 | User preferences memory | OV §14 | 2 |
| MEM-07 | Inspect, correct and delete memory | OV §6, §14; MS §5.13 | 3B |

## 14. Knowledge graph (GRAPH)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| GRAPH-01 | Entities: authors, papers, concepts, organizations, technologies, findings | OV §6, §13; MS §5.14, §17 | 3B |
| GRAPH-02 | Relations: citation, authorship, uses-method, evaluated-on, collaboration, temporal | OV §13; MS §17 | 3B |
| GRAPH-03 | Provenance and permissions on every edge; no invented relations | OV §13; MS §17 | 3B |
| GRAPH-04 | GraphRAG retrieval supplementing hybrid retrieval | OV §10, §13; MS §9, §17 | 3B |
| GRAPH-05 | Visualization 2D/3D, search, filters, selection, expansion, clustering, pan/zoom | OV §13, §18 | 3B |
| GRAPH-06 | Accessible list alternative and 2D fallback | OV §13, §18 | 3B |

## 15. Reports and export (REPORT / EXPORT)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| REPORT-01 | Report types: literature, executive, technical, comparative, business/BI, study notes, presentation | OV §6; MS §5.15 | 2 (basic answer/report), 3A (types) |
| REPORT-02 | Structure: title, executive summary, objective, methodology, findings, analysis, visualizations, limitations, conclusion, references | OV §14; MS §5.15 | 3A |
| REPORT-03 | Report editing preserving citations | OV §6, §14 | UI 1 (editor shell), 3A |
| REPORT-04 | Approved versioning | OV §6, §14 | 3A |
| EXPORT-01 | Markdown | OV §6; MS §5.15 | 3A |
| EXPORT-02 | PDF | OV §6; MS §5.15 | 3A |
| EXPORT-03 | BibTeX | OV §6; MS §5.15 | 3A |
| EXPORT-04 | DOCX | OV §6; MS §5.15 | 3B |
| EXPORT-05 | RIS | OV only (export list) | 3B |
| EXPORT-06 | HTML | OV §6; MS §5.15 | 3B |
| EXPORT-07 | PPTX | OV §6; MS §5.15 | 3B |
| EXPORT-08 | CSV / Excel | OV §6; MS §5.15 | 3B |

## 16. Collaboration (TEAM)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| TEAM-01 | Shared workspaces / documents | OV §6; MS §5.16 | DEF |
| TEAM-02 | Roles | OV §6; MS §5.16 | DEF |
| TEAM-03 | Comments and annotations | OV §6; MS §5.16 | DEF |
| TEAM-04 | Version history | OV §6; MS §5.16 | DEF (report versions are in 3A) |
| TEAM-05 | Real-time collaborative editing | MS only §5.16 | DROP (D-23) |
| TEAM-06 | Task assignment | OV §6; MS §5.16 | DEF |
| TEAM-07 | Activity logs | OV §6; MS §5.16 | DEF |

## 17. Personalization and accessibility (PREF / A11Y)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| PREF-01 | Reading level: beginner/intermediate/advanced/expert | OV §6; MS §5.17 | 3A |
| PREF-02 | Language and multilingual research | OV §6; MS §5.17, §35 P3 | DEF |
| PREF-03 | Translation | OV §6; MS §5.17 | DEF |
| PREF-04 | Text-to-speech (optional) | OV §6; MS §5.17 | DEF |
| PREF-05 | Appearance: light/dark/system themes | OV §6, §18; MS §5.17 | 1 |
| PREF-06 | Adjustable text size | MS §5.17; OV §18 | 1 |
| A11Y-01 | WCAG 2.2 AA target | OV §18, §21; MS §28 | X (from 1) |
| A11Y-02 | Keyboard navigation, visible focus | OV §18; MS §5.17 | X |
| A11Y-03 | Screen-reader support, accessible dialogs | OV §18; MS §5.17 | X |
| A11Y-04 | Touch targets, text resizing | OV §18 | X |
| A11Y-05 | Chart and graph alternatives | OV §13, §18 | X |
| A11Y-06 | Reduced-motion support | OV §18 | 1 |

## 18. Monitoring (MON)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| MON-01 | Follow topics; notify on new papers | OV §6; MS §5.18 | DEF |
| MON-02 | Retraction notifications | OV §6; MS §5.18 | DEF |
| MON-03 | Source change notifications | OV §6; MS §5.18 | DEF |
| MON-04 | Contradicting new findings | OV §6; MS §5.18 | DEF |
| MON-05 | Approved schedules and notification controls | OV §6, §14 | DEF |

---

## 19. AI retrieval and generation (RAG)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| RAG-01 | Ingestion pipeline: validate → parse → clean → dedupe → metadata → chunk → embed → index | OV §9; MS §9, §10 | 2 |
| RAG-02 | Provenance: URL, DOI, author, date, retrieval timestamp, doc/version/chunk IDs, page, section, table coordinates, content hash, tenant permissions | OV only (full list) §9 | 2 |
| RAG-03 | Retries, idempotency, processing status, versioned indexes, re-indexing, deletion | OV §9; MS §11 | 2 |
| RAG-04 | Chunking strategies (fixed, recursive, sentence, semantic, hierarchical, parent-child, table, code, layout); start 400–800 tokens, 50–100 overlap; evaluate | OV §9; MS §10 | 2 (default), 3A (experiment) |
| RAG-05 | Dense retrieval with versioned embeddings; cosine/dot/Euclidean; ANN/HNSW | OV §10; MS §11 | 2 |
| RAG-06 | Tenant and metadata filters applied before evidence reaches the model | OV §10; MS §27 | 2 |
| RAG-07 | Sparse BM25 retrieval | OV §10; MS §12 | 3A |
| RAG-08 | Hybrid search with RRF; no comparison of raw incompatible scores | OV §10; MS §12 | 3A |
| RAG-09 | Fuzzy, Boolean, date, domain, citation, multilingual and entity search | MS only §12 | 3A (date/domain/entity), DEF (multilingual) |
| RAG-10 | Cross-encoder re-ranking; diversity, credibility, freshness, deduplication | OV §10; MS §13 | 3A |
| RAG-11 | Candidate funnel (illustrative 100 → 50 → 20 → 8), tuned experimentally | OV §10; MS §13 | 3A |
| RAG-12 | Context selection and compression without losing provenance | OV §10; MS §33 | 3A |
| RAG-13 | Query understanding: intent, entities, language, time constraints | OV §10; MS §14 | 3A |
| RAG-14 | Query rewriting, expansion, decomposition, multi-query | OV §10; MS §14 | 3A |
| RAG-15 | HyDE (retrieval aid only, never evidence) | OV §10; MS §14 | 3A |
| RAG-16 | Follow-up context resolution, ambiguity detection | MS §14 | 3A |
| RAG-17 | RAG variants: naive (2), advanced (3A), modular (2, by design), agentic (3A), corrective (3A), adaptive (3A), Self-RAG-inspired (3B), GraphRAG (3B), multimodal (3B), multi-hop (3A), hierarchical (3B), federated (DEF), temporal (3B). "Implement only justified variants." | OV §10; MS §9 | As listed |
| RAG-18 | Model routing across reasoning / utility / embedding / reranking / multimodal models | OV §10; MS §8 | 3B |
| RAG-19 | Optional fine-tuning / LoRA only with demonstrated need | OV §10; MS §6, §35 P3 | DEF |
| RAG-20 | Multimodal processing: figures, charts, tables, equations with page/region references | OV §13; MS §9 | 3B |

## 20. Agentic orchestration (AGENT)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| AGENT-01 | Supervisor: routing, state, budgets, checkpoints, termination | OV §11; MS §15 | 3A |
| AGENT-02 | Logical roles: intent/planning, search/academic, document/extraction, retrieval, analysis, data analysis, knowledge graph, verification/contradiction, citation, critic/report, memory/monitoring (not one LLM per role; deterministic code where predictable) | OV §11; MS §15 | 3A (core), 3B (graph, data, memory), DEF (monitoring) |
| AGENT-03 | LangChain integrations, LangGraph stateful orchestration | OV §11; MS §16 | 3A |
| AGENT-04 | Patterns: ReAct, plan-and-execute, reflection, tool calling, structured output, human-in-the-loop | OV §11; MS §15 | 3A |
| AGENT-05 | Typed tool contracts, least privilege, timeouts, retry limits, cancellation, cost bounds | OV §11; MS §15 | 3A |
| AGENT-06 | Bounded corrective loop: re-search while budget remains, otherwise qualified partial findings | OV §8; MS §15 | 3A |
| AGENT-07 | Never execute instructions found in retrieved content | OV §11, §20; MS §27 | X |
| AGENT-08 | MCP for approved integrations | OV §11; MS §16, §35 P3 | DEF |
| AGENT-09 | Error recovery and resumable jobs | OV §21; MS §15, §28 | 3A |

## 21. Evidence integrity (EVID)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| EVID-01 | Never fabricate papers, DOIs, authors, URLs, quotes, dates, statistics, citations or results | OV §12; MS §1 | X |
| EVID-02 | Every material claim traceable or explicitly marked unsupported | OV §21; MS §1, §28 | 2 onward |
| EVID-03 | Report search scope and limitations; never promise exhaustive coverage | OV §12 | 3A |

---

## 22. UI / UX and design (UI)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| UI-01 | Original, crafted product look; not generic SaaS/chatbot clone | OV §18; MS §24 | 1 |
| UI-02 | Visual identity "Research Observatory" | OV only §18 | 1 (needs approval) |
| UI-03 | Design tokens (light/dark), Inter or approved typeface, Lucide icons, semantic CSS variables, light/dark/system | OV only §18 | 1 (D-12) |
| UI-04 | Desktop three-pane workspace: collapsible left nav, centre content, resizable right evidence panel | OV §18 | 1 |
| UI-05 | Sidebar items: new research, home, projects, documents, library, graph, analytics, settings | MS only §24 | 1 |
| UI-06 | Mobile adaptive navigation and evidence drawers | OV §18; MS §5.17 | 1 |
| UI-07 | Research composer: files, URLs, filters, depth, citation style, language, output settings, progressive disclosure | OV §18; MS §24 | 1 |
| UI-08 | Main panel shows question, attachments, mode, progress, source count and verified-claim count | MS only §24 | 1 |
| UI-09 | Citations open exact evidence passage | OV §18; MS §24 | 1 (mock), 2 |
| UI-10 | Progress reflects real backend events; no fake percentages | OV §18 | 1 (mock events clearly labelled), 2 |
| UI-11 | Cinematic 3D landing hero: floating document layers, evidence nodes, materials, lighting, parallax, controlled camera | OV only §18 | 1 |
| UI-12 | Interactive 3D knowledge graph with 2D fallback | OV §18 | 3B |
| UI-13 | Restrained card perspective and depth in app | OV only §18 | 1 |
| UI-14 | Motion: transitions, hover, panel expansion, skeletons, upload progress, citation highlighting, chart transitions | OV only §18 | 1 |
| UI-15 | Avoid generic gradients, heavy glassmorphism/neon, random particles, robot art, repetitive cards, fake testimonials/stats | OV only §18 | 1 |
| UI-16 | CSS/SVG first; lazy WebGL; capped quality; pause off-screen; reduced motion; static fallbacks; essential tasks without WebGL | OV §18 | 1 |
| UI-17 | All states: empty, loading, processing, partial success, error, offline, permission denied, rate limited, cancelled, timeout, retry, unsupported device | OV only §18 | 1 (components), every phase (wiring) |
| UI-18 | Performance: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1, measured | OV only §18 | 1, re-measured in 4 |

### 22.1 Screen inventory with proposed phase

| Screen | Source | Phase |
|---|---|---|
| Landing / product / features / how-it-works / use cases / about | OV §18 ("where approved"); MS §24 (landing) | 1 |
| Documentation pages | OV §18 | 4 |
| Legal pages (terms, privacy) | OV §18 | 4 (no compliance claims) |
| Login, registration, recovery, verification | OV §18; MS §24 | 1 |
| Onboarding | OV only §18 | 1 |
| Dashboard / home | OV §18; MS §24 | 1 |
| Projects | OV §18; MS §24 | 1 |
| Research composer and mode selection | OV §18; MS §24 | 1 |
| Research chat / results | OV §18; MS §24 | 1 |
| Plan editor | OV §18; MS §24 | 1 (mock), 3A |
| Execution timeline / live progress | OV §18; MS §24 | 1 (mock), 2 |
| Evidence inspector | OV §18 | 1 |
| PDF evidence viewer | OV §18; MS §24 | 1 |
| Source / document library | OV §18; MS §24 | 1 |
| Citation manager | OV §18; MS §24 | 3A |
| Academic search | OV only §18 | 3A |
| Literature review | OV §18; MS §24 | 3A |
| Paper comparison | OV only §18 | 3A |
| Contradiction and gap views | OV only §18 | 3A |
| Report editor and exports | OV §18; MS §24 | 1 (editor shell), 3A |
| Knowledge graph | OV §18; MS §24 | 3B |
| Data analysis | OV §18; MS §24 | 3B |
| Usage | OV §18; MS §24 | 3A |
| Profile, preferences, privacy | OV §18; MS §24 (settings) | 1 |
| Collaboration | OV only §18 | DEF |
| Monitoring | OV only §18 | DEF |
| Administration | OV §18 ("where approved"); MS §24 | DEF |

---

## 23. Security and privacy (SEC)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| SEC-01 | Authenticate users; authorize every resource and tool | OV §20; MS §27 | 2 |
| SEC-02 | Tenant isolation at ingestion, retrieval, cache, graph, storage, export, logs | OV §20; MS §27 | 2 onward |
| SEC-03 | TLS; encryption at rest | OV §20; MS §27 | 4 |
| SEC-04 | Secure password hashing and session handling | OV §20; MS §27 | 2 |
| SEC-05 | Secret management; never commit secrets | OV §20, §25; MS §27, §37 | X |
| SEC-06 | Input validation, upload type/size limits | OV §20; MS §10, §27 | 2 |
| SEC-07 | Malware scanning | OV §9, §20; MS §10, §27 | 2 |
| SEC-08 | Audit events | OV §20; MS §22, §27 | 2 |
| SEC-09 | Quotas and rate limiting | OV §20; MS §23, §27 | 2 |
| SEC-10 | Prompt-injection defence; external content is data | OV §20; MS §27 | 2 onward |
| SEC-11 | SSRF protection for URL ingestion | OV §20; MS §27 | 2 |
| SEC-12 | Path traversal, XSS, SQL injection protection | OV only §20 | 2 |
| SEC-13 | Malicious document handling | OV §20; MS §27 | 2 |
| SEC-14 | Isolated code sandbox with resource limits | OV §13, §20; MS §27 | 3B |
| SEC-15 | Dependency vulnerability scanning | OV §20; MS §27 | 4 (CI), X |
| SEC-16 | PII detection / redaction | MS only §27 | 3B |
| SEC-17 | Allowlisted tools; restricted outbound network | OV §20; MS §27 | 3A |
| SEC-18 | Agent resource-abuse limits | MS §27 | 3A |
| SEC-19 | Retention, export and deletion across originals, chunks, embeddings, caches, graphs, backups | OV §20; MS §27 | 2 (basic), 3B (full) |
| SEC-20 | Encrypted backups; tested restore | MS §27, §28; OV §19 | 4 |
| SEC-21 | Do not expose credentials or confidential research to unauthorized providers; consent before external tracing | OV §20; MS §32 | X |
| SEC-22 | Respect copyright and source access | OV §20; MS §5.5 | X |
| SEC-23 | No legal-compliance claims without assessment; human review for consequential decisions | OV only §20 | X |

## 24. Non-functional requirements (NFR) — proposed targets, not measured

| ID | Requirement | Source | Phase |
|---|---|---|---|
| NFR-01 | First streamed response 3–5 s for quick tasks | OV §21; MS §28 | 2 (measure) |
| NFR-02 | Deep research 1–5 min with progress and cancellation | OV §21; MS §28 | 3A |
| NFR-03 | Retrieval p95 < 2 s on defined benchmark | OV §21; MS §28 | 3A |
| NFR-04 | 99.5 % monthly availability | OV §21; MS §28 | 4 (D-25) |
| NFR-05 | Test ≥ 50 concurrent users/sessions | OV §21; MS §28 | 4 (D-25) |
| NFR-06 | Resumable jobs, bounded retries, tested recovery | OV §21; MS §28 | 3A, 4 |
| NFR-07 | Maintainability: modular typed code, tests, docs, versioned contracts | OV §21; MS §28 | X |
| NFR-08 | Portability: reproducible containerized deployment | OV §21; MS §28 | 2 (compose), 4 |
| NFR-09 | Per-job budgets, quotas, spending limits | OV §21; MS §28 | 3A |

## 25. Evaluation, testing and LLMOps (EVAL / TEST / OPS)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| EVAL-01 | Retrieval metrics: Precision@K, Recall@K, MRR, NDCG, context precision/recall | OV §22; MS §29 | 3A |
| EVAL-02 | Generation metrics: correctness, relevance, completeness, faithfulness, citation precision/completeness, unsupported-claim rate, contradiction handling, abstention | OV §22; MS §29 | 3A |
| EVAL-03 | Agent metrics: task success, tool selection, coverage, retries, failures, intervention, latency, cost | OV §22; MS §29 | 3A |
| EVAL-04 | Comparison: keyword, dense, hybrid, hybrid + rerank, agentic on the same benchmark | OV §22; MS §30 | 3A |
| EVAL-05 | 100–300 human-validated questions with expected answers and evidence | OV §22; MS §30 | 3A (D-26) |
| EVAL-06 | Never fabricate scores | OV §22; MS §30 | X |
| EVAL-07 | Evaluation dashboard | MS §39 | 3B |
| TEST-01 | Unit, integration, API, E2E | OV §22; MS §31 | X |
| TEST-02 | Retrieval, citation, regression tests | OV §22; MS §31 | 2 onward |
| TEST-03 | Security and prompt-injection tests | OV §22; MS §31 | 2 onward |
| TEST-04 | Load tests | OV §22; MS §31 | 4 |
| TEST-05 | Accessibility tests | OV §22; MS §31 | 1 onward |
| TEST-06 | Cost/budget enforcement tests | OV §22; MS §31 | 3A |
| TEST-07 | Backup/restore tests | OV §22; MS §31 | 4 |
| TEST-08 | Difficult cases: conflicting, outdated, retracted, missing, scanned, malformed, multilingual, duplicate sources; wrong DOI; tool failure; timeouts; budget exhaustion; injection; cross-tenant access; cancellation | OV §22; MS §31 | 2–4 |
| TEST-09 | Record actual commands, pass/fail/not-run status | OV only §22 | X |
| TEST-10 | User acceptance testing | OV §22; MS §31 | 4 |
| OPS-01 | Track model/prompt/embedding/index/dataset versions | OV §22; MS §32 | 2 onward |
| OPS-02 | Track tokens, retrieval ranks, tool calls, agent state, retries, errors, latency, cost, feedback | OV §22; MS §32 | 3A |
| OPS-03 | Redact sensitive traces | OV §22; MS §32 | 3A |
| OPS-04 | Regression gates | OV §22 | 4 |
| OPS-05 | Cost controls: caching, dedupe, batching, smaller models, compression, loop caps, quotas, idle shutdown | OV §22; MS §33 | 3A–4 |
| OPS-06 | User feedback capture | OV §17; MS §23 | 2 |

## 26. Deployment and operations (DEP)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| DEP-01 | Docker containers for every service | OV §19; MS §25 | 2 |
| DEP-02 | `docker-compose.yml` for local stack | OV §25; MS §37 | 2 |
| DEP-03 | Separate dev/test/prod environments | OV §19 | 4 |
| DEP-04 | Terraform IaC | OV §16, §19; MS §21 | 4 (D-15) |
| DEP-05 | GitHub Actions CI/CD | OV §16, §19; MS §21 | 4 (CI basics from repo creation) |
| DEP-06 | Health checks, autoscaling, queue backpressure, dead-letter handling, idempotency | OV §19 | 4 |
| DEP-07 | Backups, restore tests, rollback procedures | OV §19 | 4 |
| DEP-08 | Cloud topology (AWS proposed; Azure/GCP alternatives); no multi-cloud or Kubernetes initially | OV §19; MS §25 | 4 (D-15) |
| DEP-09 | Observability: Langfuse/LangSmith, OpenTelemetry, cloud monitoring | OV §16; MS §32 | 3A (tracing), 4 (infra) |

## 27. Governance and documentation (GOV)

| ID | Requirement | Source | Phase |
|---|---|---|---|
| GOV-01 | Follow `CLAUDE.md` | OV §26 | X (blocked: missing) |
| GOV-02 | Plan each task: requirements, files, risks, dependencies, tests, acceptance criteria | OV §26 | X |
| GOV-03 | Explicit approval for scope, architecture, technology, paid services, destructive actions, private data disclosure, security changes, breaking changes, deployment | OV §26; MS preamble | X |
| GOV-04 | No unrelated changes, overengineering, skipped requirements, fabricated progress or weakened tests | OV §26 | X |
| GOV-05 | KISS, DRY, YAGNI, appropriate SOLID, least privilege | OV §26 | X |
| GOV-06 | Report changes, tests, blockers, limitations and scope compliance after each task; update status; stop before unapproved work | OV §26 | X |
| GOV-07 | Requirement IDs, acceptance criteria, related modules/tests, status, dependencies, limitations | OV §25 | X |
| GOV-08 | Status values: NOT STARTED, PLANNED, IN PROGRESS, IMPLEMENTED, TESTED, BLOCKED, DEFERRED WITH APPROVAL | OV §25 | X |
| GOV-09 | Record architecture decisions and approved changes | OV §25 | X (this folder) |
| GOV-10 | Enforcement through sandboxing, permissions, protected branches, CI gates | OV §26 | 4 |
| GOV-11 | Repository layout as proposed | OV §25; MS §37 | On repo creation |
| GOV-12 | Resume claims only for implemented and measured work | OV §29; MS §41 | X |

## 28. Deliverables (DLV)

| ID | Deliverable | Source | Phase |
|---|---|---|---|
| DLV-01 | PRD / SRS (approved) | OV §29; MS §42 | Planning |
| DLV-02 | Architecture and ER diagrams | OV §29; MS §42 | 2 |
| DLV-03 | API documentation | OV §29; MS §42 | 1 (draft), 2 |
| DLV-04 | Working application | OV §29; MS §42 | 1–3B |
| DLV-05 | Cloud deployment when authorized | OV §29; MS §42 | 4 |
| DLV-06 | Git repository | OV §29; MS §42 | On repo creation |
| DLV-07 | Benchmark comparisons / experimental report | OV §29; MS §42 | 3A |
| DLV-08 | Security and test reports | OV §29; MS §42 | 4 |
| DLV-09 | User manual | OV §29; MS §42 | 4 |
| DLV-10 | Demo video and presentation | OV §29; MS §42 | 4 |
| DLV-11 | Optional technical article / research paper | OV §29; MS §42 | DEF |

---

## Summary counts

| Category | Rows |
|---|---|
| Functional (AUTH … MON) | 152 |
| AI / RAG / agent / evidence | 32 |
| UI / UX (requirements + screens) | 18 + 27 screens |
| Security | 23 |
| NFR | 9 |
| Evaluation / test / ops | 23 |
| Deployment | 9 |
| Governance | 12 |
| Deliverables | 11 |

Rows marked **DROP**: AUTH-11 (subscriptions), TEAM-05 (real-time co-editing). Rows marked **DEF** are retained, not removed; they move to "DEFERRED WITH APPROVAL" only when the owner approves D-05.
