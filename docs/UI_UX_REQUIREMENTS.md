# ResearchFlow AI — UI/UX Requirements and Design Specification

**Status:** Proposed design baseline — subject to project owner approval  
**Audience:** Claude, frontend developers, designers, QA engineers  
**Purpose:** Define a complete, consistent, accessible research experience without unauthorized scope expansion.

## 1. Product vision

Build a premium cloud-native research workspace that helps users discover, understand, compare, verify and organize evidence. The interface must make advanced AI capabilities understandable without requiring knowledge of RAG, embeddings or agents. Prioritize research productivity, trust, readability and control over decorative effects. The product should feel like a professional research environment, not a generic chatbot clone.

Design inspiration may be drawn from Perplexity's source-first answers, NotebookLM's document workspace, Elicit's evidence tables, Linear's information hierarchy and modern academic search tools. These are conceptual references, not instructions to copy branding, layouts or proprietary assets.

## 2. Non-negotiable boundaries

- Follow approved CLAUDE.md, user requirements, system requirements, architecture and roadmap.
- This document proposes UI behavior; it does not authorize new backend capabilities, paid services or dependencies.
- Implement only the approved phase. Do not silently change requirements or technology choices.
- Never invent papers, citations, progress, metrics, research results or working integrations.
- Clearly label mock data in development; never present it as real in production.
- Never create decorative buttons that appear functional but do nothing. Hide unavailable features or explain their status.
- Do not expose internal model reasoning, hidden prompts, credentials or private tool traces. Show concise task summaries and actual observable progress instead.
- Ask approval before material changes to navigation, design system, dependencies or architecture. Preserve existing working features.

## 3. Design principles

1. Evidence first: source inspection is always close to the associated claim.
2. Progressive disclosure: simple defaults, advanced controls on demand.
3. User control: editable plans, cancellation, filters, budgets and clear settings.
4. Consistency: shared components, tokens and interaction patterns.
5. Accessibility: target WCAG 2.2 AA; keyboard and screen reader support.
6. Research continuity: persistent projects, notes, documents and reports.
7. Honest states: communicate uncertainty, incomplete research and failures.
8. Responsive design: usable on desktop, tablet and mobile.
9. Performance: avoid unnecessary animations, network calls and large client bundles.
10. Privacy: communicate data scope and sharing before sensitive actions.

## 4. Visual identity and design tokens

Use a restrained, modern editorial design with a neutral background, indigo accent, clear typography and subtle borders. Avoid excessive gradients, glassmorphism, neon colors, oversized cards and unnecessary shadows.

| Token | Light | Dark |
|---|---|---|
| Canvas | #F8FAFC | #0B1120 |
| Surface | #FFFFFF | #111827 |
| Elevated surface | #FFFFFF | #1E293B |
| Primary text | #0F172A | #F1F5F9 |
| Secondary text | #475569 | #CBD5E1 |
| Muted text | #64748B | #94A3B8 |
| Border | #E2E8F0 | #334155 |
| Primary action | #4338CA | #A5B4FC |
| Primary action text | #FFFFFF | #111827 |
| Success | #047857 | #6EE7B7 |
| Warning | #92400E | #FCD34D |
| Error | #B91C1C | #FCA5A5 |

Validate contrast in actual component states; tokens alone do not guarantee compliance. Use color with text or icons, never as the only status indicator.

Typography: Inter or system sans-serif; optional readable serif for long-form reports; monospace for code and identifiers. Body 14–16px, research reading 16–18px, labels 12–14px, page titles 24–32px, landing hero 40–56px on desktop. Line height 1.5–1.7 for prose. Keep reading width near 65–80 characters.

Spacing: 4px base scale (4, 8, 12, 16, 24, 32, 48, 64). Radius: 6–8px controls, 12px panels, 16px large cards. Use thin borders and restrained shadows. Use consistent outline icons, preferably Lucide if approved. Icon-only controls require accessible names and tooltips. Motion 120–220ms, respect reduced-motion preference. Do not animate every element.

## 5. Information architecture

```mermaid
flowchart TD
 A[Landing] --> B[Sign in / Sign up]
 B --> C[Dashboard]
 C --> D[New research]
 C --> E[Projects]
 E --> F[Research workspace]
 D --> F
 F --> G[Research plan and execution]
 F --> H[Source library and document viewer]
 F --> I[Evidence and literature review]
 F --> J[Data analysis and knowledge graph]
 F --> K[Report editor and citations]
 C --> L[Settings and usage]
 K --> M[Export / Share]
```

