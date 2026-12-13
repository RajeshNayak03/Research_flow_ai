"use client";
import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Sparkles } from "lucide-react";
import { Badge, Button, Card, StateView, cx, inputCls } from "@/components/ui";
import {
  decideScreening, getReview, getScreening, setCriteria, startReview, startScreening,
  type Decision, type Passage, type Prisma, type ScreenItem,
} from "@/lib/api";

const passageHref = (pid: string, p: Passage) =>
  `/app/projects/${pid}/sources/${p.doc_id}?page=${p.page}${p.char_start != null ? `&start=${p.char_start}&end=${p.char_end}` : ""}`;
const DECISION: Record<Decision, string> = { include: "text-success", exclude: "text-danger", unsure: "text-warn" };
const lines = (t: string) => t.split("\n").map((x) => x.trim()).filter(Boolean);

/** Screening against inclusion/exclusion criteria (workflow §9): the model proposes, you decide. */
export function ScreeningPanel({ pid, notify }: { pid: string; notify: (m: string) => void }) {
  const qc = useQueryClient();
  const data = useQuery({
    queryKey: ["screening", pid], queryFn: () => getScreening(pid),
    refetchInterval: (q) => (q.state.data?.items.some((i) => i.screening?.status === "running") ? 2000 : false),
  });
  const [inc, setInc] = useState<string | null>(null);
  const [exc, setExc] = useState<string | null>(null);
  const refresh = () => qc.invalidateQueries({ queryKey: ["screening", pid] });
  const save = useMutation({
    mutationFn: () => setCriteria(pid, { inclusion: lines(inc ?? ""), exclusion: lines(exc ?? "") }),
    onSuccess: () => { setInc(null); setExc(null); refresh(); notify("Criteria saved. The model's earlier decisions were cleared."); },
    onError: (e) => notify((e as Error).message),
  });
  const run = useMutation({
    mutationFn: (redo: boolean) => startScreening(pid, redo),
    onSuccess: (r) => { refresh(); notify(r.started ? `Screening ${r.started} source(s)` : "Every source already has a decision"); },
    onError: (e) => notify((e as Error).message),
  });
  if (data.isLoading) return <StateView state="loading" />;
  if (!data.data) return <StateView state="error" />;
  const { criteria, prisma, items } = data.data;
  const editing = inc !== null || !criteria;
  const running = items.some((i) => i.screening?.status === "running");
  const pending = items.filter((i) => !i.duplicate_of && (!i.screening || i.screening.status === "failed")).length;

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <h2 className="font-semibold">Criteria</h2>
        {editing ? (
          <form className="mt-3 grid gap-3 md:grid-cols-2" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
            <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Include if (one per line)</span>
              <textarea className={cx(inputCls, "min-h-28")} value={inc ?? criteria?.inclusion.join("\n") ?? ""} onChange={(e) => setInc(e.target.value)}
                placeholder={"Peer-reviewed studies of coral reefs\nPublished 2015 or later"} /></label>
            <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Exclude if (one per line)</span>
              <textarea className={cx(inputCls, "min-h-28")} value={exc ?? criteria?.exclusion.join("\n") ?? ""} onChange={(e) => setExc(e.target.value)}
                placeholder={"Laboratory-only studies\nOpinion pieces"} /></label>
            <div className="flex gap-2 md:col-span-2">
              <Button type="submit" disabled={save.isPending || !lines(inc ?? criteria?.inclusion.join("\n") ?? "").length}>Save criteria</Button>
              {criteria && <Button type="button" variant="secondary" onClick={() => { setInc(null); setExc(null); }}>Cancel</Button>}
            </div>
          </form>
        ) : (
          <div className="mt-2 grid gap-4 text-sm md:grid-cols-2">
            <div><p className="font-medium">Include if</p><ul className="mt-1 list-disc pl-5">{criteria.inclusion.map((c) => <li key={c}>{c}</li>)}</ul></div>
            <div><p className="font-medium">Exclude if</p><ul className="mt-1 list-disc pl-5">{criteria.exclusion.length ? criteria.exclusion.map((c) => <li key={c}>{c}</li>) : <li className="text-muted">None</li>}</ul></div>
            <div className="flex flex-wrap gap-2 md:col-span-2">
              <Button variant="secondary" onClick={() => { setInc(criteria.inclusion.join("\n")); setExc(criteria.exclusion.join("\n")); }}>Edit criteria</Button>
              <Button disabled={run.isPending || running} onClick={() => run.mutate(pending === 0)}>
                {running ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}{pending ? `Screen ${pending} source(s)` : "Screen again"}</Button>
            </div>
          </div>
        )}
      </Card>

      <PrismaFlow p={prisma} />

      <Card className="p-0">
        <h2 className="border-b border-line px-4 py-3 font-semibold">Sources</h2>
        {items.length === 0 ? <p className="p-4 text-sm text-muted">No processed sources yet.</p> : (
          <ul className="divide-y divide-line">{items.map((i) => <ScreenRow key={i.doc.id} i={i} pid={pid} all={items} onChange={refresh} notify={notify} />)}</ul>
        )}
        <p className="border-t border-line px-4 py-2 text-xs text-muted">The model sees each source&apos;s most relevant passages, not the full text. A decision it can&apos;t back with a passage, or an exclusion that names none of your criteria, becomes &ldquo;unsure&rdquo;. Your own decisions always win and are kept when screening runs again.</p>
      </Card>
    </div>
  );
}

