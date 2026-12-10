"use client";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Button, Card, PageHeader, PreviewNote, Tabs, cx, inputCls } from "@/components/ui";
import { describe, pearson } from "@/lib/stats";

// Fictional sample dataset (development fixture). Statistics below are computed from these rows, not typed in.
const ROWS = [
  { region: "North", year: 2025, adoption: 34, training_hours: 12 },
  { region: "South", year: 2025, adoption: 41, training_hours: 18 },
  { region: "East", year: 2025, adoption: 22, training_hours: 7 },
  { region: "West", year: 2025, adoption: 38, training_hours: null },
  { region: "Central", year: 2025, adoption: 29, training_hours: 10 },
  { region: "North-East", year: 2025, adoption: 17, training_hours: 5 },
];
const COLS = [["region", "text"], ["year", "integer"], ["adoption", "percent"], ["training_hours", "hours per employee"]] as const;

export default function DataAnalysis() {
  const [tab, setTab] = useState<"preview" | "stats" | "chart">("preview");
  const [ask, setAsk] = useState("");
  const [asked, setAsked] = useState(false);
  const adoption = describe(ROWS.map((r) => r.adoption));
  const hours = describe(ROWS.map((r) => r.training_hours));
  const paired = ROWS.filter((r) => r.training_hours !== null);
  const r = pearson(paired.map((x) => x.adoption), paired.map((x) => x.training_hours as number));
  const fmt = (x: number) => x.toFixed(1);

  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Data analysis" sub="Preview a dataset, check its schema and missing values, and compute statistics and charts from the actual rows." />
      <PreviewNote phase="Phase 3B">The numbers here are computed in your browser from a small fictional table.</PreviewNote>
      <Card className="mb-4">
        <form onSubmit={(e) => { e.preventDefault(); setAsked(true); }} className="flex gap-2">
          <label htmlFor="ask" className="sr-only">Ask about this dataset</label>
          <input id="ask" className={cx(inputCls, "flex-1")} placeholder="e.g. Is adoption related to training hours?" value={ask} onChange={(e) => setAsk(e.target.value)} />
          <Button type="submit">Analyze</Button>
        </form>
        {asked && <p className="mt-3 text-sm text-muted">Natural-language analysis runs sandboxed Python on the server in Phase 3B. Until then, see the statistics computed below.</p>}
      </Card>
      <Tabs label="Analysis views" value={tab} onChange={setTab} tabs={[{ id: "preview", label: "Preview and schema" }, { id: "stats", label: "Statistics" }, { id: "chart", label: "Chart" }]} />
      <div className="mt-4" role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === "preview" && (
          <div className="grid gap-4 md:grid-cols-[1fr_240px]">
            <Card className="overflow-x-auto p-0"><table className="w-full text-left text-sm"><caption className="sr-only">Dataset preview</caption>
              <thead className="text-xs uppercase tracking-wider text-muted"><tr>{COLS.map(([c]) => <th key={c} scope="col" className="px-4 py-3">{c}</th>)}</tr></thead>
              <tbody className="divide-y divide-line">{ROWS.map((row) => <tr key={row.region}>{COLS.map(([c]) => <td key={c} className="px-4 py-2">{row[c] ?? <span className="italic text-muted">missing</span>}</td>)}</tr>)}</tbody></table></Card>
            <Card><h2 className="font-semibold">Schema</h2><dl className="mt-2 space-y-1 text-sm">{COLS.map(([c, t]) => <div key={c} className="flex justify-between gap-2"><dt className="font-mono text-xs">{c}</dt><dd className="text-muted">{t}</dd></div>)}</dl>
              <p className="mt-3 text-sm">{ROWS.length} rows · {hours.missing} missing value</p></Card>
          </div>
        )}
        {tab === "stats" && (
          <Card className="overflow-x-auto">
            <table className="w-full text-left text-sm"><caption className="mb-2 text-left font-semibold">Descriptive statistics</caption>
              <thead className="text-xs uppercase tracking-wider text-muted"><tr><th scope="col" className="py-2">Variable</th><th scope="col">n</th><th scope="col">Missing</th><th scope="col">Mean</th><th scope="col">Median</th><th scope="col">SD</th><th scope="col">Min–max</th></tr></thead>
              <tbody className="divide-y divide-line">
                {[["adoption (%)", adoption], ["training_hours", hours]].map(([name, s]) => { const v = s as ReturnType<typeof describe>; return (
                  <tr key={name as string}><th scope="row" className="py-2 font-medium">{name as string}</th><td>{v.n}</td><td>{v.missing}</td><td>{fmt(v.mean)}</td><td>{fmt(v.median)}</td><td>{fmt(v.sd)}</td><td>{v.min}–{v.max}</td></tr>); })}
              </tbody></table>
            <p className="mt-4 text-sm">Pearson correlation between adoption and training hours: <strong>r = {r.toFixed(2)}</strong> (n = {paired.length}, row with missing hours excluded).</p>
            <p className="mt-1 text-sm text-muted">Correlation does not show causation, and six rows are far too few for a reliable estimate.</p>
            <details className="mt-4 text-sm"><summary className="cursor-pointer font-medium">Reproducible code</summary>
              <pre className="mt-2 overflow-x-auto rounded-lg bg-surface-2 p-3 font-mono text-xs">{`import pandas as pd\ndf = pd.read_csv("sample.csv")\ndf[["adoption", "training_hours"]].describe()\ndf.dropna()[["adoption", "training_hours"]].corr(method="pearson")`}</pre></details>
          </Card>
        )}
        {tab === "chart" && (
          <Card>
            <h2 className="font-semibold">AI adoption by region, 2025 (%, sample data)</h2>
            <div className="mt-4 h-72" aria-hidden>
              <ResponsiveContainer><BarChart data={ROWS} margin={{ left: 0, right: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" /><XAxis dataKey="region" tick={{ fill: "var(--muted)", fontSize: 12 }} />
                <YAxis unit="%" tick={{ fill: "var(--muted)", fontSize: 12 }} /><Tooltip contentStyle={{ background: "var(--elevated)", border: "1px solid var(--line)" }} />
                <Bar dataKey="adoption" name="Adoption" fill="var(--primary)" radius={[4, 4, 0, 0]} />
              </BarChart></ResponsiveContainer>
            </div>
            <table className="mt-4 w-full text-left text-sm"><caption className="sr-only">Chart data: adoption percent by region</caption>
              <thead className="text-xs uppercase text-muted"><tr><th scope="col">Region</th><th scope="col">Adoption (%)</th></tr></thead>
              <tbody>{ROWS.map((x) => <tr key={x.region}><td>{x.region}</td><td>{x.adoption}</td></tr>)}</tbody></table>
          </Card>
        )}
      </div>
    </div>
  );
}
