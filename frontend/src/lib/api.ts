/*
 * Real API client (Phase 2). Contract: docs/API_CONTRACT.md. Same-origin `/api/v1` via the rewrite in next.config.ts,
 * so the httpOnly session cookie travels with every request.
 * Functions keep the Phase 1 mock names and shapes (Project, SourceDoc) so screens didn't need rewriting.
 */
import type { DocStatus, Project, SourceDoc } from "./mock-data";

const BASE = "/api/v1";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  const r = await fetch(BASE + path, {
    ...init,
    credentials: "same-origin",
    headers: init.body instanceof FormData ? init.headers : { "Content-Type": "application/json", ...init.headers },
  });
  if (r.status === 401 && typeof window !== "undefined" && !path.startsWith("/auth/")) window.location.assign("/login");
  if (!r.ok) {
    const body = await r.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : Array.isArray(body.detail) ? body.detail[0]?.msg : undefined;
    throw new ApiError(r.status, detail ?? (r.status >= 500 ? "Server error. Is the backend running?" : `Request failed (${r.status})`));
  }
  return r.status === 204 ? (undefined as T) : r.json();
}

// ---------- accounts ----------
export interface User { id: string; email: string; name: string; email_verified?: boolean; mfa_enabled?: boolean }
export const register = (name: string, email: string, password: string) =>
  req<User>("/auth/register", { method: "POST", body: JSON.stringify({ name, email, password }) });
export const login = (email: string, password: string, code?: string) =>
  req<User>("/auth/login", { method: "POST", body: JSON.stringify({ email, password, code }) });
export const forgotPassword = (email: string) => req<{ sent: boolean }>("/auth/forgot", { method: "POST", body: JSON.stringify({ email }) });
export const resetPassword = (token: string, password: string) =>
  req<{ reset: boolean }>("/auth/reset", { method: "POST", body: JSON.stringify({ token, password }) });
export const verifyEmail = (token: string) => req<{ email_verified: boolean }>("/auth/verify", { method: "POST", body: JSON.stringify({ token }) });
export const resendVerification = () => req<{ sent: boolean }>("/me/verify-email", { method: "POST" });
export const mfaSetup = () => req<{ secret: string; otpauth_uri: string }>("/me/mfa/setup", { method: "POST" });
export const mfaEnable = (code: string) => req<{ mfa_enabled: boolean }>("/me/mfa/enable", { method: "POST", body: JSON.stringify({ code }) });
export const mfaDisable = (password: string, code: string) =>
  req<{ mfa_enabled: boolean }>("/me/mfa/disable", { method: "POST", body: JSON.stringify({ password, code }) });
export interface AuditItem { action: string; detail: Record<string, string>; ip: string; at: string }
export const getAudit = async () => (await req<{ items: AuditItem[] }>("/me/audit")).items;
export const logout = () => req<void>("/auth/logout", { method: "POST" });
export const getMe = () => req<User>("/me");
export const deleteAccount = (password: string) => req<void>("/me/delete", { method: "POST", body: JSON.stringify({ password }) });

// ---------- projects ----------
interface ApiProject { id: string; name: string; description: string; created_at: string; allow_cloud_for_documents: boolean; document_count: number }
export type RealProject = Project & { allowCloud: boolean };
const toProject = (p: ApiProject): RealProject => ({
  id: p.id, name: p.name, description: p.description || "No description", updatedAt: p.created_at.slice(0, 10),
  sessions: 0, documents: p.document_count, reports: 0, allowCloud: p.allow_cloud_for_documents,
});
export const getProjects = async () => (await req<{ items: ApiProject[] }>("/projects")).items.map(toProject);
export const getProject = async (id: string) => toProject(await req<ApiProject>(`/projects/${id}`));
export const createProject = async (name: string, description: string) =>
  toProject(await req<ApiProject>("/projects", { method: "POST", body: JSON.stringify({ name, description }) }));
