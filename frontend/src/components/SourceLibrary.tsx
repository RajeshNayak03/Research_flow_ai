"use client";
import Link from "next/link";
import { useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileUp, Link2, Trash2 } from "lucide-react";
import { Badge, Button, Card, Modal, Skeleton, StateView, Toast, cx, inputCls } from "@/components/ui";
import { DocStatus } from "@/components/DocStatus";
import { LOW_OCR, addDocumentUrl, deleteDocument, getDocuments, getProjects, uploadDocument, type RealDoc } from "@/lib/api";
import type { DocStatus as S } from "@/lib/mock-data";
import { useToast } from "@/lib/use-toast";

const PAGE = 5;
const BUSY: S[] = ["uploaded", "parsing", "indexing"];

/** Source library (UI_UX §14): upload, search, filter, sort, paginate, delete with explanation. */
export function SourceLibrary({ projectId, initialQuery = "" }: { projectId?: string; initialQuery?: string }) {
  const qc = useQueryClient();
  const key = ["documents", projectId ?? "all"];
  // Poll while anything is still processing, so status moves on its own.
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: key, queryFn: () => getDocuments(projectId),
    refetchInterval: (q) => (q.state.data?.some((d) => BUSY.includes(d.status)) ? 1000 : false) });
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects, enabled: !projectId });
  const [q, setQ] = useState(initialQuery);
  const [status, setStatus] = useState<"all" | S>("all");
  const [sort, setSort] = useState<"addedAt" | "title" | "year">("addedAt");
  const [page, setPage] = useState(0);
  const [confirm, setConfirm] = useState<RealDoc | null>(null);
  const [toast, show] = useToast();
  const refresh = () => qc.invalidateQueries({ queryKey: ["documents"] });

  const stateOf = (d: RealDoc) => d.status;

  const addFiles = async (files: FileList | null) => {
    if (!files || !projectId) return;
    for (const f of Array.from(files)) {
      try {
        const { duplicate } = await uploadDocument(projectId, f);
        show(duplicate ? `${f.name} is already in this project` : `${f.name} uploaded, processing…`);
      } catch (e) { show(`${f.name}: ${(e as Error).message}`); }
    }
    refresh();
  };

  const [url, setUrl] = useState("");
  const [fetching, setFetching] = useState(false);
  const addUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !url.trim()) return;
    setFetching(true);
    try {
      const { doc, duplicate } = await addDocumentUrl(projectId, url.trim());
      show(duplicate ? `${doc.title} is already in this project` : `${doc.title} fetched, processing…`);
      setUrl("");
    } catch (err) { show((err as Error).message); }
    setFetching(false);
    refresh();
  };

  const remove = async (d: RealDoc) => {
    try { await deleteDocument(d.id); show("Source deleted"); } catch (e) { show((e as Error).message); }
    refresh();
  };

  const rows = useMemo(() => {
    return (data ?? [])
      .filter((d) => status === "all" || stateOf(d) === status)
      .filter((d) => !q || `${d.title} ${d.authors.join(" ")} ${d.venue}`.toLowerCase().includes(q.toLowerCase()))
      .sort((a, b) => (sort === "title" ? a.title.localeCompare(b.title) : sort === "year" ? b.year - a.year : b.addedAt.localeCompare(a.addedAt)));
  }, [data, status, q, sort]);
  const pages = Math.max(1, Math.ceil(rows.length / PAGE));
  const visible = rows.slice(page * PAGE, page * PAGE + PAGE);

  return (
    <div className="flex flex-col gap-5">
      <div className="grid gap-4 md:grid-cols-2">
        {projectId ? <label className="flex min-h-24 cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-line bg-surface px-4 text-center text-sm text-muted hover:border-primary/50 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-[var(--accent)]"
          onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}>
          <FileUp className="size-5" /> Drop files here or choose files
          <span className="text-xs">PDF (scanned ones too, via OCR), DOCX, PPTX, TXT, source code · up to 25 MB · text is indexed on your computer</span>
          <input type="file" multiple accept=".pdf,.docx,.pptx,.txt,.md,.py,.js,.jsx,.ts,.tsx,.java,.go,.rs,.c,.h,.cpp,.hpp,.cs,.rb,.php,.kt,.swift,.scala,.sql,.sh,.json,.yaml,.yml,.toml,.ipynb" className="sr-only" onChange={(e) => { addFiles(e.target.files); e.target.value = ""; }} />
        </label> : <Card className="p-4 text-sm text-muted">Open a project to upload files into it.</Card>}
        <Card className="flex flex-col justify-center gap-2 p-4">
          <label htmlFor="url-import" className="flex items-center gap-2 text-sm font-medium"><Link2 className="size-4" /> Import from URL</label>
          {projectId ? (
            <form onSubmit={addUrl} className="flex gap-2">
              <input id="url-import" type="url" className={cx(inputCls, "flex-1")} placeholder="https://…" value={url} onChange={(e) => setUrl(e.target.value)} />
              <Button type="submit" variant="secondary" disabled={!url.trim() || fetching}>{fetching ? "Fetching…" : "Add"}</Button>
            </form>
          ) : <p className="text-xs text-muted">Open a project to add a link to it.</p>}
          <p className="text-xs text-muted">A web page or PDF on a public site. Addresses on private networks are refused.</p>
        </Card>
      </div>

      <div className="flex flex-wrap items-end gap-3">
        <label className="flex min-w-48 flex-1 flex-col gap-1 text-sm"><span className="font-medium">Search</span>
          <input className={inputCls} value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} placeholder="Title, author, venue" /></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Status</span>
          <select className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value as typeof status); setPage(0); }}>
            {["all", "ready", "indexing", "parsing", "uploaded", "failed"].map((x) => <option key={x} value={x}>{x[0].toUpperCase() + x.slice(1)}</option>)}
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
                    <Link href={`/app/projects/${d.projectId}/sources/${d.id}`} className="font-medium hover:text-primary hover:underline">{d.title}</Link>{"version" in d && (d.version as number) > 1 && <span className="ml-2 text-xs text-muted">v{d.version as number}</span>}
                    <p className="text-xs text-muted">{d.pageCount > 0 && `${d.pageCount} pages · `}{d.sizeKb} KB</p>
                    {d.ocr && <p className={cx("mt-1 text-xs", d.ocr.mean_confidence < LOW_OCR ? "text-warn" : "text-muted")}>
                      Scanned: {d.ocr.pages.length} page{d.ocr.pages.length > 1 && "s"} read with OCR, {Math.round(d.ocr.mean_confidence)}% confidence
                      {d.ocr.low_confidence_pages.length > 0 && ` · check page ${d.ocr.low_confidence_pages.join(", ")}`}</p>}
                    {stateOf(d) === "failed" && <p className="mt-1 text-xs text-danger">{d.error}</p>}
                  </td>
                  <td className="px-4 py-3"><Badge>{d.kind.toUpperCase()}</Badge><p className="mt-1 text-xs text-muted">{d.sourceType}</p></td>
                  {!projectId && <td className="px-4 py-3 text-xs text-muted">{projects.data?.find((p) => p.id === d.projectId)?.name}</td>}
                  <td className="px-4 py-3"><DocStatus status={stateOf(d)} /></td>
                  <td className="px-4 py-3 text-xs text-muted">{d.addedAt}</td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-1">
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
        actions={<Button variant="danger" onClick={() => { remove(confirm!); setConfirm(null); }}>Delete source</Button>}>
        <p><strong>{confirm?.title}</strong> will be removed together with its extracted passages and search index entries.</p>
        <p className="mt-2">Saved answers keep their text, but their citations to it can no longer be opened.</p>
      </Modal>
      <Toast message={toast} />
    </div>
  );
}
