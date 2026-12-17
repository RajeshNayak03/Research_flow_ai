"use client";
import { useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Loader2, Trash2, Upload } from "lucide-react";
import { Button, Card, PageHeader, StateView, Tabs, Toast, cx, inputCls } from "@/components/ui";
import {
  analyseDataset, datasetTest, datasetTrend, deleteDataset, getDataset, getDatasets, getProjects, runSql, summariseDataset, uploadDataset,
  type Dataset, type DatasetSummary, type TestResult, type Trend,
} from "@/lib/api";
import { useToast } from "@/lib/use-toast";

const fmt = (x: number | null | undefined, d = 3) => (x == null ? "–" : Number.isInteger(x) ? String(x) : x.toFixed(d));
const fmtP = (p: number | null | undefined) => (p == null ? "–" : p < 0.001 ? "< 0.001" : p.toFixed(3));
const pText = (p: number | null | undefined) => (p != null && p < 0.001 ? "p < 0.001" : `p = ${fmtP(p)}`);

function Code({ code }: { code: string }) {
  return (
    <details className="mt-4 text-sm"><summary className="cursor-pointer font-medium">Show code</summary>
      <pre className="mt-2 overflow-x-auto rounded-lg bg-surface-2 p-3 font-mono text-xs">{code}</pre></details>
  );
}
const Th = ({ children }: { children: ReactNode }) => <th scope="col" className="px-3 py-2">{children}</th>;
const Td = ({ children, className }: { children: ReactNode; className?: string }) => <td className={cx("px-3 py-2", className)}>{children}</td>;

type Tab = "preview" | "stats" | "corr" | "trend" | "outliers" | "test";

export default function DataAnalysis() {
  const qc = useQueryClient();
  const [toast, show] = useToast();
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const [chosen, setChosen] = useState("");
  const pid = chosen || projects.data?.[0]?.id || "";
  const list = useQuery({ queryKey: ["datasets", pid], queryFn: () => getDatasets(pid), enabled: !!pid });
  const [picked, setPicked] = useState("");
  const did = list.data?.some((d) => d.id === picked) ? picked : list.data?.[0]?.id ?? "";
  const ds = useQuery({ queryKey: ["dataset", did], queryFn: () => getDataset(did), enabled: !!did });

  const upload = useMutation({
    mutationFn: (f: File) => uploadDataset(pid, f),
    onSuccess: (d) => { setPicked(d.id); qc.invalidateQueries({ queryKey: ["datasets", pid] }); show(`${d.filename}: ${d.profile.rows} rows`); },
    onError: (e) => show((e as Error).message),
  });
  const remove = useMutation({
    mutationFn: (id: string) => deleteDataset(id),
    onSuccess: () => { setPicked(""); qc.invalidateQueries({ queryKey: ["datasets", pid] }); },
    onError: (e) => show((e as Error).message),
  });

  if (projects.isLoading) return <StateView state="loading" />;
  if (!pid) return <StateView state="empty" action={<p className="text-sm text-muted">Create a project first, then upload a dataset to it.</p>} />;

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Data analysis" sub="Upload a CSV, TSV, Excel or JSON file. Statistics, tests and charts are computed in Python on the server, never written by a model. Each result shows the code that produced it."
        actions={<label className="flex items-center gap-2 text-sm"><span className="text-muted">Project</span>
          <select className={inputCls} value={pid} onChange={(e) => { setChosen(e.target.value); setPicked(""); }}>{projects.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>} />

      <Card className="mb-4 flex flex-wrap items-center gap-3">
        <label className={cx("inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-lg bg-primary px-4 text-sm font-medium text-white", upload.isPending && "opacity-60")}>
          {upload.isPending ? <Loader2 className="size-4 animate-spin" /> : <Upload className="size-4" />}Upload dataset
          <input type="file" className="sr-only" accept=".csv,.tsv,.xlsx,.json" disabled={upload.isPending}
            onChange={(e) => { const f = e.target.files?.[0]; if (f) upload.mutate(f); e.target.value = ""; }} />
        </label>
        {!!list.data?.length && (
          <label className="flex items-center gap-2 text-sm"><span className="text-muted">Dataset</span>
            <select className={inputCls} value={did} onChange={(e) => setPicked(e.target.value)}>
              {list.data.map((d) => <option key={d.id} value={d.id}>{d.filename} ({d.profile.rows} rows)</option>)}</select></label>
        )}
        {did && <Button variant="secondary" aria-label="Delete this dataset" onClick={() => remove.mutate(did)}><Trash2 className="size-4" /></Button>}
        <p className="text-xs text-muted">Up to 25 MB. Files stay on this server. Models never see the rows: the optional summary sees the computed numbers, and a SQL question sees table and column names.</p>
      </Card>

      {list.isLoading || (did && ds.isLoading) ? <StateView state="loading" /> : !ds.data ? (
        <Card><p className="text-sm text-muted">No datasets in this project yet.</p></Card>
      ) : <DatasetView key={ds.data.id} d={ds.data} />}
      {!!list.data?.length && <SqlPanel key={pid} pid={pid} />}
      <Toast message={toast} />
    </div>
  );
}