Proposed routes: `/`, `/login`, `/signup`, `/app`, `/app/projects`, `/app/projects/:id`, `/app/projects/:id/research/:runId`, `/app/projects/:id/sources`, `/app/projects/:id/reports/:reportId`, `/app/settings`, `/app/usage`. Adapt to approved routing conventions. Protect all private routes and verify resource permissions on the server.

## 6. Application shell

Desktop: collapsible left navigation (240–264px), flexible main workspace, optional right evidence panel (320–400px). Top bar contains breadcrumbs, project title, status, search and profile. The main reading area must remain usable when panels are open. Allow resizing or collapsing the evidence panel where practical.

```text
+----------------+-----------------------------------+------------------+
| ResearchFlow   | Project / Research session        | Evidence         |
| + New research | Research mode / run status        | Source details   |
| Dashboard      |                                   | Original passage |
| Projects       | Question and research plan        | Page / DOI / URL |
| Library        |                                   | Related claims   |
| Reports        | Research answer with citations    |                  |
|                |                                   |                  |
| Recent work    | Follow-up composer                | Open source      |
| Settings       |                                   |                  |
+----------------+-----------------------------------+------------------+
```

Navigation: Dashboard, New research, Projects, Library, Reports, Settings; optional monitoring and collaboration only when implemented. Group recent projects and allow search, rename, archive and delete with appropriate confirmation. On mobile, use a navigation drawer and full-screen evidence sheet; do not compress three columns into a tiny layout.

## 7. Public landing page

Hero: concise value proposition such as “Research deeper. Verify every claim.” Primary CTA: Start research; secondary CTA: View demo if a real demo exists. Include an authentic product preview, core capabilities (hybrid retrieval, research agents, evidence verification, document intelligence), a simple three-step workflow, privacy explanation, FAQ and footer. No fabricated testimonials, logos, usage numbers or accuracy guarantees. Pricing appears only if approved. Use semantic headings, optimized assets and responsive layouts.

## 8. Authentication and onboarding

Sign-in/sign-up: email and password or approved OAuth providers; password visibility toggle, accessible validation, recovery flow, clear privacy links. Support loading, expired sessions, invalid credentials and network errors without exposing account existence unnecessarily.

Onboarding: optional short introduction, research interests and preferred output style; allow skip. Explain uploading documents, selecting research modes and inspecting citations. Never require unnecessary personal information. First-run dashboard offers a sample prompt and a clearly labeled demo project if available.

## 9. Dashboard and project management

Dashboard: prominent research composer, recent projects, recent reports, ongoing research jobs and quick actions (upload document, create project, start research). Show meaningful status, last updated time and project name. Usage summary only from actual backend data. Empty state provides a clear first action. Search and filter projects; use list/grid toggle only if useful. Project creation asks for name and optional description. Deletion identifies affected data and requires confirmation. Archive and restore only if supported.

## 10. Research composer

Provide a multiline input, attachment control, research mode selector and submit button. Enter behavior must be documented; support Shift+Enter for newline and accessible keyboard submission. Modes: Quick answer, Deep research, Academic research, Document research, Comparative research, Data analysis and Fact-check, subject to availability.

Advanced settings in an expandable panel: source scope (web, academic, project documents), date range, domains, language, geography, citation style, report length and approved research budget. Display active filters as removable chips. Attachments show file name, size, processing status and remove action. Validate unsupported formats and size limits. Do not lose input on transient errors. Prevent duplicate submission. Clearly explain when data will be sent to external providers.

## 11. Research plan and execution

For deep research, display objective, proposed subquestions, source strategy, constraints and expected deliverables. Allow editing, reordering and removing tasks before approval. Provide Start research, Edit plan and Cancel. Estimates must be labeled as estimates.

```mermaid
flowchart TD
 A[Enter research question] --> B[Select mode and sources]
 B --> C{Clarification needed?}
 C -->|Yes| D[Ask focused question]
 D --> B
 C -->|No| E[Generate plan if required]
 E --> F[Review and approve]
 F --> G[Execute research]
 G --> H[Show real task progress]
 H --> I{Evidence sufficient?}
 I -->|No, budget remains| G
 I -->|Yes or budget exhausted| J[Answer with evidence and limitations]
 J --> K[Inspect, follow up, save or export]
```

