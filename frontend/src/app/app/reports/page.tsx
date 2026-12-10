"use client";
import Link from "next/link";
import { ScrollText } from "lucide-react";
import { Card, PageHeader } from "@/components/ui";
import { PROJECTS, REPORTS } from "@/lib/mock-data";
import { useApp } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";

export default function Reports() {
  const hydrated = useHydrated();
  const saved = useApp((s) => s.reports);
  const sessions = useApp((s) => s.sessions);
  const fromRuns = hydrated ? sessions.filter((s) => saved[s.id]).map((s) => ({ id: s.id, projectId: s.projectId, title: s.question, template: "Research report", updatedAt: saved[s.id].savedAt.slice(0, 10) })) : [];
  const all = [...fromRuns, ...REPORTS];
  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Reports" sub="Drafts and saved reports across projects." />
      <Card className="p-0">
        <ul className="divide-y divide-line">
          {all.map((r) => (
            <li key={r.id}><Link href={`/app/projects/${r.projectId}/reports/${r.id}`} className="flex flex-wrap items-center gap-3 px-4 py-3 hover:bg-surface-2">
              <ScrollText className="size-4 text-muted" /><span className="min-w-0 flex-1 truncate font-medium">{r.title}</span>
              <span className="text-xs text-muted">{PROJECTS.find((p) => p.id === r.projectId)?.name} · {r.template} · {r.updatedAt}</span></Link></li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
