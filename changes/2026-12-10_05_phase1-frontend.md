# CR-0005 — Phase 1 interactive frontend

| Field | Value |
|---|---|
| Change record | CR-0005 |
| Date | 2026-12-10 |
| Type | Implementation (Phase 1: frontend only, sample data, no backend) |
| Requested by | Project owner: "let's build the 1 phase now … build the user interface so we can understand the user interface. The user can be interactive with that." |
| Status | IMPLEMENTED, TESTED (automated checks below); awaiting owner review |
| Inputs | `docs/UI_UX_REQUIREMENTS.md` (design authority), `docs/prompts/TECH_STACK_PROMPT.md` (frontend stack), `docs/prompts/USER_REQUIREMENTS_PROMPT.md` and `docs/prompts/SYSTEM_REQUIREMENTS_PROMPT.md` (baseline Part A/B), `docs/PROJECT_OVERVIEW.md`, `docs/ResearchFlow_AI_Master_Specification.md`, this folder's phase plan (CR-0003) |
| Location | `research_/frontend/` |

## 1. What was built

An interactive Next.js application covering every Phase 1 screen in the phase plan plus preview versions of later-phase modules, all running on clearly labelled fictional sample data.

| Area | Screens and behaviour | Requirements addressed (CR-0002 IDs) |
|---|---|---|
| Landing | Hero "Research deeper. Verify every claim.", lazy-loaded 3D evidence constellation over a static SVG poster (static on screens under 1024 px, with reduced motion, without WebGL, or after WebGL context loss; pause button; stops rendering off-screen and in hidden tabs; bounded parallax), three-step workflow, capabilities, privacy explanation, FAQ, final CTA. No testimonials, logos, pricing or invented numbers. | UI-01, UI-02, UI-11, UI-15, UI-16 |
| Authentication | Sign in, sign up, password recovery with Zod validation, password visibility toggle, Google/GitHub buttons (mock), non-revealing recovery message; onboarding with interests and output style, skippable. | AUTH-01, -02, -03, -04, -06; screen inventory |
| Shell | Collapsible left navigation (Dashboard, New research, Projects, Library, Reports; Preview modules; Usage, Settings), breadcrumbs, library search, theme toggle, sign out, skip link, mobile drawer. | UI-04, UI-05, UI-06, A11Y-02 |
| Dashboard | Composer, quick actions (upload, create project), overview counts, recent research, document processing states, first-run welcome. | WORK-01, UI-08 |
| Projects | Search, create with optional description, delete with confirmation that lists affected data; project page with runs, reports and sources. | WORK-01, WORK-02 |
| Research composer | Multiline question (Enter submits, Shift+Enter newline), 8 modes with backend phase shown, project selection, existing documents, file upload with type/size validation and size display, URL list with http(s) validation, expandable filters (dates, region, preferred/excluded sources, scope, level, language, length, citation style) shown as removable chips, duplicate-submit guard, external-provider notice. | INPUT-01, -02, -08, -12, -14; MODE-01…09 |
| Plan review | Clarification question, objective/source strategy/constraints/deliverable, edit, reorder, remove and add steps, labelled estimates, approve or cancel. | PLAN-02, -04, -05, -06 |
| Execution | Task states queued/running/failed/retrying/completed from a scripted event stream visibly labelled "Development fixture: scripted events"; no percentages (indeterminate bar only); sources count; elapsed time; live-region announcements; cancel; resumes after navigating away (Last-Event-ID style). | PLAN-09, UI-10, NFR-06 (UI side) |
| Answer workspace | Numbered citation chips, AI interpretation visibly separated from source-backed text, tabs (answer, verified claims with verdicts, sources, limitations), copy, Markdown export, open as report, feedback, follow-up box that states it needs the backend instead of inventing an answer. | CITE-01, -02, -03; VERIFY-02, -07, -09; EVID-02, -03 |
| Evidence panel | Resizable (pointer and keyboard) right panel / full-screen sheet on mobile: title, authors, year, venue, source type, page, section, exact passage, related claims with relationship, credibility factors as explanations (no truth score), link to viewer. | UI-09, CITE-02, VERIFY-05 |
| Source library | Drag-and-drop or keyboard upload, URL import, search, status filter, sort, pagination, source states uploaded/validating/parsing/indexing/ready/failed/restricted, actionable failure reasons, retry, delete with explanation of effects. | DOC-01, DOC-11, SEC-06 (client side) |
| Document viewer | Page navigation, zoom, find-in-document with highlights, outline, metadata, cited passage highlight, restricted/failed honesty notices, notes saved locally. | DOC-13 |
| Report editor | Tiptap rich text, templates, citation style switch with stable references, autosave status, unsaved-changes warning, version snapshots and restore, export dialog (Markdown, HTML, PDF via print; other formats explained as later). | REPORT-01…04, EXPORT-01, -02, -06 |
| Preview modules | Literature review (themes, contradictions, gaps, comparison matrix with evidence links, unknown cells left unknown, column toggles, sort, CSV export); citation manager (5 styles, copy, BibTeX/RIS export, validation status); knowledge graph (Cytoscape 2D, legend with shapes, filters, search, zoom/reset, edge provenance, accessible table); data analysis (preview, schema, missing values, statistics and correlation computed from the rows, reproducible code, chart with data table, correlation ≠ causation note); usage (sample chart with data table). | REVIEW-01…03, CITE-04, -05, GRAPH-03, -05, -06, DATA-02, -03, -06, -08 |
| Settings | Profile, theme, text size, reduce motion, research defaults, AI provider disclosure, export local data, delete local data with confirmation. | PREF-05, PREF-06, A11Y-06, SEC-21 |
| States | Shared state views: empty, loading, error, offline, permission denied, rate limited, cancelled, timeout, unsupported; skeletons that match layout. | UI-17 |

