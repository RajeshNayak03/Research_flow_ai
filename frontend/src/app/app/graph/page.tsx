"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import type { Core } from "cytoscape";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Maximize, Minus, Network, Plus } from "lucide-react";
import { Button, Card, PageHeader, StateView, Tabs, Toast, inputCls } from "@/components/ui";
import { buildGraph, getGraph, getProjects, type GraphRelation } from "@/lib/api";
import { useToast } from "@/lib/use-toast";

// Must match ai_engine/agents/graph.py TYPES.
const TYPES = ["concept", "method", "dataset", "metric", "organization", "person", "finding"] as const;
type NodeType = (typeof TYPES)[number];
// Shapes + colours so type is never conveyed by colour alone.
const STYLE: Record<NodeType, { color: string; shape: string }> = {
  concept: { color: "#4338ca", shape: "ellipse" }, method: { color: "#0e7490", shape: "round-rectangle" },
  dataset: { color: "#7c3aed", shape: "barrel" }, metric: { color: "#be185d", shape: "vee" },
  organization: { color: "#64748b", shape: "triangle" }, person: { color: "#047857", shape: "diamond" },
  finding: { color: "#92400e", shape: "hexagon" },
};
const styleOf = (t: string) => STYLE[t as NodeType] ?? STYLE.concept;

const Graph3D = dynamic(() => import("@/components/Graph3D"), { ssr: false, loading: () => <StateView state="loading" /> });

type Sel = { kind: "node"; id: string } | { kind: "edge"; id: string } | null;

const passageHref = (pid: string, r: GraphRelation) =>
  `/app/projects/${pid}/sources/${r.document_id}?page=${r.page}${r.char_start != null ? `&start=${r.char_start}&end=${r.char_end}` : ""}`;

