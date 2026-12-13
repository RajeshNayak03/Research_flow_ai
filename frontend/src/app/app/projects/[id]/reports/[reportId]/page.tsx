"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { ButtonLink, Card, StateView, cx, inputCls } from "@/components/ui";
import { RUN_FINISHED, exportUrl, getRun, type ExportFormat, REF_STYLES, type RefStyle } from "@/lib/api";

const FORMATS: [ExportFormat, string][] = [["pdf", "PDF"], ["docx", "Word"], ["pptx", "PowerPoint"], ["xlsx", "Excel"], ["csv", "CSV"], ["md", "Markdown"], ["html", "HTML"], ["bib", "BibTeX"], ["ris", "RIS"]];

/** The server-built report of a completed run: preview plus downloads. Built from the saved result, including the
 *  user's edits (made on the run page); edited claims that were not re-checked are listed under limitations. */
export default function RunReport() {
  const { id, reportId } = useParams<{ id: string; reportId: string }>();
  const run = useQuery({ queryKey: ["run", reportId], queryFn: () => getRun(reportId), retry: false });
  const [style, setStyle] = useState<RefStyle>("apa");

  if (run.isLoading) return <StateView state="loading" />;
  if (!run.data) return <StateView state="denied" action={<ButtonLink href="/app/reports" variant="secondary">All reports</ButtonLink>} />;
  if (!RUN_FINISHED.includes(run.data.status)) {
    return <StateView state="empty" action={<><p className="text-sm text-muted">This run has not finished, so there is no report yet.</p>
      <ButtonLink href={`/app/projects/${id}/research/${reportId}`} variant="secondary">Open the run</ButtonLink></>} />;
  }

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <label className="flex items-center gap-2 text-sm"><span className="text-muted">References</span>
          <select className={inputCls} value={style} onChange={(e) => setStyle(e.target.value as RefStyle)}>
            {REF_STYLES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <div className="ml-auto flex flex-wrap gap-2">
          {FORMATS.map(([f, label]) => (
            <a key={f} href={exportUrl(reportId, f, style)} download
              className={cx("inline-flex min-h-10 items-center gap-1.5 rounded-lg px-3 text-sm font-medium",
                f === "pdf" ? "bg-primary text-primary-ink hover:opacity-90" : "bg-surface-2 hover:bg-line")}>
              <Download className="size-4" /> {label}</a>
          ))}
        </div>
      </div>
      <p className="text-sm text-muted">BibTeX and RIS hold the cited sources only. Excel and CSV hold the claim checks and references as tables. Missing authors, years or DOIs are left out, never guessed.</p>
      <Card className="p-0">
        <iframe title="Report preview" src={exportUrl(reportId, "html", style)} sandbox="" className="h-[75vh] w-full rounded-xl bg-white" />
      </Card>
      <p className="text-sm"><ButtonLink href={`/app/projects/${id}/research/${reportId}`} variant="ghost">Back to the run</ButtonLink></p>
    </div>
  );
}