Execution screen: show actual backend task states (queued, running, completed, failed, canceled), source counts and elapsed time when available. Use indeterminate progress if total work is unknown. Never simulate progress percentages. Show high-level activities such as discovering papers, retrieving passages, checking evidence and drafting report. Provide cancel, retry failed task and resume only if supported. Explain partial results and budget exhaustion. Keep job status available when navigating away.

## 12. Research answer workspace

Display user question, mode, source scope, timestamp, answer and limitations. Structure long answers with executive summary, headings, findings, comparison tables and references. Provide a table of contents for long reports. Render Markdown safely, including code, tables and mathematical notation if supported. Use streaming output without disruptive layout shifts; do not auto-scroll when the user is reading earlier content.

Inline citations appear as compact numbered links such as [1] and [2]. Clicking opens the evidence panel at the associated passage. Provide copy answer, save to notes, export, feedback and follow-up actions when implemented. Regeneration creates a distinct version rather than silently replacing saved work. Clearly distinguish evidence-supported findings from AI interpretation and hypotheses. Show insufficient evidence instead of confident unsupported claims.

## 13. Evidence panel and citation manager

Evidence panel displays source title, authors, publication date, source type, DOI/URL, page/section, exact supporting excerpt and relationship to the claim (supports, contradicts, mixed, insufficient). Highlight the relevant passage if offsets are available. Link to original source; handle paywalls and unavailable full text honestly. Display credibility factors with explanations, not a misleading probability of truth. Never fabricate page numbers or quotes.

Citation manager: searchable source list, deduplication, citation style selector (APA, IEEE, MLA, Chicago, Harvard as approved), copy citation and export BibTeX/RIS. Warn about missing metadata or retractions when verified. Keep citation IDs stable across report edits where feasible. Show citation validation status and distinguish source metadata from full-text evidence.

## 14. Source library and document intelligence

Provide drag-and-drop and keyboard-accessible upload, URL import and academic search if approved. Display file type, size, processing state, owner, date and tags. Support search, filters, sorting and pagination. Source states: uploaded, validating, parsing, indexing, ready, failed, restricted. Failed uploads show actionable reasons and retry where safe.

Document viewer: page navigation, zoom, text search, outline, source metadata and evidence highlights. Offer split-view document Q&A and notes. Preserve page references. For scanned files, indicate OCR quality limitations. For tables and figures, show original context and extracted representation where supported. Never imply that inaccessible content was read. Deletion must explain effects on indexes, citations and reports.

## 15. Academic search and literature review

Academic search results show title, authors, year, venue, abstract excerpt, DOI, access status and source provider. Filters: year, topic, publication type, peer-review status when known, language and inclusion/exclusion criteria. Provide save, compare and inspect actions. Do not equate citation count with quality.

Literature review workspace includes thematic summaries, study comparison matrix, methodology, sample size, datasets, findings, limitations, contradictions and research gaps. Every extracted cell should link to evidence where available; unknown values remain unknown. Support column visibility, sorting, filtering and export. For systematic review features, show screening decisions, reasons, counts and human review; never claim formal PRISMA compliance unless validated.

## 16. Knowledge graph workspace

Optional advanced module: interactive graph of papers, authors, concepts, organizations and relationships. Provide zoom, pan, search, node/edge filters, legend and detail panel. Selecting a node shows associated sources; selecting an edge shows provenance. Distinguish extracted relationships from inferred relationships. Provide accessible list/table alternative. Limit graph size and load progressively; avoid unreadable hairball graphs.

## 17. Data analysis workspace

Upload approved CSV/XLSX/JSON formats, preview data, show schema, missing values and descriptive statistics. Provide natural-language analysis requests, actual execution status, results tables and charts. Display units, sample size, filters, methods and limitations. Offer reproducible code or query when available, without exposing secrets. Never generate charts from invented data. Charts require titles, labels, legends where necessary and accessible data tables. Distinguish correlation from causation. Export only supported outputs.

## 18. Report editor and export

Report templates: research report, literature review, executive brief, comparative analysis and technical report. Editor includes title, outline, sections, citations, tables, charts, limitations and references. Support editing, autosave with visible status, version history and preview if implemented. Preserve user edits during AI-assisted revision; show scope of requested changes. Warn about unsaved work. Export PDF, Markdown, DOCX, HTML and other approved formats only when functional. Export dialog includes format, citation style and optional sections. Show real generation status, failure and download link. Ensure exported reports retain references and accessible structure where supported.

## 19. Collaboration, monitoring and settings

