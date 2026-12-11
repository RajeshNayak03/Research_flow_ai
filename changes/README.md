# changes/ — Change records for ResearchFlow AI

This folder stores every change made to the project: planning documents, decisions, file moves and, once coding starts, a record of each implemented change. Nothing is removed from this folder; superseded records are marked SUPERSEDED, not deleted.

## Files

| File | Purpose |
|---|---|
| `README.md` | This index and the conventions below |
| `CHANGELOG.md` | One dated entry per change, newest first, pointing to its record |
| `DECISIONS.md` | Decision log with options, recommendation and status (PENDING / APPROVED / REJECTED / SUPERSEDED) |
| `2026-12-10_01_gap-analysis.md` | CR-0001: missing requirements, contradictions, dependencies, risks, decisions |
| `2026-12-10_02_requirements-inventory.md` | CR-0002: every requirement from both source documents with a proposed ID and phase |
| `2026-12-10_03_proposed-phase-plan.md` | CR-0003: proposed 4-phase plan (3 split into 3A/3B) |
| `2026-12-10_05_phase1-frontend.md` | CR-0005: Phase 1 frontend — what was built, decisions, dependencies, tests, limitations |
| `2026-12-10_10_llm-gateway.md` | CR-0010: model gateway (Gemini + local Qwen) and academic/web API clients |
| `2026-12-10_15_research-workflow.md` | CR-0015: deep research plan approval, Cancel, saved runs, live steps |
| `2026-12-10_16_source-discovery.md` | CR-0016: paper and web source discovery, Academic mode, source filters |
| `2026-12-11_17_evidence-and-reports.md` | CR-0017: contradictions, fact check, comparison table, report export |
| `2026-12-11_18_evaluation-benchmark.md` | CR-0018: 66-question retrieval benchmark and measured results |
| `2026-12-11_19_reference-library-and-laptop-test.md` | CR-0019: real citation manager, laptop test of evidence and reports |
| `screenshots/` | Screenshots of the Phase 1 interface taken from automated browser checks |

## Conventions

- **Record names:** `YYYY-MM-DD_NN_short-title.md`, where `NN` is the sequence within the day.
- **Record IDs:** `CR-NNNN`, increasing, never reused.
- **Every record states:** date, type, status, inputs, what changed, files touched, tests run (with actual results) and limitations.
- **Every change gets a `CHANGELOG.md` entry**, including file moves, renames and document edits.
- **Decisions** are only marked APPROVED after the owner says so in writing.
- **Once the GitHub repository is in use,** each record also names the branch and pull request.
