import { describe, expect, it } from "vitest";
import { layout3d } from "./Graph3D";

const dist = (a: number[], b: number[]) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

describe("layout3d", () => {
  it("is deterministic and keeps linked nodes closer than unlinked ones", () => {
    const ids = ["a", "b", "c", "d", "e", "f"];
    const edges: [string, string][] = [["a", "b"], ["b", "c"], ["a", "c"], ["d", "e"], ["e", "f"], ["d", "f"]];
    const p = layout3d(ids, edges);
    expect(layout3d(ids, edges)).toEqual(p);
    const linked = edges.map(([x, y]) => dist(p.get(x)!, p.get(y)!));
    const across = [["a", "d"], ["b", "e"], ["c", "f"]].map(([x, y]) => dist(p.get(x)!, p.get(y)!));
    expect(Math.max(...linked)).toBeLessThan(Math.min(...across));
    for (const v of p.values()) expect(v.every(Number.isFinite)).toBe(true);
  });
});
