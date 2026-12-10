"use client";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, PageHeader, PreviewNote, Skeleton } from "@/components/ui";
import { getUsage } from "@/lib/mock-api";

export default function Usage() {
  const { data } = useQuery({ queryKey: ["usage"], queryFn: getUsage });
  const total = data?.reduce((a, d) => ({ quick: a.quick + d.quick, deep: a.deep + d.deep, tokens: a.tokens + d.tokens }), { quick: 0, deep: 0, tokens: 0 });
  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Usage" sub="Research tasks and model tokens over the last 7 days." />
      <PreviewNote phase="Phase 3A">Real usage and limits come from the backend; nothing here is measured.</PreviewNote>
      <div className="mb-6 grid grid-cols-3 gap-4">
        {[["Quick answers", total?.quick], ["Deep research runs", total?.deep], ["Tokens (thousands)", total?.tokens]].map(([l, v]) => (
          <Card key={l as string} className="p-4"><p className="text-sm text-muted">{l}</p><p className="mt-1 text-2xl font-semibold">{v ?? <Skeleton className="h-8 w-12" />}</p></Card>
        ))}
      </div>
      <Card>
        <h2 className="font-semibold">Research tasks per day (sample)</h2>
        <div className="mt-4 h-72" aria-hidden>
          {data && <ResponsiveContainer><BarChart data={data}><CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
            <XAxis dataKey="day" tick={{ fill: "var(--muted)", fontSize: 12 }} /><YAxis allowDecimals={false} tick={{ fill: "var(--muted)", fontSize: 12 }} />
            <Tooltip contentStyle={{ background: "var(--elevated)", border: "1px solid var(--line)" }} /><Legend />
            <Bar dataKey="quick" name="Quick" stackId="a" fill="var(--primary)" /><Bar dataKey="deep" name="Deep" stackId="a" fill="var(--link)" />
          </BarChart></ResponsiveContainer>}
        </div>
        {data && <table className="mt-4 w-full text-left text-sm"><caption className="sr-only">Chart data</caption>
          <thead className="text-xs uppercase text-muted"><tr><th scope="col">Day</th><th scope="col">Quick</th><th scope="col">Deep</th><th scope="col">Tokens (k)</th></tr></thead>
          <tbody>{data.map((d) => <tr key={d.day}><td>{d.day}</td><td>{d.quick}</td><td>{d.deep}</td><td>{d.tokens}</td></tr>)}</tbody></table>}
      </Card>
    </div>
  );
}