/* SQL over every dataset of the project (workflow §11). The query always runs here, read-only; a model only writes it. */
function SqlPanel({ pid }: { pid: string }) {
  const [question, setQuestion] = useState("");
  const [query, setQuery] = useState("");
  const run = useMutation({ mutationFn: (b: { query?: string; question?: string }) => runSql(pid, b), onSuccess: (r) => setQuery(r.query) });
  const r = run.data;
  return (
    <Card className="mt-6 flex flex-col gap-3">
      <h2 className="font-semibold">SQL</h2>
      <p className="text-sm text-muted">Each dataset of this project is a table named after its file{r && <>: {Object.entries(r.tables).map(([t, f]) => <code key={t} className="mx-1" title={f}>{t}</code>)}</>}. Queries are read-only, stop after a few seconds, and return up to 1,000 rows.</p>
      <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); if (question.trim()) run.mutate({ question }); }}>
        <label className="sr-only" htmlFor="sql-question">Ask in words</label>
        <input id="sql-question" className={cx(inputCls, "min-w-64 flex-1")} placeholder="Ask in words, e.g. total amount per region" value={question} onChange={(e) => setQuestion(e.target.value)} />
        <Button variant="secondary" disabled={run.isPending || !question.trim()}>Write the query</Button>
      </form>
      <label className="text-sm font-medium" htmlFor="sql-query">Query</label>
      <textarea id="sql-query" className={cx(inputCls, "min-h-28 font-mono text-sm")} placeholder="SELECT ..." value={query} onChange={(e) => setQuery(e.target.value)} />
      <div className="flex items-center gap-3">
        <Button disabled={run.isPending || !query.trim()} onClick={() => run.mutate({ query })}>{run.isPending && <Loader2 className="size-4 animate-spin" />}Run</Button>
        {r?.model && <span className="text-xs text-muted">Query written by {r.model} from table and column names. Check it before relying on the result.</span>}
      </div>
      {run.error && <p role="alert" className="text-sm text-danger">{run.error.message}</p>}
      {r?.error && <p role="alert" className="text-sm text-danger">{r.error}</p>}
      {r && !r.error && (
        <div className="overflow-x-auto rounded-lg border border-line">
          <table className="w-full text-left text-sm"><caption className="sr-only">Query result</caption>
            <thead className="text-xs uppercase tracking-wider text-muted"><tr>{r.columns.map((c, i) => <th key={i} scope="col" className="px-3 py-2">{c}</th>)}</tr></thead>
            <tbody className="divide-y divide-line">{r.rows.map((row, i) => <tr key={i}>{row.map((v, j) => <td key={j} className="px-3 py-1.5 tabular-nums">{v === null ? <span className="text-muted">null</span> : String(v)}</td>)}</tr>)}</tbody>
          </table>
          <p className="border-t border-line px-3 py-2 text-xs text-muted">{r.rows.length} row{r.rows.length === 1 ? "" : "s"}{r.truncated && " (first 1,000 shown)"}</p>
        </div>
      )}
    </Card>
  );
}

