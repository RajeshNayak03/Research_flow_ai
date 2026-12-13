"use client";
// 3D view of the knowledge graph (workflow §11 "graph visualization"). Loaded lazily with next/dynamic (ssr:false).
// The 2D view and the accessible list stay the main views; this one is for exploring dense graphs.
import { Canvas } from "@react-three/fiber";
import { Line, OrbitControls } from "@react-three/drei";
import { useEffect, useMemo, useState } from "react";
import { CanvasTexture, SRGBColorSpace } from "three";
import type { GraphEntity, GraphRelation } from "@/lib/api";

type V = [number, number, number];

/** Small force layout in 3D: repulsion between all nodes, springs along edges, pull to the centre. Deterministic
 *  start (golden-angle sphere) so the same graph always lands the same way. shortcut: O(n²) per step, fine to a
 *  few hundred nodes; use a Barnes-Hut layout if graphs get bigger. */
export function layout3d(ids: string[], edges: [string, string][], steps = 200): Map<string, V> {
  const n = ids.length, idx = new Map(ids.map((id, i) => [id, i]));
  const p: V[] = ids.map((_, i) => {
    const y = n > 1 ? 1 - (2 * i) / (n - 1) : 0, r = Math.sqrt(1 - y * y), a = i * 2.39996;
    return [Math.cos(a) * r * 4, y * 4, Math.sin(a) * r * 4];
  });
  const e = edges.map(([a, b]) => [idx.get(a), idx.get(b)]).filter((x): x is [number, number] => x[0] != null && x[1] != null);
  for (let s = 0; s < steps; s++) {
    const f: V[] = p.map(() => [0, 0, 0]);
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const d = [0, 1, 2].map((k) => p[i][k] - p[j][k]); const l2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2 + 0.01;
      for (let k = 0; k < 3; k++) { const v = (d[k] / l2) * 2; f[i][k] += v; f[j][k] -= v; }
    }
    for (const [a, b] of e) for (let k = 0; k < 3; k++) { const v = (p[b][k] - p[a][k]) * 0.05; f[a][k] += v; f[b][k] -= v; }
    const t = 0.5 * (1 - s / steps);
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) p[i][k] += Math.max(-t, Math.min(t, f[i][k] - p[i][k] * 0.01));
  }
  // centre and fit in a sphere of radius 5, so the camera sees every graph the same size
  const c = [0, 1, 2].map((k) => p.reduce((a, v) => a + v[k], 0) / (n || 1));
  const r = Math.max(1e-6, ...p.map((v) => Math.hypot(v[0] - c[0], v[1] - c[1], v[2] - c[2])));
  return new Map(ids.map((id, i) => [id, p[i].map((v, k) => ((v - c[k]) / r) * 5) as V]));
}

/** Text label as a sprite drawn on a canvas: no font download and no extra React roots. */
function Label({ text, color, y }: { text: string; color: string; y: number }) {
  const tex = useMemo(() => {
    const c = document.createElement("canvas"), ctx = c.getContext("2d")!, font = "500 40px system-ui, sans-serif";
    ctx.font = font; c.width = Math.ceil(ctx.measureText(text).width) + 24; c.height = 56;
    ctx.font = font; ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.fillRect(0, 0, c.width, c.height);
    ctx.fillStyle = color; ctx.textBaseline = "middle"; ctx.fillText(text, 12, 29);
    const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; return t;
  }, [text, color]);
  useEffect(() => () => tex.dispose(), [tex]);
  const w = (tex.image as HTMLCanvasElement).width / 140;
  return <sprite position={[0, y, 0]} scale={[w, 0.4, 1]}><spriteMaterial map={tex} depthTest={false} transparent toneMapped={false} /></sprite>;
}

export default function Graph3D({ entities, relations, color, selected, dimmed, onSelect }: {
  entities: GraphEntity[]; relations: GraphRelation[]; color: (type: string) => string; selected: string | null;
  dimmed: (id: string) => boolean; onSelect: (id: string) => void;
}) {
  const pos = useMemo(() => layout3d(entities.map((x) => x.id), relations.map((r) => [r.source, r.target])), [entities, relations]);
  const [hover, setHover] = useState<string | null>(null);
  const top = useMemo(() => new Set([...entities].sort((a, b) => b.degree - a.degree).slice(0, 8).map((x) => x.id)), [entities]);
  const css = typeof window !== "undefined" ? getComputedStyle(document.documentElement) : null;
  const ink = css?.getPropertyValue("--ink").trim() || "#0f172a";
  return (
    <Canvas camera={{ position: [0, 0, 14], fov: 50 }} dpr={[1, 2]}>
      <ambientLight intensity={0.8} /><directionalLight position={[5, 8, 5]} intensity={0.8} />
      {relations.map((r) => { const a = pos.get(r.source), b = pos.get(r.target); return a && b &&
        <Line key={r.id} points={[a, b]} color="#94a3b8" lineWidth={1} transparent opacity={dimmed(r.source) && dimmed(r.target) ? 0.1 : 0.6} />; })}
      {entities.map((x) => { const p = pos.get(x.id)!; const on = selected === x.id || hover === x.id; return (
        <mesh key={x.id} position={p} onClick={(e) => { e.stopPropagation(); onSelect(x.id); }}
          onPointerOver={(e) => { e.stopPropagation(); setHover(x.id); }} onPointerOut={() => setHover(null)}>
          <sphereGeometry args={[0.18 + Math.min(x.degree, 10) * 0.03, 20, 20]} />
          <meshStandardMaterial color={color(x.type)} transparent opacity={dimmed(x.id) ? 0.15 : 1} emissive={on ? "#a5b4fc" : "#000"} emissiveIntensity={on ? 0.6 : 0} />
          {(on || top.has(x.id)) && !dimmed(x.id) && <Label text={x.name} color={ink} y={-0.55 - Math.min(x.degree, 10) * 0.03} />}
        </mesh>); })}
      <OrbitControls makeDefault enableDamping />
    </Canvas>
  );
}
