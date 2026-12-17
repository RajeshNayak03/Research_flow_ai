"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, CheckCircle2, FileText, Loader2, Plus, RotateCcw, Square, Trash2 } from "lucide-react";
import { Badge, Button, ButtonLink, Card, StateView, Toast, cx, inputCls } from "@/components/ui";
import { ResultView } from "@/components/LiveAnswer";
import { RUN_ACTIVE, RUN_FINISHED, approvePlan, cancelRun, editClaim, getVersions, restoreVersion, reverifyRun, getProject, getRun, startResearch, watchRun, type ProgressEvent, type ResearchRun, type RunMode } from "@/lib/api";
import { useApp, type Session } from "@/lib/store";
import { useToast } from "@/lib/use-toast";

const MAX_STEPS = 8; // same limit the backend enforces
const STATUS_LABEL: Record<ResearchRun["status"], string> = {
  planning: "Planning", awaiting_approval: "Waiting for your approval", queued: "Queued", running: "Running", retry_wait: "Waiting to retry",
  verifying: "Verifying claims", completed: "Completed", partial: "Partial result", failed: "Failed", cancelled: "Cancelled",
};
const WORKING: ResearchRun["status"][] = ["queued", "running", "retry_wait", "verifying"];

/** Local list entry for a server run, so the dashboard and project lists show it. The server stays the source of truth. */
export const runSession = (r: ResearchRun): Session => ({
  id: r.id, question: r.question, mode: "deep", projectId: r.project_id, createdAt: r.created_at, status: "planning",
  plan: [], attachments: r.document_ids ?? [], urls: [],
  filters: { dateFrom: "", dateTo: "", region: "", preferred: "", excluded: "", level: "", language: "", length: "", citationStyle: "", sourceScope: "My documents" },
});

/** Deep research run: plan review -> live agent steps -> verified answer. Everything is read from the server. */
const MODE_LABEL: Record<RunMode, string> = { deep: "Deep research", academic: "Academic research", comparative: "Comparative research",
  technical: "Technical research", fact_check: "Fact check" };

