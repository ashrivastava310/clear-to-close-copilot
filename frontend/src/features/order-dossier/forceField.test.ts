import { describe, expect, it } from "vitest";

import { FIELD, forceRows, trackX } from "./forceField";

const f = (feature: string, points: number) => ({
  feature,
  description: feature,
  points,
  resolution: null,
});

describe("forceRows", () => {
  it("splits factors into pulls towards delay and towards on time, strongest first", () => {
    const { up, down } = forceRows([f("a", 4), f("b", 38), f("c", -3), f("d", -20)], 0.67);
    expect(up.map((r) => r.feature)).toEqual(["b", "a"]);
    expect(down.map((r) => r.feature)).toEqual(["d", "c"]);
  });
  it("keeps the strongest arrow inside the field on both sides", () => {
    const p = 0.85;
    const { up, down } = forceRows([f("a", 60), f("b", -30)], p);
    expect(trackX(p) + up[0].length).toBeLessThanOrEqual(FIELD.width);
    expect(trackX(0.1) + down[0].length).toBeGreaterThanOrEqual(0);
  });
  it("uses one scale so lengths stay proportional to points", () => {
    const { up } = forceRows([f("a", 10), f("b", 20)], 0.5);
    expect(up[0].length).toBeCloseTo(up[1].length * 2);
  });
});