export const deleteProject = (id: string) => req<void>(`/projects/${id}`, { method: "DELETE" });
export const setAllowCloud = async (id: string, allow: boolean) =>
  toProject(await req<ApiProject>(`/projects/${id}`, { method: "PATCH", body: JSON.stringify({ allow_cloud_for_documents: allow }) }));

// ---------- documents ----------
/** Provenance of a paper or web result found by source discovery; null for uploads. */
export interface DocSource {
  provider: string; url: string | null; doi: string | null; authors: string[]; year: number | null; venue: string | null;
  is_preprint: boolean; peer_reviewed: boolean | null; license: string | null; full_text: boolean; query: string; retrieved_at: string;
}
interface ApiDoc { id: string; project_id: string; filename: string; kind: "pdf" | "docx" | "pptx" | "txt" | "code" | "paper" | "web"; size: number; status: string; error: string; pages: number; source: DocSource | null; ocr: OcrInfo | null; created_at: string; version?: number; replaces?: string | null }
const STATUS: Record<string, DocStatus> = { queued: "uploaded", parsing: "parsing", embedding: "indexing", ready: "ready", failed: "failed", superseded: "superseded" };
/** Scanned pages read with OCR; mean word confidence 0-100. Pages under LOW_OCR are worth checking against the original. */
export interface OcrInfo { pages: number[]; mean_confidence: number; low_confidence_pages: number[] }
export const LOW_OCR = 80;
/** A figure, table or numbered equation found on a PDF page; bbox in PDF points. */
export interface Region { kind: "figure" | "table" | "equation"; label: string; caption: string; bbox: [number, number, number, number] }
export type RealDoc = SourceDoc & { version: number; replaces: string | null; error: string; pageCount: number; source: DocSource | null; ocr: OcrInfo | null; ocrByPage: Record<number, number>;
  regionsByPage: Record<number, Region[]>; hasImage: boolean };
/** PNG of the original PDF page, or of one region of it (index into that page's regions). */
export const pageImageUrl = (docId: string, page: number, region?: number) =>
  `${BASE}/documents/${docId}/pages/${page}/image${region != null ? `?region=${region}` : ""}`;
const PROVIDER: Record<string, string> = { openalex: "OpenAlex", crossref: "Crossref", arxiv: "arXiv", semantic_scholar: "Semantic Scholar", pubmed: "PubMed", web: "Web search", url: "a link you added" };
const sourceType = (s: DocSource): SourceDoc["sourceType"] =>
  s.provider === "web" || s.provider === "url" ? "Web" : s.is_preprint ? "Preprint" : s.peer_reviewed ? "Peer-reviewed" : "Report";
const toDoc = (d: ApiDoc): RealDoc => {
  const s = d.source;
  return {
    id: d.id, projectId: d.project_id, title: d.filename, authors: s?.authors ?? [], year: s?.year ?? Number(d.created_at.slice(0, 4)),
    venue: s ? [s.venue, `via ${PROVIDER[s.provider] ?? s.provider}`, s.full_text ? "full text" : "abstract only"].filter(Boolean).join(" · ") : "Uploaded document",
    doi: s?.doi ?? undefined, url: s?.url ?? undefined,
    kind: d.kind, sourceType: s ? sourceType(s) : "Upload", status: STATUS[d.status] ?? "uploaded",
    version: d.version ?? 1, replaces: d.replaces ?? null,
    sizeKb: Math.round(d.size / 1024), addedAt: d.created_at.slice(0, 10), pages: [], error: d.error, pageCount: d.pages, source: s, ocr: d.ocr ?? null, ocrByPage: {},
    regionsByPage: {}, hasImage: false,
  };
};

export async function getDocuments(projectId?: string): Promise<RealDoc[]> {
  // shortcut: no cross-project endpoint yet, so "all documents" is one request per project; add GET /documents if this gets slow
  const ids = projectId ? [projectId] : (await getProjects()).map((p) => p.id);
  const lists = await Promise.all(ids.map((id) => req<{ items: ApiDoc[] }>(`/projects/${id}/documents`)));
  return lists.flatMap((l) => l.items.map(toDoc));
}

