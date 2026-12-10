"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { Download } from "lucide-react";
import { Button, Card, PageHeader, PreviewNote, VerdictBadge } from "@/components/ui";
import { DOCUMENTS, CANNED_RESULTS } from "@/lib/mock-data";
import { download } from "@/lib/citations";

type Col = "year" | "method" | "sample" | "dataset" | "finding" | "limitation";
const COLS: { id: Col; label: string }[] = [
  { id: "year", label: "Year" }, { id: "method", label: "Methodology" }, { id: "sample", label: "Sample size" },
  { id: "dataset", label: "Dataset" }, { id: "finding", label: "Key finding" }, { id: "limitation", label: "Limitation" },
];

// Extracted cells: value + evidence passage id. Missing values stay "Unknown" (UI_UX §15).
const ROWS = [
  { doc: "d-1", year: 2025, method: ["Controlled comparison of RAG vs fine-tuning", "d-1-p1-a"], sample: ["1,200 questions", "d-1-p1-a"], dataset: ["Three hospital guideline collections", "d-1-p1-a"], finding: ["RAG 87% vs fine-tuning 74% guideline-consistent", "d-1-p1-b"], limitation: ["English-only, two countries", "d-1-p7-a"] },
  { doc: "d-2", year: 2024, method: ["Clinician rating of generated summaries", "d-2-p2-a"], sample: null, dataset: null, finding: ["Fine-tuned summaries better formatted; recall within 2 points", "d-2-p5-a"], limitation: null },
  { doc: "d-4", year: 2025, method: ["Task-based exposure estimate", "d-4-p3-a"], sample: null, dataset: ["Formal-sector occupation tasks", "d-4-p3-a"], finding: ["24% of tasks highly exposed", "d-4-p3-a"], limitation: ["Preprint; exposure is not displacement", "d-4-p9-a"] },
] as const;

export default function Literature() {
  const [hidden, setHidden] = useState<Col[]>([]);
  const [asc, setAsc] = useState(false);
  const rows = useMemo(() => [...ROWS].sort((a, b) => (asc ? a.year - b.year : b.year - a.year)), [asc]);
  const visible = COLS.filter((c) => !hidden.includes(c.id));
  const cell = (r: (typeof ROWS)[number], c: Col) => {
    const v = r[c];
    if (c === "year") return String(v);
    return v ? (v as readonly string[])[0] : null;
  };
  const exportCsv = () => {
    const head = ["Study", ...visible.map((c) => c.label)];
    const lines = rows.map((r) => [DOCUMENTS.find((d) => d.id === r.doc)!.title, ...visible.map((c) => cell(r, c.id) ?? "Unknown")].map((x) => `"${x.replace(/"/g, '""')}"`).join(","));
    download("evidence-table.csv", [head.join(","), ...lines].join("\n"), "text/csv");
  };
  const claims = CANNED_RESULTS.flatMap((r) => r.claims).filter((c) => c.verdict === "mixed" || c.verdict === "contradicted");

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Literature review" sub="Themes, a study comparison matrix, contradictions and research gaps across reviewed sources." />
      <PreviewNote phase="Phase 3A" />
      <div className="grid gap-4 md:grid-cols-3">
        <Card><h2 className="font-semibold">Theme: grounding vs memorization</h2><p className="mt-2 text-sm text-ink-2">Retrieval keeps answers aligned with current guidelines; fine-tuning improves format and vocabulary.</p></Card>
        <Card><h2 className="font-semibold">Contradictions</h2>
          <ul className="mt-2 flex flex-col gap-2 text-sm">{claims.map((c) => <li key={c.id} className="flex flex-col gap-1"><span>{c.text}</span><VerdictBadge v={c.verdict} /></li>)}</ul></Card>
        <Card><h2 className="font-semibold">Research gaps (in reviewed sources only)</h2>
          <ul className="mt-2 list-disc pl-5 text-sm text-ink-2"><li>No non-English clinical evaluations.</li><li>No cost comparison under equal hardware budgets.</li><li>Employment trend data missing (dataset failed to parse).</li></ul></Card>
      </div>

      <Card className="mt-6 p-0">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-4">
          <h2 className="mr-auto font-semibold">Study comparison matrix</h2>
          <details className="relative">
            <summary className="min-h-10 cursor-pointer list-none rounded-lg bg-surface-2 px-3 py-2 text-sm">Columns</summary>
            <div className="absolute right-0 z-10 mt-1 w-48 rounded-lg border border-line bg-elevated p-2 shadow-lg">
              {COLS.map((c) => (
                <label key={c.id} className="flex min-h-9 items-center gap-2 px-2 text-sm">
                  <input type="checkbox" checked={!hidden.includes(c.id)} onChange={() => setHidden((h) => h.includes(c.id) ? h.filter((x) => x !== c.id) : [...h, c.id])} className="accent-[var(--primary)]" />{c.label}
                </label>
              ))}
            </div>
          </details>
          <Button variant="secondary" onClick={exportCsv}><Download className="size-4" /> CSV</Button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left text-sm">
            <thead className="text-xs uppercase tracking-wider text-muted">
              <tr><th scope="col" className="px-4 py-3 font-medium">Study</th>
                {visible.map((c) => <th key={c.id} scope="col" className="px-4 py-3 font-medium" aria-sort={c.id === "year" ? (asc ? "ascending" : "descending") : undefined}>
                  {c.id === "year" ? <button onClick={() => setAsc((a) => !a)} className="uppercase">Year {asc ? "↑" : "↓"}</button> : c.label}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((r) => { const d = DOCUMENTS.find((x) => x.id === r.doc)!; return (
                <tr key={r.doc} className="align-top">
                  <th scope="row" className="px-4 py-3 font-medium">{d.authors[0].split(" ").pop()} et al.</th>
                  {visible.map((c) => { const v = cell(r, c.id); const ev = c.id !== "year" && r[c.id] ? (r[c.id] as readonly string[])[1] : null; return (
                    <td key={c.id} className="px-4 py-3">
                      {v === null ? <span className="italic text-muted">Unknown</span> : ev ? <Link className="hover:text-primary hover:underline" href={`/app/projects/${d.projectId}/sources/${d.id}?passage=${ev}&page=${d.pages.find((p) => p.passages.some((x) => x.id === ev))?.n}`}>{v}</Link> : v}
                    </td>); })}
                </tr>); })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
