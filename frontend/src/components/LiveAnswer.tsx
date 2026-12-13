"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Cloud, Copy, Cpu, Loader2, Pencil, RotateCcw, Square } from "lucide-react";
import { Badge, Button, Card, StateView, Toast, cx, inputCls } from "@/components/ui";
import { LOW_OCR, chat, getDocuments, type ChatResult, type Citation, type FactVerdict, type Verdict } from "@/lib/api";
import { useApp, type Session } from "@/lib/store";
import { useToast } from "@/lib/use-toast";
import { BookmarkButton, FeedbackBar } from "@/components/Workspace";

type Meta = Pick<ChatResult, "provider" | "model" | "fallback" | "fallback_reason">;

/** Streams a real answer from POST /chat once, then shows the saved result from the session. */
export function LiveAnswer({ session }: { session: Session }) {
  const update = useApp((s) => s.updateSession);
  const [stage, setStage] = useState("Starting");
  const [text, setText] = useState("");
  const [meta, setMeta] = useState<Meta | null>(null);
  const [rewritten, setRewritten] = useState("");
  const ctrl = useRef<AbortController | null>(null);

  useEffect(() => {
    if (session.status !== "running") return;
    const c = new AbortController();
    ctrl.current = c;
    setText(""); setMeta(null);
    (async () => {
      if (session.attachments.length) {
        setStage("Processing your documents");
        for (;;) { // wait for newly uploaded files; ready or failed both end the wait
          const docs = (await getDocuments(session.projectId)).filter((d) => session.attachments.includes(d.id));
          if (docs.every((d) => d.status === "ready" || d.status === "failed")) break;
          if (c.signal.aborted) return;
          await new Promise((r) => setTimeout(r, 1000));
        }
      }
      setStage("Searching your documents");
      await chat({ project_id: session.projectId, message: session.question, mode: session.mode === "document" ? "document" : "quick",
        document_ids: session.attachments.length ? session.attachments : undefined }, (e) => {
        if (e.event === "query.rewritten") setRewritten(e.data.question);
        if (e.event === "retrieval.completed") setStage(e.data.passages.length ? `Found ${e.data.passages.length} relevant passages · writing the answer` : "No document passages used · writing the answer");
        if (e.event === "model.selected") setMeta(e.data as Meta);
        if (e.event === "report.delta") setText((t) => t + e.data.text);
        if (e.event === "job.completed") update(session.id, { status: "completed", result: e.data });
        if (e.event === "job.failed") update(session.id, { status: "failed", error: e.data.error });
      }, c.signal);
    })().catch((err) => { if (!c.signal.aborted) update(session.id, { status: "failed", error: (err as Error).message }); });
    return () => c.abort();
    // Run once per (re)start of this session.
  }, [session.status, session.id]);

  const retry = () => update(session.id, { status: "running", result: undefined, error: undefined });

  if (session.status === "failed") {
    return <StateView state="error" action={<><p className="text-sm text-danger">{session.error}</p>
      <Button variant="secondary" onClick={retry}><RotateCcw className="size-4" /> Try again</Button></>} />;
  }
  if (session.status === "cancelled") {
    return <StateView state="cancelled" action={<Button variant="secondary" onClick={retry}><RotateCcw className="size-4" /> Run again</Button>} />;
  }

  const r = session.result;
  return (
    <div className="flex flex-col gap-4">
      {!r && (
        <Card className="flex items-center justify-between gap-3">
          <span className="flex items-center gap-2 text-sm" aria-live="polite"><Loader2 className="size-4 animate-spin text-primary" /> {stage}</span>
          <Button variant="secondary" onClick={() => { ctrl.current?.abort(); update(session.id, { status: "cancelled" }); }}><Square className="size-4" /> Cancel</Button>
        </Card>
      )}
      {(r?.standalone || rewritten) && <p className="text-sm text-muted">Understood with the earlier conversation as: “{r?.standalone || rewritten}”</p>}
      <ResultView r={r} body={r?.answer ?? text} meta={r ?? meta} question={session.question} projectId={session.projectId}
        feedback={r?.message_id ? { target_type: "message", target_id: r.message_id } : undefined} />
      {r && <FollowUp session={session} />}
    </div>
  );
}

