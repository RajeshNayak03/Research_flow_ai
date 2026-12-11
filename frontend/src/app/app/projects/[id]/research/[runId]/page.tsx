"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import {
  ArrowDown, ArrowUp, CheckCircle2, Circle, Copy, Download, FileText, Loader2, Plus, RotateCcw, Square, ThumbsDown, ThumbsUp, Trash2, TriangleAlert, XCircle,
} from "lucide-react";
import { Badge, Button, ButtonLink, Card, StateView, Tabs, Toast, VerdictBadge, cx, inputCls } from "@/components/ui";
import { EvidencePanel } from "@/components/EvidencePanel";
import { LiveAnswer } from "@/components/LiveAnswer";
import { ResearchRunView } from "@/components/ResearchRun";
import { useQuery } from "@tanstack/react-query";
import { getDocuments, getProject } from "@/lib/api";
import { buildRunEvents, deriveTasks, playRun, type TaskState } from "@/lib/mock-api";
import { findPassage, pickResult, type CannedResult } from "@/lib/mock-data";
import { modeById } from "@/lib/modes";
import { useApp, type Session } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";
import { useToast } from "@/lib/use-toast";
import { formatCitation } from "@/lib/citations";

const stateIcon: Record<TaskState, React.ReactNode> = {
  queued: <Circle className="size-4 text-muted" />,
  running: <Loader2 className="size-4 animate-spin text-primary" />,
  failed: <XCircle className="size-4 text-danger" />,
  retrying: <RotateCcw className="size-4 text-warn" />,
  completed: <CheckCircle2 className="size-4 text-success" />,
};
const stateLabel: Record<TaskState, string> = { queued: "Queued", running: "Running", failed: "Failed", retrying: "Retrying", completed: "Completed" };