/** Document with its extracted text: one "passage" per indexed chunk, grouped by page. */
export async function getDocument(id: string): Promise<RealDoc | null> {
  const d = await req<ApiDoc>(`/documents/${id}`).catch((e) => { if (e instanceof ApiError && e.status === 404) return null; throw e; });
  if (!d) return null;
  const doc = toDoc(d);
  if (d.status !== "ready") return doc;
  const pages = await Promise.all(Array.from({ length: d.pages }, (_, i) =>
    req<{ page: number; ocr_confidence: number | null; chunks: { chunk_id: string; text: string }[]; regions?: Region[]; has_image?: boolean }>(
      `/documents/${id}/pages/${i + 1}`).catch(() => null)));
  for (const p of pages) {
    if (p && p.ocr_confidence != null) doc.ocrByPage[p.page] = p.ocr_confidence;
    if (p?.regions?.length) doc.regionsByPage[p.page] = p.regions;
    if (p?.has_image) doc.hasImage = true;
  }
  doc.pages = pages.filter((p) => p !== null).map((p) => ({
    n: p.page, passages: p.chunks.map((c) => ({ id: c.chunk_id, text: c.text, section: `Page ${p.page}` })),
  }));
  return doc;
}

export const uploadDocument = async (projectId: string, file: File) => {
  const form = new FormData();
  form.append("file", file);
  const d = await req<ApiDoc & { duplicate: boolean }>(`/projects/${projectId}/documents/upload`, { method: "POST", body: form });
  return { doc: toDoc(d), duplicate: d.duplicate };
};
/** Fetch a public web page or PDF by URL into the project; indexed like an upload. */
export const addDocumentUrl = async (projectId: string, url: string) => {
  const d = await req<ApiDoc & { duplicate: boolean }>(`/projects/${projectId}/documents/url`, { method: "POST", body: JSON.stringify({ url }) });
  return { doc: toDoc(d), duplicate: d.duplicate };
};
export const deleteDocument = (id: string) => req<void>(`/documents/${id}`, { method: "DELETE" });

// ---------- chat (SSE over fetch, because EventSource can't POST) ----------
export interface Citation {
  n: number; evidence_id: string; document_id: string; filename: string; page: number; passage: string;
  char_start: number | null; char_end: number | null;
  /** Set when the passage was read from a scanned page with OCR: mean word confidence 0-100. */
  ocr_confidence?: number | null;
  /** Research reports: heuristic 0-100 (workflow §20), not a probability that the source is right. */
  credibility?: { score: number; parts: Record<"authority" | "relevance" | "methodology" | "freshness" | "corroboration", number> };
  /** Citations with the same group come from one original source (same DOI or title, or copied text). */
  group?: number;
}
/** edited: changed by the user and not checked again yet. */
export type Verdict = "supported" | "partial" | "contradicted" | "unsupported" | "unverified" | "edited";
export type Stance = "supports" | "contradicts" | "neutral";
/** stances: how each cited passage relates to the claim (absent when the verifier didn't say). */
export interface Claim { text: string; verdict: Verdict; reason: string; citations: number[]; stances?: { citation: number; stance: Stance }[];
  /** Research reports: how many different original sources support the claim. */
  independent_sources?: number }
