# ResearchFlow AI — Phase 2 API contract

Status: **implemented and tested** in `backend/` (12 API tests with fake models; retrieval and answers come from `ai_engine/`, model calls from `llm_gateway/`). Base URL `http://localhost:8000/api/v1`.
The frontend reaches it same-origin through a Next.js rewrite (`/api/*` → `:8000`), so cookies work without CORS.
OpenAPI: `GET /openapi.json`, interactive docs at `/docs`.

## Conventions
- Auth: httpOnly cookie `rf_session` (SameSite=Lax), set by register/login. Only a SHA-256 of the token is stored.
- Errors: FastAPI JSON `{"detail": "..."}`; 401 not signed in, 404 missing *or not yours* (ids of other users stay hidden),
  409 conflict, 413 too large, 415 unsupported type, 422 validation.
- Streams: `text/event-stream`, numbered `id:` lines, `: heartbeat` comments.

## Accounts (one account per email; logging in with the same email continues that account)
| Method | Path | Body | Result |
|---|---|---|---|
| POST | /auth/register | `{email, password (10–128), name?}` | 201 user, sets cookie; 409 if email exists |
| POST | /auth/login | `{email, password, code?}` | 200 user, sets cookie; 401 wrong email/password or code; 428 password right but two-factor sign-in is on and `code` is missing; 429 after 5 wrong passwords for that email from one address within 15 minutes |
| POST | /auth/logout | — | 204 |
| GET | /me | — | user `{id, email, name, created_at, email_verified, mfa_enabled}` |
| POST | /auth/verify | `{token}` | confirms the email from the link sent at sign-up (48 h, one use); 400 bad or used link |
| POST | /me/verify-email | — | 202 `{sent}`: a new confirmation link (`false` if already confirmed) |
| POST | /auth/forgot | `{email}` | always 202 (doesn't reveal accounts); emails a reset link (1 h, one use, at most 3 an hour) |
| POST | /auth/reset | `{token, password}` | new password, email marked confirmed, every session signed out; 400 bad or used link |
| POST | /me/mfa/setup | — | `{secret, otpauth_uri}` for an authenticator app (TOTP, 30 s, 6 digits); 409 if already on |
| POST | /me/mfa/enable | `{code}` | turns two-factor sign-in on; 400 wrong code |
| POST | /me/mfa/disable | `{password, code}` | turns it off; 403 wrong password or code |
| GET | /me/audit | `?limit=50` | `{items: [{action, detail, ip, at}]}` newest first: sign-ins (and failures), sign-out, email and password changes, MFA, deletions, exports, cloud-AI changes |
| GET | /me/export | — | JSON download: `{user, exported_at, projects: [project + {review, criteria, documents, messages, research_runs, datasets}]}` (no file contents) |
| POST | /me/delete | `{password}` | 204: deletes the account, its projects, files, vectors, runs, datasets and usage, and signs out; 403 wrong password |

Mail goes through `SMTP_HOST`/`SMTP_PORT` (Mailpit locally, D-22); without `SMTP_HOST` it is appended to
`DATA_DIR/outbox.log`. Daily per-user quotas (429 with a plain message): `QUOTA_RUNS_PER_DAY` (40) research runs,
`QUOTA_CHATS_PER_DAY` (300) questions, `QUOTA_UPLOAD_MB_PER_DAY` (500) MB of uploads, fetched URLs and datasets.

## Projects
| Method | Path | Notes |
|---|---|---|
| GET | /projects | `{items: [project]}` |
| POST | /projects | `{name, description?}` → 201 |
| GET/PATCH/DELETE | /projects/{pid} | PATCH `{name?, description?, allow_cloud_for_documents?}`; DELETE also removes files and vectors |

Project: `{id, name, description, created_at, allow_cloud_for_documents (default false), document_count}`.

## Documents
| Method | Path | Notes |
|---|---|---|
| POST | /projects/{pid}/documents/upload | multipart `file`; PDF/DOCX/PPTX/TXT (and source code) checked by magic bytes; a PPTX gives one page per slide, with tables and speaker notes; ≤ 25 MB; 202 document + `duplicate` flag (same SHA-256 in the project returns the existing one) |
| POST | /projects/{pid}/documents/url | `{url}`: fetches a public web page or PDF (http(s) only; every redirect re-checked; private, loopback and link-local addresses refused; ≤ 25 MB). A page becomes text without scripts, styles or navigation; `source: {url, provider: "url", retrieved_at}`. 202 document + `duplicate`; 422 refused address, page with almost no text, or fetch error; 415 neither HTML, plain text nor PDF; 502 the site failed |
| GET | /projects/{pid}/documents | `{items: [document]}` |
| GET/DELETE | /documents/{did} | DELETE removes original file, chunks and vectors |
| GET | /documents/{did}/pages/{n} | `{document_id, page, pages, ocr_confidence, chunks: [{chunk_id, text}]}` (`ocr_confidence` 0-100 when the page was a scanned image read with OCR, else null): the page's full text (one entry) for the evidence viewer. Also `regions` (figures, tables and numbered equations on the page) and `has_image` (an uploaded PDF the page can be rendered from) |
| GET | /documents/{did}/regions | `{items: [{page, index, kind: figure\|table\|equation, label, caption, bbox}]}`: every region in the PDF, page order. `bbox` is `[x0, y0, x1, y1]` in PDF points; `label` is like `Figure 2`, `Table 1` or `Equation (3)`, empty when no caption was found next to it |
| GET | /documents/{did}/pages/{n}/image?region= | PNG of the original page (144 dpi), or of region `index` on that page, to check the extracted text against the PDF. 404 for documents without an uploaded PDF |
| GET | /documents/{did}/events | SSE `document.status` with the document each time status changes; ends at `ready`/`failed` |

Document: `{id, project_id, filename, kind, size, status: queued|parsing|embedding|ready|failed|superseded, error, pages, chunks, ocr, replaces, version, created_at}`. Uploading a file with the same name as an existing uploaded document (different content) makes a new version: `replaces` is the older document's id and `version` counts up. Once the new version is ready, the older one is taken out of the search index and marked `superseded`; its record and file stay until deleted. `ocr` is null unless some pages were scanned images: `{pages, mean_confidence, low_confidence_pages}` (confidence under 80 is flagged). Every citation also carries `ocr_confidence` (null for text-layer pages), and a research report lists low-confidence OCR citations under limitations.

## Chat (quick and document modes)
`POST /chat` `{project_id, message, mode: "quick"|"document", document_ids?}` → SSE (deep research moved to `/research`, below):

| Event | Data |
|---|---|
| `retrieval.completed` | `{passages: [passage]}` (quick/document) |
| `model.selected` | `{provider: cloud|local, model, fallback, fallback_reason}` |
| `report.delta` | `{text}`. Grounded answers arrive as one checked delta; general answers stream token by token |
| `job.completed` | `{message_id, answer, citations: [{n, ...passage}], model, provider, fallback, fallback_reason, status, claims, limitations}` |
| `job.failed` | `{error}` user-readable |

Passage: `{evidence_id, document_id, filename, page, passage, char_start, char_end, score}`; `char_start/char_end` locate the
passage inside that page's text from `GET /documents/{id}/pages/{n}`.

`status`: `answered`, `uncited` (the model gave no valid citation: not grounded), `insufficient_evidence`, `general` (no documents,
general knowledge, no citations), and for deep mode `completed` or `partial`. Deep mode adds `claims: [{text, verdict:
supported|partial|contradicted|unsupported|unverified, reason, citations: [n]}]` and `limitations`.

Rules: the answer cites passages as `[n]`; markers that don't match a retrieved passage are removed. Quick and document mode use
hybrid retrieval (BM25 + dense + RRF + rerank) over the project's documents; quick mode with no documents answers from general
knowledge, labelled as unsourced. Document or deep mode with no ready documents → 409.

## Deep research runs (plan approval, cancel, resume)
Runs are saved in the `research_runs` table, so they survive a reload, another browser and a server restart.

| Method | Path | Result |
|---|---|---|
| GET | /projects/{pid}/memory | `{items: [{id, role, content, created_at}], limit}`: the last messages (6) used to turn a follow-up into a standalone question. `/chat` then emits `query.rewritten {question}` and `job.completed.standalone`. The rewrite goes to the local model, because earlier answers quote documents |
| DELETE | /projects/{pid}/memory | Forget all turns so far (the messages stay in `/messages`) → 204 |
| DELETE | /projects/{pid}/memory/{mid} | Forget one message → 204 |
| GET/POST | /projects/{pid}/facts | Long-term memory: facts the user wants kept for every question (topic, scope). `{items: [{id, text, created_at}], limit: 30}`; POST `{text (1-500)}` → 201. They help rewrite questions into standalone searches and are never cited as evidence; they go to the same model as the rewrite (local when documents are private) |
| PATCH/DELETE | /facts/{fid} | Edit `{text}` or delete → 204 |
| GET/POST | /projects/{pid}/notes | `{items: [note]}`; POST `{kind: note\|bookmark, text?, target?}` → 201. Note: `{id, project_id, kind, text, target, created_at, updated_at}`; `target` is `{type: passage, document_id, page, char_start?, char_end?, text?}`, `{type: document, document_id}` or `{type: run, run_id}`, checked to be in the project |
| PATCH/DELETE | /notes/{nid} | Edit `{text}` or delete → 204 |
| POST | /feedback | `{target_type: message\|run, target_id, rating: 1\|-1, reasons?: [str], comment?}` → 201; a second rating of the same answer replaces the first. Quick/document `job.completed` carries `message_id` for this |
| GET | /projects/{pid}/feedback | `{items: [{id, target_type, target_id, rating, reasons, comment, created_at}]}` |
| POST | /route | `{project_id, question}` → `{mode: quick\|document\|deep\|academic\|comparative\|technical\|fact_check\|data, reason, objective, entities, timeframe, assumptions, by: model\|rules}`. Only the question is sent to the light model; keyword rules decide if it can't. `document` is never returned for a project without ready documents. The client shows it and the user may override it |
| POST | /research | `{project_id, question (8-4000 chars), document_ids?, mode?: deep\|academic\|comparative\|technical\|fact_check, providers?, filters?, routing?}` (`routing` = the `/route` answer the user accepted or overrode, saved in `options.routing`) → 201 run in `planning`; the agent proposes sub-questions in the background. 409 if the project has no documents |
| GET | /projects/{pid}/research | `{items: [run]}`, newest first |
| GET | /research/{rid} | run |
| POST | /research/{rid}/approve | `{subquestions: [string ≤300 chars], ≤8 items, may be empty}` → run in `running`. Allowed from `awaiting_approval`, `cancelled` and `failed` (runs the saved plan again); 409 otherwise |
| POST | /research/{rid}/cancel | run in `cancelled`. The worker stops before its next step and its result is discarded |
| PATCH | /research/{rid}/claims/{i} | Edit claim `i` (0-based) of a finished report: `{text}` (≤ 2000; empty removes it). `[n]` markers may point only at the report's citations; others are removed. The claim becomes `verdict: edited` until re-checked, the answer and limitations are rebuilt, and the previous result is kept as a version → run. 409 unless the run is completed/partial with claims |
| POST | /research/{rid}/reverify | Check the `edited` claims again against the passages they cite (same verifier and privacy rule as the run) → run |
| GET | /research/{rid}/versions | `{items: [{version, saved_at, status, answer}], current}`: earlier results, oldest first (last 20 kept) |
| POST | /research/{rid}/versions/{v}/restore | Make version `v` current again; the current one is kept as a version → run |
| GET | /research/{rid}/events | SSE. `research.progress` (id = event number) replays the saved agent events, then follows live ones: `{type:"status", step, message}` (step: wait, plan, retrieve, synthesize, verify, refine), `{type:"plan", subquestions}`, `{type:"search", query}`, `{type:"evidence", count}`, `{type:"verification", supported, total}`. `run.status` (the run) whenever the status changes; the stream ends once the run is not `planning`/`running`. Resumes from `?after=n` or `Last-Event-ID` |

Run: `{id, project_id, question, document_ids, options, status, plan, result, error, created_at, event_count}`.
Status follows workflow §8: `planning → awaiting_approval → queued → running ⇄ verifying`, `running → retry_wait → running`
after a transient failure (no model reachable, dropped connection; waits 10/30/90 s with jitter, then resumes from the last
checkpoint; fails after the third retry), ending in `completed`, `partial` (unresolved evidence or a used-up budget; the
report is readable and exportable), `failed` or `cancelled`. Every finished agent step is checkpointed
(`DATA_DIR/checkpoints.sqlite`), so after a server restart active runs are queued and resume where they stopped.
`POST /research` takes `budget: {max_seconds 60-3600, max_model_calls 5-200, max_search_calls 0-60}` (defaults 1800/60/24);
`result.budget` reports what was used and `result.budget_exhausted` why it stopped early, if it did.
`result` has the `job.completed` shape above, with `status` `completed`, `partial` or `insufficient_evidence`, plus `claims: [{text, verdict:
supported|partial|contradicted|unsupported|unverified, reason, citations: [n]}]` and `limitations`. `error` explains a failure, a planner
that gave no sub-questions, or a run interrupted by a restart (a running run goes back to `awaiting_approval` with its plan kept).

`GET /projects/{pid}/messages` → saved conversation `{items: [{id, role, mode, content, citations, model, provider, fallback, created_at}]}`.

## Usage and health
- `GET /usage` (successful model calls only) → `{today: [{provider, kind, requests, approx_tokens}], gemini: {configured, model, requests_today, daily_limit}, local: {model, embed_model}}`
- `GET /evaluation` → `{items: [{file, kind: retrieval|answers|scifact, date, k, questions or claims, embed_model, rerank_model, device, prompt_version, results: {method: metrics}}], prompt_version}`: saved offline evaluation runs from `ai_engine/evaluation/results`, newest first, without per-question rows. `prompt_version` is the hash of the current prompt files (`ai_engine/prompts/*.txt`); research results carry the one they were made with.
- `GET /health/live` → `{status: "ok"}`

## Model routing (D-30, D-32)
Done by `llm_gateway/` (see `docs/LLM_GATEWAY.md`) and `docs/WORKFLOW.md` §A. Prompts containing uploaded text go to local Qwen
unless the project sets `allow_cloud_for_documents`; otherwise Gemini first, local Qwen on any Gemini failure. Embeddings and
reranking are always local. Every model attempt is written to the Usage table through `llm_gateway.set_usage_sink`.

## Module boundaries
- `backend/`: users, sessions, projects, uploads, authorization, SSE. Checks ownership before every `ai_engine` call.
- `ai_engine/`: parsing, chunking, embeddings, Qdrant index, hybrid retrieval, cited answers, research agents (`docs/AI_ENGINE_INTERFACE.md`).
- `llm_gateway/`: every LLM call, routing, fallback, usage (`docs/LLM_GATEWAY.md`).

## Source discovery (Phase 3, CR-0016)
- `POST /research` also takes `mode` (`"deep"` default, or `"academic"`), `providers` (any of `openalex`, `crossref`,
  `arxiv`, `semantic_scholar`, `pubmed`, `web`) and `filters` `{year_from?, year_to?, include_preprints (true), peer_reviewed_only (false),
  domains: [], exclude_domains: []}` (domains like `nature.com`; 422 otherwise). Academic mode defaults to the five paper
  APIs and never uses `web`. Year filters also apply to the project's own sources: one with a known year outside the range
  is left out of the run's retrieval (uploads have no year and stay in). Deep mode searches only uploads unless `providers` is given. With providers chosen, a project
  needs no uploads (otherwise 409). The run echoes them in `options`.
- During the run each query is searched on the chosen providers; new results are saved as documents with `kind` `paper` or
  `web` and a `source` object `{provider, url, doi, authors, year, venue, is_preprint, peer_reviewed, license, pdf_url,
  citations, full_text, query, retrieved_at, keys}` (uploads have `source: null`). Their page text, citations and delete work
  like uploads. Extra `research.progress` events: `{type:"status", step:"discover", message}` and
  `{type:"sources", query, added, titles, counts: {provider: n}, errors: {provider: message}}`.

## Evidence checks and reports (Phase 3, CR-0017)
- **Contradictions.** A completed deep or academic run's `result.contradictions` is `[{topic, sides: [{citation: n, position}]}]`:
  sources that disagree, each side pointing at a numbered citation from at least two different documents. Passages cited only by a
  contradiction are numbered after the answer's own citations. Extra progress event: `{type:"contradictions", count}`.
- **Comparative and technical.** Same flow as deep research with their own planner and answer rules. A comparative result adds
  `comparison: {items, dimensions, cells: [{item, dimension, text, verdict, citations: [n]}]}`; every cell cites passages and
  passed claim verification (others are dropped and counted under limitations). Technical runs can use uploaded source code
  (`kind: "code"`, chunked at top-level definitions).
- **Fact check.** `POST /research` with `mode: "fact_check"` treats `question` as the claim. No plan step: the run starts in
  `running` (`plan: []`), can use `providers` and `filters` like deep mode, and can be cancelled and re-run with `/approve`. Its
  `result` adds `verdict: supported|contradicted|mixed|insufficient` and `evidence: [{citation: n, relation: supports|contradicts,
  rationale}]`; `answer` is one sentence stating the verdict.
- **Comparison table.** `POST /projects/{pid}/evidence-table` `{document_ids?: [id], redo: false}` → 202 `{started: n}`: extracts
  method, dataset, sample size, results and limitations from each ready document not yet extracted (or all with `redo`), in the
  background. `GET /projects/{pid}/evidence-table` → `{items: [document + {extraction: null | {status: running|done|failed,
  fields?: {method|dataset|sample_size|results|limitations: {value, evidence: {doc_id, page, text, char_start, char_end}} | null},
  error?}}]}`. `null` fields mean the passages did not say ("Unknown").
- **Credibility and independence (workflow §20).** Each research and fact-check citation carries `credibility: {score, parts: {authority, relevance, methodology, freshness, corroboration}}` (0-100, weights 25/25/25/10/15) and `group`; citations with the same `group` are one original source (same document, DOI or title, or copied text). Each claim carries `independent_sources`. A claim whose several citations are all one original gets a limitation. The score is a heuristic, not a probability of being right.
- **Export.** `GET /research/{rid}/export?format=md|html|pdf|docx|pptx|csv|xlsx|bib|ris&style=apa|ieee|mla|harvard|chicago`
  (defaults `md`, `apa`; `chicago` is author-date) → the file,
  `Content-Disposition: attachment` (`inline` for `html`, used as the on-screen preview). Only for `completed` runs (409
  otherwise). Report sections: title, objective (or claim), methodology (sources, filters, sub-questions, how claims were
  checked), findings (or verdict and evidence), claim checks, where sources disagree, limitations, references. `pptx` has one slide per
  section. `xlsx` has sheets Claims (claim, verdict, reason, citations, stances), Evidence (fact checks), Comparison and
  References; `csv` is the claims (or evidence) table, a blank row, then the references. `bib`/`ris` hold
  the cited documents only. Built from saved data; missing author, year or DOI is left out (uploads show `n.d.`).
- **Reference library.** `GET /projects/{pid}/references?style=apa|ieee|mla|harvard|chicago` → `{items: [{document_id, title, kind, source,
  reference, missing: ["authors"|"year"|"DOI or link"], cited_in: n completed runs, duplicate_of: document_id | null}]}` for
  every ready document. `duplicate_of` points at an earlier source with the same DOI or normalized title (for example an upload
  also found online). `GET /projects/{pid}/references/export?format=bib|ris` → the whole library as a file.

## Literature review (workflow §9, §10)
- **Screening.** `PUT /projects/{pid}/criteria` `{inclusion: [text] (1-20), exclusion: [text]}` saves the criteria and clears
  the model's earlier decisions (yours stay). `POST /projects/{pid}/screening` `{redo: false}` → 202 `{started}` screens every
  non-duplicate source in the background (409 without criteria); it never overwrites your decisions. `PATCH
  /documents/{did}/screening` `{decision: include|exclude|unsure|null, reason}` sets (or with `null` clears) your decision.
  `GET /projects/{pid}/screening` → `{criteria, prisma, items: [document + {screening: null | {decision, criterion, reason,
  evidence: passage | null, by: model|user, status?: running|failed, model?: the model's earlier decision}, duplicate_of,
  duplicate_reason}]}`. A model decision becomes `unsure` unless it cites a passage it was shown and, for `exclude`, names one
  of the exclusion criteria. `prisma`: `{identified, identified_by: {databases, web, uploads}, not_retrieved, duplicates,
  screened, excluded, excluded_by: {criterion: n}, included, unsure, not_screened}`.
- **Themes and gaps.** `POST /projects/{pid}/review` `{document_ids?}` → 202 (409 while running or with fewer than two
  sources). Uses the included sources once any are included, else every non-duplicate source. Passages (3 per source) are
  grouped by embedding; the model names each group and suggests gaps. `GET /projects/{pid}/review` → `{review: null |
  {status: running|done|failed, sources, themes: [{name, summary, evidence_ids}], gaps: [{gap, why, themes: [n]}], evidence:
  [passage], built_at}}`. Only groups spanning two or more sources are themes; a summary citing a passage outside its group
  loses that citation.
- **Retraction checks.** `POST /projects/{pid}/integrity` → 202 `{started}` asks Crossref about every source with a DOI
  (publisher notices and Retraction Watch; only the DOI is sent). References gain `integrity: null | {status: running} |
  {checked_at, updates: [{kind: retraction|correction|concern|other, label, source, notice_doi, date}]} | {checked_at,
  error}`. Runs citing a retracted source, or one under an expression of concern, list it under `limitations`.
- **Claim-evidence table.** Each claim in a run result has `stances: [{citation, stance: supports|contradicts|neutral}]` for the
  passages it cites (a passage missing a number from the claim never counts as support). The Markdown, HTML, PDF and DOCX
  exports list them after each claim check.
- **Duplicates.** References gain `duplicate_reason`: "Same DOI", "Same arXiv paper (another version)", "Same title", "Same
  link" or "Nearly the same title" (90% similar). Identical files are refused at upload, and discovery skips a paper already in
  the project by DOI, arXiv id or title.

## Knowledge graph and data analysis (workflow §11)
- **Knowledge graph.** `POST /projects/{pid}/graph` `{document_ids?: [id]}` → 202 `{status}`: extracts entities (concept,
  method, dataset, metric, organization, person, finding) and relations from the project's passages in the background, with the
  local model unless the project allows cloud. Replaces the previous graph; 409 while one is building. A relation is kept only
  if both entity names appear in the passage it cites. `GET /projects/{pid}/graph` → `{status: null | {status: running|done|failed,
  done?, total?, error?, built_at?, batches?, failed_batches?}, entities: [{id, name, type, mentions, degree}], relations: [{id, source, target, label,
  document_id, filename, page, passage, char_start, char_end, verified: false}]}`. Deleting a document deletes its relations.
  The build is `failed` when every extraction call failed (model unreachable or unreadable replies), never `done` with
  an empty graph; in a finished build `failed_batches` of `batches` model calls failed and their passages were skipped.
  Chat and research runs add the graph as a third ranking in hybrid search (RRF) when the question names a graph entity.
- **Datasets.** `POST /projects/{pid}/datasets` (multipart `file`: CSV, TSV, XLSX or JSON, up to 25 MB) → 201 dataset with
  `profile: {rows, columns: [{name, dtype, kind: numeric|categorical|datetime|text, missing, unique, sample}], duplicate_rows,
  check: [{column, issue}], preview: first 20 rows}`; 415 for other files, 422 if it can't be read. `GET /projects/{pid}/datasets`
  (profiles without `preview`), `GET /datasets/{id}`, `DELETE /datasets/{id}` → 204.
- **Analyses** (pandas and SciPy; every result carries `code` that reproduces it). `GET /datasets/{id}/analysis` →
  `{describe: {numeric: [{column, count, missing, mean, std, min, q1, median, q3, max}], categorical: [{column, top: [{value,
  count}]}]}, correlations: {pairs: [{a, b, r, p, n}], note}, outliers: {columns: [{column, low, high, count, rows}]}}` (Pearson on
  complete pairs; outliers outside 1.5 × IQR). `GET /datasets/{id}/trend?date=&value=` → `{period: year|month|day, points: [{t,
  mean}], slope_per_year, r2, p, n}`. `GET /datasets/{id}/test?kind=ttest|chi2&column=&group=` → Welch t-test `{t, p, groups}` or
  chi-square `{chi2, p, dof, table}`, with `warnings` (small groups, non-normal values, expected counts below 5). 422 with a
  plain message when columns don't fit the analysis.
- **Summary.** `POST /datasets/{id}/summary` → `{summary, rejected: false, model}` written by the model from the computed numbers
  only (rows never leave the server). If it contains any number that wasn't computed: `{summary: null, rejected: true,
  unknown_numbers, message}`.
- **SQL.** `POST /projects/{pid}/sql` `{query?, question?, dataset_ids?}` → `{query, columns, rows, truncated, error, tables: {table: filename}, model}`. Every dataset of the project (or the chosen ones) is a table in a private in-memory SQLite database, named after its file (`Sales 2024.csv` → `sales_2024`). One read-only `SELECT`/`WITH` statement runs: an authorizer denies writes, `ATTACH`, `PRAGMA` and extensions, a step budget stops long queries after a few seconds, and at most 1,000 rows come back (`truncated`). A query that fails returns 200 with `error` and the query, so it can be fixed. With `question` and no `query`, the model writes the query from table and column names only, routed like other private data (local unless the project allows cloud); `model` says which one. 409 without datasets.
