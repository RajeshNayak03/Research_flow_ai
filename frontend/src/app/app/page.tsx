"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, FileText, FolderKanban, FolderPlus, ShieldCheck, Sparkles, Upload } from "lucide-react";
import { Badge, Button, ButtonLink, Card, PageHeader, Skeleton } from "@/components/ui";
import { useHydrated } from "@/lib/use-hydrated";
import { DocStatus } from "@/components/DocStatus";
import { getDocuments, getProjects } from "@/lib/api";
import { CANNED_RESULTS } from "@/lib/mock-data";
import { modeById } from "@/lib/modes";
import { useApp } from "@/lib/store";

function Welcome() {
  const welcome = useSearchParams().get("welcome");
  if (!welcome) return null;
  return (
    <Card className="mb-6 border-accent/50 bg-highlight/40">
      <p className="font-medium">Welcome to ResearchFlow.</p>
      <p className="mt-1 text-sm text-muted">Three steps to your first cited answer: create a project, add a document or URL, then ask a question in Quick answer mode.</p>
    </Card>
  );
}

export default function Dashboard() {
  const router = useRouter();
  const [q, setQ] = useState("");
  const hydrated = useHydrated();
  const all = useApp((s) => s.sessions);
  const sessions = hydrated ? all : [];
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const docs = useQuery({ queryKey: ["documents"], queryFn: () => getDocuments() });
  const verified = CANNED_RESULTS.flatMap((r) => r.claims).filter((c) => c.verdict === "supported").length;

  const stats = [
    { label: "Projects", value: projects.data?.length, icon: <FolderKanban /> },
    { label: "Documents", value: docs.data?.length, icon: <FileText /> },
    { label: "Research sessions", value: sessions.length, icon: <Sparkles /> },
    { label: "Verified claims (sample)", value: verified, icon: <ShieldCheck /> },
  ];

  return (
    <div className="mx-auto max-w-6xl">
      <Suspense><Welcome /></Suspense>
      <PageHeader title="Dashboard" sub="Pick up where you left off, or start a new question."
        actions={<><ButtonLink href={projects.data?.[0] ? `/app/projects/${projects.data[0].id}/sources` : "/app/projects?new=1"} variant="secondary"><Upload className="size-4" /> Upload document</ButtonLink>
          <ButtonLink href="/app/projects?new=1" variant="secondary"><FolderPlus className="size-4" /> Create project</ButtonLink></>} />

      <Card className="mb-8">
        <form onSubmit={(e) => { e.preventDefault(); router.push(`/app/research/new?q=${encodeURIComponent(q)}`); }} className="flex flex-col gap-3 sm:flex-row">
          <label htmlFor="quick-q" className="sr-only">Research question</label>
          <input id="quick-q" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask a research question, e.g. Compare RAG and fine-tuning for healthcare AI"
            className="min-h-11 flex-1 rounded-lg border border-line bg-bg px-4 text-base" />
          <Button type="submit" className="min-h-11 px-5">Start research <ArrowRight className="size-4" /></Button>
        </form>
      </Card>

      <section aria-label="Overview" className="mb-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map((s) => (
          <Card key={s.label} className="p-4">
            <div className="flex items-center gap-2 text-sm text-muted [&_svg]:size-4">{s.icon}{s.label}</div>
            <p className="mt-2 text-3xl font-semibold">{s.value ?? <Skeleton className="h-8 w-10" />}</p>
          </Card>
        ))}
      </section>

      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <section className="min-w-0">
          <h2 className="mb-3 font-semibold">Recent research</h2>
          {sessions.length === 0 ? (
            <Card className="text-sm text-muted">No research yet. Try the sample prompt above, or <Link href="/app/research/new?q=Compare%20RAG%20and%20fine-tuning%20for%20healthcare%20AI&mode=deep" className="text-primary underline">start a sample deep research task</Link>.</Card>
          ) : (
            <ul className="flex flex-col gap-2">
              {sessions.slice(0, 6).map((s) => (
                <li key={s.id}>
                  <Link href={`/app/projects/${s.projectId}/research/${s.id}`} className="flex items-center justify-between gap-3 rounded-xl border border-line bg-surface px-4 py-3 hover:border-primary/50">
                    <span className="min-w-0"><span className="block truncate font-medium">{s.question}</span>
                      <span className="text-xs text-muted">{modeById(s.mode).label} · {new Date(s.createdAt).toLocaleString()}</span></span>
                    <Badge>{s.status}</Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className="min-w-0">
          <h2 className="mb-3 font-semibold">Document processing</h2>
          <Card className="p-0">
            <ul className="divide-y divide-line">
              {docs.isLoading && <li className="p-4"><Skeleton className="h-10" /></li>}
              {docs.data?.map((d) => (
                <li key={d.id}><Link href={`/app/projects/${d.projectId}/sources/${d.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-surface-2">
                  <span className="min-w-0 truncate text-sm">{d.title}</span><span className="shrink-0"><DocStatus status={d.status} /></span></Link></li>
              ))}
            </ul>
          </Card>
        </section>
      </div>
    </div>
  );
}