export function ResearchRunView({ runId }: { runId: string }) {
  const router = useRouter();
  const update = useApp((s) => s.updateSession);
  const addSession = useApp((s) => s.addSession);
  const known = useApp((s) => s.sessions.some((x) => x.id === runId));
  const q = useQuery({ queryKey: ["run", runId], queryFn: () => getRun(runId) });
  const [fresh, setRun] = useState<ResearchRun | null>(null);
  const [events, setEvents] = useState<ProgressEvent[]>([]);
  const [busy, setBusy] = useState(false);
  const [toast, show] = useToast();
  const run = fresh ?? q.data;
  const project = useQuery({ queryKey: ["project", run?.project_id], queryFn: () => getProject(run!.project_id), enabled: !!run });
  const status = run?.status;
  // Follow live runs; replay the saved steps of a finished one once.
  const follow = status && RUN_ACTIVE.includes(status) ? "live" : status && RUN_FINISHED.includes(status) ? "done" : "";

  useEffect(() => {
    if (!follow) return;
    setEvents([]);
    return watchRun(runId, (e) => setEvents((x) => [...x, e]), setRun);
  }, [runId, follow]);

  useEffect(() => { // keep the browser's run list in step with the server
    if (!run) return;
    if (!known) addSession(runSession(run));
    const local: Session["status"] = run.status === "awaiting_approval" ? "planning" : WORKING.includes(run.status) ? "running"
      : run.status === "partial" ? "completed" : (run.status as Session["status"]);
    update(run.id, { status: local, result: run.result ?? undefined });
  }, [status, known]);

  if (q.isLoading) return <StateView state="loading" />;
  if (!run) return <StateView state="denied" action={<ButtonLink href="/app/research/new" variant="secondary">Start a new research task</ButtonLink>} />;

  const editable = !!run && ["completed", "partial"].includes(run.status) && (run.result?.claims.length ?? 0) > 0;
  const act = async (p: () => Promise<ResearchRun>) => {
    setBusy(true);
    try { setRun(await p()); } catch (e) { show((e as Error).message); } finally { setBusy(false); }
  };
  const startAgain = async () => {
    setBusy(true);
    try {
      const r = await startResearch(run.project_id, run.question, run.document_ids ?? undefined, run.options ?? {});
      addSession(runSession(r));
      router.replace(`/app/projects/${r.project_id}/research/${r.id}`);
    } catch (e) { show((e as Error).message); setBusy(false); }
  };
  const reviewable = run.plan !== null && ["awaiting_approval", "cancelled", "failed"].includes(run.status);

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-5 px-4 py-6 md:px-8">
      <header>
        <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
          <Badge>{MODE_LABEL[run.options?.mode ?? "deep"]}</Badge><span>{project.data?.name ?? "Project"}</span><span>·</span>
          <time dateTime={run.created_at}>{new Date(run.created_at).toLocaleString()}</time>
          <Badge>{STATUS_LABEL[run.status]}</Badge>
        </div>
        <h1 className="mt-2 text-2xl font-semibold leading-snug">{run.question}</h1>
        {run.options?.routing && (
          <p className="mt-2 text-sm text-muted">
            {run.options.routing.mode === run.options.mode ? "Mode picked automatically" : `Auto suggested ${run.options.routing.mode.replace("_", " ")}; you chose ${MODE_LABEL[run.options.mode ?? "deep"].toLowerCase()}`}
            {run.options.routing.reason && `: ${run.options.routing.reason}`}
            {run.options.routing.assumptions.length > 0 && ` Assumed: ${run.options.routing.assumptions.join("; ")}.`}
          </p>
        )}
      </header>

      {run.status === "planning" && (
        <Card className="flex items-center justify-between gap-3">
          <span className="flex items-center gap-2 text-sm" aria-live="polite"><Loader2 className="size-4 animate-spin text-primary" /> Proposing sub-questions</span>
          <Button variant="secondary" disabled={busy} onClick={() => act(() => cancelRun(run.id))}><Square className="size-4" /> Cancel</Button>
        </Card>
      )}

      {reviewable && (
        <PlanEditor key={`${run.status}-${run.plan!.join("|")}`} run={run} busy={busy}
          onApprove={(subs) => act(() => approvePlan(run.id, subs))} onCancel={() => act(() => cancelRun(run.id))} />
      )}

      {run.status === "failed" && run.plan === null && (
        <StateView state="error" action={<><p className="text-sm text-danger">{run.error}</p>
          <Button variant="secondary" disabled={busy} onClick={startAgain}><RotateCcw className="size-4" /> Start again</Button></>} />
      )}

      {(WORKING.includes(run.status) || (RUN_FINISHED.includes(run.status) && events.length > 0)) && (
        <Steps events={events} running={WORKING.includes(run.status)} busy={busy} onCancel={() => act(() => cancelRun(run.id))} />
      )}
      {run.status === "retry_wait" && <p role="status" className="text-sm text-warn">A model or connection failed for a moment. The run waits, then continues from its last finished step.</p>}
      {run.result?.budget && (
        <p className="text-xs text-muted">Used {run.result.budget.model_calls} of {run.result.budget.max_model_calls} model calls, {run.result.budget.search_calls} of {run.result.budget.max_search_calls} paper/web searches, {Math.round(run.result.budget.seconds / 60)} of {Math.round(run.result.budget.max_seconds / 60)} minutes.
          {run.result.budget_exhausted && <span className="text-warn"> Stopped early: {run.result.budget_exhausted}.</span>}</p>
      )}

      {run.result && <ResultView r={run.result} body={run.result.answer} meta={run.result} question={run.question} projectId={run.project_id}
        feedback={{ target_type: "run", target_id: run.id }}
        edit={editable ? { busy, save: (i, text) => act(() => editClaim(run.id, i, text)) } : undefined} />}
      {editable && <ReportVersions run={run} busy={busy} act={act} />}
      {RUN_FINISHED.includes(run.status) && (
        <div className="flex justify-end">
          <ButtonLink href={`/app/projects/${run.project_id}/reports/${run.id}`}><FileText className="size-4" /> Report and export</ButtonLink>
        </div>
      )}

      <p className="text-sm text-muted"><Link href={`/app/projects/${run.project_id}`} className="underline">Back to project</Link></p>
      <Toast message={toast} />
    </div>
  );
}

