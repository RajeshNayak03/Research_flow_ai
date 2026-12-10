"use client";
// Landing hero scene: scattered document sheets drift into a connected evidence network.
// Loaded lazily (next/dynamic, ssr:false) over a static SVG poster; never mounted on small screens, with reduced motion, or without WebGL.
// Falls back to the poster on context loss. R3F disposes geometries/materials on unmount.
import { Canvas, useFrame } from "@react-three/fiber";
import { Line } from "@react-three/drei";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Group } from "three";

const SHEETS = Array.from({ length: 9 }, (_, i) => {
  const a = (i / 9) * Math.PI * 2;
  return { pos: [Math.cos(a) * 3.2, Math.sin(a * 1.3) * 1.4, Math.sin(a) * 1.8] as [number, number, number], rot: a };
});
const NODES: [number, number, number][] = [
  [0, 0, 0], [1.1, 0.6, 0.3], [-1.0, 0.7, -0.2], [0.4, -0.9, 0.5], [-0.6, -0.7, -0.6], [1.4, -0.3, -0.7],
];
const LINKS: [number, number][] = [[0, 1], [0, 2], [0, 3], [0, 4], [1, 5], [3, 5], [2, 4]];

function Scene({ accent, primary, link, paper }: { accent: string; primary: string; link: string; paper: string }) {
  const group = useRef<Group>(null);
  useFrame((state, dt) => {
    if (!group.current) return;
    group.current.rotation.y += dt * 0.08;
    group.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.2) * 0.08;
    group.current.position.x = state.pointer.x * 0.12; // bounded parallax ≈ 8–16 px (UI_UX §26.6)
    group.current.position.y = state.pointer.y * 0.08;
  });
  const links = useMemo(() => LINKS.map(([a, b]) => [NODES[a], NODES[b]] as const), []);
  return (
    <group ref={group}>
      <ambientLight intensity={0.7} />
      <directionalLight position={[3, 4, 5]} intensity={1.1} />
      <directionalLight position={[-3, -2, -5]} intensity={0.8} />
      {SHEETS.map((s, i) => (
        <mesh key={i} position={s.pos} rotation={[0.2, s.rot, 0.1]}>
          <planeGeometry args={[0.9, 1.2]} />
          <meshStandardMaterial color={paper} roughness={0.85} side={2} transparent opacity={0.92} />
        </mesh>
      ))}
      {NODES.map((p, i) => (
        <mesh key={i} position={p}>
          <sphereGeometry args={[i === 0 ? 0.22 : 0.12, 32, 32]} />
          <meshStandardMaterial color={i === 0 ? accent : primary} roughness={0.35} metalness={0.1} />
        </mesh>
      ))}
      {links.map(([a, b], i) => <Line key={i} points={[a, b]} color={link} lineWidth={1.2} transparent opacity={0.7} />)}
    </group>
  );
}

export default function Hero3D({ paused, onFail }: { paused: boolean; onFail: () => void }) {
  const box = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(true);
  const [tabVisible, setTabVisible] = useState(true);
  const [colors, setColors] = useState({ accent: "#4338ca", primary: "#4338ca", link: "#0e7490", paper: "#fbf9f4" });

  useEffect(() => {
    const css = getComputedStyle(document.documentElement);
    const v = (n: string) => css.getPropertyValue(n).trim();
    setColors({ accent: v("--link"), primary: v("--primary"), link: v("--link"), paper: v("--paper") });
    const io = new IntersectionObserver(([e]) => setVisible(e.isIntersecting)); // stop rendering off-screen
    if (box.current) io.observe(box.current);
    const vis = () => setTabVisible(!document.hidden); // stop rendering in hidden tabs
    document.addEventListener("visibilitychange", vis);
    return () => { io.disconnect(); document.removeEventListener("visibilitychange", vis); };
  }, []);

  return (
    <div ref={box} className="absolute inset-0" aria-hidden>
      <Canvas dpr={[1, 1.5]} frameloop={visible && tabVisible && !paused ? "always" : "never"} camera={{ position: [0, 0, 6.5], fov: 45 }} gl={{ antialias: true, alpha: true }}
        onCreated={({ gl }) => gl.domElement.addEventListener("webglcontextlost", onFail)}>
        <Scene {...colors} />
      </Canvas>
    </div>
  );
}