function ScreenRow({ i, pid, all, onChange, notify }: { i: ScreenItem; pid: string; all: ScreenItem[]; onChange: () => void; notify: (m: string) => void }) {
  const s = i.screening;
  const decide = useMutation({
    mutationFn: (d: Decision | null) => decideScreening(i.doc.id, d),
    onSuccess: onChange, onError: (e) => notify((e as Error).message),
  });
  const dup = i.duplicate_of && all.find((x) => x.doc.id === i.duplicate_of);
  return (
    <li className="flex flex-col gap-2 p-4 sm:flex-row sm:items-start">
      <div className="min-w-0 flex-1 text-sm">
        <Link href={`/app/projects/${pid}/sources/${i.doc.id}`} className="font-medium hover:underline">{i.doc.title}</Link>
        {dup ? <p className="text-xs text-muted">Removed as a duplicate of &ldquo;{dup.doc.title}&rdquo; ({i.duplicate_reason?.toLowerCase()}).</p> : s?.status === "running" ? (
          <p className="text-xs text-muted">Screening…</p>
        ) : s?.status === "failed" ? <p className="text-xs text-danger">{s.error}</p> : s?.decision ? (
          <p className="text-xs"><span className={cx("font-medium capitalize", DECISION[s.decision])}>{s.decision}</span>
            <span className="text-muted"> · {s.by === "user" ? "your decision" : "suggested by the model"}{s.criterion ? ` · ${s.criterion}` : ""}{s.reason ? `: ${s.reason}` : ""}</span>
            {s.evidence && <> · <Link className="text-primary underline" href={passageHref(pid, s.evidence)} title={s.evidence.text}>passage, p. {s.evidence.page}</Link></>}
            {s.by === "user" && s.model?.decision && <span className="text-muted"> (model suggested {s.model.decision})</span>}</p>
        ) : <p className="text-xs text-muted">Not screened</p>}
      </div>
      {!dup && (
        <div className="flex shrink-0 gap-1" role="group" aria-label={`Decision for ${i.doc.title}`}>
          {(["include", "exclude", "unsure"] as Decision[]).map((d) => (
            <Button key={d} variant={s?.by === "user" && s.decision === d ? "primary" : "secondary"} className="capitalize" disabled={decide.isPending}
              aria-pressed={s?.by === "user" && s.decision === d} onClick={() => decide.mutate(s?.by === "user" && s.decision === d ? null : d)}>{d}</Button>
          ))}
        </div>
      )}
    </li>
  );
}