function DatasetView({ d }: { d: Dataset }) {
  const [tab, setTab] = useState<Tab>("preview");
  const an = useQuery({ queryKey: ["analysis", d.id], queryFn: () => analyseDataset(d.id), enabled: tab === "stats" || tab === "corr" || tab === "outliers" });
  const cols = d.profile.columns;
  const preview = d.profile.preview ?? [];
  return (
    <>
      <Tabs label="Analysis views" value={tab} onChange={setTab} tabs={[
        { id: "preview", label: "Preview and schema" }, { id: "stats", label: "Statistics" }, { id: "corr", label: "Correlations" },
        { id: "trend", label: "Trend" }, { id: "outliers", label: "Outliers" }, { id: "test", label: "Compare groups" },
      ]} />
      <div className="mt-4" role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === "preview" && (
          <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
            <Card className="overflow-x-auto p-0"><table className="w-full text-left text-sm"><caption className="sr-only">First {preview.length} rows</caption>
              <thead className="text-xs uppercase tracking-wider text-muted"><tr>{cols.map((c) => <Th key={c.name}>{c.name}</Th>)}</tr></thead>
              <tbody className="divide-y divide-line">{preview.map((row, i) => <tr key={i}>{cols.map((c) => <Td key={c.name}>{row[c.name] ?? <span className="italic text-muted">missing</span>}</Td>)}</tr>)}</tbody></table>
              <p className="px-3 py-2 text-xs text-muted">First {preview.length} of {d.profile.rows} rows.</p></Card>
            <Card><h2 className="font-semibold">Schema</h2>
              <dl className="mt-2 space-y-1 text-sm">{cols.map((c) => <div key={c.name} className="flex justify-between gap-2"><dt className="truncate font-mono text-xs">{c.name}</dt>
                <dd className="shrink-0 text-muted">{c.kind}{c.missing ? `, ${c.missing} missing` : ""}</dd></div>)}</dl>
              <p className="mt-3 text-sm">{d.profile.rows} rows · {cols.length} columns · {d.profile.duplicate_rows} duplicate row{d.profile.duplicate_rows === 1 ? "" : "s"}</p>
              {!!d.profile.check.length && <><h3 className="mt-4 text-sm font-semibold">Worth checking</h3>
                <ul className="mt-1 space-y-2 text-sm">{d.profile.check.map((c, i) => <li key={i}><span className="font-mono text-xs">{c.column}</span>: {c.issue}</li>)}</ul></>}
            </Card>
          </div>
        )}
        {(tab === "stats" || tab === "corr" || tab === "outliers") && (an.isLoading ? <StateView state="loading" /> : an.error ? <StateView state="error" /> : an.data && (<>
          {tab === "stats" && <Card className="overflow-x-auto">
            <table className="w-full text-left text-sm"><caption className="mb-2 text-left font-semibold">Numeric columns</caption>
              <thead className="text-xs uppercase tracking-wider text-muted"><tr><Th>Column</Th><Th>n</Th><Th>Missing</Th><Th>Mean</Th><Th>SD</Th><Th>Min</Th><Th>Q1</Th><Th>Median</Th><Th>Q3</Th><Th>Max</Th></tr></thead>
              <tbody className="divide-y divide-line">{an.data.describe.numeric.map((s) => <tr key={s.column}><th scope="row" className="px-3 py-2 font-medium">{s.column}</th>
                <Td>{s.count}</Td><Td>{s.missing}</Td><Td>{fmt(s.mean)}</Td><Td>{fmt(s.std)}</Td><Td>{fmt(s.min)}</Td><Td>{fmt(s.q1)}</Td><Td>{fmt(s.median)}</Td><Td>{fmt(s.q3)}</Td><Td>{fmt(s.max)}</Td></tr>)}</tbody></table>
            {!an.data.describe.numeric.length && <p className="text-sm text-muted">No numeric columns.</p>}
            {!!an.data.describe.categorical.length && <div className="mt-6 grid gap-4 md:grid-cols-2">{an.data.describe.categorical.map((c) => (
              <table key={c.column} className="w-full text-left text-sm"><caption className="mb-1 text-left font-semibold">{c.column}: most common values</caption>
                <tbody className="divide-y divide-line">{c.top.map((t, i) => <tr key={i}><Td>{String(t.value)}</Td><Td className="text-right">{t.count}</Td></tr>)}</tbody></table>))}</div>}
            <Code code={an.data.describe.code} />
          </Card>}
          {tab === "corr" && <Card className="overflow-x-auto">
            <table className="w-full text-left text-sm"><caption className="mb-2 text-left font-semibold">Pearson correlations, strongest first</caption>
              <thead className="text-xs uppercase tracking-wider text-muted"><tr><Th>Variable A</Th><Th>Variable B</Th><Th>r</Th><Th>p</Th><Th>n</Th></tr></thead>
              <tbody className="divide-y divide-line">{an.data.correlations.pairs.map((p) => <tr key={p.a + p.b}><Td>{p.a}</Td><Td>{p.b}</Td><Td className="font-medium">{fmt(p.r, 2)}</Td><Td>{fmtP(p.p)}</Td><Td>{p.n}</Td></tr>)}</tbody></table>
            {!an.data.correlations.pairs.length && <p className="text-sm text-muted">Needs at least two numeric columns with 3 or more paired values.</p>}
            <p className="mt-3 text-sm text-muted">{an.data.correlations.note}</p>
            <Code code={an.data.correlations.code} />
          </Card>}
          {tab === "outliers" && <Card className="overflow-x-auto">
            <table className="w-full text-left text-sm"><caption className="mb-2 text-left font-semibold">Values outside 1.5 × IQR</caption>
              <thead className="text-xs uppercase tracking-wider text-muted"><tr><Th>Column</Th><Th>Below</Th><Th>Above</Th><Th>Outliers</Th><Th>Row numbers (first 10)</Th></tr></thead>
              <tbody className="divide-y divide-line">{an.data.outliers.columns.map((o) => <tr key={o.column}><Td>{o.column}</Td><Td>{fmt(o.low)}</Td><Td>{fmt(o.high)}</Td><Td>{o.count}</Td><Td>{o.rows.map((r) => r + 1).join(", ") || "–"}</Td></tr>)}</tbody></table>
            <p className="mt-3 text-sm text-muted">An outlier is a value to look at, not an error to delete.</p>
            <Code code={an.data.outliers.code} />
          </Card>}
        </>))}
        {tab === "trend" && <TrendPanel d={d} />}
        {tab === "test" && <TestPanel d={d} />}
        <SummaryPanel id={d.id} />
      </div>
    </>
  );
}

