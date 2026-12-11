"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Loader2, Sparkles } from "lucide-react";
import { Button, Card, PageHeader, StateView, Tabs, Toast, inputCls } from "@/components/ui";
import { ScreeningPanel, ThemesPanel } from "@/components/ReviewPanels";
import { extractTable, getEvidenceTable, getProjects, getRuns, type TableCell, type TableField, type TableRow } from "@/lib/api";
import { csvCell, download } from "@/lib/citations";
import { useToast } from "@/lib/use-toast";

const COLS: { id: TableField; label: string }[] = [
  { id: "method", label: "Methodology" }, { id: "dataset", label: "Dataset" }, { id: "sample_size", label: "Sample size" },
  { id: "results", label: "Results" }, { id: "limitations", label: "Limitations" },
];

const sourceHref = (pid: string, docId: string, e: { page: number; char_start: number | null; char_end: number | null }) =>
  `/app/projects/${pid}/sources/${docId}?page=${e.page}${e.char_start != null ? `&start=${e.char_start}&end=${e.char_end}` : ""}`;

export default function Literature() {
  const qc = useQueryClient();
  const [toast, show] = useToast();
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const [chosen, setChosen] = useState("");
  const pid = chosen || projects.data?.[0]?.id || "";
  const table = useQuery({
    queryKey: ["evidence-table", pid], queryFn: () => getEvidenceTable(pid), enabled: !!pid,
    refetchInterval: (q) => (q.state.data?.some((r) => r.extraction?.status === "running") ? 2000 : false),
  });
  const runs = useQuery({ queryKey: ["runs", pid], queryFn: () => getRuns(pid), enabled: !!pid });
  const extract = useMutation({
    mutationFn: (redo: boolean) => extractTable(pid, redo),
    onSuccess: (r) => { show(r.started ? `Extracting details from ${r.started} source(s)` : "Every source is already extracted"); qc.invalidateQueries({ queryKey: ["evidence-table", pid] }); },
    onError: (e) => show((e as Error).message),
  });
  const [asc, setAsc] = useState(false);
  const [tab, setTab] = useState<"screen" | "themes" | "table">("screen");
  const rows = useMemo(() => [...(table.data ?? [])].sort((a, b) => { // unknown years last either way
    const ya = a.doc.source?.year, yb = b.doc.source?.year;
    return ya == null ? (yb == null ? 0 : 1) : yb == null ? -1 : asc ? ya - yb : yb - ya;
  }), [table.data, asc]);
  const contradictions = (runs.data ?? []).flatMap((r) => (r.result?.contradictions ?? []).map((c) => ({ ...c, run: r })));
  const pending = rows.filter((r) => !r.extraction || r.extraction.status === "failed").length;
  const running = rows.some((r) => r.extraction?.status === "running");

  const exportCsv = () => {
    const head = ["Study", "Authors", "Year", "DOI or link", ...COLS.map((c) => c.label)];
    const lines = rows.map((r) => [r.doc.title, r.doc.authors.join("; "), String(r.doc.source?.year ?? ""), r.doc.doi ?? r.doc.url ?? "",
      ...COLS.map((c) => r.extraction?.fields?.[c.id]?.value ?? "Unknown")].map(csvCell).join(","));
    download("evidence-table.csv", [head.map(csvCell).join(","), ...lines].join("\n"), "text/csv");
  };

  if (projects.isLoading) return <StateView state="loading" />;
  if (!pid) return <StateView state="empty" action={<p className="text-sm text-muted">Create a project and add papers to compare them.</p>} />;

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Literature review" sub="Screen sources against your criteria, find themes and gaps, compare studies and see where they disagree. Every value links to the passage it came from."
        actions={<label className="flex items-center gap-2 text-sm"><span className="text-muted">Project</span>
          <select className={inputCls} value={pid} onChange={(e) => setChosen(e.target.value)}>{projects.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>} />

      <Tabs label="Review steps" value={tab} onChange={setTab} tabs={[
        { id: "screen", label: "Screening" }, { id: "themes", label: "Themes and gaps" }, { id: "table", label: "Comparison and disagreements" }]} />
      <div className="mt-4" role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
      {tab === "screen" && <ScreeningPanel key={pid} pid={pid} notify={show} />}
      {tab === "themes" && <ThemesPanel key={pid} pid={pid} notify={show} />}
      {tab === "table" && <>
      <Card className="p-0">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-4">
          <h2 className="mr-auto font-semibold">Study comparison table</h2>
          {running && <span className="flex items-center gap-2 text-sm text-muted" aria-live="polite"><Loader2 className="size-4 animate-spin" /> Extracting</span>}
          <Button disabled={extract.isPending || running || !rows.length} onClick={() => extract.mutate(pending === 0)}>
            <Sparkles className="size-4" /> {pending ? `Extract details (${pending})` : "Extract again"}</Button>
          <Button variant="secondary" disabled={!rows.length} onClick={exportCsv}><Download className="size-4" /> CSV</Button>
        </div>
        {table.isLoading ? <div className="p-6"><StateView state="loading" /></div> : rows.length === 0 ? (
          <p className="p-6 text-sm text-muted">No processed sources in this project yet. Upload papers or run Academic research to find some.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="text-xs uppercase tracking-wider text-muted">
                <tr><th scope="col" className="px-4 py-3 font-medium">Study</th>
                  <th scope="col" className="px-4 py-3 font-medium" aria-sort={asc ? "ascending" : "descending"}><button onClick={() => setAsc((a) => !a)} className="uppercase">Year {asc ? "↑" : "↓"}</button></th>
                  {COLS.map((c) => <th key={c.id} scope="col" className="px-4 py-3 font-medium">{c.label}</th>)}</tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((r) => <Row key={r.doc.id} r={r} pid={pid} />)}
              </tbody>
            </table>
          </div>
        )}
        <p className="border-t border-line px-4 py-2 text-xs text-muted">A model reads the most relevant passages of each source; a value is kept only if it cites one of them and its numbers appear there. Unknown means the passages did not say. Abstract-only sources often leave cells unknown.</p>
      </Card>

      <Card className="mt-6 p-0">
        <h2 className="border-b border-line px-4 py-3 font-semibold">Where sources disagree</h2>
        {contradictions.length === 0 ? <p className="p-4 text-sm text-muted">No disagreements found in this project&apos;s research runs yet. Each deep research run looks for them in the passages it used.</p> : (
          <ul className="divide-y divide-line">
            {contradictions.map((c, i) => (
              <li key={i} className="p-4">
                <p className="font-medium">{c.topic}</p>
                <p className="text-xs text-muted">From <Link className="underline" href={`/app/projects/${pid}/research/${c.run.id}`}>{c.run.question}</Link></p>
                <ul className="mt-2 flex flex-col gap-1 text-sm">
                  {c.sides.map((s) => { const cite = c.run.result!.citations.find((x) => x.n === s.citation); return (
                    <li key={s.citation}>{cite ? <Link className="text-primary hover:underline" href={sourceHref(pid, cite.document_id, cite)}>{cite.filename}, p. {cite.page}</Link> : `Source ${s.citation}`}: {s.position}</li>); })}
                </ul>
              </li>
            ))}
          </ul>
        )}
      </Card>
      </>}
      </div>
      <Toast message={toast} />
    </div>
  );
}

function Row({ r, pid }: { r: TableRow; pid: string }) {
  const d = r.doc, x = r.extraction;
  const cell = (c: TableCell | null | undefined) => {
    if (!x || x.status === "failed") return <span className="text-muted">{x?.error ? "Failed" : "Not extracted"}</span>;
    if (x.status === "running") return <span className="text-muted">…</span>;
    if (!c) return <span className="italic text-muted">Unknown</span>;
    return <Link className="hover:text-primary hover:underline" title={c.evidence.text} href={sourceHref(pid, d.id, c.evidence)}>{c.value}</Link>;
  };
  return (
    <tr className="align-top">
      <th scope="row" className="max-w-56 px-4 py-3 font-medium">
        <Link href={`/app/projects/${pid}/sources/${d.id}`} className="hover:underline">{d.title}</Link>
        {d.authors.length > 0 && <span className="block text-xs font-normal text-muted">{d.authors[0]}{d.authors.length > 1 && " et al."}</span>}
      </th>
      <td className="px-4 py-3">{d.source?.year ?? <span className="italic text-muted">Unknown</span>}</td>
      {COLS.map((c) => <td key={c.id} className="px-4 py-3">{cell(x?.fields?.[c.id])}</td>)}
    </tr>
  );
}
