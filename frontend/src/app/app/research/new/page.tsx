"use client";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { Suspense, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, Link2, Paperclip, Plus, X } from "lucide-react";
import { Badge, Button, Card, Field, PageHeader, cx, inputCls } from "@/components/ui";
import { ACADEMIC_PROVIDERS, getDocuments, parseDomains, getProjects, routeQuestion, startResearch, uploadDocument, addDocumentUrl, type Provider, type RouteResult, type RunBudget, type RunMode, type SourceFilters } from "@/lib/api";
import { runSession } from "@/components/ResearchRun";
import { pickResult, type ModeId } from "@/lib/mock-data";
import { MODES, modeById } from "@/lib/modes";
import { STYLES } from "@/lib/citations";
import { useApp, type ResearchFilters } from "@/lib/store";

// Source code files are accepted for technical research (same list as ai_engine CODE_EXT).
const ACCEPT = ".pdf,.docx,.pptx,.txt,.md,.py,.js,.jsx,.ts,.tsx,.java,.go,.rs,.c,.h,.cpp,.hpp,.cs,.rb,.php,.kt,.swift,.scala,.sql,.sh,.json,.yaml,.yml,.toml,.ipynb";
const ROUTED: Record<RouteResult["mode"], ModeId> = { quick: "quick", document: "document", deep: "deep", academic: "academic",
  comparative: "comparative", technical: "technical", fact_check: "factcheck", data: "data" };
const MAX_MB = 25; // same limit the backend enforces
const QUICK_PLAN = ["Understand the question", "Retrieve evidence from selected sources", "Draft answer with citations", "Validate every citation"];

// Per-run budgets (workflow §2 "Select mode and budget"). The run stops as a partial report when one runs out.
const BUDGETS: Record<string, { label: string; budget: RunBudget }> = {
  small: { label: "Small: up to 10 min, 30 model calls, 8 searches", budget: { max_seconds: 600, max_model_calls: 30, max_search_calls: 8 } },
  standard: { label: "Standard: up to 30 min, 60 model calls, 24 searches", budget: { max_seconds: 1800, max_model_calls: 60, max_search_calls: 24 } },
  large: { label: "Large: up to 60 min, 150 model calls, 48 searches", budget: { max_seconds: 3600, max_model_calls: 150, max_search_calls: 48 } },
};

const DEFAULT_FILTERS: ResearchFilters = {
  dateFrom: "", dateTo: "", region: "", preferred: "", excluded: "", level: "Intermediate",
  language: "English", length: "Medium", citationStyle: "APA", sourceScope: "Web + my documents",
};

