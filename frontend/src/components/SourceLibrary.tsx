"use client";
import Link from "next/link";
import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FileUp, Link2, RotateCcw, Trash2 } from "lucide-react";
import { Badge, Button, Card, Modal, Skeleton, StateView, Toast, cx, inputCls } from "@/components/ui";
import { DocStatus } from "@/components/DocStatus";
import { getDocuments } from "@/lib/mock-api";
import { PROJECTS, type DocStatus as S, type SourceDoc } from "@/lib/mock-data";
import { useToast } from "@/lib/use-toast";

const PAGE = 5;
const UPLOAD_STEPS: S[] = ["uploaded", "validating", "parsing", "indexing", "ready"];

/** Source library (UI_UX §14): upload, URL import, search, filter, sort, paginate, retry, delete with explanation. */
export function SourceLibrary({ projectId, initialQuery = "" }: { projectId?: string; initialQuery?: string }) {
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: ["documents", projectId ?? "all"], queryFn: () => getDocuments(projectId) });
  const [q, setQ] = useState(initialQuery);
  const [status, setStatus] = useState<"all" | S>("all");
  const [sort, setSort] = useState<"addedAt" | "title" | "year">("addedAt");
  const [page, setPage] = useState(0);
  const [local, setLocal] = useState<SourceDoc[]>([]);
  const [removed, setRemoved] = useState<string[]>([]);
  const [overrides, setOverrides] = useState<Record<string, S>>({});
  const [confirm, setConfirm] = useState<SourceDoc | null>(null);
  const [url, setUrl] = useState("");
  const [toast, show] = useToast();

  const stateOf = (d: SourceDoc) => overrides[d.id] ?? d.status;

  // Walks a new upload through the real state names so each state is visible. Labelled as a fixture in the UI.
  const simulate = (id: string, failAt?: S) => {
    UPLOAD_STEPS.forEach((st, i) => setTimeout(() => setOverrides((o) => {
      if (o[id] === "failed") return o;
      return { ...o, [id]: failAt && st === failAt ? "failed" : st };
    }), i * 900));
  };

  const addFiles = (files: FileList | null) => {
    if (!files) return;
    Array.from(files).forEach((f, i) => {
      const id = `u-${Date.now()}-${i}`;
      const kind = (f.name.split(".").pop() ?? "txt") as SourceDoc["kind"];
      setLocal((l) => [{ id, projectId: projectId ?? "p-rag-health", title: f.name, authors: ["You"], year: new Date().getFullYear(), venue: "Uploaded document",
        kind, sourceType: "Upload", status: "uploaded", sizeKb: Math.round(f.size / 1024), addedAt: new Date().toISOString().slice(0, 10),
        pages: [{ n: 1, passages: [{ id: `${id}-p`, section: "Preview", text: "Files are not parsed in the interface preview; real parsing arrives in Phase 2." }] }] }, ...l]);
      simulate(id, f.size > 25 * 1024 * 1024 ? "validating" : undefined);
    });
    show("Upload started (development fixture)");
  };

  const importUrl = (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const u = new URL(url);
      if (!["http:", "https:"].includes(u.protocol)) throw new Error();
      const id = `u-${Date.now()}`;
      setLocal((l) => [{ id, projectId: projectId ?? "p-rag-health", title: u.hostname + u.pathname, authors: [u.hostname], year: new Date().getFullYear(), venue: "Web page",
        kind: "url", url: u.toString(), sourceType: "Web", status: "uploaded", sizeKb: 0, addedAt: new Date().toISOString().slice(0, 10),
        pages: [{ n: 1, passages: [{ id: `${id}-p`, section: "Preview", text: "Web pages are not fetched in the interface preview." }] }] }, ...l]);
      simulate(id); setUrl("");
    } catch { show("Enter a full http(s) address"); }
  };

  const rows = useMemo(() => {
    const all = [...local, ...(data ?? [])].filter((d) => !removed.includes(d.id));
    return all
      .filter((d) => status === "all" || stateOf(d) === status)
      .filter((d) => !q || `${d.title} ${d.authors.join(" ")} ${d.venue}`.toLowerCase().includes(q.toLowerCase()))
      .sort((a, b) => (sort === "title" ? a.title.localeCompare(b.title) : sort === "year" ? b.year - a.year : b.addedAt.localeCompare(a.addedAt)));
  }, [local, data, removed, status, q, sort, overrides]); // stateOf reads overrides
  const pages = Math.max(1, Math.ceil(rows.length / PAGE));
  const visible = rows.slice(page * PAGE, page * PAGE + PAGE);

  return (
    <div className="flex flex-col gap-5">
      <div className="grid gap-4 md:grid-cols-2">
        <label className="flex min-h-24 cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-line bg-surface px-4 text-center text-sm text-muted hover:border-primary/50 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-[var(--accent)]"
          onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}>
          <FileUp className="size-5" /> Drop files here or choose files
          <span className="text-xs">PDF, DOCX, TXT, PPTX, CSV, Excel, JSON · up to 25 MB (proposed limit)</span>
          <input type="file" multiple className="sr-only" onChange={(e) => addFiles(e.target.files)} />
        </label>
        <Card className="flex flex-col justify-center gap-2 p-4">
          <form onSubmit={importUrl} className="flex gap-2">
            <label htmlFor="url-import" className="sr-only">Import from URL</label>
            <input id="url-import" className={cx(inputCls, "flex-1")} placeholder="https://… import a web page or paper" value={url} onChange={(e) => setUrl(e.target.value)} />
            <Button type="submit" variant="secondary"><Link2 className="size-4" /> Import</Button>
          </form>
          <p className="text-xs text-muted">URLs are checked to be http(s). In Phase 2 the server also blocks private-network addresses.</p>
        </Card>
      </div>

      <div className="flex flex-wrap items-end gap-3">
        <label className="flex min-w-48 flex-1 flex-col gap-1 text-sm"><span className="font-medium">Search</span>
          <input className={inputCls} value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} placeholder="Title, author, venue" /></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Status</span>
          <select className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value as typeof status); setPage(0); }}>
            {["all", "ready", "indexing", "parsing", "validating", "uploaded", "failed", "restricted"].map((x) => <option key={x} value={x}>{x[0].toUpperCase() + x.slice(1)}</option>)}
          </select></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Sort</span>
          <select className={inputCls} value={sort} onChange={(e) => setSort(e.target.value as typeof sort)}>
            <option value="addedAt">Newest</option><option value="title">Title</option><option value="year">Publication year</option>
          </select></label>
      </div>

      {isLoading ? <Skeleton className="h-48" /> : isError ? <StateView state="error" action={<Button onClick={() => refetch()}>Retry</Button>} />
        : rows.length === 0 ? <StateView state="empty" /> : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[640px] text-left text-sm">
            <caption className="sr-only">Sources</caption>
            <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
              <tr><th scope="col" className="px-4 py-3 font-medium">Source</th><th scope="col" className="px-4 py-3 font-medium">Type</th>
                {!projectId && <th scope="col" className="px-4 py-3 font-medium">Project</th>}
                <th scope="col" className="px-4 py-3 font-medium">Status</th><th scope="col" className="px-4 py-3 font-medium">Added</th><th scope="col" className="px-4 py-3"><span className="sr-only">Actions</span></th></tr>
            </thead>
            <tbody className="divide-y divide-line">
              {visible.map((d) => (
                <tr key={d.id} className="align-top">
                  <td className="px-4 py-3">
                    <Link href={`/app/projects/${d.projectId}/sources/${d.id}`} className="font-medium hover:text-primary hover:underline">{d.title}</Link>
                    <p className="text-xs text-muted">{d.authors.join(", ")} · {d.year}{d.sizeKb > 0 && ` · ${d.sizeKb} KB`}</p>
                    {stateOf(d) === "failed" && <p className="mt-1 text-xs text-danger">{d.pages[0].passages[0].text.startsWith("Parsing failed") ? d.pages[0].passages[0].text : "Validation failed: file is larger than the limit."}</p>}
                  </td>
                  <td className="px-4 py-3"><Badge>{d.kind.toUpperCase()}</Badge><p className="mt-1 text-xs text-muted">{d.sourceType}</p></td>
                  {!projectId && <td className="px-4 py-3 text-xs text-muted">{PROJECTS.find((p) => p.id === d.projectId)?.name}</td>}
                  <td className="px-4 py-3"><DocStatus status={stateOf(d)} /></td>
                  <td className="px-4 py-3 text-xs text-muted">{d.addedAt}</td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-1">
                      {stateOf(d) === "failed" && <button onClick={() => { setOverrides((o) => ({ ...o, [d.id]: "uploaded" })); simulate(d.id); }} className="grid size-9 place-items-center rounded-lg hover:bg-surface-2" aria-label={`Retry ${d.title}`}><RotateCcw className="size-4" /></button>}
                      <button onClick={() => setConfirm(d)} className="grid size-9 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-danger" aria-label={`Delete ${d.title}`}><Trash2 className="size-4" /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="flex items-center justify-between border-t border-line px-4 py-2 text-sm">
            <span className="text-muted">{rows.length} sources · page {page + 1} of {pages}</span>
            <span className="flex gap-1">
              <Button variant="ghost" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>Previous</Button>
              <Button variant="ghost" disabled={page >= pages - 1} onClick={() => setPage((p) => p + 1)}>Next</Button>
            </span>
          </div>
        </Card>
      )}

      <Modal open={!!confirm} onClose={() => setConfirm(null)} title="Delete this source?"
        actions={<Button variant="danger" onClick={() => { setRemoved((r) => [...r, confirm!.id]); setConfirm(null); show("Source removed from this view"); }}>Delete source</Button>}>
        <p><strong>{confirm?.title}</strong> will be removed together with its extracted passages and search index entries.</p>
        <p className="mt-2">Citations to it in saved answers and reports will be marked as “source deleted”. This preview only hides it in this session.</p>
      </Modal>
      <Toast message={toast} />
    </div>
  );
}
