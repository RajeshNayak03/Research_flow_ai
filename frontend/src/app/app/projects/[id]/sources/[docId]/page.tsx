"use client";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Lock, Minus, Plus, Search } from "lucide-react";
import { Badge, Button, ButtonLink, Card, Skeleton, StateView, cx, inputCls } from "@/components/ui";
import { DocStatus } from "@/components/DocStatus";
import { LOW_OCR, getDocument, pageImageUrl } from "@/lib/api";

function mark(text: string, q: string) {
  if (!q) return text;
  const parts = text.split(new RegExp(`(${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi"));
  return parts.map((p, i) => (p.toLowerCase() === q.toLowerCase() ? <mark key={i} className="rounded bg-highlight text-ink">{p}</mark> : p));
}

function Viewer() {
  const { id, docId } = useParams<{ id: string; docId: string }>();
  const params = useSearchParams();
  const { data: doc, isLoading } = useQuery({ queryKey: ["document", docId], queryFn: () => getDocument(docId) });
  const [pageIdx, setPageIdx] = useState(0);
  const [zoom, setZoom] = useState(100);
  const [q, setQ] = useState("");
  const [notes, setNotes] = useState("");
  const [original, setOriginal] = useState(false);
  const target = params.get("passage");
  const start = params.get("start") !== null ? Number(params.get("start")) : null;
  const end = Number(params.get("end"));
  const citedPage = Number(params.get("page"));

  useEffect(() => {
    if (!doc) return;
    const p = Number(params.get("page"));
    const idx = doc.pages.findIndex((x) => x.n === p);
    if (idx >= 0) setPageIdx(idx);
    setNotes(localStorage.getItem(`notes:${docId}`) ?? "");
  }, [doc, params, docId]);

  useEffect(() => { (target ? document.getElementById(target) : document.getElementById("cited-span"))?.scrollIntoView({ block: "center" }); }, [target, pageIdx]);

  if (isLoading) return <Skeleton className="h-96" />;
  if (!doc) return <StateView state="denied" action={<ButtonLink href={`/app/projects/${id}/sources`} variant="secondary">Back to sources</ButtonLink>} />;
  const page = doc.pages[pageIdx];
  if (!page) return <StateView state={doc.status === "failed" ? "error" : "loading"} action={<ButtonLink href={`/app/projects/${id}/sources`} variant="secondary">Back to sources</ButtonLink>} />;
  const hits = q ? doc.pages.filter((p) => p.passages.some((x) => x.text.toLowerCase().includes(q.toLowerCase()))).map((p) => p.n) : [];
  const outline = [...new Map(doc.pages.flatMap((p, i) => p.passages.map((x) => [x.section, i] as const))).entries()];
  const regions = doc.regionsByPage[page.n] ?? [];
  const figureList = doc.pages.flatMap((p, i) => (doc.regionsByPage[p.n] ?? []).filter((r) => r.label).map((r) => ({ ...r, i, n: p.n })));

  return (
    <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-[220px_1fr_280px]">
      <aside className="order-2 lg:order-1" aria-label="Outline">
        <h2 className="mb-2 text-xs font-medium uppercase tracking-wider text-muted">Outline</h2>
        <ul className="flex flex-col gap-0.5 text-sm">
          {outline.map(([section, i]) => (
            <li key={section}><button onClick={() => setPageIdx(i)} className={cx("w-full rounded-md px-2 py-1.5 text-left hover:bg-surface-2", i === pageIdx && "text-primary")}>{section} <span className="text-xs text-muted">p. {doc.pages[i].n}</span></button></li>
          ))}
        </ul>
        {figureList.length > 0 && <>
          <h2 className="mb-2 mt-5 text-xs font-medium uppercase tracking-wider text-muted">Figures, tables and equations</h2>
          <ul className="flex flex-col gap-0.5 text-sm">
            {figureList.map((r, k) => (
              <li key={k}><button onClick={() => setPageIdx(r.i)} className={cx("w-full rounded-md px-2 py-1.5 text-left hover:bg-surface-2", r.i === pageIdx && "text-primary")}>{r.label} <span className="text-xs text-muted">p. {r.n}</span></button></li>
            ))}
          </ul>
        </>}
      </aside>

      <section className="order-1 min-w-0 lg:order-2" aria-label="Document">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <Button variant="secondary" disabled={pageIdx === 0} onClick={() => setPageIdx((i) => i - 1)} aria-label="Previous page"><ChevronLeft className="size-4" /></Button>
          <span className="text-sm">Page {page.n} <span className="text-muted">({pageIdx + 1} of {doc.pages.length} extracted)</span></span>
          <Button variant="secondary" disabled={pageIdx === doc.pages.length - 1} onClick={() => setPageIdx((i) => i + 1)} aria-label="Next page"><ChevronRight className="size-4" /></Button>
          <span className="mx-2 h-6 w-px bg-line" />
          <Button variant="secondary" onClick={() => setZoom((z) => Math.max(80, z - 10))} aria-label="Zoom out"><Minus className="size-4" /></Button>
          <span className="w-12 text-center text-sm">{zoom}%</span>
          <Button variant="secondary" onClick={() => setZoom((z) => Math.min(160, z + 10))} aria-label="Zoom in"><Plus className="size-4" /></Button>
          {doc.hasImage && <Button variant={original ? "primary" : "secondary"} aria-pressed={original} onClick={() => setOriginal((o) => !o)}>Original page</Button>}
          <div className="relative ml-auto">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" />
            <input aria-label="Search in document" className={cx(inputCls, "w-56 pl-9")} placeholder="Find in document" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
        </div>
        {q && <p className="mb-2 text-sm text-muted" role="status">{hits.length ? `Found on page ${hits.join(", ")}` : "No matches in extracted text"}</p>}

        {doc.status === "restricted" && <p className="mb-3 flex items-center gap-2 rounded-lg bg-surface-2 p-3 text-sm"><Lock className="size-4" /> Full text not available. Only metadata was read; nothing from the full text is used as evidence.</p>}
        {doc.status === "failed" && <p className="mb-3 rounded-lg border border-danger/40 p-3 text-sm text-danger">This source failed to process. Fix the file and re-upload, or retry from the Sources list.</p>}

        {doc.ocrByPage[page.n] != null && (
          <p role="note" className={cx("mb-3 rounded-lg p-3 text-sm", doc.ocrByPage[page.n] < LOW_OCR ? "border border-warn/50 text-warn" : "bg-surface-2 text-ink-2")}>
            This page is a scanned image, read with OCR at {Math.round(doc.ocrByPage[page.n])}% word confidence.
            {doc.ocrByPage[page.n] < LOW_OCR ? " Some words may be misread: check quotes against the original file before relying on them." : " Minor misreadings are still possible."}
          </p>
        )}
        {original && (
          <img src={pageImageUrl(doc.id, page.n)} alt={`Original page ${page.n} of ${doc.title}`} style={{ width: `${zoom}%` }}
            className="mb-4 max-w-none rounded-md border border-line bg-white shadow-sm" />
        )}
        {regions.length > 0 && (
          <div className="mb-4 grid gap-3 sm:grid-cols-2">
            {regions.map((r, k) => (
              <figure key={k} className="rounded-md border border-line bg-surface p-3">
                {doc.hasImage && (
                  <img src={pageImageUrl(doc.id, page.n, k)} alt={r.caption || r.label || `${r.kind} on page ${page.n}`} loading="lazy"
                    className="max-h-64 w-full rounded bg-white object-contain" />
                )}
                <figcaption className="mt-2 text-xs text-ink-2">{r.kind === "equation" ? <><span className="font-medium">{r.label}</span> · <code>{r.caption}</code></>
                  : r.caption || <span className="font-medium capitalize">{r.label || r.kind}</span>}</figcaption>
              </figure>
            ))}
          </div>
        )}
        <article style={{ fontSize: `${zoom}%` }} className="min-h-[60vh] rounded-md border border-line bg-paper p-8 text-[#1f2328] shadow-sm sm:p-12">
          <p className="mb-6 text-xs uppercase tracking-wider text-[#6b6f76]">Extracted text · page {page.n} · split into the passages used as evidence</p>
          {page.passages.map((p) => (
            <div key={p.id} id={p.id} className={cx("mb-5 scroll-mt-24 rounded p-2", p.id === target && "bg-[#e0e7ff] ring-2 ring-[#4338ca]")}>
              <p className="whitespace-pre-wrap font-display text-[1.05em] leading-relaxed">
                {start !== null && page.n === citedPage && end > start ? <>
                  {mark(p.text.slice(0, start), q)}
                  <mark id="cited-span" className="rounded bg-[#e0e7ff] px-0.5 text-inherit ring-2 ring-[#4338ca]">{p.text.slice(start, end)}</mark>
                  {mark(p.text.slice(end), q)}
                </> : mark(p.text, q)}
              </p>
              {start !== null && page.n === citedPage && <p className="mt-1 text-xs text-[#3730a3]">Highlighted: the cited evidence passage</p>}
              {p.id === target && <p className="mt-1 text-xs text-[#3730a3]">Cited evidence passage</p>}
            </div>
          ))}
        </article>
      </section>

      <aside className="order-3 flex flex-col gap-4" aria-label="Source details">
        <Card className="p-4">
          <h1 className="font-semibold leading-snug">{doc.title}</h1>
          <p className="mt-1 text-sm text-ink-2">{doc.pageCount} pages · {doc.sizeKb} KB</p>
          <p className="text-sm text-muted">{doc.venue} · added {doc.addedAt}</p>
          <div className="mt-2 flex flex-wrap gap-1.5"><Badge>{doc.kind.toUpperCase()}</Badge><Badge>{doc.sourceType}</Badge><DocStatus status={doc.status} /></div>
          {doc.source ? (
            <div className="mt-3 space-y-1 text-xs text-muted">
              {doc.authors.length > 0 && <p>{doc.authors.slice(0, 6).join(", ")}{doc.authors.length > 6 && " et al."}</p>}
              {(doc.doi || doc.url) && (
                <a href={doc.doi ? `https://doi.org/${doc.doi}` : doc.url} target="_blank" rel="noopener noreferrer nofollow"
                  className="inline-flex items-center gap-1 break-all font-mono text-primary underline">{doc.doi ? `doi:${doc.doi}` : doc.url}</a>
              )}
              <p>Found for “{doc.source.query}” · retrieved {new Date(doc.source.retrieved_at).toLocaleString()}{doc.source.license && ` · licence ${doc.source.license}`}</p>
              <p>Text from the source is shown as found and treated as untrusted data.</p>
            </div>
          ) : doc.doi && <p className="mt-2 font-mono text-xs text-muted">doi:{doc.doi} (sample)</p>}
        </Card>
        <Card className="p-4">
          <label htmlFor="notes" className="text-sm font-medium">Notes</label>
          <textarea id="notes" rows={6} className={cx(inputCls, "mt-2 w-full")} value={notes} placeholder="Your notes on this source"
            onChange={(e) => { setNotes(e.target.value); localStorage.setItem(`notes:${docId}`, e.target.value); }} />
          <p className="mt-1 text-xs text-muted">Saved in this browser as you type.</p>
        </Card>
      </aside>
    </div>
  );
}

export default function DocumentViewer() {
  return <Suspense><Viewer /></Suspense>;
}