Collaboration (advanced): invite, roles, comments, annotations, activity history and version comparison. Display sharing scope clearly; enforce permissions server-side. Confirm public sharing or permission escalation. Monitoring (advanced): saved research topics, frequency, source filters, notification preferences, pause and delete. Never imply monitoring is active without a configured job.

Settings: profile, theme (light/dark/system), language, research defaults, citation style, model preferences if approved, notifications, privacy, data export/deletion, usage and billing if applicable. Admin screens are role-restricted and expose only necessary operational data. Show actual usage, limits and costs; label estimates. Destructive actions require explicit confirmation.

## 20. Component system

Use reusable, typed components following approved Next.js/React/TypeScript/Tailwind conventions. Use shadcn/ui or other libraries only if approved. Define variants and states centrally.

| Component | Required behavior |
|---|---|
| Button | Primary, secondary, ghost, destructive; hover, focus, disabled, loading |
| Input / textarea | Label, help, validation, error, disabled, accessible name |
| Select / combobox | Keyboard navigation, search where needed, empty state |
| Modal / drawer | Focus trap, Escape where safe, focus restoration, accessible title |
| Tabs | Keyboard navigation, selected state, URL/state preservation where useful |
| Tooltip | Supplemental information, never sole access to essential content |
| Toast | Nonblocking feedback; persistent inline error for important failures |
| Table | Sort/filter/paginate, accessible headers, mobile overflow |
| Citation chip | Stable reference, keyboard activation, evidence panel |
| Source card | Metadata, access status, save/open actions |
| Research task | Actual status, duration, error and retry when supported |
| File uploader | Progress, validation, cancellation and retry |
| Empty state | Explanation and useful next action |
| Skeleton | Match final layout; no fake data |
| Chart | Accessible labels, units and data alternative |
| Markdown renderer | Sanitized content, safe links, code and tables |

Use design tokens rather than hardcoded styling across screens. Avoid duplicated components. Use native HTML semantics wherever possible.

## 21. Responsive and accessibility requirements

Proposed breakpoints: mobile <640px, tablet 640–1023px, desktop 1024–1439px, wide desktop >=1440px. Test at 320, 375, 768, 1024 and 1440 CSS pixels. On mobile, stack content, collapse navigation, open evidence in a sheet and keep composer accessible above the keyboard. Tables may scroll within their container; avoid page-level horizontal scrolling. Touch targets should generally be at least 44px where feasible and meet WCAG 2.2 AA target-size requirements.

Support keyboard-only navigation, visible focus, skip links, logical heading order, semantic landmarks, screen reader labels, live announcements for important asynchronous updates, text resizing and reduced motion. Ensure text contrast of at least 4.5:1 for normal text and 3:1 for large text; validate relevant non-text contrast. Do not rely on hover, color or drag-only interactions. Provide accessible alternatives for graphs and charts. Test with automated accessibility tools and manual keyboard/screen reader checks.

## 22. Loading, empty, error and offline states

Every data-driven screen must define initial loading, success, empty, partial success, error, permission denied, session expired and offline/network interruption where applicable. Use contextual messages and next actions. Preserve drafts and safe retry behavior. Distinguish no results from failed search. Show real backend errors in user-friendly language, without stack traces or credentials. Handle rate limits and budget exhaustion with clear recovery options. Use confirmation for destructive actions, not routine navigation.

## 23. Performance, security and privacy

Use server rendering where appropriate, lazy-load heavy viewers/graphs, paginate large collections, debounce search and avoid unnecessary re-renders. Proposed targets for representative production conditions: LCP <=2.5s, INP <=200ms, CLS <=0.1 at the 75th percentile; measure rather than claim compliance. Research latency is separate from interface responsiveness. Use cancellation and reconnect logic for streaming. Sanitize rendered Markdown/HTML, validate URLs, prevent unsafe embeds and avoid storing secrets in client code. Server-side authorization is mandatory; hidden buttons are not security controls. Avoid logging private documents or research queries to analytics without approved controls.

## 24. UX evaluation and acceptance criteria

Test representative tasks: create project, upload PDF, ask question, inspect citation, edit plan, cancel research, compare papers, export report, recover failed upload, navigate by keyboard, switch theme and use mobile layout. Measure task completion, time, errors, accessibility issues and user feedback. Do not fabricate usability results.

A screen is complete only when approved functionality is connected to real APIs, all relevant states are implemented, responsive layouts work, accessibility is checked, security boundaries are preserved, tests pass and documentation reflects actual behavior. Verify citations open the correct evidence, permissions prevent cross-project access, cancel/retry do not duplicate jobs, and exports contain actual saved content.