/** Sources that disagree; each side points at a numbered citation. */
export interface Contradiction { topic: string; sides: { citation: number; position: string }[] }
export type FactVerdict = "supported" | "contradicted" | "mixed" | "insufficient";
export interface FactEvidence { citation: number; relation: "supports" | "contradicts" | "neutral"; rationale: string }
export interface ChatResult {
  /** Saved assistant message (quick/document chat), for feedback. */
  message_id?: string;
  answer: string; citations: Citation[]; model: string; provider: "cloud" | "local" | ""; fallback: boolean; fallback_reason: string;
  /** answered | uncited (no valid citation, so not grounded) | insufficient_evidence | general | completed | partial */
  status: string; claims: Claim[]; limitations: string[];
  contradictions?: Contradiction[];
  /** Quick/document answers to a follow-up: the standalone question that was actually searched. */
  standalone?: string | null;
  /** Research runs: what the run used, and why it stopped early if the budget ran out. */
  budget?: RunBudget & { seconds: number; model_calls: number; search_calls: number };
  budget_exhausted?: string | null;
  /** Comparative runs: items x dimensions; every cell cites passages and passed claim verification. */
  comparison?: { items: string[]; dimensions: string[]; cells: { item: string; dimension: string; text: string; verdict: Verdict; citations: number[] }[] } | null;
  /** Fact-check runs only. */
  verdict?: FactVerdict; evidence?: FactEvidence[];
}
export type ChatEvent =
  | { event: "query.rewritten"; data: { question: string } }
  | { event: "retrieval.completed"; data: { passages: Citation[] } }
  | { event: "model.selected"; data: { provider: string; model: string; fallback: boolean; fallback_reason: string } }
  | { event: "report.delta"; data: { text: string } }
  | { event: "research.progress"; data: { type: string; step?: string; message?: string; subquestions?: string[]; count?: number; supported?: number; total?: number } }
  | { event: "job.completed"; data: ChatResult }
  | { event: "job.failed"; data: { error: string } };

export async function chat(
  body: { project_id: string; message: string; mode: "quick" | "document" | "deep"; document_ids?: string[] },
  onEvent: (e: ChatEvent) => void, signal?: AbortSignal,
) {
  const r = await fetch(`${BASE}/chat`, { method: "POST", credentials: "same-origin", signal,
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok || !r.body) {
    const b = await r.json().catch(() => ({}));
    throw new ApiError(r.status, typeof b.detail === "string" ? b.detail : "Could not start the answer");
  }
  const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += value;
    let i: number;
    while ((i = buf.indexOf("\n\n")) >= 0) {
      const e = parseSse(buf.slice(0, i));
      buf = buf.slice(i + 2);
      if (e) onEvent(e);
    }
  }
}

export function parseSse(block: string): ChatEvent | null {
  let event = "", data = "";
  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) event = line.slice(7);
    else if (line.startsWith("data: ")) data += line.slice(6);
  }
  return event && data ? ({ event, data: JSON.parse(data) } as ChatEvent) : null;
}