/* ---------- Plan review (UI_UX §11) ---------- */
function PlanReview({ session }: { session: Session }) {
  const update = useApp((s) => s.updateSession);
  const [steps, setSteps] = useState(session.plan);
  const [draft, setDraft] = useState("");
  const [clarified, setClarified] = useState(!!session.filters.dateFrom || !["deep", "academic"].includes(session.mode));
  const move = (i: number, d: -1 | 1) => setSteps((s) => { const n = [...s]; [n[i], n[i + d]] = [n[i + d], n[i]]; return n; });

  const answerClarify = (from: string) => {
    if (from) update(session.id, { filters: { ...session.filters, dateFrom: from } });
    setClarified(true);
  };

  return (
    <div className="flex flex-col gap-5">
      {!clarified && (
        <Card className="border-primary/40">
          <p className="text-sm font-medium">One question before planning</p>
          <p className="mt-1">Which time period should this research cover?</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button variant="secondary" onClick={() => answerClarify("2024-01-01")}>Last 2 years</Button>
            <Button variant="secondary" onClick={() => answerClarify("2021-01-01")}>Last 5 years</Button>
            <Button variant="secondary" onClick={() => answerClarify("")}>Any time</Button>
          </div>
        </Card>
      )}
      <Card>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-semibold">Research plan</h2>
          <span className="text-xs text-muted">Estimate (not a measurement): about {steps.length * 40} s and {steps.length * 3} searches</span>
        </div>
        <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
          <div><dt className="text-muted">Source strategy</dt><dd>{session.filters.sourceScope}</dd></div>
          <div><dt className="text-muted">Constraints</dt><dd>{session.filters.dateFrom ? `From ${session.filters.dateFrom}` : "Any date"}{session.filters.region && ` · ${session.filters.region}`}</dd></div>
          <div><dt className="text-muted">Deliverable</dt><dd>{session.filters.length} cited report · {session.filters.citationStyle}</dd></div>
        </dl>
        <ol className="mt-5 flex flex-col gap-2">
          {steps.map((s, i) => (
            <li key={i} className="flex items-center gap-2">
              <span className="w-6 shrink-0 text-right text-sm text-muted">{i + 1}.</span>
              <label className="sr-only" htmlFor={`step-${i}`}>Step {i + 1}</label>
              <input id={`step-${i}`} className={cx(inputCls, "flex-1")} value={s} onChange={(e) => setSteps((x) => x.map((y, j) => (j === i ? e.target.value : y)))} />
              <button onClick={() => move(i, -1)} disabled={i === 0} className="grid size-10 place-items-center rounded-lg hover:bg-surface-2 disabled:opacity-30" aria-label={`Move step ${i + 1} up`}><ArrowUp className="size-4" /></button>
              <button onClick={() => move(i, 1)} disabled={i === steps.length - 1} className="grid size-10 place-items-center rounded-lg hover:bg-surface-2 disabled:opacity-30" aria-label={`Move step ${i + 1} down`}><ArrowDown className="size-4" /></button>
              <button onClick={() => setSteps((x) => x.filter((_, j) => j !== i))} disabled={steps.length === 1} className="grid size-10 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-danger disabled:opacity-30" aria-label={`Remove step ${i + 1}`}><Trash2 className="size-4" /></button>
            </li>
          ))}
        </ol>
        <form className="mt-3 flex gap-2 pl-8" onSubmit={(e) => { e.preventDefault(); if (draft.trim()) { setSteps((x) => [...x, draft.trim()]); setDraft(""); } }}>
          <label className="sr-only" htmlFor="new-step">New step</label>
          <input id="new-step" className={cx(inputCls, "flex-1")} placeholder="Add a step…" value={draft} onChange={(e) => setDraft(e.target.value)} />
          <Button type="submit" variant="secondary"><Plus className="size-4" /> Add</Button>
        </form>
      </Card>
      <div className="flex justify-end gap-2">
        <Button variant="ghost" onClick={() => update(session.id, { status: "cancelled" })}>Cancel</Button>
        <Button disabled={!clarified || steps.some((s) => !s.trim())} onClick={() => update(session.id, { plan: steps.map((s) => s.trim()), status: "running", lastEventId: 0 })}>Approve and start research</Button>
      </div>
    </div>
  );
}

/* ---------- Execution timeline (UI_UX §11: real states, no percentages) ---------- */
function Timeline({ session, events }: { session: Session; events: ReturnType<typeof buildRunEvents> }) {
  const update = useApp((s) => s.updateSession);
  const { tasks, sources, done } = deriveTasks(session.plan, events, session.lastEventId ?? 0);
  const [elapsed, setElapsed] = useState(0);
  const running = session.status === "running";

  useEffect(() => {
    if (!running) return;
    const stop = playRun(events, (e) => update(session.id, { lastEventId: e.id, ...(e.type === "run_completed" ? { status: "completed" } : {}) }), session.lastEventId ?? 0);
    const tick = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => { stop(); clearInterval(tick); };
    // Restart only when the run (re)starts; lastEventId is read once as the resume point.
  }, [running, session.id]);

  const current = tasks.find((t) => t.state === "running" || t.state === "retrying" || t.state === "failed");

  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-semibold">Research progress</h2>
        <div className="flex items-center gap-3 text-sm text-muted">
          <span>{sources} sources found</span>
          {running && <span>{elapsed}s elapsed</span>}
          <Badge className="border-primary/40 text-primary">Development fixture: scripted events</Badge>
        </div>
      </div>
      {running && !done && <div className="mt-3 h-1 overflow-hidden rounded bg-surface-2" aria-hidden><div className="h-full w-1/3 animate-[pulse_1.2s_ease-in-out_infinite] rounded bg-primary/60" /></div>}
      <p className="sr-only" aria-live="polite">{current ? `${stateLabel[current.state]}: ${current.title}` : done ? "Research completed" : ""}</p>
      <ol className="mt-4 flex flex-col gap-1">
        {tasks.map((t, i) => (
          <li key={i} className="flex items-start gap-3 rounded-lg px-2 py-2">
            <span className="mt-0.5">{stateIcon[t.state]}</span>
            <span className="min-w-0 flex-1">
              <span className={cx("block text-sm", t.state === "queued" && "text-muted")}>{t.title}</span>
              {t.note && <span className={cx("block text-xs", t.state === "failed" ? "text-danger" : "text-warn")}>{t.note}</span>}
            </span>
            <span className="text-xs text-muted">{stateLabel[t.state]}</span>
          </li>
        ))}
      </ol>
      {running && (
        <div className="mt-3 flex justify-end">
          <Button variant="secondary" onClick={() => update(session.id, { status: "cancelled" })}><Square className="size-4" /> Cancel research</Button>
        </div>
      )}
    </Card>
  );
}

