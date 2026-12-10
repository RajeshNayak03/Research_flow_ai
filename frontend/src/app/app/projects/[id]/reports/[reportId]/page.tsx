"use client";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Bold, Download, Heading2, History, Italic, List, ListOrdered, Quote, Save } from "lucide-react";
import { Badge, Button, Card, Modal, StateView, Toast, cx, inputCls } from "@/components/ui";
import { CANNED_RESULTS, REPORTS, findPassage, pickResult, type CannedResult } from "@/lib/mock-data";
import { STYLES, formatCitation, type CitationStyle } from "@/lib/citations";
import { useApp } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";
import { useToast } from "@/lib/use-toast";

const TEMPLATES = ["Research report", "Literature review", "Executive brief", "Comparative analysis", "Technical report"];

function initialHtml(title: string, r: CannedResult, order: string[]) {
  const cited = r.answer.filter((s) => !s.interpretation).map((s) => s.text.trim() + (s.cite ?? []).map((c) => ` [${order.indexOf(c) + 1}]`).join("")).join(" ");
  const interp = r.answer.filter((s) => s.interpretation).map((s) => s.text.trim()).join(" ");
  return `<h1>${title}</h1>
<p><em>Sample report generated from labelled development fixtures — not real research.</em></p>
<h2>Executive summary</h2><p>${cited}</p>
<h2>Objective</h2><p>${r.title}.</p>
<h2>Methodology</h2><ol>${r.plan.map((p) => `<li>${p}</li>`).join("")}</ol>
<h2>Findings</h2><ul>${r.claims.map((c) => `<li>${c.text} — <strong>${c.verdict}</strong>. ${c.note}</li>`).join("")}</ul>
${interp ? `<h2>Analysis</h2><blockquote>AI interpretation: ${interp}</blockquote>` : ""}
<h2>Limitations</h2><ul>${r.limitations.map((l) => `<li>${l}</li>`).join("")}</ul>
<h2>Conclusion</h2><p>Write your conclusion here.</p>`;
}

