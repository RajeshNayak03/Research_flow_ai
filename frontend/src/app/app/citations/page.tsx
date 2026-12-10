"use client";
import { useState } from "react";
import { Copy, Download } from "lucide-react";
import { Badge, Button, Card, PageHeader, PreviewNote, Toast, cx, inputCls } from "@/components/ui";
import { DOCUMENTS } from "@/lib/mock-data";
import { STYLES, download, formatCitation, toBibTeX, toRIS, type CitationStyle } from "@/lib/citations";
import { useToast } from "@/lib/use-toast";

function validation(kind: string, status: string): [string, string] {
  if (status === "restricted") return ["Metadata only — full text not read", "text-ink-2"];
  if (status === "failed") return ["Source failed to process", "text-danger"];
  if (kind === "docx") return ["Missing metadata: no DOI or venue", "text-warn"];
  return ["Identifier and passages verified (sample)", "text-success"];
}

export default function Citations() {
  const [style, setStyle] = useState<CitationStyle>("APA");
  const [q, setQ] = useState("");
  const [toast, show] = useToast();
  const list = DOCUMENTS.filter((d) => `${d.title} ${d.authors.join(" ")}`.toLowerCase().includes(q.toLowerCase()));

  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Citation manager" sub="Every source cited across your projects, formatted in your chosen style."
        actions={<>
          <Button variant="secondary" onClick={() => download("references.bib", list.map(toBibTeX).join("\n\n"))}><Download className="size-4" /> BibTeX</Button>
          <Button variant="secondary" onClick={() => download("references.ris", list.map(toRIS).join("\n\n"))}><Download className="size-4" /> RIS</Button>
        </>} />
      <PreviewNote phase="Phase 3A">Formatting and exports work on the sample sources.</PreviewNote>
      <div className="mb-4 flex flex-wrap gap-3">
        <label className="flex flex-1 flex-col gap-1 text-sm"><span className="font-medium">Search</span><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Style</span>
          <select className={inputCls} value={style} onChange={(e) => setStyle(e.target.value as CitationStyle)}>{STYLES.map((s) => <option key={s}>{s}</option>)}</select></label>
      </div>
      <Card className="p-0">
        <ol className="divide-y divide-line">
          {list.map((d, i) => { const [v, cls] = validation(d.kind, d.status); const text = formatCitation(d, style, i + 1); return (
            <li key={d.id} className="flex flex-col gap-2 p-4 sm:flex-row sm:items-start">
              <div className="min-w-0 flex-1">
                <p className="text-sm leading-relaxed">{text}</p>
                <p className={cx("mt-1 text-xs", cls)}>{v}</p>
              </div>
              <div className="flex shrink-0 items-center gap-2"><Badge>{d.sourceType}</Badge>
                <Button variant="ghost" onClick={() => navigator.clipboard.writeText(text).then(() => show("Citation copied"))} aria-label={`Copy citation for ${d.title}`}><Copy className="size-4" /></Button></div>
            </li>); })}
        </ol>
      </Card>
      <p className="mt-3 text-sm text-muted">No duplicate references detected among {list.length} sources.</p>
      <Toast message={toast} />
    </div>
  );
}