// ---------- deep research runs (plan approval, cancel, resume; saved on the server) ----------
/** Workflow §8 states. partial: finished with unresolved evidence or a used-up budget; its report is still readable. */
export type RunStatus = "planning" | "awaiting_approval" | "queued" | "running" | "retry_wait" | "verifying" | "completed" | "partial" | "failed" | "cancelled";
export const RUN_FINISHED: RunStatus[] = ["completed", "partial"];
export const ACADEMIC_PROVIDERS = ["openalex", "crossref", "arxiv", "semantic_scholar", "pubmed"] as const;
export type Provider = (typeof ACADEMIC_PROVIDERS)[number] | "web";
export interface SourceFilters {
  year_from?: number; year_to?: number; include_preprints?: boolean; peer_reviewed_only?: boolean; domains?: string[]; exclude_domains?: string[];
}
/** "https://www.nature.com/x, arxiv.org" -> ["nature.com", "arxiv.org"]; null if an entry isn't a domain. */
export function parseDomains(text: string): string[] | null {
  const out = text.split(/[\s,]+/).filter(Boolean).map((x) => x.toLowerCase().replace(/^https?:\/\//, "").replace(/^www\./, "").split("/")[0]);
  return out.every((d) => /^[a-z0-9.-]+\.[a-z]{2,}$/.test(d)) ? out : null;
}

export type RunMode = "deep" | "academic" | "comparative" | "technical" | "fact_check";
/** Automatic mode choice (workflow §4): what the router picked, why, and what it assumed. */
export interface RouteResult {
  mode: "quick" | "document" | RunMode | "data"; reason: string; objective: string; entities: string[]; timeframe: string;
  assumptions: string[]; by: "model" | "rules";
}
export const routeQuestion = (project_id: string, question: string) =>
  req<RouteResult>("/route", { method: "POST", body: JSON.stringify({ project_id, question }) });
/** Per-run limits; the server caps them (60-3600 s, 5-200 model calls, 0-60 searches). */
export interface RunBudget { max_seconds: number; max_model_calls: number; max_search_calls: number }
export interface RunOptions { mode?: RunMode; providers?: Provider[]; filters?: SourceFilters; routing?: RouteResult | null; budget?: RunBudget }
export interface ResearchRun {
  id: string; project_id: string; question: string; document_ids: string[] | null; options: RunOptions | null; status: RunStatus;
  plan: string[] | null; result: ChatResult | null; error: string; created_at: string; event_count: number;
}
/** One real agent step: status (step + message), plan, sources (papers/web found), search (query), evidence (count), verification. */
export interface ProgressEvent {
  type: string; step?: string; message?: string; subquestions?: string[]; query?: string; count?: number; supported?: number; total?: number;
  added?: number; titles?: string[]; counts?: Record<string, number>; errors?: Record<string, string>;
}
export const RUN_ACTIVE: RunStatus[] = ["planning", "queued", "running", "retry_wait", "verifying"];

export const startResearch = (project_id: string, question: string, document_ids?: string[], options: RunOptions = {}) =>
  req<ResearchRun>("/research", { method: "POST", body: JSON.stringify({ project_id, question, document_ids, ...options }) });
export const getRun = (id: string) => req<ResearchRun>(`/research/${id}`);
export const getRuns = async (projectId: string) => (await req<{ items: ResearchRun[] }>(`/projects/${projectId}/research`)).items;
export const approvePlan = (id: string, subquestions: string[]) =>
  req<ResearchRun>(`/research/${id}/approve`, { method: "POST", body: JSON.stringify({ subquestions }) });
export const editClaim = (id: string, i: number, text: string) =>
  req<ResearchRun>(`/research/${id}/claims/${i}`, { method: "PATCH", body: JSON.stringify({ text }) });
export const reverifyRun = (id: string) => req<ResearchRun>(`/research/${id}/reverify`, { method: "POST" });
export interface ReportVersion { version: number; saved_at: string; status: string; answer: string }
export const getVersions = (id: string) => req<{ items: ReportVersion[]; current: number }>(`/research/${id}/versions`);
export const restoreVersion = (id: string, v: number) => req<ResearchRun>(`/research/${id}/versions/${v}/restore`, { method: "POST" });
export const cancelRun = (id: string) => req<ResearchRun>(`/research/${id}/cancel`, { method: "POST" });

/** Replays the run's saved events, then follows it live. EventSource resumes with Last-Event-ID if the line drops. */
export function watchRun(id: string, onProgress: (e: ProgressEvent) => void, onStatus: (r: ResearchRun) => void) {
  const es = new EventSource(`${BASE}/research/${id}/events`);
  es.addEventListener("research.progress", (m) => onProgress(JSON.parse(m.data)));
  es.addEventListener("run.status", (m) => {
    const r: ResearchRun = JSON.parse(m.data);
    onStatus(r);
    if (!RUN_ACTIVE.includes(r.status)) es.close(); // otherwise EventSource reconnects forever
  });
  return () => es.close();
}

export type ExportFormat = "md" | "html" | "pdf" | "docx" | "pptx" | "csv" | "xlsx" | "bib" | "ris";
export type RefStyle = "apa" | "ieee" | "mla" | "harvard" | "chicago";
export const REF_STYLES: [RefStyle, string][] = [["apa", "APA 7"], ["ieee", "IEEE"], ["mla", "MLA 9"], ["harvard", "Harvard"], ["chicago", "Chicago (author-date)"]];
/** Server-built report of a completed run (same origin, so the session cookie goes along). */
export const exportUrl = (runId: string, format: ExportFormat, style: RefStyle = "apa") =>
  `${BASE}/research/${runId}/export?format=${format}&style=${style}`;

// ---------- reference library ----------
export interface Reference {
  document_id: string; title: string; kind: string; source: DocSource | null; reference: string;
  missing: string[]; cited_in: number; duplicate_of: string | null; duplicate_reason: string | null; integrity: Integrity | null;
}
/** Crossref notices recorded against a source's DOI (publisher or Retraction Watch). */
export interface Integrity {
  status?: "running"; checked_at?: string; error?: string;
  updates?: { kind: "retraction" | "correction" | "concern" | "other"; label: string; source: string; notice_doi: string | null; date: string | null }[];
}
export const checkRetractions = (projectId: string) => req<{ started: number }>(`/projects/${projectId}/integrity`, { method: "POST" });
export const getReferences = async (projectId: string, style: RefStyle) =>
  (await req<{ items: Reference[] }>(`/projects/${projectId}/references?style=${style}`)).items;
export const referencesExportUrl = (projectId: string, format: "bib" | "ris") => `${BASE}/projects/${projectId}/references/export?format=${format}`;

// ---------- literature review: paper comparison table ----------
export type TableField = "method" | "dataset" | "sample_size" | "results" | "limitations";
export interface TableCell { value: string; evidence: { doc_id: string; page: number; text: string; char_start: number | null; char_end: number | null } }
export interface TableRow {
  doc: RealDoc;
  extraction: { status: "running" | "done" | "failed"; fields?: Record<TableField, TableCell | null>; error?: string } | null;
}
export const getEvidenceTable = async (projectId: string): Promise<TableRow[]> =>
  (await req<{ items: (ApiDoc & { extraction: TableRow["extraction"] })[] }>(`/projects/${projectId}/evidence-table`)).items
    .map((d) => ({ doc: toDoc(d), extraction: d.extraction }));
export const extractTable = (projectId: string, redo = false) =>
  req<{ started: number }>(`/projects/${projectId}/evidence-table`, { method: "POST", body: JSON.stringify({ redo }) });

// ---------- literature review: screening, themes and gaps ----------
export interface Passage { evidence_id: string; doc_id: string; title: string; page: number; text: string; char_start?: number | null; char_end?: number | null }
export type Decision = "include" | "exclude" | "unsure";
export interface Screening {
  decision: Decision | null; criterion?: string; reason?: string; by?: "model" | "user"; status?: "running" | "failed";
  error?: string; evidence?: Passage | null; model?: Screening | null;
}
export interface Criteria { inclusion: string[]; exclusion: string[] }
export interface Prisma {
  identified: number; identified_by: { databases: number; web: number; uploads: number }; not_retrieved: number; duplicates: number;
  screened: number; excluded: number; excluded_by: Record<string, number>; included: number; unsure: number; not_screened: number;
}
export interface ScreenItem { doc: RealDoc; screening: Screening | null; duplicate_of: string | null; duplicate_reason: string | null }
export const getScreening = async (projectId: string) => {
  const r = await req<{ criteria: Criteria | null; prisma: Prisma; items: (ApiDoc & Omit<ScreenItem, "doc">)[] }>(`/projects/${projectId}/screening`);
  return { criteria: r.criteria, prisma: r.prisma, items: r.items.map((d) => ({ doc: toDoc(d), screening: d.screening, duplicate_of: d.duplicate_of, duplicate_reason: d.duplicate_reason })) };
};
export const setCriteria = (projectId: string, c: Criteria) => req<Criteria>(`/projects/${projectId}/criteria`, { method: "PUT", body: JSON.stringify(c) });
export const startScreening = (projectId: string, redo = false) =>
  req<{ started: number }>(`/projects/${projectId}/screening`, { method: "POST", body: JSON.stringify({ redo }) });
export const decideScreening = (docId: string, decision: Decision | null, reason = "") =>
  req<{ screening: Screening | null }>(`/documents/${docId}/screening`, { method: "PATCH", body: JSON.stringify({ decision, reason }) });
export interface Review {
  status: "running" | "done" | "failed"; error?: string; sources?: number; built_at?: string;
  themes?: { name: string; summary: string; evidence_ids: string[] }[];
  gaps?: { gap: string; why: string; themes: number[] }[];
  evidence?: Passage[];
}
export const getReview = async (projectId: string) => (await req<{ review: Review | null }>(`/projects/${projectId}/review`)).review;
export const startReview = (projectId: string) => req<{ review: Review }>(`/projects/${projectId}/review`, { method: "POST", body: JSON.stringify({}) });

// ---------- knowledge graph (entities and relations extracted from the project's documents) ----------
export interface GraphStatus { status: "running" | "done" | "failed"; done?: number; total?: number; error?: string; built_at?: string }
export interface GraphEntity { id: string; name: string; type: string; mentions: number; degree: number }
export interface GraphRelation {
  id: string; source: string; target: string; label: string; document_id: string; filename: string; page: number;
  passage: string; char_start: number | null; char_end: number | null; verified: false;
}
export interface KnowledgeGraph { status: GraphStatus | null; entities: GraphEntity[]; relations: GraphRelation[] }
export const getGraph = (projectId: string) => req<KnowledgeGraph>(`/projects/${projectId}/graph`);
export const buildGraph = (projectId: string, document_ids?: string[]) =>
  req<{ status: GraphStatus }>(`/projects/${projectId}/graph`, { method: "POST", body: JSON.stringify({ document_ids }) });

// ---------- data analysis (every number is computed by pandas/SciPy on the server) ----------
type Cell = string | number | boolean | null;
export interface DatasetColumn { name: string; dtype: string; kind: "numeric" | "categorical" | "datetime" | "text"; missing: number; unique: number; sample: Cell[] }
export interface Dataset {
  id: string; project_id: string; filename: string; kind: string; size: number; created_at: string;
  profile: { rows: number; columns: DatasetColumn[]; duplicate_rows: number; check: { column: string; issue: string }[]; preview?: Record<string, Cell>[] };
}
export interface NumStat { column: string; count: number; missing: number; mean: number | null; std: number | null; min: number | null; q1: number | null; median: number | null; q3: number | null; max: number | null }
export interface DatasetAnalysis {
  describe: { numeric: NumStat[]; categorical: { column: string; top: { value: Cell; count: number }[] }[]; code: string };
  correlations: { columns: string[]; pairs: { a: string; b: string; r: number | null; p: number | null; n: number }[]; note: string; code: string };
  outliers: { columns: { column: string; low: number | null; high: number | null; count: number; rows: number[] }[]; code: string };
}
export interface Trend { date: string; value: string; period: string; points: { t: string; mean: number | null }[]; slope_per_year: number | null; r2: number | null; p: number | null; n: number; code: string }
export interface TestResult {
  kind: "ttest" | "chi2"; column: string; group: string; p: number | null; warnings: string[]; code: string;
  t?: number | null; groups?: { group: Cell; n: number; mean: number | null; std: number | null }[];
  chi2?: number | null; dof?: number; table?: { rows: Cell[]; cols: Cell[]; counts: number[][] };
}
export interface DatasetSummary { summary: string | null; rejected: boolean; unknown_numbers?: string[]; message?: string; model?: string }
export const getDatasets = async (projectId: string) => (await req<{ items: Dataset[] }>(`/projects/${projectId}/datasets`)).items;
export const getDataset = (id: string) => req<Dataset>(`/datasets/${id}`);
export const uploadDataset = (projectId: string, file: File) => {
  const form = new FormData();
  form.append("file", file);
  return req<Dataset>(`/projects/${projectId}/datasets`, { method: "POST", body: form });
};
export interface SqlResult { query: string; columns: string[]; rows: Cell[][]; truncated: boolean; error: string | null; tables: Record<string, string>; model: string | null }
/** Read-only SQL over the project's datasets; with `question` instead of `query` the model writes the query. */
export const runSql = (projectId: string, body: { query?: string; question?: string }) =>
  req<SqlResult>(`/projects/${projectId}/sql`, { method: "POST", body: JSON.stringify(body) });
export const deleteDataset = (id: string) => req<void>(`/datasets/${id}`, { method: "DELETE" });
export const analyseDataset = (id: string) => req<DatasetAnalysis>(`/datasets/${id}/analysis`);
export const datasetTrend = (id: string, date: string, value: string) =>
  req<Trend>(`/datasets/${id}/trend?${new URLSearchParams({ date, value })}`);
export const datasetTest = (id: string, kind: "ttest" | "chi2", column: string, group: string) =>
  req<TestResult>(`/datasets/${id}/test?${new URLSearchParams({ kind, column, group })}`);
export const summariseDataset = (id: string) => req<DatasetSummary>(`/datasets/${id}/summary`, { method: "POST" });

// ---------- usage ----------
export interface UsageInfo {
  today: { provider: string; kind: string; requests: number; approx_tokens: number }[];
  gemini: { configured: boolean; model: string; requests_today: number; daily_limit: number };
  local: { model: string; embed_model: string };
}
export const getUsage = () => req<UsageInfo>("/usage");

// ---------- conversation memory (workflow §11): the turns used to understand follow-ups ----------
export interface MemoryTurn { id: string; role: "user" | "assistant"; content: string; created_at: string }
export const getMemory = (projectId: string) => req<{ items: MemoryTurn[]; limit: number }>(`/projects/${projectId}/memory`);
export const forgetTurn = (projectId: string, messageId: string) => req<void>(`/projects/${projectId}/memory/${messageId}`, { method: "DELETE" });
export const clearMemory = (projectId: string) => req<void>(`/projects/${projectId}/memory`, { method: "DELETE" });

// ---------- notes, bookmarks, feedback, remembered facts ----------
export type NoteTarget =
  | { type: "passage"; document_id: string; page: number; char_start?: number | null; char_end?: number | null; text?: string; filename?: string }
  | { type: "document"; document_id: string; filename?: string }
  | { type: "run"; run_id: string; question?: string };
export interface Note { id: string; project_id: string; kind: "note" | "bookmark"; text: string; target: NoteTarget | null; created_at: string; updated_at: string }
export const getNotes = async (projectId: string) => (await req<{ items: Note[] }>(`/projects/${projectId}/notes`)).items;
export const addNote = (projectId: string, n: { kind?: "note" | "bookmark"; text?: string; target?: NoteTarget }) =>
  req<Note>(`/projects/${projectId}/notes`, { method: "POST", body: JSON.stringify(n) });
export const editNote = (id: string, text: string) => req<Note>(`/notes/${id}`, { method: "PATCH", body: JSON.stringify({ text }) });
export const deleteNote = (id: string) => req<void>(`/notes/${id}`, { method: "DELETE" });
export type FeedbackReason = "wrong citation" | "missing source" | "not relevant" | "incorrect" | "too long" | "other";
export const sendFeedback = (f: { target_type: "message" | "run"; target_id: string; rating: 1 | -1; reasons?: FeedbackReason[]; comment?: string }) =>
  req<{ saved: boolean }>("/feedback", { method: "POST", body: JSON.stringify(f) });
export interface Fact { id: string; text: string; created_at: string }
export const getFacts = (projectId: string) => req<{ items: Fact[]; limit: number }>(`/projects/${projectId}/facts`);
export const addFact = (projectId: string, text: string) => req<Fact>(`/projects/${projectId}/facts`, { method: "POST", body: JSON.stringify({ text }) });
export const editFact = (id: string, text: string) => req<Fact>(`/facts/${id}`, { method: "PATCH", body: JSON.stringify({ text }) });
export const deleteFact = (id: string) => req<void>(`/facts/${id}`, { method: "DELETE" });

/** Offline evaluation runs saved in ai_engine/evaluation/results (workflow §17). */
export interface EvalRun {
  file: string; kind: "retrieval" | "answers" | "scifact"; date?: string; k: number; questions?: number; claims?: number; abstracts?: number;
  no_answer_questions?: number; gold_labels?: Record<string, number>; dataset?: string;
  embed_model?: string; rerank_model?: string; device?: string; prompt_version?: string;
  results: Record<string, Record<string, number | Record<string, number>>>;
}
export const getEvaluation = () => req<{ items: EvalRun[]; prompt_version: string }>("/evaluation");