function TrendPanel({ d }: { d: Dataset }) {
  const dates = d.profile.columns.filter((c) => c.kind === "datetime").map((c) => c.name);
  const nums = d.profile.columns.filter((c) => c.kind === "numeric").map((c) => c.name);
  const [date, setDate] = useState(dates[0] ?? "");
  const [value, setValue] = useState(nums[0] ?? "");
  const run = useMutation<Trend, Error>({ mutationFn: () => datasetTrend(d.id, date, value) });
  if (!dates.length || !nums.length) return <Card><p className="text-sm text-muted">A trend needs a date column and a numeric column. This dataset has {dates.length} date and {nums.length} numeric column(s).</p></Card>;
  const t = run.data;
  return (
    <Card>
      <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); run.mutate(); }}>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Date</span><select className={inputCls} value={date} onChange={(e) => setDate(e.target.value)}>{dates.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Value</span><select className={inputCls} value={value} onChange={(e) => setValue(e.target.value)}>{nums.map((c) => <option key={c}>{c}</option>)}</select></label>
        <Button type="submit" disabled={run.isPending}>Show trend</Button>
      </form>
      {run.error && <p className="mt-3 text-sm text-danger">{run.error.message}</p>}
      {t && <>
        <h2 className="mt-4 font-semibold">Mean {t.value} per {t.period}</h2>
        <div className="mt-2 h-72" aria-hidden>
          <ResponsiveContainer width="100%" height="100%"><LineChart data={t.points} margin={{ left: 0, right: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" /><XAxis dataKey="t" tick={{ fill: "var(--muted)", fontSize: 12 }} />
            <YAxis tick={{ fill: "var(--muted)", fontSize: 12 }} /><Tooltip contentStyle={{ background: "var(--elevated)", border: "1px solid var(--line)" }} />
            <Line dataKey="mean" name={t.value} stroke="var(--primary)" strokeWidth={2} dot={t.points.length < 40} />
          </LineChart></ResponsiveContainer>
        </div>
        <p className="mt-3 text-sm">Linear fit over {t.n} rows: change of <strong>{fmt(t.slope_per_year)}</strong> per year, R² = {fmt(t.r2, 2)}, {pText(t.p)}.</p>
        <details className="mt-2 text-sm"><summary className="cursor-pointer">Chart data as a table</summary>
          <table className="mt-2 text-left text-sm"><thead className="text-xs uppercase text-muted"><tr><Th>{t.period}</Th><Th>Mean {t.value}</Th></tr></thead>
            <tbody>{t.points.map((p) => <tr key={p.t}><Td>{p.t}</Td><Td>{fmt(p.mean)}</Td></tr>)}</tbody></table></details>
        <Code code={t.code} />
      </>}
    </Card>
  );
}

function TestPanel({ d }: { d: Dataset }) {
  const nums = d.profile.columns.filter((c) => c.kind === "numeric").map((c) => c.name);
  // Two-valued categories first, since the t-test needs exactly 2 groups.
  const cats = d.profile.columns.filter((c) => c.kind === "categorical").sort((a, b) => Number(b.unique === 2) - Number(a.unique === 2)).map((c) => c.name);
  const [kind, setKind] = useState<"ttest" | "chi2">(nums.length ? "ttest" : "chi2");
  const [column, setColumn] = useState("");
  const [group, setGroup] = useState("");
  const options = kind === "ttest" ? nums : cats;
  const col = options.includes(column) ? column : options[0] ?? "";
  const grp = cats.includes(group) && group !== col ? group : cats.find((c) => c !== col) ?? "";
  const run = useMutation<TestResult, Error>({ mutationFn: () => datasetTest(d.id, kind, col, grp) });
  const r = run.data;
  return (
    <Card>
      <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); run.mutate(); }}>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Test</span>
          <select className={inputCls} value={kind} onChange={(e) => { setKind(e.target.value as "ttest" | "chi2"); run.reset(); }}>
            <option value="ttest">Welch t-test (numeric value, 2 groups)</option><option value="chi2">Chi-square (two categories)</option></select></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">{kind === "ttest" ? "Value" : "Category A"}</span>
          <select className={inputCls} value={col} onChange={(e) => setColumn(e.target.value)}>{options.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">{kind === "ttest" ? "Group by" : "Category B"}</span>
          <select className={inputCls} value={grp} onChange={(e) => setGroup(e.target.value)}>{cats.filter((c) => c !== col).map((c) => <option key={c}>{c}</option>)}</select></label>
        <Button type="submit" disabled={run.isPending || !col || !grp}>Run test</Button>
      </form>
      {(!col || !grp) && <p className="mt-3 text-sm text-muted">This test needs {kind === "ttest" ? "a numeric column and a category column" : "two category columns"}.</p>}
      {run.error && <p className="mt-3 text-sm text-danger">{run.error.message}</p>}
      {r && <div className="mt-4 text-sm">
        {r.kind === "ttest" && <>
          <table className="text-left"><thead className="text-xs uppercase text-muted"><tr><Th>{r.group}</Th><Th>n</Th><Th>Mean {r.column}</Th><Th>SD</Th></tr></thead>
            <tbody>{r.groups?.map((g) => <tr key={String(g.group)}><Td>{String(g.group)}</Td><Td>{g.n}</Td><Td>{fmt(g.mean)}</Td><Td>{fmt(g.std)}</Td></tr>)}</tbody></table>
          <p className="mt-3">t = <strong>{fmt(r.t)}</strong>, <strong>{pText(r.p)}</strong></p>
        </>}
        {r.kind === "chi2" && r.table && <>
          <table className="text-left"><thead className="text-xs uppercase text-muted"><tr><Th>{r.column} \ {r.group}</Th>{r.table.cols.map((c) => <Th key={String(c)}>{String(c)}</Th>)}</tr></thead>
            <tbody>{r.table.rows.map((row, i) => <tr key={String(row)}><Td className="font-medium">{String(row)}</Td>{r.table!.counts[i].map((n, j) => <Td key={j}>{n}</Td>)}</tr>)}</tbody></table>
          <p className="mt-3">χ² = <strong>{fmt(r.chi2)}</strong>, df = {r.dof}, <strong>{pText(r.p)}</strong></p>
        </>}
        {r.warnings.map((w, i) => <p key={i} className="mt-2 rounded-lg bg-surface-2 p-2">{w}</p>)}
        <p className="mt-2 text-muted">A small p-value says the difference is unlikely to be chance alone; it says nothing about cause or size.</p>
        <Code code={r.code} />
      </div>}
    </Card>
  );
}

function SummaryPanel({ id }: { id: string }) {
  const run = useMutation<DatasetSummary, Error>({ mutationFn: () => summariseDataset(id) });
  return (
    <Card className="mt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-semibold">Plain-language summary</h2>
        <Button variant="secondary" onClick={() => run.mutate()} disabled={run.isPending}>{run.isPending && <Loader2 className="size-4 animate-spin" />}Write summary</Button>
      </div>
      <p className="mt-1 text-xs text-muted">Written by the local model from the computed numbers only. A summary that uses any number that wasn&apos;t computed is not shown.</p>
      <div aria-live="polite">
        {run.error && <p className="mt-3 text-sm text-danger">{run.error.message}</p>}
        {run.data?.summary && <p className="mt-3 text-sm">{run.data.summary}</p>}
        {run.data?.rejected && <p className="mt-3 text-sm">{run.data.message} <span className="text-muted">Numbers it made up: {run.data.unknown_numbers?.join(", ")}</span></p>}
      </div>
    </Card>
  );
}
