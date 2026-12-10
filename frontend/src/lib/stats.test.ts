import { describe as d, expect, it } from "vitest";
import { describe, pearson } from "./stats";

d("stats", () => {
  it("computes descriptive stats and counts missing values", () => {
    const s = describe([1, 2, 3, 4, null]);
    expect(s).toMatchObject({ n: 4, missing: 1, mean: 2.5, median: 2.5, min: 1, max: 4 });
    expect(s.sd).toBeCloseTo(1.291, 3);
  });
  it("pearson is 1 for perfectly linear data and -1 for inverse", () => {
    expect(pearson([1, 2, 3], [2, 4, 6])).toBeCloseTo(1);
    expect(pearson([1, 2, 3], [3, 2, 1])).toBeCloseTo(-1);
  });
});