/* Report editing (workflow §15): edited claims stay flagged until re-checked; every change keeps the previous version. */
function ReportVersions({ run, busy, act }: { run: ResearchRun; busy: boolean; act: (p: () => Promise<ResearchRun>) => Promise<void> }) {
  const edited = run.result!.claims.filter((c) => c.verdict === "edited").length;
  const versions = useQuery({ queryKey: ["versions", run.id, run.result!.answer, edited], queryFn: () => getVersions(run.id) });
  const items = versions.data?.items ?? [];
  if (!edited && !items.length) return <p className="text-xs text-muted">You can edit or remove a claim with its pencil button. Edited claims are checked again against their sources before they count as verified.</p>;
  return (
    <Card className="flex flex-col gap-3">
      {edited > 0 && <div className="flex flex-wrap items-center gap-3">
        <p className="text-sm text-warn">{edited} edited claim{edited > 1 ? "s are" : " is"} not checked against the sources yet.</p>
        <Button disabled={busy} onClick={() => act(() => reverifyRun(run.id))}>{busy ? <Loader2 className="size-4 animate-spin" /> : <CheckCircle2 className="size-4" />} Re-check edited claims</Button>
      </div>}
      {items.length > 0 && <details>
        <summary className="cursor-pointer text-sm font-medium">Version {versions.data!.current} · {items.length} earlier version{items.length > 1 ? "s" : ""}</summary>
        <ul className="mt-2 divide-y divide-line text-sm">{[...items].reverse().map((v) => (
          <li key={v.version} className="flex items-start gap-3 py-2">
            <span className="shrink-0 text-muted">v{v.version} · {new Date(v.saved_at).toLocaleString()}</span>
            <span className="line-clamp-2 min-w-0 flex-1">{v.answer || "(no findings)"}</span>
            <Button variant="ghost" disabled={busy} onClick={() => act(() => restoreVersion(run.id, v.version))}>Restore</Button>
          </li>))}</ul>
      </details>}
    </Card>
  );
}

/* Plan review: the agent's sub-questions, editable before any search runs (UI_UX §11). */
function PlanEditor({ run, busy, onApprove, onCancel }: { run: ResearchRun; busy: boolean; onApprove: (s: string[]) => void; onCancel: () => void }) {
  const [steps, setSteps] = useState(run.plan ?? []);
  const [draft, setDraft] = useState("");
  const move = (i: number, d: -1 | 1) => setSteps((s) => { const n = [...s]; [n[i], n[i + d]] = [n[i + d], n[i]]; return n; });
  const notice = run.status === "cancelled" ? "Research was cancelled. You can edit the plan and run it again."
    : run.error;

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <h2 className="font-semibold">Research plan</h2>
        <p className="mt-1 text-sm text-muted">Your question is always searched. The agent will also search these sub-questions, then write a cited answer and check every claim. Edit, reorder, remove or add sub-questions before it starts.</p>
        {notice && <p className={cx("mt-3 text-sm", run.status === "cancelled" ? "text-muted" : "text-warn")} role="status">{notice}</p>}
        {steps.length === 0 && <p className="mt-4 text-sm text-muted">No sub-questions: only your main question will be searched.</p>}
        <ol className="mt-4 flex flex-col gap-2">
          {steps.map((s, i) => (
            <li key={i} className="flex items-center gap-2">
              <span className="w-6 shrink-0 text-right text-sm text-muted">{i + 1}.</span>
              <label className="sr-only" htmlFor={`step-${i}`}>Sub-question {i + 1}</label>
              <input id={`step-${i}`} maxLength={300} className={cx(inputCls, "flex-1")} value={s} onChange={(e) => setSteps((x) => x.map((y, j) => (j === i ? e.target.value : y)))} />
              <button onClick={() => move(i, -1)} disabled={i === 0} className="grid size-10 place-items-center rounded-lg hover:bg-surface-2 disabled:opacity-30" aria-label={`Move sub-question ${i + 1} up`}><ArrowUp className="size-4" /></button>
              <button onClick={() => move(i, 1)} disabled={i === steps.length - 1} className="grid size-10 place-items-center rounded-lg hover:bg-surface-2 disabled:opacity-30" aria-label={`Move sub-question ${i + 1} down`}><ArrowDown className="size-4" /></button>
              <button onClick={() => setSteps((x) => x.filter((_, j) => j !== i))} className="grid size-10 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-danger" aria-label={`Remove sub-question ${i + 1}`}><Trash2 className="size-4" /></button>
            </li>
          ))}
        </ol>
        {steps.length < MAX_STEPS && (
          <form className="mt-3 flex gap-2 pl-8" onSubmit={(e) => { e.preventDefault(); if (draft.trim()) { setSteps((x) => [...x, draft.trim()]); setDraft(""); } }}>
            <label className="sr-only" htmlFor="new-step">New sub-question</label>
            <input id="new-step" maxLength={300} className={cx(inputCls, "flex-1")} placeholder="Add a sub-question…" value={draft} onChange={(e) => setDraft(e.target.value)} />
            <Button type="submit" variant="secondary"><Plus className="size-4" /> Add</Button>
          </form>
        )}
      </Card>
      <div className="flex justify-end gap-2">
        {run.status === "awaiting_approval" && <Button variant="ghost" disabled={busy} onClick={onCancel}>Cancel</Button>}
        <Button disabled={busy || steps.some((s) => !s.trim())} onClick={() => onApprove(steps.map((s) => s.trim()))}>
          {run.status === "awaiting_approval" ? "Approve and start research" : "Run this plan again"}
        </Button>
      </div>
    </div>
  );
}

