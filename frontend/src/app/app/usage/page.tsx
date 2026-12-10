"use client";
import { useQuery } from "@tanstack/react-query";
import { Card, PageHeader, Skeleton } from "@/components/ui";
import { getUsage } from "@/lib/api";

export default function Usage() {
  const { data, error } = useQuery({ queryKey: ["usage"], queryFn: getUsage, refetchInterval: 15000 });
  const g = data?.gemini;
  const count = (provider: string, kind: string) => data?.today.find((r) => r.provider === provider && r.kind === kind)?.requests ?? 0;
  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Usage" sub="Model calls made today (UTC). Token counts are estimates." />
      {error && <p role="alert" className="mb-4 text-sm text-danger">{error.message}</p>}
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <Card className="p-4">
          <p className="text-sm text-muted">Gemini requests today</p>
          {g ? <>
            <p className="mt-1 text-2xl font-semibold">{g.requests_today} <span className="text-base font-normal text-muted">of {g.daily_limit}</span></p>
            <div className="mt-2 h-2 overflow-hidden rounded bg-surface-2" role="meter" aria-valuemin={0} aria-valuemax={g.daily_limit} aria-valuenow={g.requests_today} aria-label="Gemini free daily limit used">
              <div className="h-full rounded bg-primary" style={{ width: `${Math.min(100, (g.requests_today / g.daily_limit) * 100)}%` }} />
            </div>
            <p className="mt-2 text-xs text-muted">{g.configured ? g.model : "No Gemini key set: everything runs locally."}</p>
          </> : <Skeleton className="mt-1 h-8 w-20" />}
        </Card>
        <Card className="p-4">
          <p className="text-sm text-muted">Local answers today</p>
          <p className="mt-1 text-2xl font-semibold">{data ? count("local", "chat") : <Skeleton className="h-8 w-12" />}</p>
          <p className="mt-2 text-xs text-muted">{data?.local.model}</p>
        </Card>
        <Card className="p-4">
          <p className="text-sm text-muted">Embedding batches today</p>
          <p className="mt-1 text-2xl font-semibold">{data ? count("local", "embed") : <Skeleton className="h-8 w-12" />}</p>
          <p className="mt-2 text-xs text-muted">{data?.local.embed_model} · always local</p>
        </Card>
      </div>
      {data && (
        <Card>
          <table className="w-full text-left text-sm"><caption className="mb-2 text-left font-semibold">Today by model</caption>
            <thead className="text-xs uppercase text-muted"><tr><th scope="col">Where</th><th scope="col">Call</th><th scope="col">Requests</th><th scope="col">Tokens (approx.)</th></tr></thead>
            <tbody>{data.today.length === 0 ? <tr><td colSpan={4} className="py-2 text-muted">No model calls yet today.</td></tr>
              : data.today.map((r) => <tr key={r.provider + r.kind}><td>{r.provider === "cloud" ? "Gemini (cloud)" : "On your computer"}</td><td>{r.kind}</td><td>{r.requests}</td><td>{r.approx_tokens}</td></tr>)}</tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
