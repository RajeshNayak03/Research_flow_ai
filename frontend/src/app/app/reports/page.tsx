"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ScrollText } from "lucide-react";
import { Card, PageHeader, StateView } from "@/components/ui";
import { RUN_FINISHED, getProjects, getRuns } from "@/lib/api";

/** Every completed research or fact-check run is a report that can be exported. */
export default function Reports() {
  const q = useQuery({
    queryKey: ["reports"],
    // shortcut: one request per project, like getDocuments(); add GET /reports if this gets slow
    queryFn: async () => {
      const projects = await getProjects();
      const runs = await Promise.all(projects.map(async (p) => (await getRuns(p.id)).map((r) => ({ ...r, projectName: p.name }))));
      return runs.flat().filter((r) => RUN_FINISHED.includes(r.status)).sort((a, b) => b.created_at.localeCompare(a.created_at));
    },
  });
  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Reports" sub="Completed research runs, ready to export as PDF, Word, Markdown, BibTeX or RIS." />
      {q.isLoading ? <StateView state="loading" /> : !q.data?.length ? (
        <StateView state="empty" action={<p className="text-sm text-muted">Finish a deep research or fact-check run to get a report.</p>} />
      ) : (
        <Card className="p-0">
          <ul className="divide-y divide-line">
            {q.data.map((r) => (
              <li key={r.id}><Link href={`/app/projects/${r.project_id}/reports/${r.id}`} className="flex flex-wrap items-center gap-3 px-4 py-3 hover:bg-surface-2">
                <ScrollText className="size-4 text-muted" /><span className="min-w-0 flex-1 truncate font-medium">{r.question}</span>
                <span className="text-xs text-muted">{r.projectName} · {r.options?.mode === "fact_check" ? "Fact check" : "Research report"} · {r.created_at.slice(0, 10)}</span></Link></li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