/* Real agent steps as they happen; no percentages (UI_UX §11). */
function Steps({ events, running, busy, onCancel }: { events: ProgressEvent[]; running: boolean; busy: boolean; onCancel: () => void }) {
  const lines = events.flatMap((e): { text: string; sub?: boolean }[] => {
    if (e.type === "status") return [{ text: e.message ?? e.step ?? "Working" }];
    if (e.type === "plan") return [{ text: `Using your plan: ${e.subquestions?.length ?? 0} sub-question(s)` }];
    if (e.type === "search") return [{ text: `Searched: ${e.query}`, sub: true }];
    if (e.type === "evidence") return [{ text: `${e.count} evidence passages collected so far`, sub: true }];
    if (e.type === "verification") return [{ text: `${e.supported} of ${e.total} claims supported by their citations`, sub: true }];
    if (e.type === "contradictions") return [{ text: e.count ? `${e.count} disagreement(s) between sources found` : "No disagreement between sources found", sub: true }];
    if (e.type === "comparison") return [{ text: e.count ? `Comparison table: ${e.count} checked cell(s)` : "No comparison table: the evidence didn't cover the items on shared points", sub: true }];
    return [];
  });
  return (
    <Card>
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-semibold">Research steps</h2>
        {running && <Button variant="secondary" disabled={busy} onClick={onCancel}><Square className="size-4" /> Cancel research</Button>}
      </div>
      <p className="sr-only" aria-live="polite">{running ? lines.at(-1)?.text : "Research finished"}</p>
      <ol className="mt-3 flex flex-col gap-1">
        {lines.length === 0 && running && <li className="flex items-center gap-2 text-sm"><Loader2 className="size-4 animate-spin text-primary" /> Starting</li>}
        {lines.map((l, i) => {
          const live = running && i === lines.length - 1;
          return (
            <li key={i} className={cx("flex items-start gap-2 text-sm", l.sub && "pl-6 text-muted")}>
              {live ? <Loader2 className="mt-0.5 size-4 shrink-0 animate-spin text-primary" /> : l.sub ? <span className="w-4 shrink-0" /> : <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-success" />}
              <span className="min-w-0 break-words">{l.text}</span>
            </li>
          );
        })}
      </ol>
    </Card>
  );
}
