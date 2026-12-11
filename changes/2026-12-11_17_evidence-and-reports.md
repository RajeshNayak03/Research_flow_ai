# CR-0017 — Evidence checks and report export

**Date:** 2026-12-11 · **Type:** feature (Phase 3, workstream 3) · **Status:** in review · **Branch / PR:** `claude/project-thread-rj332u` (builds on PR #7 and PR #8)
**Inputs:** Phase 3 plan item 3; `docs/ResearchFlow_AI_WORKFLOW.md` §2 (nodes U, W, Y), §9, §10, §18, Appendix A §5.7–5.10, §5.15, §18, Appendix B §9–§11.

## What changed

| Area | Change | Files |
|---|---|---|
| Contradiction detection | New last graph node: the model is shown the passages the final answer was written from and asked which sources disagree; code keeps only items whose sides are known passages from at least two documents. Those passages are cited and numbered in the result | `ai_engine/ai_engine/agents/evidence.py` (new), `agents/research.py`, `backend/app/main.py`, `rag.py` |
| Fact-check mode | `mode: "fact_check"` on `/research`: no plan step; optional paper/web discovery; retrieval over rewrites of the claim; the model labels each passage supports / contradicts / neutral; numbers must match for support; the label (supported, contradicted, mixed, insufficient) is computed in code | `evidence.py`, `engine.py` (`check_fact`), `main.py`, composer, `lib/modes.ts` |
| Comparison table | Per document, the most relevant passages for each field are retrieved and the model extracts method, dataset, sample size, results and limitations, each with its passage; values that cite no shown passage or whose numbers are not in it are dropped. Stored on `documents.extraction` | `evidence.py`, `engine.py` (`extract_paper`), `db.py`, `main.py` |
| Literature review screen | Sample data replaced: project picker, real comparison table (each value links to its passage), CSV export with formula-injection guard, and the disagreements found by the project's runs. Sample "themes" and "research gaps" cards removed rather than kept as fakes | `app/app/literature/page.tsx`, `lib/citations.ts` |
| Report export | `GET /research/{rid}/export`: PDF (PyMuPDF), Word (python-docx), Markdown, HTML, BibTeX, RIS; APA 7 or IEEE references from saved document metadata, never invented. No new dependencies | `backend/app/export.py` (new), `main.py` |
| Report screens | Report page shows the server-built report with downloads; Reports list and project page list real completed runs; run page gets "Report and export"; answer view shows fact-check evidence and "Where sources disagree" with jump-to-source | `reports/[reportId]/page.tsx`, `app/app/reports/page.tsx`, `projects/[id]/page.tsx`, `LiveAnswer.tsx`, `ResearchRun.tsx`, `Shell.tsx`, `lib/api.ts` |
| Bug fix | Claim texts were renumbered on their own, so a claim citing source 2 showed [1]; claims now share the answer's numbers | `backend/app/rag.py` (`relabel`), `main.py` |

## Tests (actual results)

- Container: ai_engine **37 passed**, 1 failed (`test_gateway_adapter_reads_real_completion`: fails the same way on `main` when run from `ai_engine/`, because `llm_gateway` is not on the path there). New: `tests/test_evidence.py` (5), 3 new agent tests.
- Backend **23 passed** (new `tests/test_evidence_reports.py`: contradictions numbered across two documents; all six export formats parsed back, including PDF text and DOCX headings; 409 before completion; other user 404; fact-check run without plan; uploads stay on the local route; comparison table with a dropped value; APA/IEEE/BibTeX formatting and escaping).
- llm_gateway + external_apis **16 passed**. Frontend `tsc`, **11 vitest** tests and `next build` pass.
- Browser check against the real API with a scripted model (no GPU): run page, fact check, literature review and report preview render with no console errors.
- Not yet run on the laptop with real Gemini/Qwen.

## Limitations

- Contradiction detection and fact-check labels rest on one model judgement each (no separate NLI model, D-49). They are signals, and the screens and reports say so.
- Contradictions are looked for only among the passages the final answer used (at most 12), not across the whole project.
- The comparison table reads the top passages per field (about 10 per document), so long papers can leave real values "Unknown"; abstract-only sources often do.
- Reports cannot be edited (D-48). No executive summary or conclusion section, since those would need new model text that is not claim-checked.
- MLA, Harvard and Chicago remain only in the (sample) citation manager; exports offer APA and IEEE as agreed. PPTX, CSV and Excel report exports are not built.
- The citation manager screen still shows sample data.

Screenshots (scripted model, real API): `screenshots/21-contradictions.png`, `22-fact-check.png`, `23-comparison-table.png`, `24-report-export.png`.
