"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Cloud, Copy, Cpu, Loader2, RotateCcw, Square } from "lucide-react";
import { Badge, Button, Card, StateView, Toast, cx } from "@/components/ui";
import { chat, getDocuments, type ChatResult, type Citation, type Verdict } from "@/lib/api";
import { useApp, type Session } from "@/lib/store";
import { useToast } from "@/lib/use-toast";

type Meta = Pick<ChatResult, "provider" | "model" | "fallback" | "fallback_reason">;

/** Streams a real answer from POST /chat once, then shows the saved result from the session. */
export function LiveAnswer({ session }: { session: Session }) {
  const update = useApp((s) => s.updateSession);
  const [stage, setStage] = useState("Starting");
  const [text, setText] = useState("");
  const [meta, setMeta] = useState<Meta | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const [toast, show] = useToast();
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
      await chat({ project_id: session.projectId, message: session.question, mode: session.mode === "document" || session.mode === "deep" ? session.mode : "quick",
        document_ids: session.attachments.length ? session.attachments : undefined }, (e) => {
        if (e.event === "retrieval.completed") setStage(e.data.passages.length ? `Found ${e.data.passages.length} relevant passages · writing the answer` : "No document passages used · writing the answer");
        if (e.event === "research.progress") setStage(progressText(e.data));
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
  const body = r?.answer ?? text;
  const m = r ?? meta;
  const cites = r?.citations ?? [];
  const byN = new Map(cites.map((c) => [c.n, c]));

  return (
    <div className="flex flex-col gap-4">
      {!r && (
        <Card className="flex items-center justify-between gap-3">
          <span className="flex items-center gap-2 text-sm" aria-live="polite"><Loader2 className="size-4 animate-spin text-primary" /> {stage}</span>
          <Button variant="secondary" onClick={() => { ctrl.current?.abort(); update(session.id, { status: "cancelled" }); }}><Square className="size-4" /> Cancel</Button>
        </Card>
      )}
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
              <Button variant="secondary" onClick={() => navigator.clipboard.writeText(toMarkdown(session.question, r)).then(() => show("Answer copied with sources"))}><Copy className="size-4" /> Copy</Button>
              {r.status === "uncited" && <span className="text-sm text-warn">The model gave no valid citation, so this answer is not grounded in your documents.</span>}
              {r.status === "general" && <span className="text-sm text-muted">No documents in this project yet: general answer without sources.</span>}
              {r.status === "partial" && <span className="text-sm text-warn">Some claims could not be verified; see the claim checks below.</span>}
            </div>
          )}
        </Card>
      )}
      {r && r.claims.length > 0 && (
        <Card className="p-0">
          <h2 className="border-b border-line px-4 py-3 font-semibold">Claim checks ({r.claims.filter((c) => c.verdict === "supported").length} of {r.claims.length} supported)</h2>
          <ul className="divide-y divide-line">
            {r.claims.map((c, i) => (
              <li key={i} className="flex flex-col gap-1 p-4 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
                <span className="min-w-0"><span className="block">{c.text.replace(/\[\d+\]/g, "")}</span>{c.reason && <span className="block text-xs text-muted">{c.reason}</span>}</span>
                <Badge className={cx("shrink-0 capitalize", VERDICT[c.verdict])}>{c.verdict}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {r && r.limitations.length > 0 && (
        <Card><h2 className="font-semibold">Limitations</h2><ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{r.limitations.map((l) => <li key={l}>{l}</li>)}</ul></Card>
      )}
      {cites.length > 0 && (
        <Card className="p-0">
          <h2 className="border-b border-line px-4 py-3 font-semibold">Sources ({cites.length})</h2>
          <ol className="divide-y divide-line">
            {cites.map((c) => <Source key={c.n} c={c} projectId={session.projectId} active={active === c.n} onFocus={() => setActive(c.n)} />)}
          </ol>
        </Card>
      )}
      <Toast message={toast} />
    </div>
  );
}

const VERDICT: Record<Verdict, string> = {
  supported: "border-success/50 text-success", partial: "border-warn/50 text-warn", contradicted: "border-danger/50 text-danger",
  unsupported: "border-danger/50 text-danger", unverified: "text-muted",
};

function progressText(e: { type: string; step?: string; message?: string; subquestions?: string[]; count?: number; supported?: number; total?: number }) {
  if (e.type === "plan" && e.subquestions) return `Planned ${e.subquestions.length} sub-questions`;
  if (e.type === "evidence") return `Collected ${e.count} evidence passages`;
  if (e.type === "verification") return `Verified ${e.supported} of ${e.total} claims`;
  return e.message ?? e.step ?? "Working";
}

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
    <li className={cx("flex items-start gap-3 p-4", active && "bg-highlight/40")}>
      <button onClick={onFocus} className="grid h-6 min-w-6 place-items-center rounded bg-highlight text-xs font-semibold text-primary" aria-label={`Highlight source ${c.n}`}>{c.n}</button>
      <div className="min-w-0 flex-1">
        <p className="font-medium">{c.filename} <span className="font-normal text-muted">· page {c.page}</span></p>
        <p className={cx("mt-1 text-sm text-ink-2", !active && "line-clamp-2")}>{c.passage}</p>
        <Link href={`/app/projects/${projectId}/sources/${c.document_id}?page=${c.page}${c.char_start != null ? `&start=${c.char_start}&end=${c.char_end}` : ""}`} className="mt-1 inline-block text-sm text-primary underline">Open in document</Link>
      </div>
    </li>
  );
}

function toMarkdown(q: string, r: ChatResult) {
  const refs = r.citations.map((c) => `${c.n}. ${c.filename}, page ${c.page}`).join("\n");
  return `# ${q}\n\n${r.answer}\n\n${refs ? `## Sources\n\n${refs}\n` : ""}\n_Answered by ${r.model}_\n`;
}