/** A finished (or streaming) answer: text with citation buttons, claim checks, limitations and sources. */
/** edit: research reports only; lets the user change or remove a claim (it is then re-checked on request). */
export function ResultView({ r, body, meta, question, projectId, feedback, edit }: { r?: ChatResult | null; body: string; meta: Meta | null; question: string; projectId: string;
  feedback?: { target_type: "message" | "run"; target_id: string }; edit?: { busy: boolean; save: (i: number, text: string) => void } }) {
  const [active, setActive] = useState<number | null>(null);
  const [toast, show] = useToast();
  const m = meta;
  const cites = r?.citations ?? [];
  const byN = new Map(cites.map((c) => [c.n, c]));
  const focus = (n: number) => { setActive(n); document.getElementById(`source-${n}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); };

  return (
    <>
      {(body || r) && (
        <Card>
          {m && <ModelBadge meta={m} />}
          <div className="max-w-[72ch] whitespace-pre-wrap text-[17px] leading-[1.7]">
            {body.split(/(\[\d+\])/).map((part, i) => {
              const n = Number(part.match(/^\[(\d+)\]$/)?.[1]);
              const c = byN.get(n);
              if (!c) return <span key={i}>{part}</span>;
              return <button key={i} onClick={() => setActive(n)} aria-label={`Citation ${n}: ${c.filename}, page ${c.page}`}
                className={cx("mx-0.5 inline-grid h-6 min-w-6 place-items-center rounded px-1 align-baseline text-xs font-semibold",
                  active === n ? "bg-primary text-primary-ink" : "bg-highlight text-primary hover:bg-primary hover:text-primary-ink")}>{n}</button>;
            })}
          </div>
          {r && (
            <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-line pt-4">
              <Button variant="secondary" onClick={() => navigator.clipboard.writeText(toMarkdown(question, r)).then(() => show("Answer copied with sources"))}><Copy className="size-4" /> Copy</Button>
              {r.status === "uncited" && <span className="text-sm text-warn">The model gave no valid citation, so this answer is not grounded in your documents.</span>}
              {r.status === "general" && <span className="text-sm text-muted">No documents in this project yet: general answer without sources.</span>}
              {r.status === "partial" && <span className="text-sm text-warn">Some claims could not be verified; see the claim checks below.</span>}
              {feedback && <FeedbackBar target={feedback} />}
            </div>
          )}
        </Card>
      )}
      {r?.verdict && (
        <Card className="p-0">
          <div className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3">
            <h2 className="font-semibold">Fact check</h2>
            <Badge className={cx("capitalize", FACT[r.verdict])}>{r.verdict}</Badge>
          </div>
          {(r.evidence ?? []).length === 0 ? <p className="p-4 text-sm text-muted">No passage in the searched sources supports or contradicts this claim.</p> : (
            <ul className="divide-y divide-line">
              {r.evidence!.map((e) => (
                <li key={e.citation} className="flex items-start gap-3 p-4 text-sm">
                  <Cite n={e.citation} onClick={focus} />
                  <span className="min-w-0 flex-1">{e.rationale}</span>
                  <Badge className={cx("shrink-0 capitalize", e.relation === "supports" ? FACT.supported : FACT.contradicted)}>{e.relation}</Badge>
                </li>
              ))}
            </ul>
          )}
          <p className="border-t border-line px-4 py-2 text-xs text-muted">Labels come from a model reading each passage, then fixed rules. They are a signal, not proof: open the passages to check.</p>
        </Card>
      )}
      {r && (r.contradictions ?? []).length > 0 && (
        <Card className="p-0">
          <h2 className="border-b border-line px-4 py-3 font-semibold">Where sources disagree ({r.contradictions!.length})</h2>
          <ul className="divide-y divide-line">
            {r.contradictions!.map((c, i) => (
              <li key={i} className="p-4">
                <p className="font-medium">{c.topic}</p>
                <ul className="mt-2 flex flex-col gap-1.5 text-sm">
                  {c.sides.map((s) => <li key={s.citation} className="flex items-start gap-2"><Cite n={s.citation} onClick={focus} />
                    <span><span className="text-muted">{byN.get(s.citation)?.filename}: </span>{s.position}</span></li>)}
                </ul>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {r?.comparison && (
        <Card className="overflow-x-auto p-0">
          <h2 className="border-b border-line px-4 py-3 font-semibold">Comparison</h2>
          <table className="w-full min-w-[520px] text-left text-sm">
            <caption className="sr-only">Comparison of {r.comparison.items.join(", ")}</caption>
            <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
              <tr><th scope="col" className="px-4 py-2 font-medium">Dimension</th>
                {r.comparison.items.map((it) => <th key={it} scope="col" className="px-4 py-2 font-medium">{it}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-line">
              {r.comparison.dimensions.map((dim) => (
                <tr key={dim} className="align-top">
                  <th scope="row" className="px-4 py-3 font-medium">{dim}</th>
                  {r.comparison!.items.map((it) => {
                    const cell = r.comparison!.cells.find((c) => c.item === it && c.dimension === dim);
                    return <td key={it} className="px-4 py-3">{cell ? <>{cell.text.replace(/\[\d+\]/g, "").trim()}
                      <span className="ml-1 inline-flex gap-0.5">{cell.citations.map((n) => <Cite key={n} n={n} onClick={focus} />)}</span>
                      {cell.verdict !== "supported" && <Badge className={cx("ml-1 capitalize", VERDICT[cell.verdict])}>{cell.verdict}</Badge>}</>
                      : <span className="text-muted">No evidence found</span>}</td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="border-t border-line px-4 py-2 text-xs text-muted">Every cell cites the passage it comes from and was checked against it. Empty cells mean the searched sources didn't cover that point.</p>
        </Card>
      )}
      {r && r.claims.length > 0 && (
        <Card className="p-0">
          <h2 className="border-b border-line px-4 py-3 font-semibold">Claim checks ({r.claims.filter((c) => c.verdict === "supported").length} of {r.claims.length} supported)</h2>
          <ul className="divide-y divide-line">
            {r.claims.map((c, i) => <ClaimRow key={`${i}-${c.text}`} c={c} i={i} edit={edit} />)}
          </ul>
        </Card>
      )}
      {r && r.claims.some((c) => c.stances?.length) && <ClaimEvidence claims={r.claims} cites={cites} />}
      {r && r.limitations.length > 0 && (
        <Card><h2 className="font-semibold">Limitations</h2><ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{r.limitations.map((l) => <li key={l}>{l}</li>)}</ul></Card>
      )}
      {cites.length > 0 && (
        <Card className="p-0">
          <h2 className="border-b border-line px-4 py-3 font-semibold">Sources ({cites.length})</h2>
          <ol className="divide-y divide-line">
            {cites.map((c) => <Source key={c.n} c={c} projectId={projectId} active={active === c.n} onFocus={() => setActive(c.n)} />)}
          </ol>
        </Card>
      )}
      <Toast message={toast} />
    </>
  );
}

function ClaimRow({ c, i, edit }: { c: ChatResult["claims"][number]; i: number; edit?: { busy: boolean; save: (i: number, text: string) => void } }) {
  const [draft, setDraft] = useState<string | null>(null);
  if (draft !== null) return (
    <li className="flex flex-col gap-2 p-4">
      <label className="text-xs text-muted" htmlFor={`claim-${i}`}>Edit the claim. Keep [n] to cite a source of this report; other numbers are removed.</label>
      <textarea id={`claim-${i}`} className={cx(inputCls, "min-h-20")} value={draft} onChange={(e) => setDraft(e.target.value)} />
      <div className="flex flex-wrap gap-2">
        <Button disabled={edit!.busy || !draft.trim()} onClick={() => { edit!.save(i, draft); setDraft(null); }}>Save</Button>
        <Button variant="ghost" onClick={() => setDraft(null)}>Cancel</Button>
        <Button variant="ghost" className="ml-auto text-danger" disabled={edit!.busy} onClick={() => { edit!.save(i, ""); setDraft(null); }}>Remove claim</Button>
      </div>
    </li>
  );
  return (
    <li className="flex flex-col gap-1 p-4 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
      <span className="min-w-0"><span className="block">{c.text.replace(/\[\d+\]/g, "")}</span>{c.reason && <span className="block text-xs text-muted">{c.reason}</span>}
        {c.independent_sources != null && c.citations.length > 0 && <span className="block text-xs text-muted">
          {c.independent_sources === 1 ? "1 independent source" : `${c.independent_sources} independent sources`}</span>}</span>
      <span className="flex shrink-0 items-center gap-1">
        <Badge className={cx("capitalize", VERDICT[c.verdict])}>{c.verdict === "edited" ? "Edited, not checked" : c.verdict}</Badge>
        {edit && <button onClick={() => setDraft(c.text)} className="grid size-8 place-items-center rounded-lg text-muted hover:bg-surface-2" aria-label={`Edit claim ${i + 1}`}><Pencil className="size-4" /></button>}
      </span>
    </li>
  );
}

function Cite({ n, onClick }: { n: number; onClick: (n: number) => void }) {
  return <button onClick={() => onClick(n)} aria-label={`Show source ${n}`} className="grid h-6 min-w-6 shrink-0 place-items-center rounded bg-highlight px-1 text-xs font-semibold text-primary hover:bg-primary hover:text-primary-ink">{n}</button>;
}

const FACT: Record<FactVerdict, string> = {
  supported: "border-success/50 text-success", contradicted: "border-danger/50 text-danger", mixed: "border-warn/50 text-warn", insufficient: "text-muted",
};

const VERDICT: Record<Verdict, string> = {
  supported: "border-success/50 text-success", partial: "border-warn/50 text-warn", contradicted: "border-danger/50 text-danger",
  unsupported: "border-danger/50 text-danger", unverified: "text-muted", edited: "border-warn/50 text-warn",
};

function ModelBadge({ meta }: { meta: Meta }) {
  const cloud = meta.provider === "cloud";
  if (!meta.provider) return null;
  return (
    <p className="mb-3 flex flex-wrap items-center gap-2 text-xs text-muted">
      <Badge className="inline-flex items-center gap-1">{cloud ? <Cloud className="size-3.5" /> : <Cpu className="size-3.5" />}
        {cloud ? "Gemini · cloud" : "Qwen · on your computer"}</Badge>
      <span className="font-mono">{meta.model}</span>
      {meta.fallback && <Badge className="border-warn/50 text-warn">Fallback used{meta.fallback_reason && `: ${meta.fallback_reason}`}</Badge>}
    </p>
  );
}

function Source({ c, projectId, active, onFocus }: { c: Citation; projectId: string; active: boolean; onFocus: () => void }) {
  return (
    <li id={`source-${c.n}`} className={cx("flex items-start gap-3 p-4", active && "bg-highlight/40")}>
      <button onClick={onFocus} className="grid h-6 min-w-6 place-items-center rounded bg-highlight text-xs font-semibold text-primary" aria-label={`Highlight source ${c.n}`}>{c.n}</button>
      <div className="min-w-0 flex-1">
        <p className="font-medium">{c.filename} <span className="font-normal text-muted">· page {c.page}</span>
          {c.ocr_confidence != null && <Badge className={cx("ml-2", c.ocr_confidence < LOW_OCR && "border-warn/50 text-warn")}
            title="Read from a scanned page with OCR; the wording may differ from the original">
            OCR {Math.round(c.ocr_confidence)}%{c.ocr_confidence < LOW_OCR && " · check original"}</Badge>}
          {c.credibility && <Badge className="ml-2" title={`Heuristic, not a measure of truth. ${Object.entries(c.credibility.parts).map(([k, v]) => `${k} ${v}`).join(", ")}`}>
            Credibility {c.credibility.score}</Badge>}</p>
        <p className={cx("mt-1 text-sm text-ink-2", !active && "line-clamp-2")}>{c.passage}</p>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <Link href={`/app/projects/${projectId}/sources/${c.document_id}?page=${c.page}${c.char_start != null ? `&start=${c.char_start}&end=${c.char_end}` : ""}`} className="text-sm text-primary underline">Open in document</Link>
          <BookmarkButton projectId={projectId} target={{ type: "passage", document_id: c.document_id, page: c.page, char_start: c.char_start ?? undefined, char_end: c.char_end ?? undefined, text: c.passage }} />
        </div>
      </div>
    </li>
  );
}

function toMarkdown(q: string, r: ChatResult) {
  const refs = r.citations.map((c) => `${c.n}. ${c.filename}, page ${c.page}`).join("\n");
  return `# ${q}\n\n${r.answer}\n\n${refs ? `## Sources\n\n${refs}\n` : ""}\n_Answered by ${r.model}_\n`;
}

const STANCE = { supports: { label: "Supports", cls: "text-success", mark: "✓" }, contradicts: { label: "Contradicts", cls: "text-danger", mark: "✗" },
  neutral: { label: "Neutral", cls: "text-muted", mark: "–" } } as const;

/** Claim-evidence table: which cited source supports or contradicts which claim, and each claim's overall verdict. */
function ClaimEvidence({ claims, cites }: { claims: ChatResult["claims"]; cites: Citation[] }) {
  const cols = cites.filter((c) => claims.some((x) => x.citations.includes(c.n)));
  return (
    <Card className="overflow-x-auto p-0">
      <table className="w-full min-w-[600px] text-left text-sm">
        <caption className="border-b border-line px-4 py-3 text-left font-semibold">Claim-evidence table</caption>
        <thead className="text-xs uppercase tracking-wider text-muted"><tr>
          <th scope="col" className="px-4 py-2">Claim</th><th scope="col" className="px-3 py-2">Verdict</th>
          {cols.map((c) => <th key={c.n} scope="col" className="px-3 py-2 font-medium normal-case" title={`${c.filename}, p. ${c.page}`}>[{c.n}]</th>)}
        </tr></thead>
        <tbody className="divide-y divide-line">{claims.map((c, i) => (
          <tr key={i} className="align-top">
            <th scope="row" className="max-w-md px-4 py-2 font-normal">{c.text.replace(/\[\d+\]/g, "")}</th>
            <td className="px-3 py-2"><Badge className={cx("capitalize", VERDICT[c.verdict])}>{c.verdict}</Badge></td>
            {cols.map((s) => { const st = c.stances?.find((x) => x.citation === s.n)?.stance; return (
              <td key={s.n} className={cx("px-3 py-2", st && STANCE[st].cls)}>
                {st ? <span><span aria-hidden>{STANCE[st].mark} </span>{STANCE[st].label}</span> : c.citations.includes(s.n) ? <span className="text-muted">Cited</span> : null}</td>); })}
          </tr>))}</tbody>
      </table>
      <p className="border-t border-line px-4 py-2 text-xs text-muted">Columns are the numbered sources. Stances come from the claim verifier; a source counts as support only if every number in the claim appears in its passage.</p>
    </Card>
  );
}

/** Ask a follow-up in the same project: the server resolves "it" or "the second paper" from the recent turns. */
function FollowUp({ session }: { session: Session }) {
  const router = useRouter();
  const addSession = useApp((s) => s.addSession);
  const [q, setQ] = useState("");
  const ask = (e: React.FormEvent) => {
    e.preventDefault();
    if (!q.trim()) return;
    const id = `s-${Date.now().toString(36)}`;
    addSession({ ...session, id, question: q.trim(), createdAt: new Date().toISOString(), status: "running", result: undefined, error: undefined });
    router.push(`/app/projects/${session.projectId}/research/${id}`);
  };
  return (
    <form onSubmit={ask} className="flex flex-col gap-2 sm:flex-row">
      <label htmlFor="follow-up" className="sr-only">Ask a follow-up question</label>
      <input id="follow-up" className={cx(inputCls, "flex-1")} value={q} onChange={(e) => setQ(e.target.value)}
        placeholder="Ask a follow-up, e.g. “what about the second paper?”" />
      <Button type="submit" disabled={!q.trim()}>Ask</Button>
    </form>
  );
}
