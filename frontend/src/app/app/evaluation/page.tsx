"use client";
import { useQuery } from "@tanstack/react-query";
import { Badge, Card, PageHeader, StateView } from "@/components/ui";
import { getEvaluation, type EvalRun } from "@/lib/api";

const KIND = { retrieval: "Retrieval", answers: "Answers and abstention", scifact: "SciFact (public set)" } as const;
// Columns shown when a run has them; the rest of each run's numbers stay in its JSON file.
const COLS: [string, string, (v: number) => string][] = [
  ["recall@k", "Recall@k", (v) => v.toFixed(3)], ["mrr", "MRR", (v) => v.toFixed(3)], ["ndcg@k", "nDCG@k", (v) => v.toFixed(3)],
  ["faithfulness", "Faithfulness", (v) => v.toFixed(3)], ["abstention_accuracy", "Abstention accuracy", (v) => v.toFixed(3)],
  ["no_answer_filtered", "No-answer filtered", (v) => `${Math.round(v * 100)}%`], ["label_accuracy", "Label accuracy", (v) => v.toFixed(3)],
  ["latency_ms_p50", "Median latency", (v) => (v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${v.toFixed(v < 10 ? 1 : 0)} ms`)],
];

/** Offline evaluation results (workflow §17): every saved run, with the exact models and prompt version it used. */
export default function Evaluation() {
  const q = useQuery({ queryKey: ["evaluation"], queryFn: getEvaluation });
  if (q.isLoading) return <StateView state="loading" />;
  if (q.error) return <StateView state="error" action={<p className="text-sm text-danger">{q.error.message}</p>} />;
  const runs = q.data?.items ?? [];
  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Evaluation" sub="Saved benchmark runs. Each compares keyword (BM25), dense, hybrid and hybrid+rerank retrieval on the same questions. The bundled benchmark was written by the developer; SciFact is a public set annotated by experts." />
      <p className="mb-4 text-sm text-muted">Current prompt version <code className="font-mono">{q.data?.prompt_version}</code>. Runs made with other prompts show their own version. Judge models are fallible: treat faithfulness and labels as estimates.</p>
      {!runs.length ? <Card><p className="text-sm text-muted">No saved runs. Run <code>python -m ai_engine.evaluation.run_eval --out …</code> and save the file in ai_engine/evaluation/results.</p></Card> : (
        <div className="flex flex-col gap-6">{runs.map((r) => <RunCard key={r.file} r={r} current={q.data!.prompt_version} />)}</div>
      )}
    </div>
  );
}

function RunCard({ r, current }: { r: EvalRun; current: string }) {
  const methods = Object.entries(r.results);
  const cols = COLS.filter(([key]) => methods.some(([, m]) => typeof m[key] === "number"));
  const best = Object.fromEntries(cols.filter(([key]) => key !== "latency_ms_p50").map(([key]) =>
    [key, Math.max(...methods.map(([, m]) => (typeof m[key] === "number" ? (m[key] as number) : -1)))]));
  const size = r.kind === "scifact" ? `${r.claims} claims over ${r.abstracts} abstracts` : `${r.questions} questions${r.no_answer_questions ? ` (${r.no_answer_questions} with no answer in the corpus)` : ""}`;
  return (
    <Card className="overflow-x-auto p-0">
      <div className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3">
        <h2 className="font-semibold">{KIND[r.kind]}</h2><span className="text-sm text-muted">{r.date} · {size} · top {r.k}</span>
        {r.prompt_version && r.prompt_version !== current && <Badge className="border-warn/50 text-warn">older prompts</Badge>}
      </div>
      <table className="w-full min-w-[640px] text-left text-sm">
        <caption className="sr-only">{KIND[r.kind]} results, {r.file}</caption>
        <thead className="text-xs uppercase tracking-wider text-muted"><tr><th scope="col" className="px-4 py-2">Method</th>
          {cols.map(([key, label]) => <th key={key} scope="col" className="px-3 py-2 text-right">{label}</th>)}</tr></thead>
        <tbody className="divide-y divide-line">{methods.map(([name, m]) => (
          <tr key={name}><th scope="row" className="px-4 py-2 font-medium">{name}</th>
            {cols.map(([key, , fmt]) => { const v = m[key]; return (
              <td key={key} className={`px-3 py-2 text-right tabular-nums ${typeof v === "number" && v === best[key] && methods.length > 1 ? "font-semibold text-primary" : ""}`}>
                {typeof v === "number" ? fmt(v) : "–"}</td>); })}</tr>
        ))}</tbody>
      </table>
      <p className="border-t border-line px-4 py-2 text-xs text-muted">
        {[r.embed_model, r.rerank_model, r.device].filter(Boolean).join(" · ")}{r.prompt_version && ` · prompts ${r.prompt_version}`} · <span className="font-mono">{r.file}</span>
        {r.gold_labels && ` · gold labels ${Object.entries(r.gold_labels).map(([k, v]) => `${k} ${v}`).join(", ")}`}</p>
    </Card>
  );
}