/* ---------- Answer workspace (UI_UX §12) ---------- */
function toMarkdown(s: Session, r: CannedResult, order: string[]) {
  const body = r.answer.map((seg) => seg.text + (seg.cite ?? []).map((c) => `[${order.indexOf(c) + 1}]`).join("") + (seg.interpretation ? " _(AI interpretation)_" : "")).join("");
  const refs = order.map((id, i) => { const h = findPassage(id)!; return `${i + 1}. ${formatCitation(h.doc, "APA")} (p. ${h.page.n})`; }).join("\n");
  return `# ${s.question}\n\n_Sample result generated by the ResearchFlow interface preview — not real research._\n\n${body}\n\n## Limitations\n\n${r.limitations.map((l) => `- ${l}`).join("\n")}\n\n## References\n\n${refs}\n`;
}

function Answer({ session, result, onCite, active }: { session: Session; result: CannedResult; onCite: (id: string) => void; active: string | null }) {
  const update = useApp((s) => s.updateSession);
  const [tab, setTab] = useState<"answer" | "claims" | "sources" | "limits">("answer");
  const [toast, show] = useToast();
  const [followUp, setFollowUp] = useState("");
  const [followUps, setFollowUps] = useState<string[]>([]);
  const order = useMemo(() => [...new Set(result.answer.flatMap((s) => s.cite ?? []))], [result]);
  const md = toMarkdown(session, result, order);

  const download = () => {
    const url = URL.createObjectURL(new Blob([md], { type: "text/markdown" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: "researchflow-answer.md" });
    a.click(); URL.revokeObjectURL(url); show("Markdown file downloaded");
  };

  return (
    <div className="flex flex-col gap-4">
      <Tabs label="Result sections" value={tab} onChange={setTab} tabs={[
        { id: "answer", label: "Answer" }, { id: "claims", label: `Verified claims (${result.claims.length})` },
        { id: "sources", label: `Sources (${order.length})` }, { id: "limits", label: "Limitations" },
      ]} />

      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === "answer" && (
          <Card>
            <p className="mb-3 text-xs text-muted">Sample result — real answers arrive with the Phase 2 backend.</p>
            <div className="max-w-[72ch] text-[17px] leading-[1.7]">
              {result.answer.map((seg, i) => (
                <span key={i} className={cx(seg.interpretation && "rounded bg-surface-2 px-1")}>
                  {seg.text}
                  {seg.cite?.map((c) => (
                    <button key={c} onClick={() => onCite(c)} aria-label={`Citation ${order.indexOf(c) + 1}: open evidence`}
                      className={cx("mx-0.5 inline-grid h-6 min-w-6 place-items-center rounded px-1 align-baseline text-xs font-semibold",
                        active === c ? "bg-primary text-primary-ink" : "bg-highlight text-primary hover:bg-primary hover:text-primary-ink")}>
                      {order.indexOf(c) + 1}
                    </button>
                  ))}
                  {seg.interpretation && <Badge className="ml-1 align-middle">AI interpretation — not from a source</Badge>}
                </span>
              ))}
            </div>
            <div className="mt-5 flex flex-wrap gap-2 border-t border-line pt-4">
              <Button variant="secondary" onClick={() => navigator.clipboard.writeText(md).then(() => show("Answer copied with references"))}><Copy className="size-4" /> Copy</Button>
              <Button variant="secondary" onClick={download}><Download className="size-4" /> Export Markdown</Button>
              <ButtonLink variant="secondary" href={`/app/projects/${session.projectId}/reports/${session.id}`}><FileText className="size-4" /> Open as report</ButtonLink>
              <span className="ml-auto flex gap-1">
                <button onClick={() => { update(session.id, { feedback: "up" }); show("Thanks — feedback saved in this browser"); }} aria-pressed={session.feedback === "up"} aria-label="Helpful"
                  className={cx("grid size-10 place-items-center rounded-lg hover:bg-surface-2", session.feedback === "up" && "text-primary")}><ThumbsUp className="size-4" /></button>
                <button onClick={() => { update(session.id, { feedback: "down" }); show("Thanks — feedback saved in this browser"); }} aria-pressed={session.feedback === "down"} aria-label="Not helpful"
                  className={cx("grid size-10 place-items-center rounded-lg hover:bg-surface-2", session.feedback === "down" && "text-primary")}><ThumbsDown className="size-4" /></button>
              </span>
            </div>
          </Card>
        )}

        {tab === "claims" && (
          <Card className="p-0">
            <ul className="divide-y divide-line">
              {result.claims.map((c) => (
                <li key={c.id} className="flex flex-col gap-2 p-4 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0"><p>{c.text}</p><p className="mt-1 text-xs text-muted">{c.note}</p></div>
                  <div className="flex shrink-0 items-center gap-2">
                    <VerdictBadge v={c.verdict} />
                    {c.evidence[0] && <Button variant="ghost" onClick={() => onCite(c.evidence[0])}>Evidence</Button>}
                  </div>
                </li>
              ))}
            </ul>
          </Card>
        )}

        {tab === "sources" && (
          <Card className="p-0">
            <ol className="divide-y divide-line">
              {order.map((id, i) => { const h = findPassage(id)!; return (
                <li key={id} className="flex items-start gap-3 p-4">
                  <span className="grid h-6 min-w-6 place-items-center rounded bg-highlight text-xs font-semibold text-primary">{i + 1}</span>
                  <div className="min-w-0 flex-1"><p className="font-medium">{h.doc.title}</p><p className="text-sm text-muted">{h.doc.authors.join(", ")} · {h.doc.year} · p. {h.page.n}</p></div>
                  <Button variant="ghost" onClick={() => onCite(id)}>Inspect</Button>
                </li>
              ); })}
            </ol>
          </Card>
        )}

        {tab === "limits" && (
          <Card>
            <ul className="list-disc space-y-2 pl-5">{result.limitations.map((l) => <li key={l}>{l}</li>)}</ul>
            <p className="mt-4 text-sm text-muted">ResearchFlow assists research; it does not guarantee completeness or replace expert judgment.</p>
          </Card>
        )}
      </div>

      <Card>
        <form onSubmit={(e) => { e.preventDefault(); if (followUp.trim()) { setFollowUps((f) => [...f, followUp.trim()]); setFollowUp(""); } }} className="flex gap-2">
          <label htmlFor="follow" className="sr-only">Ask a follow-up question</label>
          <input id="follow" className={cx(inputCls, "flex-1")} placeholder="Ask a follow-up…" value={followUp} onChange={(e) => setFollowUp(e.target.value)} />
          <Button type="submit">Ask</Button>
        </form>
        {followUps.map((f, i) => (
          <div key={i} className="mt-4 rounded-lg bg-surface-2 p-3 text-sm">
            <p className="font-medium">{f}</p>
            <p className="mt-1 text-muted">Follow-up answers need the Phase 2 backend. This preview does not generate new answers, so nothing is shown rather than an invented one.</p>
          </div>
        ))}
      </Card>
      <Toast message={toast} />
    </div>
  );
}

