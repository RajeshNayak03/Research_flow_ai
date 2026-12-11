# CR-0019 — Real citation manager and laptop test of evidence and reports

**Date:** 2026-12-11 · **Type:** feature + verification (Phase 3, workstream 3 follow-up) · **Status:** in progress · **Branch:** `claude/project-thread-rj332u`
**Inputs:** owner asked to finish Phase 3; `docs/ResearchFlow_AI_WORKFLOW.md` Appendix A §5.9, Appendix B §9 (`/projects/{pid}/references`, `/references/export`).

## What changed

| Area | Change | Files |
|---|---|---|
| Reference library API | Every processed source of a project as an APA 7 or IEEE reference from its real metadata, with missing fields, number of completed runs citing it, and possible duplicates (same DOI or normalized title); whole-library BibTeX/RIS export | `backend/app/main.py`, `backend/app/export.py` (`reference` works without a page; `missing`) |
| Citation manager screen | Sample data replaced: project picker, style, search, copy, BibTeX/RIS download, metadata gaps, "cited in n reports", duplicate warning, link to the source. Literature review and Citation manager move out of "Preview modules" | `frontend/src/app/app/citations/page.tsx`, `lib/api.ts`, `components/Shell.tsx` |

## Tests (actual results)

- Container: backend **25 passed** (new reference-library test: APA/IEEE text, missing fields for an upload, duplicate of a fetched paper, BibTeX/RIS, other user 404). Frontend `tsc`, 11 vitest tests and `next build` pass.
- Laptop with real Gemini and Qwen: pending (waits for the faithfulness benchmark to free the GPU).

## Limitations

- Retraction and correction status is not checked (shown as not checked). MLA, Harvard and Chicago are not offered (agreed scope: APA and IEEE).
