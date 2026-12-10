# ResearchFlow AI — Frontend (Phase 1)

Interactive interface for ResearchFlow AI built against **labelled sample data**. There is no backend yet: nothing you type leaves your browser, and every sample answer, source and number is fictional (DOIs use the `10.0000/sample` prefix). Phase 2 replaces `src/lib/mock-api.ts` with real API calls.

## Run it

Requirements: **Node.js 20.9 or newer** (LTS recommended) and npm.

```bash
cd frontend
npm install        # first time only
npm run dev        # development server with hot reload
```

Open **http://localhost:3000**. Sign up with any details (the form validates but sends nothing).

Other scripts:

| Command | What it does |
|---|---|
| `npm run build` then `npm start` | Production build and server |
| `npm test` | Unit tests (Vitest): citation formatting, run-event state, statistics |
| `npm run typecheck` | TypeScript check |

## Try this tour

1. Landing page → **Start research** → sign up → onboarding (or Skip).
2. Dashboard → **start a sample deep research task** link.
3. Answer the clarification question, edit/reorder/remove plan steps, **Approve and start research**.
4. Watch the scripted progress (one task fails and retries on purpose). Navigate away and back: the run resumes where it was.
5. Click citation numbers → the evidence panel shows the exact passage, related claims and credibility factors → **Open in document viewer**.
6. **Open as report** → edit in the rich-text editor (autosaves), **Save version**, **Export** (Markdown, HTML or PDF via print).
7. Library: upload a file to see the source states (uploaded → validating → parsing → indexing → ready).
8. Preview modules: literature review matrix, citation manager (BibTeX/RIS export), knowledge graph (2D + accessible list), data analysis (statistics computed from the sample table).
9. Settings: theme, text size, reduce motion, export or delete local data.

## Routes

| Route | Screen |
|---|---|
| `/` | Landing (lazy 3D hero over a static poster; static on mobile / reduced motion) |
| `/login`, `/signup`, `/recover`, `/onboarding` | Authentication and onboarding |
| `/app` | Dashboard |
| `/app/research/new` | Research composer (8 modes, sources, filters) |
| `/app/projects`, `/app/projects/:id` | Projects |
| `/app/projects/:id/research/:runId` | Plan review, progress, answer, evidence panel |
| `/app/projects/:id/sources`, `/app/library` | Source library |
| `/app/projects/:id/sources/:docId` | Document viewer |
| `/app/projects/:id/reports/:reportId`, `/app/reports` | Report editor and list |
| `/app/literature`, `/app/citations`, `/app/graph`, `/app/data` | Preview modules (later-phase backends) |
| `/app/usage`, `/app/settings` | Account |

## Structure

```text
frontend/
  src/
    app/            routes (Next.js App Router); globals.css holds the design tokens
    components/     shared UI (ui.tsx), Shell, EvidencePanel, SourceLibrary, Hero3D, AuthForm, DocStatus
    lib/            mock-data.ts (sample fixtures), mock-api.ts (API + scripted SSE events),
                    store.ts (Zustand, persisted to localStorage), citations.ts, stats.ts, modes.ts, tests
  package.json
```

## Stack

Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Zustand, TanStack Query, React Hook Form + Zod, Motion, Lucide, Tiptap (report editor), Cytoscape.js (graph), Recharts (charts), Three.js + React Three Fiber + Drei (landing hero only, lazy-loaded), Vitest.

Shared components are hand-written in the shadcn/ui style (Tailwind classes) rather than generated with the shadcn CLI. The document viewer renders extracted text pages; React PDF arrives when real PDFs exist (Phase 2).

## Known limitations

- Sample data only; follow-up questions, natural-language data analysis and DOCX/PPTX export explain that they need the backend instead of inventing output.
- Research runs, report drafts and notes are stored in this browser's localStorage.
- Accessibility was checked with keyboard and automated browser tests, not yet with a screen reader or an automated WCAG audit tool.
- Core Web Vitals have not been measured yet.