function PrismaFlow({ p }: { p: Prisma }) {
  const box = "rounded-lg border border-line bg-surface p-3 text-sm";
  return (
    <Card>
      <h2 className="font-semibold">PRISMA flow</h2>
      <div className="mt-3 grid gap-2 md:grid-cols-[1fr_1fr]" aria-label="PRISMA flow counts">
        <div className={box}><strong>{p.identified}</strong> records identified
          <span className="block text-xs text-muted">{p.identified_by.databases} from paper databases · {p.identified_by.web} from the web · {p.identified_by.uploads} uploaded</span></div>
        <div className={box}><strong>{p.duplicates + p.not_retrieved}</strong> removed before screening
          <span className="block text-xs text-muted">{p.duplicates} duplicate(s) · {p.not_retrieved} could not be processed</span></div>
        <div className={box}><strong>{p.screened}</strong> records screened
          <span className="block text-xs text-muted">{p.unsure} unsure · {p.not_screened} not screened yet</span></div>
        <div className={box}><strong>{p.excluded}</strong> excluded
          <span className="block text-xs text-muted">{Object.entries(p.excluded_by).map(([r, n]) => `${r}: ${n}`).join(" · ") || "No exclusions"}</span></div>
        <div className={cx(box, "md:col-span-2 border-primary/40")}><strong>{p.included}</strong> included in the review</div>
      </div>
      <p className="mt-2 text-xs text-muted">Screening here is on titles and the most relevant passages; there is no separate full-text eligibility stage.</p>
    </Card>
  );
}

/** Themes across sources and the gaps between them. Groups come from passage embeddings; the model only names them. */
export function ThemesPanel({ pid, notify }: { pid: string; notify: (m: string) => void }) {
  const qc = useQueryClient();
  const review = useQuery({
    queryKey: ["review", pid], queryFn: () => getReview(pid),
    refetchInterval: (q) => (q.state.data?.status === "running" ? 2000 : false),
  });
  const run = useMutation({
    mutationFn: () => startReview(pid),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["review", pid] }),
    onError: (e) => notify((e as Error).message),
  });
  const r = review.data;
  const byId = new Map((r?.evidence ?? []).map((e) => [e.evidence_id, e]));
  const running = r?.status === "running";
  return (
    <div className="flex flex-col gap-6">
      <Card className="flex flex-wrap items-center gap-3">
        <p className="mr-auto text-sm text-muted">Uses the sources you included in screening, or every non-duplicate source if none are included yet.</p>
        <Button disabled={running || run.isPending} onClick={() => run.mutate()}>
          {running ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}{r?.status === "done" ? "Find themes again" : "Find themes"}</Button>
      </Card>
      {review.isLoading ? <StateView state="loading" /> : !r ? null : running ? (
        <p className="text-sm text-muted" aria-live="polite">Reading {r.sources} sources…</p>
      ) : r.status === "failed" ? <p className="text-sm text-danger">{r.error}</p> : (<>
        <section aria-labelledby="themes-h">
          <h2 id="themes-h" className="mb-2 font-semibold">Themes across {r.sources} sources</h2>
          {!r.themes?.length ? <Card className="text-sm text-muted">No topic was shared by two or more sources.</Card> : (
            <div className="grid gap-4 md:grid-cols-2">{r.themes.map((t, n) => (
              <Card key={n}>
                <h3 className="font-medium"><Badge className="mr-2">Theme {n + 1}</Badge>{t.name}</h3>
                {t.summary ? <p className="mt-2 text-sm">{t.summary.replace(/\s*\[E\d+(?:,\s*E\d+)*\]/g, "")}</p>
                  : <p className="mt-2 text-sm italic text-muted">No summary could be checked against its passages.</p>}
                <ul className="mt-3 flex flex-col gap-1 text-xs">{t.evidence_ids.map((id) => { const e = byId.get(id); return e && (
                  <li key={id}><Link className="text-primary hover:underline" href={passageHref(pid, e)} title={e.text}>{e.title}, p. {e.page}</Link></li>); })}</ul>
              </Card>))}</div>
          )}
        </section>
        <section aria-labelledby="gaps-h">
          <h2 id="gaps-h" className="mb-2 font-semibold">Possible research gaps</h2>
          <Card>
            {!r.gaps?.length ? <p className="text-sm text-muted">No gaps suggested.</p> : (
              <ul className="flex flex-col gap-3 text-sm">{r.gaps.map((g, i) => (
                <li key={i}><p>{g.gap}</p><p className="text-xs text-muted">{g.why} (from theme {g.themes.join(", ")})</p></li>))}</ul>
            )}
            <p className="mt-3 text-xs text-muted">Suggested by the model from the themes above, in the {r.sources} sources searched. A gap means these sources don&apos;t cover it, not that no research exists.</p>
          </Card>
        </section>
      </>)}
    </div>
  );
}