export default function RunPage() {
  const { id: projectId, runId } = useParams<{ id: string; runId: string }>();
  const hydrated = useHydrated();
  const session = useApp((s) => s.sessions.find((x) => x.id === runId));
  const update = useApp((s) => s.updateSession);
  const [passage, setPassage] = useState<string | null>(null);
  const events = useMemo(() => (session ? buildRunEvents(session.plan, modeById(session.mode).needsPlan ? 1 : undefined) : []), [session?.plan, session?.mode]);
  const result = useMemo(() => pickResult(session?.question ?? ""), [session?.question]);
  const { data: project } = useQuery({ queryKey: ["project", projectId], queryFn: () => getProject(projectId) });
  const docs = useQuery({ queryKey: ["documents", projectId], queryFn: () => getDocuments(projectId) });

  if (!hydrated) return <StateView state="loading" />;
  // Deep research runs live on the server (ids without the "s-" prefix), so they open in any browser.
  if (session?.mode === "deep" || (!session && !runId.startsWith("s-"))) return <ResearchRunView runId={runId} />;
  if (!session) {
    return <StateView state="denied" action={<ButtonLink href="/app/research/new" variant="secondary">Start a new research task</ButtonLink>} />;
  }
  const mode = modeById(session.mode);
  const live = ["quick", "document"].includes(session.mode); // real backend; the other modes stay labelled samples
  const names = session.attachments.map((a) => docs.data?.find((d) => d.id === a)?.title ?? a);

  return (
    <div className="-mx-4 -my-6 flex md:-mx-8">
      <div className="min-w-0 flex-1 px-4 py-6 md:px-8">
        <div className="mx-auto flex max-w-3xl flex-col gap-5">
          <header>
            <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
              <Badge>{mode.label}</Badge>{!live && <Badge>{session.filters.sourceScope}</Badge>}
              <span>{project?.name ?? "Project"}</span><span>·</span><time dateTime={session.createdAt}>{new Date(session.createdAt).toLocaleString()}</time>
              <Badge className="capitalize">{session.status}</Badge>
            </div>
            <h1 className="mt-2 text-2xl font-semibold leading-snug">{session.question}</h1>
            {(session.attachments.length > 0 || session.urls.length > 0) && (
              <p className="mt-2 text-sm text-muted">Sources selected: {[...names, ...session.urls].join(" · ")}</p>
            )}
          </header>

          {live && <LiveAnswer session={session} />}
          {!live && session.status === "planning" && <PlanReview session={session} />}
          {!live && (session.status === "running" || session.status === "completed") && <Timeline session={session} events={events} />}
          {!live && session.status === "completed" && <Answer session={session} result={result} onCite={setPassage} active={passage} />}
          {!live && session.status === "cancelled" && (
            <StateView state="cancelled" action={
              <Button variant="secondary" onClick={() => update(session.id, { status: mode.needsPlan ? "planning" : "running", lastEventId: 0 })}>
                <RotateCcw className="size-4" /> {mode.needsPlan ? "Back to plan" : "Run again"}
              </Button>} />
          )}
          {!live && session.status === "completed" && result.claims.some((c) => c.verdict !== "supported") && (
            <p className="flex items-center gap-2 text-sm text-warn"><TriangleAlert className="size-4" /> Some claims are mixed, contradicted or lack evidence — see Verified claims.</p>
          )}
          <p className="text-sm text-muted"><Link href={`/app/projects/${projectId}`} className="underline">Back to project</Link></p>
        </div>
      </div>
      {!live && session.status === "completed" && <EvidencePanel passageId={passage} claims={result.claims} projectId={projectId} onClose={() => setPassage(null)} />}
    </div>
  );
}