## 25. Implementation sequence and Claude handoff

Phase A: approve design tokens, navigation, low-fidelity wireframes and shared components. Phase B: authentication, dashboard, projects, composer, document upload and basic cited answers. Phase C: hybrid research interface, evidence viewer, plan approval and live task progress. Phase D: literature review, citation manager and report export. Phase E: graph, data analysis, collaboration and monitoring only after corresponding backend capabilities are approved. Phase F: accessibility, performance, security and usability testing throughout and before release.

Before coding, inspect existing repository and approved requirements. Produce a screen inventory, route map, component inventory, responsive wireframes, API dependency map, state matrix and acceptance criteria. Identify missing backend contracts and decisions requiring approval. Do not start a substantial redesign without approval. For each implementation task report changed files, requirements addressed, tests executed, known limitations and next recommended step. Do not automatically proceed to another phase.

**Final rule:** The UI must communicate what ResearchFlow AI actually knows, what evidence supports it, what work is being performed and what remains uncertain. Build a trustworthy research workspace, not a decorative AI demonstration.

## 26. Premium human-designed visual identity and 3D experience

This section refines the earlier visual guidelines. Restrained editorial styling remains the default for research content; expressive three-dimensional visuals are permitted in designated brand, onboarding and visualization surfaces. This is a proposed design direction, not authorization to add dependencies or backend features. Obtain approval for material design or stack changes.

### 26.1 Art direction: the research observatory

Create an original visual language around discovering, connecting and validating knowledge. The signature motif is an abstract three-dimensional constellation of evidence nodes, translucent document planes and connecting paths. It should communicate research rather than imitate a robot, brain or chatbot. Use midnight ink, mineral slate, warm paper white and controlled indigo accents from the existing palette. Use subtle cyan highlights only for interactive depth and evidence connections. Design light and dark variants deliberately; do not simply invert colors.

Use an editorial typographic hierarchy, carefully aligned content, deliberate whitespace, asymmetrical hero composition and a consistent icon family. A restrained display typeface may be proposed for marketing headings, while Inter or the approved system sans remains the application reading font. Use real product screenshots once available. Do not copy competitors' branding or assets.

### 26.2 Anti-template and anti-generic design rules

- Avoid generic purple-blue gradient backgrounds, glowing orbs without purpose, repetitive bento grids, excessive pill badges, floating cards everywhere, emoji-based navigation, generic robot illustrations and stock AI-generated marketing copy.
- Avoid oversized headings that crowd out actual functionality, identical card layouts on every page, excessive rounded corners, arbitrary shadows and decorative glass panels behind long text.
- Establish a recognizable brand motif, intentional grid, consistent spacing, optical alignment, purposeful asymmetry and a clear focal point on each screen.
- Use concise, specific copy that explains research capabilities; no invented testimonials, customer logos, usage numbers or research results.
- Make the product feel handcrafted through consistent details, not through adding decoration to every component.

### 26.3 3D surface inventory

| Surface | Proposed effect | Interaction and fallback |
|---|---|---|
| Landing hero | Sculptural evidence constellation with layered document planes, subtle lighting and depth | Gentle pointer parallax on capable desktop; static poster on mobile or reduced motion |
| Feature demonstrations | Layered retrieval pipeline, showing documents becoming connected evidence | Scroll-triggered, one-time transitions; equivalent static diagram |
| Onboarding | Small dimensional document or workspace illustration | Brief entrance; skip available |
| Project cards | Restrained elevation and slight perspective on hover | Keyboard focus equivalent without tilt; flat touch layout |
| Research execution | Layered stage visualization driven by actual job events | No fake progress; accessible textual status always available |
| Knowledge graph | Optional 3D node-link exploration with source-backed edges | Default accessible 2D mode, search, reset, zoom, keyboard controls and evidence table |
| Empty states | Small original dimensional illustration | Static and lightweight; meaningful next action |
| Dialogs and menus | Subtle elevation and short scale/fade transition | No blur that impairs legibility; reduced-motion fallback |
| Reports and PDF reader | Flat editorial reading surface | No perspective distortion or moving text |

### 26.4 Landing page composition

Desktop: compact navigation with wordmark, product links and primary action. Hero uses an asymmetric split: clear headline, concrete value proposition and primary CTA on the left; original interactive evidence sculpture on the right. Keep the main CTA above the fold at common desktop sizes. Follow with a real product walkthrough, source-to-answer workflow, research use cases, trust and privacy explanation, and a final CTA. Use restrained transitions between sections. Do not add fictional pricing, integrations or customer claims. On mobile, stack content with text and CTA first and a static hero image below.

