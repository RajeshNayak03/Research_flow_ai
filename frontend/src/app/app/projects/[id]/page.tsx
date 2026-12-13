"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Plus, ScrollText, X } from "lucide-react";
import { Badge, Button, ButtonLink, Card, PageHeader, Skeleton, StateView } from "@/components/ui";
import { DocStatus } from "@/components/DocStatus";
import { FactsCard, NotesCard } from "@/components/Workspace";
import { RUN_FINISHED, clearMemory, forgetTurn, getDocuments, getMemory, getProject, getRuns, setAllowCloud } from "@/lib/api";
import type { ModeId } from "@/lib/mock-data";
import { modeById } from "@/lib/modes";
import { useApp } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";

export default function ProjectPage() {
  const { id } = useParams<{ id: string }>();
  const hydrated = useHydrated();
  const qc = useQueryClient();
  const { data: project, isLoading } = useQuery({ queryKey: ["project", id], queryFn: () => getProject(id), retry: false });
  const cloud = useMutation({ mutationFn: (v: boolean) => setAllowCloud(id, v), onSuccess: (p) => qc.setQueryData(["project", id], p) });
  const allSessions = useApp((s) => s.sessions);
  const runs = useQuery({ queryKey: ["runs", id], queryFn: () => getRuns(id) });
  // Deep research runs come from the server (any browser); other modes are still kept in this browser.
  const serverRuns = (runs.data ?? []).map((r) => ({ id: r.id, question: r.question, mode: (r.options?.mode === "fact_check" ? "factcheck" : r.options?.mode ?? "deep") as ModeId, createdAt: r.created_at, status: r.status.replace("_", " ") }));
  const sessions = [...serverRuns, ...allSessions.filter((x) => x.projectId === id && !serverRuns.some((r) => r.id === x.id))]; // filter outside the selector: a new array per call loops in zustand v5
  const docs = useQuery({ queryKey: ["documents", id], queryFn: () => getDocuments(id) });
  const memory = useQuery({ queryKey: ["memory", id], queryFn: () => getMemory(id) });
  const forget = async (fn: () => Promise<void>) => { await fn(); qc.invalidateQueries({ queryKey: ["memory", id] }); };
  if (isLoading) return <Skeleton className="h-64" />;
  if (!project) return <StateView state="denied" action={<ButtonLink href="/app/projects" variant="secondary">All projects</ButtonLink>} />;
  const reports = (runs.data ?? []).filter((r) => RUN_FINISHED.includes(r.status));

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title={project.name} sub={project.description}
        actions={<><ButtonLink href={`/app/projects/${id}/sources`} variant="secondary"><FileText className="size-4" /> Sources</ButtonLink>
          <ButtonLink href={`/app/research/new?project=${id}`}><Plus className="size-4" /> New research</ButtonLink></>} />
      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <section className="min-w-0">
          <h2 className="mb-3 font-semibold">Research runs</h2>
          {!hydrated ? null : sessions.length === 0 ? (
            <Card className="text-sm text-muted">No runs in this project yet.</Card>
          ) : (
            <ul className="flex flex-col gap-2">
              {sessions.map((s) => (
                <li key={s.id}><Link href={`/app/projects/${id}/research/${s.id}`} className="flex items-center justify-between gap-3 rounded-xl border border-line bg-surface px-4 py-3 hover:border-primary/50">
                  <span className="min-w-0"><span className="block truncate font-medium">{s.question}</span><span className="text-xs text-muted">{modeById(s.mode).label} · {new Date(s.createdAt).toLocaleString()}</span></span>
                  <Badge className="capitalize">{s.status}</Badge></Link></li>
              ))}
            </ul>
          )}
          <h2 className="mb-3 mt-8 font-semibold">Reports</h2>
          {reports.length === 0 ? <Card className="text-sm text-muted">No reports yet. Each completed deep research or fact-check run becomes a report you can export.</Card> : (
            <ul className="flex flex-col gap-2">{reports.map((r) => (
              <li key={r.id}><Link href={`/app/projects/${id}/reports/${r.id}`} className="flex items-center gap-3 rounded-xl border border-line bg-surface px-4 py-3 hover:border-primary/50">
                <ScrollText className="size-4 text-muted" /><span className="min-w-0 flex-1 truncate font-medium">{r.question}</span><span className="shrink-0 text-xs text-muted">{r.created_at.slice(0, 10)}</span></Link></li>
            ))}</ul>
          )}
        </section>
        <section className="min-w-0">
          <Card className="mb-6 p-4">
            <label className="flex items-start gap-3 text-sm">
              <input type="checkbox" className="mt-0.5 size-4 accent-[var(--primary)]" checked={project.allowCloud} disabled={cloud.isPending}
                onChange={(e) => cloud.mutate(e.target.checked)} />
              <span><span className="font-medium">Allow cloud AI to read my uploaded documents</span>
                <span className="mt-1 block text-xs text-muted">Off: answers from your documents use the local model on your computer (slower, private).
                  On: Gemini may be used. On the free tier Google may use what you send to improve its products, and people may review it.</span></span>
            </label>
          </Card>
          <Card className="mb-6 p-0">
            <div className="flex items-center justify-between gap-2 border-b border-line px-4 py-3">
              <h2 className="font-semibold">Conversation memory</h2>
              {(memory.data?.items.length ?? 0) > 0 && <Button variant="ghost" onClick={() => forget(() => clearMemory(id))}>Clear all</Button>}
            </div>
            <p className="px-4 pt-3 text-xs text-muted">Follow-up questions in this project are understood using these last {memory.data?.limit ?? 6} messages. They stay in this project and, when they quote your documents, go only to the local model. Removing one doesn&apos;t delete it from the history.</p>
            {(memory.data?.items.length ?? 0) === 0 ? <p className="p-4 text-sm text-muted">Nothing remembered yet.</p> : (
              <ul className="divide-y divide-line">
                {memory.data!.items.map((m) => (
                  <li key={m.id} className="flex items-start gap-2 px-4 py-2 text-sm">
                    <Badge className="shrink-0">{m.role === "user" ? "You" : "Answer"}</Badge>
                    <span className="line-clamp-2 min-w-0 flex-1">{m.content}</span>
                    <button onClick={() => forget(() => forgetTurn(id, m.id))} className="grid size-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-surface-2" aria-label="Remove from memory"><X className="size-4" /></button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <FactsCard projectId={id} />
          <NotesCard projectId={id} />
          <h2 className="mb-3 font-semibold">Sources</h2>
          <Card className="p-0"><ul className="divide-y divide-line">
            {docs.data?.map((d) => (
              <li key={d.id}><Link href={`/app/projects/${id}/sources/${d.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-surface-2">
                <span className="min-w-0 truncate text-sm">{d.title}</span><span className="shrink-0"><DocStatus status={d.status} /></span></Link></li>
            ))}
          </ul></Card>
        </section>
      </div>
    </div>
  );
}
