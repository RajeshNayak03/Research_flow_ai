"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { FileText, Plus, ScrollText } from "lucide-react";
import { Badge, ButtonLink, Card, PageHeader, StateView } from "@/components/ui";
import { DocStatus } from "@/components/DocStatus";
import { getDocuments } from "@/lib/mock-api";
import { PROJECTS, REPORTS } from "@/lib/mock-data";
import { modeById } from "@/lib/modes";
import { useApp } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";

export default function ProjectPage() {
  const { id } = useParams<{ id: string }>();
  const hydrated = useHydrated();
  const project = PROJECTS.find((p) => p.id === id);
  const allSessions = useApp((s) => s.sessions);
  const sessions = allSessions.filter((x) => x.projectId === id); // filter outside the selector: a new array per call loops in zustand v5
  const docs = useQuery({ queryKey: ["documents", id], queryFn: () => getDocuments(id) });
  if (!project) return <StateView state="denied" action={<ButtonLink href="/app/projects" variant="secondary">All projects</ButtonLink>} />;
  const reports = REPORTS.filter((r) => r.projectId === id);

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title={project.name} sub={project.description}
        actions={<><ButtonLink href={`/app/projects/${id}/sources`} variant="secondary"><FileText className="size-4" /> Sources</ButtonLink>
          <ButtonLink href={`/app/research/new?project=${id}`}><Plus className="size-4" /> New research</ButtonLink></>} />
      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <section className="min-w-0">
          <h2 className="mb-3 font-semibold">Research runs</h2>
          {!hydrated ? null : sessions.length === 0 ? (
            <Card className="text-sm text-muted">No runs in this project yet (runs are stored in this browser during the preview).</Card>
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
          {reports.length === 0 ? <Card className="text-sm text-muted">No reports yet. Open a completed answer as a report to start one.</Card> : (
            <ul className="flex flex-col gap-2">{reports.map((r) => (
              <li key={r.id}><Link href={`/app/projects/${id}/reports/${r.id}`} className="flex items-center gap-3 rounded-xl border border-line bg-surface px-4 py-3 hover:border-primary/50">
                <ScrollText className="size-4 text-muted" /><span className="flex-1 font-medium">{r.title}</span><span className="text-xs text-muted">{r.template} · {r.updatedAt}</span></Link></li>
            ))}</ul>
          )}
        </section>
        <section className="min-w-0">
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
