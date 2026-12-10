"use client";
import { useEffect, useRef, useState } from "react";
import type { Core } from "cytoscape";
import { Maximize, Minus, Plus } from "lucide-react";
import { Button, Card, PageHeader, PreviewNote, Tabs, cx, inputCls } from "@/components/ui";
import { GRAPH, findPassage } from "@/lib/mock-data";

const TYPES = ["concept", "paper", "author", "finding", "organization"] as const;
type NodeType = (typeof TYPES)[number];
// Shapes + colours so type is never conveyed by colour alone.
const STYLE: Record<NodeType, { color: string; shape: string }> = {
  concept: { color: "#4338ca", shape: "ellipse" }, paper: { color: "#0e7490", shape: "round-rectangle" },
  author: { color: "#047857", shape: "diamond" }, finding: { color: "#92400e", shape: "hexagon" }, organization: { color: "#64748b", shape: "triangle" },
};

type Sel = { kind: "node"; id: string } | { kind: "edge"; source: string; target: string; label: string; evidence: string } | null;

export default function GraphPage() {
  const box = useRef<HTMLDivElement>(null);
  const cy = useRef<Core | null>(null);
  const [view, setView] = useState<"graph" | "list">("graph");
  const [types, setTypes] = useState<NodeType[]>([...TYPES]);
  const [q, setQ] = useState("");
  const [sel, setSel] = useState<Sel>(null);

  useEffect(() => {
    if (view !== "graph" || !box.current) return;
    let disposed = false;
    import("cytoscape").then(({ default: cytoscape }) => {
      if (disposed || !box.current) return;
      const css = getComputedStyle(document.documentElement);
      const ink = css.getPropertyValue("--ink").trim();
      const surface = css.getPropertyValue("--surface").trim();
      cy.current = cytoscape({
        container: box.current,
        elements: [
          ...GRAPH.nodes.map((n) => ({ data: { id: n.id, label: n.label, type: n.type } })),
          ...GRAPH.edges.map((e, i) => ({ data: { id: `e${i}`, source: e.source, target: e.target, label: e.label, evidence: e.evidence } })),
        ],
        layout: { name: "cose", animate: false, padding: 40, nodeRepulsion: () => 18000, idealEdgeLength: () => 110 },
        style: [
          { selector: "node", style: { label: "data(label)", "font-size": 11, color: ink, "text-valign": "bottom", "text-margin-y": 6, width: 26, height: 26,
            "text-background-color": surface, "text-background-opacity": 0.85, "text-background-padding": "2px", "text-wrap": "wrap", "text-max-width": "120px",
            "background-color": (n: cytoscape.NodeSingular) => STYLE[n.data("type") as NodeType].color, shape: ((n: cytoscape.NodeSingular) => STYLE[n.data("type") as NodeType].shape) as unknown as cytoscape.Css.NodeShape } },
          { selector: "edge", style: { width: 1.5, "line-color": "#94a3b8", "target-arrow-color": "#94a3b8", "target-arrow-shape": "triangle", "curve-style": "bezier", "font-size": 10, color: ink, "text-rotation": "autorotate", "text-background-color": surface, "text-background-opacity": 0.9 } },
          { selector: "edge:selected", style: { label: "data(label)" } }, // edge labels on selection only, to avoid clutter
          { selector: ":selected", style: { "border-width": 3, "border-color": "#a5b4fc", "line-color": "#4338ca" } },
          { selector: ".dim", style: { opacity: 0.15 } },
        ],
        wheelSensitivity: 0.3,
      });
      cy.current.on("tap", "node", (e) => setSel({ kind: "node", id: e.target.id() }));
      cy.current.on("tap", "edge", (e) => setSel({ kind: "edge", source: e.target.data("source"), target: e.target.data("target"), label: e.target.data("label"), evidence: e.target.data("evidence") }));
    });
    return () => { disposed = true; cy.current?.destroy(); cy.current = null; };
  }, [view]);

  useEffect(() => {
    const c = cy.current;
    if (!c) return;
    c.nodes().forEach((n) => { n.style("display", types.includes(n.data("type")) ? "element" : "none"); });
    c.elements().removeClass("dim");
    if (q) c.nodes().filter((n) => !n.data("label").toLowerCase().includes(q.toLowerCase())).addClass("dim");
  }, [types, q, view]);

  const label = (id: string) => GRAPH.nodes.find((n) => n.id === id)?.label ?? id;
  const nodes = GRAPH.nodes.filter((n) => types.includes(n.type as NodeType) && n.label.toLowerCase().includes(q.toLowerCase()));

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Knowledge graph" sub="Papers, authors, concepts, findings and organizations. Every edge links to the passage it was extracted from." />
      <PreviewNote phase="Phase 3B">Default view is 2D; a 3D view is planned only once the graph backend exists.</PreviewNote>
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Search nodes</span><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <fieldset className="flex flex-wrap gap-2"><legend className="mb-1 text-sm font-medium">Show</legend>
          {TYPES.map((t) => (
            <label key={t} className="flex min-h-10 items-center gap-2 rounded-lg border border-line bg-surface px-3 text-sm capitalize">
              <input type="checkbox" checked={types.includes(t)} onChange={() => setTypes((x) => x.includes(t) ? x.filter((y) => y !== t) : [...x, t])} className="accent-[var(--primary)]" />
              <svg width="12" height="12" aria-hidden><rect width="12" height="12" rx={STYLE[t].shape === "ellipse" ? 6 : 2} fill={STYLE[t].color} /></svg>{t}
            </label>
          ))}
        </fieldset>
      </div>
      <Tabs label="Graph view" value={view} onChange={setView} tabs={[{ id: "graph", label: "Graph" }, { id: "list", label: "Accessible list" }]} />
      <div className="mt-4 grid gap-4 lg:grid-cols-[1fr_300px]">
        {view === "graph" ? (
          <Card className="relative p-0">
            <div ref={box} className="h-[520px] w-full" role="img" aria-label="Knowledge graph. Use the Accessible list tab for the same information as text." />
            <div className="absolute right-3 top-3 flex flex-col gap-1">
              <Button variant="secondary" aria-label="Zoom in" onClick={() => cy.current?.zoom(cy.current.zoom() * 1.2)}><Plus className="size-4" /></Button>
              <Button variant="secondary" aria-label="Zoom out" onClick={() => cy.current?.zoom(cy.current.zoom() / 1.2)}><Minus className="size-4" /></Button>
              <Button variant="secondary" aria-label="Reset view" onClick={() => cy.current?.fit(undefined, 30)}><Maximize className="size-4" /></Button>
            </div>
          </Card>
        ) : (
          <Card className="overflow-x-auto p-0">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Relationships</caption>
              <thead className="text-xs uppercase tracking-wider text-muted"><tr><th scope="col" className="px-4 py-3">From</th><th scope="col" className="px-4 py-3">Relation</th><th scope="col" className="px-4 py-3">To</th><th scope="col" className="px-4 py-3">Evidence</th></tr></thead>
              <tbody className="divide-y divide-line">
                {GRAPH.edges.filter((e) => nodes.some((n) => n.id === e.source) || nodes.some((n) => n.id === e.target)).map((e, i) => (
                  <tr key={i}><td className="px-4 py-2">{label(e.source)}</td><td className="px-4 py-2 text-muted">{e.label}</td><td className="px-4 py-2">{label(e.target)}</td>
                    <td className="px-4 py-2"><button className="text-primary underline" onClick={() => setSel({ kind: "edge", ...e })}>View</button></td></tr>
                ))}
              </tbody>
            </table>
          </Card>
        )}
        <Card aria-live="polite">
          <h2 className="font-semibold">Details</h2>
          {!sel && <p className="mt-2 text-sm text-muted">Select a node or edge to see its sources and provenance.</p>}
          {sel?.kind === "node" && (() => { const n = GRAPH.nodes.find((x) => x.id === sel.id)!; const links = GRAPH.edges.filter((e) => e.source === n.id || e.target === n.id); return (
            <div className="mt-2 text-sm"><p className="font-medium">{n.label}</p><p className="capitalize text-muted">{n.type}</p>
              <ul className="mt-3 flex flex-col gap-1">{links.map((e, i) => <li key={i}>{label(e.source)} <span className="text-muted">{e.label}</span> {label(e.target)}</li>)}</ul></div>); })()}
          {sel?.kind === "edge" && (() => { const h = findPassage(sel.evidence); return (
            <div className="mt-2 text-sm"><p><strong>{label(sel.source)}</strong> {sel.label} <strong>{label(sel.target)}</strong></p>
              <p className="mt-1 text-xs text-muted">Extracted relationship (not inferred)</p>
              {h && <blockquote className="mt-3 border-l-2 border-primary pl-3 text-ink-2">“{h.passage.text}”<footer className="mt-1 text-xs text-muted">{h.doc.title}, p. {h.page.n}</footer></blockquote>}</div>); })()}
        </Card>
      </div>
      <p className={cx("mt-3 text-xs text-muted")}>{GRAPH.nodes.length} nodes · {GRAPH.edges.length} edges (sample). Large graphs will load progressively.</p>
    </div>
  );
}
