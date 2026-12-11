# CR-0016 — Source discovery: papers and web in deep research, Academic mode

**Date:** 2026-12-10 · **Type:** feature (Phase 3, workstream 2) · **Status:** in review (laptop-tested) · **Branch / PR:** `claude/project-thread-7ki5eo`, PR #8 (builds on PR #7)
**Inputs:** Phase 3 plan item 2; `docs/ResearchFlow_AI_WORKFLOW.md` §2 (node P), §5, §9, §14 and Appendix B §12; audit gap G-7.

## What changed

| Area | Change | Files |
|---|---|---|
| Discovery tool | Search OpenAlex, Crossref, arXiv, Semantic Scholar and (opt-in) DuckDuckGo per query; filter by year, preprint, peer review (where the provider says), domain allow/block; dedupe by DOI and normalized title, also against sources already in the project; open-access PDF full text (≤3 per run, ≤15 MB, http(s) to public hosts only, re-checked on redirects), otherwise the abstract | `ai_engine/ai_engine/discovery.py` (new), `config.py` |
| Agent | `plan → discover → retrieve → synthesize → verify`, and `refine → discover`; cancel checked between queries; `sources` and `status/discover` events. A run with no answer refines with rephrased questions (not invented topics); a later empty draft no longer replaces an earlier cited answer | `agents/research.py`, `engine.py` |
| Ingestion | Each new result becomes a project `Document` (`kind` paper or web, `source` JSON with provider, DOI, URL, authors, year, venue, peer review, licence, query, retrieval time), indexed through `ingest_pages`, so citations, viewer and delete work as for uploads | `backend/app/discover.py` (new), `db.py`, `main.py` |
| API | `POST /research` takes `mode` (deep/academic), `providers`, `filters`; with providers a project needs no uploads; old SQLite files get the new columns automatically | `backend/app/main.py`, `db.py`, `docs/API_CONTRACT.md` |
| Provider clients | `pdf_url` (open access only), `peer_reviewed`, `license`; per-host rate limits (arXiv 3 s, Semantic Scholar 1.1 s); one retry on 429/503 | `external_apis/academic.py` |
| Prompt-injection defence | Fetched text is cleaned of control characters and instruction-like sentences; answer and verify prompts say evidence is quoted data | `discovery.py`, `rag/answer.py`, `agents/verify.py` |
| Laptop fixes found by the live runs | Local Qwen gets an 8k context (`LOCAL_NUM_CTX`), since Ollama's default cut long evidence prompts; the reranker returns raw logits, since newer sentence-transformers applied a sigmoid that saturated at 1.0 and disabled `MIN_RERANK_SCORE` | `llm_gateway/config.py`, `gateway.py`, `retrieval/models.py` |
| Frontend | Academic mode live; "Also search" options (papers, web, peer-reviewed only, preprints); date and domain filters sent to the server; source viewer shows DOI/link, authors, query, retrieval time, licence | `research/new/page.tsx`, `lib/api.ts`, `lib/modes.ts`, `sources/[docId]/page.tsx` |
| Smoke script | Live check with real APIs and models in a throwaway data folder | `backend/smoke_discovery.py` |

## Tests (actual results)

- Container: ai_engine + external_apis + llm_gateway **46 passed**; backend **18 passed**; frontend `tsc`, 10 vitest tests and `next build` pass.
- Laptop, run 1 (qwen2.5:7b local): 44 + 18 passed. OpenAlex, Crossref, arXiv and DuckDuckGo returned results; **Semantic Scholar returned 429** (no API key). 3 open-access PDFs ingested (33, 21, 11 pages), 32 sources saved. Answer: insufficient evidence; the refine loop invented off-topic queries (climate, social media). Both fixed.
- Laptop, run 2 (with the refine fix and 8k context): refine now rephrases the question (5 of 32 sources weakly off-topic, down from 16). Loop 1 produced an answer with 7 weak claims; loop 2's empty draft replaced it, and reranker scores were all 1.00. Both fixed (keep earlier answer, raw logits).
- Laptop, run 3 (2026-12-11, all fixes; 938 s because an evaluation job and a server held the GPU, so Qwen ran mostly on CPU; run 2 took 329 s): **first cited answer**, report status `partial`. Every loop produced a draft; 9 claims: 3 supported, 5 unsupported, 1 contradicted; 5 citations to fetched papers; raw reranker scores 5.4 to 7.6 for the top passages. 32 sources (3 full text), 1 off-topic and about 5 tangential. Two display/query bugs found and fixed after the run: claims were renumbered separately from the answer (claim said [1][2] where the answer said [3][4]), and `[E#]` labels leaked into refine search queries.
- Container after the run 3 fixes: 47 + 19 passed.

## Limitations

- Semantic Scholar's shared public pool rate-limits (429) without `SEMANTIC_SCHOLAR_API_KEY`; the run continues with the other providers and reports it.
- Web results use the search-result summary only (no page fetching, so no robots.txt or HTML parsing yet).
- Fetched text stays in `private=True` prompts because it is mixed with uploads, so it goes to local Qwen unless the project allows cloud.
- Peer review is known only where the provider says (journal/conference type); otherwise unknown and excluded by "peer-reviewed only".
- An uploaded PDF is not matched against the same paper fetched online.
- Most claims fail verification when 29 of 32 sources are abstracts only; more open-access full text per run (`RF_FULLTEXT_PER_RUN`) trades time for support.
- The raw-logit reranker change makes `MIN_RERANK_SCORE` filter for the first time on the laptop, which also affects quick answers; the evaluation workstream should re-tune it.
