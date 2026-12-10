"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ExternalLink, FileText, X } from "lucide-react";
import { Badge, VerdictBadge, cx } from "@/components/ui";
import { findPassage, type Claim, type SourceDoc } from "@/lib/mock-data";

/** Plain-language credibility factors — explanations, never a probability of truth (UI_UX §13). */
function credibility(d: SourceDoc): string[] {
  const f: string[] = [];
  if (d.sourceType === "Peer-reviewed") f.push("Published in a peer-reviewed venue.");
  if (d.sourceType === "Preprint") f.push("Preprint: not yet peer-reviewed; treat findings as provisional.");
  if (d.sourceType === "Upload") f.push("Your own uploaded document; authority depends on its origin.");
  f.push(new Date().getFullYear() - d.year <= 2 ? `Recent (${d.year}).` : `Published ${d.year}; check whether newer evidence exists.`);
  f.push("Retraction status: not checked in this preview (arrives in Phase 3B).");
  return f;
}

const relationText = { supported: "Supports the claim", mixed: "Mixed: partly supports the claim", contradicted: "Contradicts the claim", insufficient: "Insufficient: does not establish the claim" };

function Body({ passageId, claims, projectId, onClose }: { passageId: string | null; claims: Claim[]; projectId: string; onClose?: () => void }) {
  const hit = passageId ? findPassage(passageId) : undefined;
  if (!hit) {
    return <p className="p-5 text-sm text-muted">Select a citation number in the answer to inspect its source and the exact supporting passage.</p>;
  }
  const { doc, page, passage } = hit;
  const related = claims.filter((c) => c.evidence.includes(passage.id));
  return (
    <div className="flex flex-col gap-5 p-5">
      <div>
        <div className="flex items-start justify-between gap-2">
          <h2 className="font-semibold leading-snug">{doc.title}</h2>
          {onClose && <button onClick={onClose} className="grid size-9 shrink-0 place-items-center rounded-lg hover:bg-surface-2" aria-label="Close evidence panel"><X className="size-4" /></button>}
        </div>
        <p className="mt-1 text-sm text-ink-2">{doc.authors.join(", ")} · {doc.year}</p>
        <p className="text-sm text-muted">{doc.venue}</p>
        <div className="mt-2 flex flex-wrap gap-1.5"><Badge>{doc.sourceType}</Badge><Badge>p. {page.n}</Badge><Badge>{passage.section}</Badge></div>
      </div>

      <figure>
        <figcaption className="mb-1.5 text-xs font-medium uppercase tracking-wider text-muted">Exact passage</figcaption>
        <blockquote className="rounded-lg border-l-[3px] border-primary bg-highlight/50 p-3 text-[15px] leading-relaxed">“{passage.text}”</blockquote>
      </figure>

      {related.length > 0 && (
        <section>
          <h3 className="mb-2 text-xs font-medium uppercase tracking-wider text-muted">Related claims</h3>
          <ul className="flex flex-col gap-2">
            {related.map((c) => (
              <li key={c.id} className="rounded-lg border border-line p-3 text-sm">
                <p>{c.text}</p>
                <div className="mt-2 flex flex-wrap items-center gap-2"><VerdictBadge v={c.verdict} /><span className="text-xs text-muted">{relationText[c.verdict]}</span></div>
                <p className="mt-1 text-xs text-muted">{c.note}</p>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section>
        <h3 className="mb-2 text-xs font-medium uppercase tracking-wider text-muted">Credibility factors</h3>
        <ul className="list-disc space-y-1 pl-5 text-sm text-ink-2">{credibility(doc).map((x) => <li key={x}>{x}</li>)}</ul>
      </section>

      <div className="flex flex-wrap gap-2 text-sm">
        <Link href={`/app/projects/${projectId}/sources/${doc.id}?page=${page.n}&passage=${passage.id}`} className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-surface-2 px-3 hover:bg-line">
          <FileText className="size-4" /> Open in document viewer
        </Link>
        {(doc.doi || doc.url) && (
          <span className="inline-flex min-h-10 items-center gap-2 px-1 text-muted" title="Sample identifiers do not resolve">
            <ExternalLink className="size-4" /> {doc.doi ? `doi:${doc.doi}` : doc.url} (sample)
          </span>
        )}
      </div>
    </div>
  );
}

/** Desktop: resizable right panel. Mobile: full-screen sheet (UI_UX §6). */
export function EvidencePanel(props: { passageId: string | null; claims: Claim[]; projectId: string; onClose: () => void }) {
  const [width, setWidth] = useState(360);
  const drag = useRef<{ x: number; w: number } | null>(null);

  useEffect(() => {
    const move = (e: PointerEvent) => { if (drag.current) setWidth(Math.min(520, Math.max(300, drag.current.w + drag.current.x - e.clientX))); };
    const up = () => { drag.current = null; };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    return () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up); };
  }, []);

  const resizeKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowLeft") setWidth((w) => Math.min(520, w + 20));
    if (e.key === "ArrowRight") setWidth((w) => Math.max(300, w - 20));
  };

  return (
    <>
      <aside aria-label="Evidence" style={{ width }} className="sticky top-14 hidden h-[calc(100dvh-3.5rem)] shrink-0 overflow-y-auto border-l border-line bg-surface lg:block">
        <div role="separator" aria-orientation="vertical" aria-label="Resize evidence panel" aria-valuenow={width} aria-valuemin={300} aria-valuemax={520} tabIndex={0}
          onKeyDown={resizeKey} onPointerDown={(e) => { drag.current = { x: e.clientX, w: width }; }}
          className="absolute left-0 top-0 h-full w-1.5 cursor-col-resize hover:bg-primary/30 focus-visible:bg-primary/40" />
        <div className="border-b border-line px-5 py-3 text-sm font-semibold">Evidence</div>
        <Body {...props} />
      </aside>
      <div className={cx("fixed inset-0 z-40 overflow-y-auto bg-surface lg:hidden", props.passageId ? "block" : "hidden")} role="dialog" aria-modal="true" aria-label="Evidence">
        <Body {...props} />
      </div>
    </>
  );
}
