"use client";
import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Download, Loader2, ShieldCheck } from "lucide-react";
import { Badge, Button, Card, PageHeader, StateView, Toast, cx, inputCls } from "@/components/ui";
import { checkRetractions, getProjects, getReferences, referencesExportUrl, type Reference, REF_STYLES, type RefStyle } from "@/lib/api";
import { useToast } from "@/lib/use-toast";

const TYPE: Record<string, string> = { paper: "Paper", web: "Web", pdf: "Upload", docx: "Upload", txt: "Upload" };
const link = "inline-flex min-h-10 items-center gap-1.5 rounded-lg bg-surface-2 px-3 text-sm font-medium hover:bg-line";

/** The project's reference library (MS §5.9): every processed source, formatted on the server from its real metadata. */
export default function Citations() {
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const [chosen, setChosen] = useState("");
  const pid = chosen || projects.data?.[0]?.id || "";
  const [style, setStyle] = useState<RefStyle>("apa");
  const [q, setQ] = useState("");
  const [toast, show] = useToast();
  const qc = useQueryClient();
  const refs = useQuery({
    queryKey: ["references", pid, style], queryFn: () => getReferences(pid, style), enabled: !!pid,
    refetchInterval: (q) => (q.state.data?.some((r) => r.integrity?.status === "running") ? 2000 : false),
  });
  const check = useMutation({
    mutationFn: () => checkRetractions(pid),
    onSuccess: (r) => { show(r.started ? `Checking ${r.started} DOI(s) with Crossref` : "No source has a DOI to check"); qc.invalidateQueries({ queryKey: ["references", pid] }); },
    onError: (e) => show((e as Error).message),
  });
  const checking = (refs.data ?? []).some((r) => r.integrity?.status === "running");
  const flagged = (refs.data ?? []).filter((r) => r.integrity?.updates?.some((u) => u.kind === "retraction" || u.kind === "concern")).length;
  const list = (refs.data ?? []).filter((r) => r.reference.toLowerCase().includes(q.toLowerCase()));
  const dups = (refs.data ?? []).filter((r) => r.duplicate_of).length;

  if (projects.isLoading) return <StateView state="loading" />;
  if (!pid) return <StateView state="empty" action={<p className="text-sm text-muted">Create a project and add sources to build a reference list.</p>} />;

  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Citation manager" sub="Every processed source in a project, formatted from its real metadata. Nothing missing is guessed."
        actions={<>
          <Button variant="secondary" onClick={() => check.mutate()} disabled={check.isPending || checking}>
            {checking ? <Loader2 className="size-4 animate-spin" /> : <ShieldCheck className="size-4" />}Check retractions</Button>
          <a className={link} href={referencesExportUrl(pid, "bib")} download><Download className="size-4" /> BibTeX</a>
          <a className={link} href={referencesExportUrl(pid, "ris")} download><Download className="size-4" /> RIS</a>
        </>} />
      <div className="mb-4 flex flex-wrap gap-3">
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Project</span>
          <select className={inputCls} value={pid} onChange={(e) => setChosen(e.target.value)}>{projects.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
        <label className="flex flex-1 flex-col gap-1 text-sm"><span className="font-medium">Search</span><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Style</span>
          <select className={inputCls} value={style} onChange={(e) => setStyle(e.target.value as RefStyle)}>{REF_STYLES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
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
        <p className="mt-3 text-sm text-muted">{dups ? `${dups} possible duplicate(s).` : `No duplicate references among ${refs.data.length} sources.`}{" "}
          {flagged ? `${flagged} source(s) retracted or under an expression of concern.` : refs.data.some((r) => r.integrity?.checked_at) ? "No retractions found for the sources checked." : "Retractions not checked yet: Check retractions asks Crossref (publisher notices and Retraction Watch) about each DOI. Sources without a DOI can't be checked."}</p>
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
          {dup && <span className="text-warn">Possible duplicate of “{dup.title}” ({r.duplicate_reason?.toLowerCase()})</span>}
          {r.integrity?.status === "running" && <span className="text-muted">Checking Crossref…</span>}
          {r.integrity?.error && <span className="text-warn">{r.integrity.error}</span>}
          {r.integrity?.updates?.map((u, i) => (
            <span key={i} className={u.kind === "retraction" || u.kind === "concern" ? "font-medium text-danger" : "text-warn"}>
              {u.label}{u.date ? ` (${u.date})` : ""}{u.source === "retraction-watch" ? ", via Retraction Watch" : ""}
              {u.notice_doi && <> · <a className="underline" href={`https://doi.org/${u.notice_doi}`} target="_blank" rel="noreferrer">notice</a></>}</span>))}
          {r.integrity?.updates && !r.integrity.updates.length && <span className="text-success">No retraction or correction on record</span>}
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