## 2. Design decisions applied

- **Tokens** follow `UI_UX_REQUIREMENTS.md` §4 exactly (indigo `#4338CA` / `#A5B4FC`, slate neutrals). This resolves D-12 in favour of option (c): the owner's own design document. Two motif tokens from §26.1 were added: warm paper white (`--paper`) for document planes and subtle cyan (`--link`) for evidence connections.
- **Typography:** system/Inter sans for the application; a restrained serif only for marketing headings and the document reading surface (§4, §26.1).
- **Routes** follow §5 (`/signup`, `/app/projects/:id/research/:runId`, `/app/projects/:id/sources`, `/app/projects/:id/reports/:reportId`, `/app/usage`), plus `/app/research/new`, `/app/library`, `/app/reports` for the navigation items in §6.
- **Honest UI** (§2): every sample is labelled; no button does nothing — features without a backend say so when used.

## 3. Dependencies added (needs owner confirmation — D-29)

From the owner's `TECH_STACK` baseline: `next`, `react`, `react-dom`, `typescript`, `tailwindcss`, `@tailwindcss/postcss`, `zustand`, `@tanstack/react-query`, `react-hook-form`, `zod`, `@hookform/resolvers`, `motion`, `lucide-react`, `@tiptap/react`, `@tiptap/starter-kit`, `@tiptap/pm`, `cytoscape`, `recharts`, `three`, `@react-three/fiber`, `@react-three/drei`, `vitest`, type packages.

`UI_UX_REQUIREMENTS.md` §26.7 asks for owner approval before adding Three.js / React Three Fiber and says to prove value with a lightweight prototype first. The landing hero is that prototype: it is lazy-loaded, outside the initial bundle, and the page works fully without it. If not approved, removing `Hero3D.tsx` and the three packages leaves the static poster in place.

Not added: shadcn/ui CLI and Radix (components hand-written in the same style; native `<dialog>` provides focus trap and Escape), GSAP, Plotly, React PDF (no real PDFs until Phase 2), Mermaid.

## 4. Tests run (actual results)

| Check | Command | Result |
|---|---|---|
| Type check | `npx tsc --noEmit` | Pass, 0 errors |
| Unit tests | `npm test` (Vitest) | 8 passed, 0 failed (citation formats, BibTeX, run-event ordering, task-state derivation, statistics) |
| Production build | `npx next build` | Pass, 22 routes |
| Browser flows | Playwright script against the production build (not committed; scratch tooling) | 18 of 18 flows passed: landing, sign-up validation → onboarding → dashboard, composer with filter chip, plan clarification + reorder + approve, failed-then-retried task, resume after navigation, citation → evidence panel, keyboard tab navigation, open in viewer with highlighted passage, report autosave + export dialog, upload states, project delete confirmation, all preview modules, graph accessible list, dark mode, mobile navigation drawer with no horizontal overflow at 375 px |
| Console errors | Same script + route sweep in dev and production | None after fixes (fixed: a hydration mismatch from a `<div>` skeleton inside `<p>`, a Zustand selector loop on the project page, duplicate React keys in report references, breadcrumb links to non-page segments) |

Not run: screen-reader testing, automated WCAG audit (axe), Lighthouse / Core Web Vitals, cross-browser (only Chromium), Windows run (the code was built and tested on Linux).

## 5. Limitations

- All data is fictional sample data; there is no backend, authentication, upload processing or AI.
- State persists in the browser's localStorage only.
- Clicking a citation in the answer opens a passage from the fixed sample set regardless of the question; real retrieval arrives in Phase 2.
- Breakpoints were checked at 1440 px and 375 px only.

## 6. Files

All new, under `research_/frontend/`: `package.json`, `package-lock.json`, `tsconfig.json`, `next.config.ts`, `postcss.config.mjs`, `.gitignore`, `README.md`, `AGENTS.md` (generated by Next.js), `src/app/**` (22 routes, `globals.css`, `providers.tsx`, `icon.svg`), `src/components/*` (8 files), `src/lib/*` (10 files including 2 test files).