function Composer() {
  const params = useSearchParams();
  const router = useRouter();
  const addSession = useApp((s) => s.addSession);
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const docs = useQuery({ queryKey: ["documents"], queryFn: () => getDocuments() });

  const [question, setQuestion] = useState(params.get("q") ?? "");
  const [mode, setMode] = useState<ModeId>((params.get("mode") as ModeId) ?? "auto");
  const [routed, setRouted] = useState<RouteResult | null>(null); // the automatic choice, shown before anything runs
  const [chosen, setProjectId] = useState(params.get("project") ?? "");
  const projectId = chosen || projects.data?.[0]?.id || "";
  const [selected, setSelected] = useState<string[]>([]);
  const [files, setFiles] = useState<{ name: string; size: number; error?: string; file: File }[]>([]);
  const [urls, setUrls] = useState<string[]>([]);
  const [urlDraft, setUrlDraft] = useState("");
  const [urlError, setUrlError] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [error, setError] = useState("");
  // Source discovery for deep/academic runs: papers are on by default, the web is opt-in (unofficial search).
  const [papers, setPapers] = useState(true);
  const [web, setWeb] = useState(false);
  const [peerReviewed, setPeerReviewed] = useState(false);
  const [preprints, setPreprints] = useState(true);
  const [budget, setBudget] = useState("standard");
  const agentMode = ["deep", "academic", "comparative", "technical", "factcheck"].includes(mode);

  const f = (k: keyof ResearchFilters) => ({ value: filters[k], onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setFilters({ ...filters, [k]: e.target.value }) });

  const addFiles = (list: FileList | null) => {
    if (!list) return;
    const exts = ACCEPT.split(",");
    setFiles((cur) => [...cur, ...Array.from(list).map((file) => {
      const ext = "." + file.name.split(".").pop()?.toLowerCase();
      if (!exts.includes(ext)) return { name: file.name, size: file.size, file, error: "Unsupported file type" };
      if (file.size > MAX_MB * 1024 * 1024) return { name: file.name, size: file.size, file, error: `Larger than ${MAX_MB} MB` };
      return { name: file.name, size: file.size, file };
    })]);
  };

  const addUrl = () => {
    try {
      const u = new URL(urlDraft.trim());
      if (!["http:", "https:"].includes(u.protocol)) throw new Error();
      setUrls((x) => [...x, u.toString()]); setUrlDraft(""); setUrlError("");
    } catch { setUrlError("Enter a full http(s) address"); }
  };

  const [submitting, setSubmitting] = useState(false);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return; // prevent duplicate submission
    if (question.trim().length < 8) return setError("Describe your question in a few more words (at least 8 characters).");
    if (!projectId) return setError("Create a project first: answers and documents are saved inside a project.");
    const domains = parseDomains(filters.preferred), excluded = parseDomains(filters.excluded);
    if (agentMode && (!domains || !excluded)) { setShowFilters(true); return setError("Domains must look like nature.com or arxiv.org, separated by commas."); }
    setSubmitting(true);
    if (mode === "auto") { // route first, show the choice and its reason; the next click runs it (or the user picks another)
      try {
        const r = await routeQuestion(projectId, question.trim());
        setRouted(r); setMode(ROUTED[r.mode]);
      } catch (err) { setError((err as Error).message); }
      return setSubmitting(false);
    }
    if (mode === "data") { setSubmitting(false); return router.push("/app/data"); }
    const m = modeById(mode);
    // Upload new files into the project first; the run page waits for them to finish processing.
    const uploaded: string[] = [];
    for (const x of files.filter((f) => !f.error)) {
      try { uploaded.push((await uploadDocument(projectId, x.file)).doc.id); }
      catch (err) { setSubmitting(false); return setError(`${x.name}: ${(err as Error).message}`); }
    }
    for (const u of urls) {
      try { uploaded.push((await addDocumentUrl(projectId, u)).doc.id); }
      catch (err) { setSubmitting(false); return setError(`${u}: ${(err as Error).message}`); }
    }
    if (agentMode) { // real agent: the server proposes the plan, saves the run, and waits for approval
      const providers: Provider[] = [...(papers || mode === "academic" ? ACADEMIC_PROVIDERS : []), ...(web && mode !== "academic" ? ["web" as const] : [])];
      const year = (d: string) => (d ? Number(d.slice(0, 4)) : undefined);
      const sourceFilters: SourceFilters = { year_from: year(filters.dateFrom), year_to: year(filters.dateTo), include_preprints: preprints,
        peer_reviewed_only: peerReviewed, domains: domains ?? [], exclude_domains: excluded ?? [] };
      try {
        const run = await startResearch(projectId, question.trim(), [...selected, ...uploaded].length ? [...selected, ...uploaded] : undefined,
          { mode: mode === "factcheck" ? "fact_check" : mode as RunMode, providers, filters: sourceFilters, routing: routed, budget: BUDGETS[budget].budget });
        addSession(runSession(run));
        return router.push(`/app/projects/${projectId}/research/${run.id}`);
      } catch (err) { setSubmitting(false); return setError((err as Error).message); }
    }
    const id = `s-${Date.now().toString(36)}`;
    addSession({
      id, question: question.trim(), mode, projectId, createdAt: new Date().toISOString(),
      status: m.needsPlan ? "planning" : "running",
      plan: m.needsPlan ? pickResult(question).plan : QUICK_PLAN,
      filters, attachments: [...selected, ...uploaded], urls,
    });
    router.push(`/app/projects/${projectId}/research/${id}`);
  };

  const chipLabels: Partial<Record<keyof ResearchFilters, string>> = { dateFrom: "From", dateTo: "To", region: "Region", preferred: "Only", excluded: "Exclude", level: "Level", language: "Language", length: "Length", citationStyle: "Style" };
  const activeChips = (Object.keys(chipLabels) as (keyof ResearchFilters)[])
    .filter((k) => filters[k] !== DEFAULT_FILTERS[k])
    .map((k) => [k, `${chipLabels[k]}: ${filters[k]}`] as const);

  const projectDocs = docs.data?.filter((d) => d.projectId === projectId && d.status === "ready") ?? [];

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader title="New research" sub="Describe what you want to find out. Choose how deep to go, add sources, and refine filters if you need to." />
      <form onSubmit={submit} className="flex flex-col gap-6" noValidate>
        <Card>
          <Field label={mode === "factcheck" ? "Claim to check" : "Research question or objective"} hint={error || "Enter starts research, Shift+Enter adds a new line. Example: Compare RAG and fine-tuning for healthcare AI using recent papers."}>
            <textarea value={question} onChange={(e) => { setQuestion(e.target.value); setError(""); }} rows={3} aria-invalid={!!error}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.currentTarget.form?.requestSubmit(); } }}
              className={cx(inputCls, "resize-y text-base", error && "border-danger")} />
          </Field>
        </Card>

        <fieldset>
          <legend className="mb-3 font-semibold">Research mode</legend>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {MODES.map((m) => (
              <label key={m.id} className={cx("cursor-pointer rounded-xl border bg-surface p-4 transition has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-accent",
                mode === m.id ? "border-primary ring-1 ring-primary" : "border-line hover:border-primary/40")}>
                <input type="radio" name="mode" value={m.id} checked={mode === m.id} onChange={() => setMode(m.id)} className="sr-only" />
                <span className="block font-medium">{m.label}</span>
                <span className="mt-1 block text-xs text-muted">{m.blurb}</span>
                <span className="mt-2 flex flex-wrap gap-1">
                  {m.needsPlan && <Badge>Plan review</Badge>}
                  <Badge>{m.backendPhase === "Live" ? "Live" : `Backend: ${m.backendPhase}`}</Badge>
                </span>
              </label>
            ))}
          </div>
        </fieldset>

        <Card className="grid gap-5">
          <Field label="Project">
            <select className={inputCls} value={projectId} onChange={(e) => setProjectId(e.target.value)}>
              {projects.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </Field>

          <fieldset>
            <legend className="mb-2 text-sm font-medium">Use documents already in this project</legend>
            {projectDocs.length === 0 ? <p className="text-sm text-muted">No indexed documents in this project yet.</p> : (
              <ul className="flex flex-col gap-1">
                {projectDocs.map((d) => (
                  <li key={d.id}><label className="flex min-h-10 items-center gap-3 rounded-lg px-2 text-sm hover:bg-surface-2">
                    <input type="checkbox" className="size-4 accent-[var(--primary)]" checked={selected.includes(d.id)}
                      onChange={(e) => setSelected((s) => e.target.checked ? [...s, d.id] : s.filter((x) => x !== d.id))} />
                    {d.title}</label></li>
                ))}
              </ul>
            )}
          </fieldset>

          {agentMode && (
            <fieldset>
              <legend className="mb-2 text-sm font-medium">Also search</legend>
              <div className="flex flex-col gap-1 text-sm">
                <label className="flex min-h-10 items-center gap-3 rounded-lg px-2 hover:bg-surface-2">
                  <input type="checkbox" className="size-4 accent-[var(--primary)]" checked={papers || mode === "academic"} disabled={mode === "academic"} onChange={(e) => setPapers(e.target.checked)} />
                  Papers: OpenAlex, arXiv, Crossref, Semantic Scholar, PubMed <span className="text-muted">(open-access full text when available, otherwise abstracts)</span></label>
                {mode !== "academic" && (
                  <label className="flex min-h-10 items-center gap-3 rounded-lg px-2 hover:bg-surface-2">
                    <input type="checkbox" className="size-4 accent-[var(--primary)]" checked={web} onChange={(e) => setWeb(e.target.checked)} />
                    The web <span className="text-muted">(DuckDuckGo result summaries)</span></label>
                )}
                <label className="flex min-h-10 items-center gap-3 rounded-lg px-2 hover:bg-surface-2">
                  <input type="checkbox" className="size-4 accent-[var(--primary)]" checked={peerReviewed} onChange={(e) => setPeerReviewed(e.target.checked)} />
                  Peer-reviewed papers only <span className="text-muted">(where the source says so)</span></label>
                <label className="flex min-h-10 items-center gap-3 rounded-lg px-2 hover:bg-surface-2">
                  <input type="checkbox" className="size-4 accent-[var(--primary)]" checked={preprints && !peerReviewed} disabled={peerReviewed} onChange={(e) => setPreprints(e.target.checked)} />
                  Include preprints</label>
              </div>
              <label className="mt-3 flex flex-col gap-1 text-sm"><span className="font-medium">Run budget</span>
                <select className={inputCls} value={budget} onChange={(e) => setBudget(e.target.value)}>
                  {Object.entries(BUDGETS).map(([k, b]) => <option key={k} value={k}>{b.label}</option>)}
                </select>
                <span className="text-xs text-muted">If a limit is reached the run stops and reports what it found so far, marked as partial.</span></label>
              <p className="mt-1 text-xs text-muted">Found sources are added to this project with their DOI or link, and cited like your files. Date and domain filters are under Filters below.</p>
            </fieldset>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <p className="mb-2 text-sm font-medium">Upload files</p>
              <label className="flex min-h-24 cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-line px-3 text-center text-sm text-muted hover:border-primary/50 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-accent">
                <Paperclip className="size-5" /> Choose files or drop them here
                <span className="text-xs">PDF, DOCX, PPTX, TXT, source code · up to {MAX_MB} MB · added to the project</span>
                <input type="file" multiple accept={ACCEPT} className="sr-only" onChange={(e) => addFiles(e.target.files)} />
              </label>
              <ul className="mt-2 flex flex-col gap-1 text-sm">
                {files.map((x, i) => (
                  <li key={i} className="flex items-center justify-between gap-2 rounded-lg bg-surface-2 px-3 py-1.5">
                    <span className="truncate">{x.name} <span className="text-muted">· {(x.size / 1024).toFixed(0)} KB</span>
                      {x.error ? <span className="ml-1 text-danger">· {x.error}</span> : <span className="ml-1 text-muted">· uploads when you start</span>}</span>
                    <button type="button" onClick={() => setFiles((fs) => fs.filter((_, j) => j !== i))} aria-label={`Remove ${x.name}`}><X className="size-4" /></button>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <p className="mb-2 text-sm font-medium">Add URLs <span className="font-normal text-muted">(web pages or PDFs, added to the project)</span></p>
              <div className="flex gap-2">
                <label className="sr-only" htmlFor="url-in">URL</label>
                <input id="url-in" className={cx(inputCls, "flex-1")} placeholder="https://…" value={urlDraft} onChange={(e) => setUrlDraft(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addUrl(); } }} />
                <Button type="button" variant="secondary" onClick={addUrl} aria-label="Add URL"><Plus className="size-4" /></Button>
              </div>
              {urlError && <p className="mt-1 text-xs text-danger">{urlError}</p>}
              <ul className="mt-2 flex flex-col gap-1 text-sm">
                {urls.map((u, i) => (
                  <li key={u} className="flex items-center justify-between gap-2 rounded-lg bg-surface-2 px-3 py-1.5">
                    <span className="flex min-w-0 items-center gap-2"><Link2 className="size-4 shrink-0" /><span className="truncate">{u}</span></span>
                    <button type="button" onClick={() => setUrls((us) => us.filter((_, j) => j !== i))} aria-label={`Remove ${u}`}><X className="size-4" /></button>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </Card>

        <Card>
          <button type="button" onClick={() => setShowFilters((s) => !s)} aria-expanded={showFilters} className="flex w-full items-center justify-between font-semibold">
            Filters and output settings <ChevronDown className={cx("size-5 transition", showFilters && "rotate-180")} />
          </button>
          {activeChips.length > 0 && (
            <ul aria-label="Active filters" className="mt-3 flex flex-wrap gap-2">
              {activeChips.map(([k, label]) => (
                <li key={k}><button type="button" onClick={() => setFilters({ ...filters, [k]: DEFAULT_FILTERS[k] })}
                  className="inline-flex min-h-8 items-center gap-1 rounded-full border border-line bg-surface-2 px-3 text-xs" aria-label={`Remove filter ${label}`}>{label} <X className="size-3" /></button></li>
              ))}
            </ul>
          )}
          {showFilters && (
            <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <Field label="Published from"><input type="date" className={inputCls} {...f("dateFrom")} /></Field>
              <Field label="Published to"><input type="date" className={inputCls} {...f("dateTo")} /></Field>
              <Field label="Geographic region"><input className={inputCls} placeholder="e.g. India, EU" {...f("region")} /></Field>
              <Field label="Only these domains"><input className={inputCls} placeholder="e.g. who.int, nature.com" {...f("preferred")} /></Field>
              <Field label="Excluded domains"><input className={inputCls} placeholder="e.g. example.com" {...f("excluded")} /></Field>
              <Field label="Academic level">
                <select className={inputCls} {...f("level")}>{["Beginner", "Intermediate", "Advanced", "Expert"].map((x) => <option key={x}>{x}</option>)}</select>
              </Field>
              <Field label="Output language">
                <select className={inputCls} {...f("language")}>{["English", "Hindi", "Telugu", "Spanish", "French", "German"].map((x) => <option key={x}>{x}</option>)}</select>
              </Field>
              <Field label="Report length">
                <select className={inputCls} {...f("length")}>{["Short", "Medium", "Long"].map((x) => <option key={x}>{x}</option>)}</select>
              </Field>
              <Field label="Citation style">
                <select className={inputCls} {...f("citationStyle")}>{STYLES.map((x) => <option key={x}>{x}</option>)}</select>
              </Field>
            </div>
          )}
        </Card>

        {routed && (
          <Card role="status" className="border-primary/40">
            <p className="font-medium">Suggested mode: {modeById(ROUTED[routed.mode]).label}{mode !== ROUTED[routed.mode] && <span className="font-normal text-muted"> (you changed it to {modeById(mode).label})</span>}</p>
            {routed.reason && <p className="mt-1 text-sm text-ink-2">{routed.reason}</p>}
            {routed.assumptions.length > 0 && <ul className="mt-2 list-disc pl-5 text-sm text-muted">{routed.assumptions.map((a) => <li key={a}>Assumed: {a}</li>)}</ul>}
            <p className="mt-2 text-xs text-muted">{routed.by === "model" ? "Picked by the light model from your question only." : "Picked by keyword rules because no model answered."} Change the mode above if it's wrong, then start.</p>
            {routed.mode === "data" && <p className="mt-2 text-sm">Data analysis runs on its own screen: <Link href="/app/data" className="text-primary underline">open Data analysis</Link>.</p>}
          </Card>
        )}
        <div className="flex flex-wrap items-center justify-end gap-3">
          <p className="max-w-md text-sm text-muted">{mode === "auto" ? "First the mode is picked and shown to you; nothing runs until you confirm." : modeById(mode).needsPlan ? "You will review the plan before anything runs." : "Runs immediately with a bounded search."} Answers built from your documents use the local model unless the project allows cloud AI.</p>
          <Button type="submit" disabled={submitting} className="min-h-11 px-6">{mode === "auto" ? "Pick mode" : modeById(mode).needsPlan ? "Create plan" : "Start research"}</Button>
        </div>
      </form>
    </div>
  );
}

export default function NewResearch() {
  return <Suspense><Composer /></Suspense>;
}
