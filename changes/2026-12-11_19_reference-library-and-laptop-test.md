# CR-0019 — Real citation manager and laptop test of evidence and reports

**Date:** 2026-12-11 · **Type:** feature + verification (Phase 3, workstream 3 follow-up) · **Status:** in review · **Branch:** `claude/project-thread-rj332u`
**Inputs:** owner asked to finish Phase 3; `docs/ResearchFlow_AI_WORKFLOW.md` Appendix A §5.9, Appendix B §9 (`/projects/{pid}/references`, `/references/export`).

## What changed

| Area | Change | Files |
|---|---|---|
| Reference library API | Every processed source of a project as an APA 7 or IEEE reference from its real metadata, with missing fields, number of completed runs citing it, and possible duplicates (same DOI or normalized title); whole-library BibTeX/RIS export | `backend/app/main.py`, `backend/app/export.py` (`reference` works without a page; `missing`) |
| Fixes from the laptop run | Fact-check results record the model that judged them (reports said "unknown model"); a report lists each source once and later passages say "See [1], p. 6" instead of repeating the reference; BibTeX `url`/`doi` no longer escape `_` (broke links); no doubled period after titles ending in "..." ; methodology says "sources already in this project" instead of "documents" | `agents/evidence.py`, `engine.py`, `backend/app/export.py` |
| Runaway local JSON replies | Gateway caps JSON replies at `JSON_MAX_TOKENS` (2048); extraction prompt says limitations are the paper's own | `llm_gateway/config.py`, `gateway.py`, `agents/evidence.py` |
| Citation manager screen | Sample data replaced: project picker, style, search, copy, BibTeX/RIS download, metadata gaps, "cited in n reports", duplicate warning, link to the source. Literature review and Citation manager move out of "Preview modules" | `frontend/src/app/app/citations/page.tsx`, `lib/api.ts`, `components/Shell.tsx` |

## Tests (actual results)

- Container: backend **25 passed** (new reference-library test: APA/IEEE text, missing fields for an upload, duplicate of a fetched paper, BibTeX/RIS, other user 404). Frontend `tsc`, 11 vitest tests and `next build` pass.
- Laptop (2026-12-11, qwen2.5:7b local on the 6 GB GPU, Gemini key set; backend tests 25 passed there):
  - Academic research (OpenAlex, arXiv, Crossref): completed, plan 24 s + run 129 s, 2 claims both supported, 3 citations (one paper, three passages: now listed once), 0 contradictions found. Reviewer note: one claim ("compared to fine-tuning alone") was judged supported though the passages make no head-to-head comparison; a directly comparative paper in the library was not cited.
  - Fact check (OpenAlex, arXiv): supported, 11 evidence passages, 372 s. Most labels fair; one wrong (ReDeEP, a hallucination-detection paper, labelled "supports"), two weak.
  - Fact check, web only: supported, 8 web results added, 75 s. Fact check with cloud allowed: supported, 10 passages, 103 s (provider not recorded then: fixed above).
  - Exports: all 24 (6 formats × 2 styles × 2 runs) returned 200 in ≤0.3 s; PDF 2 and 3 pages; no broken characters, citation numbers match, no invented authors, years or DOIs.
  - Reference library: 56 sources in APA and IEEE, 56 BibTeX and RIS entries; web results flagged as missing authors and year.
  - Comparison table: 27 of 56 sources extracted, 0 failed, then stuck: local Qwen looped on one paper's JSON reply past 12,000 tokens (Ollama shifted its 8k context and never stopped; the 180 s timeout did not end the request). Fixed: every JSON call is capped at `JSON_MAX_TOKENS` (2048, sent to Ollama as `num_predict`). Of the 27 rows: 43 values, method 15, dataset 10, sample size 1, results 13, limitations 4; every value cites a passage of the same paper (27 verbatim, 16 paraphrased). Spot check of 7: 5 right, 2 limitations wrong (they described earlier work's problems); the extraction prompt now says limitations are the paper's own. Finish (after the cap, cloud allowed for this public-paper test project only): the other 29 sources took 189 s (about 6.5 s each, almost all on Gemini), 0 failed. All 56: method 40, dataset 25, sample size 7, results 29, limitations 11; fields per row 0/1/2/3/4/5 = 10/14/8/14/10/0 (Gemini about 2.4 per row, Qwen 1.5). All 112 values cite a passage of the same paper (47 verbatim). Spot check of 5 new values: 3 limitations correct and the paper's own, 1 web value taken from a search snippet, 1 dataset list with a name not in its passage.

## Limitations

- Labels come from one Qwen 7B judgement and can be wrong or generous (see the laptop notes); the screens say they are signals.
- Contradiction detection found none in the laptop run; it only sees the up to 12 passages the answer used.
- Web results are extracted from their search snippet, and a list value (e.g. datasets) can include a name its passage lacks; the number check does not catch names.
- Source discovery pulled 4 off-topic papers (tiling, wavelets, radio astronomy) into the test library, and the comparison table spends time on them.
- Duplicate detection misses web results whose search-result title differs from the paper's title (2 such pairs on the laptop).
- Passage text from some PDFs has broken characters from extraction (e.g. "B�chard"); exports are clean.
- Retraction and correction status is not checked (shown as not checked). MLA, Harvard and Chicago are not offered (agreed scope: APA and IEEE).