export default function ReportEditor() {
  const { reportId } = useParams<{ id: string; reportId: string }>();
  const hydrated = useHydrated();
  const session = useApp((s) => s.sessions.find((x) => x.id === reportId));
  const saved = useApp((s) => s.reports[reportId]);
  const saveReport = useApp((s) => s.saveReport);
  const fixed = REPORTS.find((r) => r.id === reportId);
  const result = fixed ? CANNED_RESULTS[fixed.resultIndex] : session ? pickResult(session.question) : null;
  const title = fixed?.title ?? session?.question ?? "Report";
  const order = useMemo(() => (result ? [...new Set(result.answer.flatMap((s) => s.cite ?? []))] : []), [result]);

  const [status, setStatus] = useState<"saved" | "saving" | "unsaved">("saved");
  const [template, setTemplate] = useState(fixed?.template ?? TEMPLATES[0]);
  const [style, setStyle] = useState<CitationStyle>("APA");
  const [exportOpen, setExportOpen] = useState(false);
  const [format, setFormat] = useState("md");
  const [historyOpen, setHistoryOpen] = useState(false);
  const [toast, show] = useToast();
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const editor = useEditor({
    extensions: [StarterKit],
    immediatelyRender: false,
    editorProps: { attributes: { class: "prose-report min-h-[60vh]", "aria-label": "Report content", role: "textbox", "aria-multiline": "true" } },
    onUpdate: ({ editor }) => {
      setStatus("unsaved");
      clearTimeout(timer.current);
      timer.current = setTimeout(() => { setStatus("saving"); saveReport(reportId, editor.getHTML()); setTimeout(() => setStatus("saved"), 300); }, 800);
    },
  }, [reportId]);

  useEffect(() => {
    if (editor && hydrated && result && editor.isEmpty) editor.commands.setContent(saved?.html ?? initialHtml(title, result, order));
  }, [editor, hydrated]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const warn = (e: BeforeUnloadEvent) => { if (status !== "saved") e.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [status]);

  if (!hydrated) return <StateView state="loading" />;
  if (!result) return <StateView state="denied" />;

  // One entry per cited passage so in-text numbers map 1:1; the page tells repeated sources apart.
  const refs = order.map((id, i) => { const h = findPassage(id)!; return `${formatCitation(h.doc, style, i + 1)} (p. ${h.page.n})`; });

  const doExport = () => {
    if (!editor) return;
    if (format === "pdf") { setExportOpen(false); setTimeout(() => window.print(), 100); return; }
    const refsText = refs.map((r, i) => (style === "IEEE" ? r : `${i + 1}. ${r}`));
    const content = format === "html"
      ? `<!doctype html><html lang="en"><meta charset="utf-8"><title>${title}</title><body>${editor.getHTML()}<h2>References</h2><ol>${refsText.map((r) => `<li>${r}</li>`).join("")}</ol></body></html>`
      : `${editor.getText({ blockSeparator: "\n\n" })}\n\n## References\n\n${refsText.join("\n")}\n`;
    const url = URL.createObjectURL(new Blob([content], { type: format === "html" ? "text/html" : "text/markdown" }));
    Object.assign(document.createElement("a"), { href: url, download: `report.${format}` }).click();
    URL.revokeObjectURL(url);
    setExportOpen(false); show(`Exported ${format.toUpperCase()}`);
  };

  const tool = (label: string, icon: React.ReactNode, action: () => void, active?: boolean) => (
    <button type="button" onClick={action} aria-label={label} aria-pressed={active} title={label}
      className={cx("grid size-9 place-items-center rounded-md hover:bg-surface-2", active && "bg-surface-2 text-primary")}>{icon}</button>
  );

  return (
    <div className="mx-auto max-w-4xl">
      <div className="mb-4 flex flex-wrap items-center gap-2 print:hidden">
        <label className="flex items-center gap-2 text-sm"><span className="text-muted">Template</span>
          <select className={inputCls} value={template} onChange={(e) => setTemplate(e.target.value)}>{TEMPLATES.map((t) => <option key={t}>{t}</option>)}</select></label>
        <label className="flex items-center gap-2 text-sm"><span className="text-muted">Citation style</span>
          <select className={inputCls} value={style} onChange={(e) => setStyle(e.target.value as CitationStyle)}>{STYLES.map((s) => <option key={s}>{s}</option>)}</select></label>
        <span role="status" aria-live="polite" className="ml-auto text-sm text-muted">{status === "saved" ? "All changes saved (this browser)" : status === "saving" ? "Saving…" : "Unsaved changes"}</span>
        <Button variant="secondary" onClick={() => { if (editor) { saveReport(reportId, editor.getHTML(), true); show("Version saved"); } }}><Save className="size-4" /> Save version</Button>
        <Button variant="secondary" onClick={() => setHistoryOpen(true)}><History className="size-4" /> History</Button>
        <Button onClick={() => setExportOpen(true)}><Download className="size-4" /> Export</Button>
      </div>

      <Card className="p-0">
        <div role="toolbar" aria-label="Formatting" className="flex flex-wrap gap-1 border-b border-line p-2 print:hidden">
          {editor && <>
            {tool("Bold", <Bold className="size-4" />, () => editor.chain().focus().toggleBold().run(), editor.isActive("bold"))}
            {tool("Italic", <Italic className="size-4" />, () => editor.chain().focus().toggleItalic().run(), editor.isActive("italic"))}
            {tool("Heading", <Heading2 className="size-4" />, () => editor.chain().focus().toggleHeading({ level: 2 }).run(), editor.isActive("heading", { level: 2 }))}
            {tool("Bulleted list", <List className="size-4" />, () => editor.chain().focus().toggleBulletList().run(), editor.isActive("bulletList"))}
            {tool("Numbered list", <ListOrdered className="size-4" />, () => editor.chain().focus().toggleOrderedList().run(), editor.isActive("orderedList"))}
            {tool("Quote", <Quote className="size-4" />, () => editor.chain().focus().toggleBlockquote().run(), editor.isActive("blockquote"))}
          </>}
          <Badge className="ml-auto self-center">{template}</Badge>
        </div>
        <div className="px-6 py-6 sm:px-10"><EditorContent editor={editor} /></div>
        <section className="border-t border-line px-6 py-5 sm:px-10" aria-label="References">
          <h2 className="font-semibold">References <span className="text-sm font-normal text-muted">({style}, kept stable while you edit)</span></h2>
          <ol className={cx("mt-2 space-y-1.5 text-sm", style !== "IEEE" && "list-decimal pl-5")}>{refs.map((r, i) => <li key={i}>{r}</li>)}</ol>
        </section>
      </Card>

      <Modal open={exportOpen} onClose={() => setExportOpen(false)} title="Export report" actions={<Button onClick={doExport}>Export</Button>}>
        <fieldset className="flex flex-col gap-2">
          <legend className="mb-1 font-medium text-ink">Format</legend>
          {[["md", "Markdown"], ["html", "HTML"], ["pdf", "PDF (browser print dialog)"]].map(([v, l]) => (
            <label key={v} className="flex min-h-9 items-center gap-2"><input type="radio" name="fmt" checked={format === v} onChange={() => setFormat(v)} className="accent-[var(--primary)]" />{l}</label>
          ))}
          <p className="text-xs text-muted">DOCX, PPTX, BibTeX and RIS exports arrive with the backend (Phase 3A/3B). References use the {style} style selected above.</p>
        </fieldset>
      </Modal>

      <Modal open={historyOpen} onClose={() => setHistoryOpen(false)} title="Version history">
        {(saved?.versions ?? []).length === 0 ? <p>No saved versions yet. Use “Save version” to keep a snapshot.</p> : (
          <ul className="flex flex-col gap-2">
            {saved!.versions.map((v) => (
              <li key={v.at} className="flex items-center justify-between gap-2">
                <span>{new Date(v.at).toLocaleString()}</span>
                <Button variant="secondary" onClick={() => { editor?.commands.setContent(v.html); saveReport(reportId, v.html); setHistoryOpen(false); show("Version restored"); }}>Restore</Button>
              </li>
            ))}
          </ul>
        )}
      </Modal>
      <Toast message={toast} />
    </div>
  );
}