### 26.5 Application design

Keep the approved three-pane research layout: navigation, research content, and evidence inspector. Use depth to distinguish structural layers: background, workspace surface, raised interactive controls and overlays. The active research content must remain visually dominant. Avoid 3D transforms on answer text, tables, citations, forms, PDF pages and charts. Evidence inspection should be fast and predictable. Use actual status transitions and never simulate research work for aesthetic purposes.

### 26.6 Motion and interaction tokens

- Fast feedback: 100–160 ms; ordinary transitions: 180–250 ms; larger entrances: 300–450 ms. These are starting values to validate.
- Use ease-out for entrances and ease-in for exits. Prefer transform and opacity; avoid layout-thrashing animations.
- Hover elevation: approximately 2–4 px; optional card tilt no more than 2–3 degrees. No tilt on touch, keyboard focus or reduced-motion mode.
- Hero parallax: small bounded movement, approximately 8–16 px. Do not attach the entire page to pointer motion.
- Use subtle button press feedback, clear focus rings, smooth panel opening, and meaningful upload or research status changes.
- Never hijack scrolling, hide the cursor, force long intro animations, autoplay sound, flash rapidly or delay navigation for effects.
- Provide pause/stop for persistent decorative motion; respect prefers-reduced-motion and an optional app motion preference.

### 26.7 Implementation and dependency boundaries

Start with CSS perspective, transforms, gradients used as lighting, SVG and layered shadows. Use CSS custom properties for elevation, lighting and motion. Consider Motion for React for complex transitions only if approved. Consider Three.js and React Three Fiber for the hero sculpture or optional graph only after a lightweight prototype demonstrates value and the owner approves dependencies. Do not install all of these by default. Do not require WebGL for core functionality. Load optional 3D modules client-side and lazily, outside the critical rendering path; reserve layout space and show a static poster immediately. Handle unsupported WebGL, context loss, low-power devices and rendering errors gracefully. Dispose geometries, materials, textures and event listeners. Stop rendering when offscreen or the tab is hidden. Prefer on-demand rendering, modest geometry, compressed assets and capped device pixel ratio (initial target 1.5–2). No remote asset hotlinking or unlicensed models. Keep assets local or in approved storage with license records.

### 26.8 Performance and accessibility gates

Target WCAG 2.2 AA, including contrast, keyboard access, visible focus, screen-reader labels and non-color-only state communication. Decorative canvas must be hidden from assistive technology; meaningful graph information must have an accessible DOM alternative. Reduced-motion mode removes parallax, tilt, continuous rotation and nonessential transitions. No information may depend on motion or depth alone. Maintain touch targets of at least 24 CSS px where WCAG permits and prefer 44 px for primary touch controls. Proposed field targets: LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1 at the 75th percentile; validate rather than claim compliance. Aim for smooth 60 fps on capable devices and degrade gracefully on slower devices. Keep optional 3D assets out of the initial application bundle. Test mobile, integrated graphics, keyboard-only, reduced motion, light/dark mode and WebGL disabled. Compare performance with effects enabled and disabled.

### 26.9 Acceptance criteria and design approval

- Produce desktop, tablet and mobile wireframes plus light/dark high-fidelity designs before implementation.
- Present the signature 3D motif, typography, color tokens, component states and motion storyboard for owner approval.
- Demonstrate that the landing page has a distinctive visual identity without relying on generic AI design patterns.
- Demonstrate that research, citations, document reading and report editing remain fully usable with all 3D effects disabled.
- Verify that all visualizations and progress reflect actual data, or clearly labeled development fixtures.
- Verify keyboard navigation, contrast, motion preferences, static fallbacks, responsive layout and performance on representative devices.
- Document any new dependencies, asset licenses, measured performance, limitations and approved deviations.
- Do not claim that a design is human-authored or guarantee that nobody will perceive it as AI-generated. Evaluate originality and usability through actual design review and user feedback.

### 26.10 Implementation sequence

First approve brand direction and wireframes. Next implement tokens, typography, navigation and accessible research components. Build the landing hero as a separate optional module with a static fallback. Add restrained micro-interactions and validate them. Add 3D graph exploration only when the approved knowledge graph functionality exists. Finish with responsive, accessibility, visual regression and performance testing. Preserve all earlier requirements and do not expand product functionality merely to support decorative effects.