export default function GraphPage() {
  const qc = useQueryClient();
  const [toast, show] = useToast();
  const box = useRef<HTMLDivElement>(null);
  const cy = useRef<Core | null>(null);
  const projects = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const [chosen, setChosen] = useState("");
  const pid = chosen || projects.data?.[0]?.id || "";
  const graph = useQuery({
    queryKey: ["graph", pid], queryFn: () => getGraph(pid), enabled: !!pid,
    refetchInterval: (q) => (q.state.data?.status?.status === "running" ? 2000 : false),
  });
  const build = useMutation({
    mutationFn: () => buildGraph(pid),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["graph", pid] }),
    onError: (e) => show((e as Error).message),
  });
  const [view, setView] = useState<"graph" | "3d" | "list">("graph");
  const [types, setTypes] = useState<NodeType[]>([...TYPES]);
  const [q, setQ] = useState("");
  const [sel, setSel] = useState<Sel>(null);

  const entities = useMemo(() => graph.data?.entities ?? [], [graph.data]);
  const relations = useMemo(() => graph.data?.relations ?? [], [graph.data]);
  const status = graph.data?.status;
  const running = status?.status === "running";
  const byId = useMemo(() => new Map(entities.map((e) => [e.id, e])), [entities]);
  const name = (id: string) => byId.get(id)?.name ?? id;

  useEffect(() => { setSel(null); }, [pid]);

  useEffect(() => {
    if (view !== "graph" || !box.current || !entities.length) return;
    let disposed = false;
    import("cytoscape").then(({ default: cytoscape }) => {
      if (disposed || !box.current) return;
      const css = getComputedStyle(document.documentElement);
      const ink = css.getPropertyValue("--ink").trim();
      const surface = css.getPropertyValue("--surface").trim();
      cy.current = cytoscape({
        container: box.current,
        elements: [
          ...entities.map((n) => ({ data: { id: n.id, label: n.name, type: n.type, size: 20 + Math.min(n.degree, 10) * 2 } })),
          ...relations.map((r) => ({ data: { id: r.id, source: r.source, target: r.target, label: r.label } })),
        ],
        layout: { name: "cose", animate: false, padding: 40, nodeRepulsion: () => 18000, idealEdgeLength: () => 110 },
        style: [
          { selector: "node", style: { label: "data(label)", "font-size": 11, color: ink, "text-valign": "bottom", "text-margin-y": 6, width: "data(size)", height: "data(size)",
            "text-background-color": surface, "text-background-opacity": 0.85, "text-background-padding": "2px", "text-wrap": "wrap", "text-max-width": "120px",
            "background-color": (n: cytoscape.NodeSingular) => styleOf(n.data("type")).color, shape: ((n: cytoscape.NodeSingular) => styleOf(n.data("type")).shape) as unknown as cytoscape.Css.NodeShape } },
          { selector: "edge", style: { width: 1.5, "line-color": "#94a3b8", "target-arrow-color": "#94a3b8", "target-arrow-shape": "triangle", "curve-style": "bezier", "font-size": 10, color: ink, "text-rotation": "autorotate", "text-background-color": surface, "text-background-opacity": 0.9 } },
          { selector: "edge:selected", style: { label: "data(label)" } }, // edge labels on selection only, to avoid clutter
          { selector: ":selected", style: { "border-width": 3, "border-color": "#a5b4fc", "line-color": "#4338ca" } },
          { selector: ".dim", style: { opacity: 0.15 } },
        ],
        wheelSensitivity: 0.3,
      });
      cy.current.on("tap", "node", (e) => setSel({ kind: "node", id: e.target.id() }));
      cy.current.on("tap", "edge", (e) => setSel({ kind: "edge", id: e.target.id() }));
    });
    return () => { disposed = true; cy.current?.destroy(); cy.current = null; };
  }, [view, entities, relations]);

  useEffect(() => {
    const c = cy.current;
    if (!c) return;
    c.nodes().forEach((n) => { n.style("display", types.includes(n.data("type")) ? "element" : "none"); });
    c.elements().removeClass("dim");
    if (q) c.nodes().filter((n) => !n.data("label").toLowerCase().includes(q.toLowerCase())).addClass("dim");
  }, [types, q, view, entities]);

  const shown = new Set(entities.filter((n) => types.includes(n.type as NodeType) && n.name.toLowerCase().includes(q.toLowerCase())).map((n) => n.id));
  const listed = relations.filter((r) => shown.has(r.source) || shown.has(r.target));

  if (projects.isLoading) return <StateView state="loading" />;
  if (!pid) return <StateView state="empty" action={<p className="text-sm text-muted">Create a project and add documents to build a graph.</p>} />;

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Knowledge graph" sub="Concepts, methods, datasets, metrics, organizations, people and findings named in your documents. Every relationship links to the passage it was extracted from."
        actions={<>
          <label className="flex items-center gap-2 text-sm"><span className="text-muted">Project</span>
            <select className={inputCls} value={pid} onChange={(e) => setChosen(e.target.value)}>{projects.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
          <Button onClick={() => build.mutate()} disabled={running || build.isPending}>
            {running ? <Loader2 className="size-4 animate-spin" /> : <Network className="size-4" />}{entities.length ? "Rebuild graph" : "Build graph"}
          </Button>
        </>} />

      <div aria-live="polite" className="mb-4 text-sm">
        {running && <p className="text-muted">Reading passages{status?.total ? `: batch ${status.done} of ${status.total}` : "…"} Private documents are read by the local model unless this project allows cloud.</p>}
        {status?.status === "failed" && <p className="text-danger">{status.error}</p>}
      </div>

      {graph.isLoading ? <StateView state="loading" /> : !entities.length ? (
        <Card><p className="text-sm text-muted">{running ? "The graph appears here when extraction finishes." :
          status?.status === "done" ? "No relationships were found that the passages state directly. Add more documents and rebuild." :
            "No graph yet. Build one from this project's ready documents."}</p></Card>
      ) : (<>
        <div className="mb-4 flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1 text-sm"><span className="font-medium">Search entities</span><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} /></label>
          <fieldset className="flex flex-wrap gap-2"><legend className="mb-1 text-sm font-medium">Show</legend>
            {TYPES.map((t) => (
              <label key={t} className="flex min-h-10 items-center gap-2 rounded-lg border border-line bg-surface px-3 text-sm capitalize">
                <input type="checkbox" checked={types.includes(t)} onChange={() => setTypes((x) => x.includes(t) ? x.filter((y) => y !== t) : [...x, t])} className="accent-[var(--primary)]" />
                <svg width="12" height="12" aria-hidden><rect width="12" height="12" rx={STYLE[t].shape === "ellipse" ? 6 : 2} fill={STYLE[t].color} /></svg>{t}
              </label>
            ))}
          </fieldset>
        </div>
        <Tabs label="Graph view" value={view} onChange={setView} tabs={[{ id: "graph", label: "Graph" }, { id: "3d", label: "3D" }, { id: "list", label: "Accessible list" }]} />
        <div className="mt-4 grid gap-4 lg:grid-cols-[1fr_320px]">
          {view === "graph" ? (
            <Card className="relative p-0">
              <div ref={box} className="h-[520px] w-full" role="img" aria-label="Knowledge graph. Use the Accessible list tab for the same information as text." />
              <div className="absolute right-3 top-3 flex flex-col gap-1">
                <Button variant="secondary" aria-label="Zoom in" onClick={() => cy.current?.zoom(cy.current.zoom() * 1.2)}><Plus className="size-4" /></Button>
                <Button variant="secondary" aria-label="Zoom out" onClick={() => cy.current?.zoom(cy.current.zoom() / 1.2)}><Minus className="size-4" /></Button>
                <Button variant="secondary" aria-label="Reset view" onClick={() => cy.current?.fit(undefined, 30)}><Maximize className="size-4" /></Button>
              </div>
            </Card>
          ) : view === "3d" ? (
            <Card className="relative h-[520px] p-0" role="img" aria-label="3D knowledge graph. Drag to rotate, scroll to zoom. Use the Accessible list tab for the same information as text.">
              <Graph3D entities={entities.filter((n) => types.includes(n.type as NodeType))}
                relations={relations.filter((r) => types.includes(byId.get(r.source)?.type as NodeType) && types.includes(byId.get(r.target)?.type as NodeType))}
                color={(t) => styleOf(t).color} selected={sel?.kind === "node" ? sel.id : null}
                dimmed={(id) => !!q && !name(id).toLowerCase().includes(q.toLowerCase())} onSelect={(id) => setSel({ kind: "node", id })} />
              <p className="pointer-events-none absolute bottom-2 left-3 text-xs text-muted">Drag to rotate · scroll to zoom · click a node for details</p>
            </Card>
          ) : (
            <Card className="overflow-x-auto p-0">
              <table className="w-full text-left text-sm">
                <caption className="sr-only">Relationships</caption>
                <thead className="text-xs uppercase tracking-wider text-muted"><tr><th scope="col" className="px-4 py-3">From</th><th scope="col" className="px-4 py-3">Relation</th><th scope="col" className="px-4 py-3">To</th><th scope="col" className="px-4 py-3">Source</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {listed.map((r) => (
                    <tr key={r.id}><td className="px-4 py-2">{name(r.source)}</td><td className="px-4 py-2 text-muted">{r.label}</td><td className="px-4 py-2">{name(r.target)}</td>
                      <td className="px-4 py-2"><button className="text-primary underline" onClick={() => setSel({ kind: "edge", id: r.id })}>{r.filename}, p. {r.page}</button></td></tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}
          <Card aria-live="polite">
            <h2 className="font-semibold">Details</h2>
            {!sel && <p className="mt-2 text-sm text-muted">Select an entity or relationship to see the passage it came from.</p>}
            {sel?.kind === "node" && byId.get(sel.id) && (() => { const n = byId.get(sel.id)!; const links = relations.filter((r) => r.source === n.id || r.target === n.id); return (
              <div className="mt-2 text-sm"><p className="font-medium">{n.name}</p><p className="capitalize text-muted">{n.type} · {n.mentions} mention{n.mentions === 1 ? "" : "s"}</p>
                <ul className="mt-3 flex flex-col gap-1">{links.map((r) => <li key={r.id}><button className="text-left hover:underline" onClick={() => setSel({ kind: "edge", id: r.id })}>{name(r.source)} <span className="text-muted">{r.label}</span> {name(r.target)}</button></li>)}</ul></div>); })()}
            {sel?.kind === "edge" && (() => { const r = relations.find((x) => x.id === sel.id); return r && (
              <div className="mt-2 text-sm"><p><strong>{name(r.source)}</strong> {r.label} <strong>{name(r.target)}</strong></p>
                <p className="mt-1 text-xs text-muted">Extracted by the model, not verified. Both names appear in the passage below.</p>
                <blockquote className="mt-3 border-l-2 border-primary pl-3 text-ink-2">“{r.passage}”
                  <footer className="mt-1 text-xs"><Link className="text-primary underline" href={passageHref(pid, r)}>{r.filename}, p. {r.page}</Link></footer></blockquote></div>); })()}
          </Card>
        </div>
        <p className="mt-3 text-xs text-muted">{entities.length} entities · {relations.length} relationships{status?.built_at ? ` · built ${status.built_at.slice(0, 16).replace("T", " ")}` : ""}</p>
      </>)}
      <Toast message={toast} />
    </div>
  );
}
