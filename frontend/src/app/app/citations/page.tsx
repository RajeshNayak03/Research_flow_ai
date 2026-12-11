"use client";
import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Copy, Download } from "lucide-react";
import { Badge, Button, Card, PageHeader, StateView, Toast, cx, inputCls } from "@/components/ui";
import { getProjects, getReferences, referencesExportUrl, type Reference } from "@/lib/api";
import { useToast } from "@/lib/use-toast";

const TYPE: Record<string, string> = { paper: "Paper", web: "Web", pdf: "Upload", docx: "Upload", txt: "Upload" };
const link = "inline-flex min-h-10 items-center gap-1.5 rounded-lg bg-surface-2 px-3 text-sm font-medium hover:bg-line";

/** The project's reference library (MS §5.9): every processed source, formatted on the server from its real metadata. */
export default function Citations() {
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const [chosen, setChosen] = useState("");
  const pid = chosen || projects.data?.[0]?.id || "";
  const [style, setStyle] = useState<"apa" | "ieee">("apa");
  const [q, setQ] = useState("");
  const [toast, show] = useToast();
  const refs = useQuery({ queryKey: ["references", pid, style], queryFn: () => getReferences(pid, style), enabled: !!pid });
  const list = (refs.data ?? []).filter((r) => r.reference.toLowerCase().includes(q.toLowerCase()));
  const dups = (refs.data ?? []).filter((r) => r.duplicate_of).length;

  if (projects.isLoading) return <StateView state="loading" />;
  if (!pid) return <StateView state="empty" action={<p className="text-sm text-muted">Create a project and add sources to build a reference list.</p>} />;

  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Citation manager" sub="Every processed source in a project, formatted from its real metadata. Nothing missing is guessed."
        actions={<>
          <a className={link} href={referencesExportUrl(pid, "bib")} download><Download className="size-4" /> BibTeX</a>
          <a className={link} href={referencesExportUrl(pid, "ris")} download><Download className="size-4" /> RIS</a>
        </>} />
      <div className="mb-4 flex flex-wrap gap-3">
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Project</span>
          <select className={inputCls} value={pid} onChange={(e) => setChosen(e.target.value)}>{projects.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
        <label className="flex flex-1 flex-col gap-1 text-sm"><span className="font-medium">Search</span><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Style</span>
          <select className={inputCls} value={style} onChange={(e) => setStyle(e.target.value as "apa" | "ieee")}><option value="apa">APA 7</option><option value="ieee">IEEE</option></select></label>
      </div>
      {refs.isLoading ? <StateView state="loading" /> : list.length === 0 ? (
        <Card className="text-sm text-muted">{refs.data?.length ? "No reference matches your search." : "No processed sources in this project yet."}</Card>
      ) : (
        <Card className="p-0">
          <ol className="divide-y divide-line">
            {list.map((r) => <Row key={r.document_id} r={r} pid={pid} all={refs.data!} onCopy={() => navigator.clipboard.writeText(r.reference).then(() => show("Reference copied"))} />)}
          </ol>
        </Card>
      )}
      {refs.data && refs.data.length > 0 && (
        <p className="mt-3 text-sm text-muted">{dups ? `${dups} possible duplicate(s): same DOI or title as another source.` : `No duplicate references among ${refs.data.length} sources.`} Retraction status is not checked yet.</p>
      )}
      <Toast message={toast} />
    </div>
  );
}

function Row({ r, pid, all, onCopy }: { r: Reference; pid: string; all: Reference[]; onCopy: () => void }) {
  const dup = r.duplicate_of && all.find((x) => x.document_id === r.duplicate_of);
  return (
    <li className="flex flex-col gap-2 p-4 sm:flex-row sm:items-start">
      <div className="min-w-0 flex-1">
        <p className="text-sm leading-relaxed">{r.reference}</p>
        <p className="mt-1 flex flex-wrap gap-x-3 text-xs">
          <span className={r.missing.length ? "text-warn" : "text-success"}>{r.missing.length ? `Missing: ${r.missing.join(", ")}` : "Authors, year and identifier present"}</span>
          <span className="text-muted">{r.cited_in ? `Cited in ${r.cited_in} report(s)` : "Not cited yet"}</span>
          {dup && <span className="text-warn">Possible duplicate of “{dup.title}”</span>}
          <Link href={`/app/projects/${pid}/sources/${r.document_id}`} className="text-primary underline">Open source</Link>
        </p>
      </div>
      <div className="flex shrink-0 items-center gap-2">
        <Badge className={cx(r.source?.is_preprint && "border-warn/50 text-warn")}>{r.source?.is_preprint ? "Preprint" : TYPE[r.kind] ?? r.kind}</Badge>
        <Button variant="ghost" onClick={onCopy} aria-label={`Copy reference for ${r.title}`}><Copy className="size-4" /></Button>
      </div>
    </li>
  );
}
