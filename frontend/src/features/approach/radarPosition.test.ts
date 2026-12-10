import { describe, expect, it } from "vitest";

import { jitter, placeLabels, radarPosition, riskY } from "./radarPosition";

describe("radarPosition", () => {
  it("puts closing day at the right edge and high risk at the top", () => {
    expect(radarPosition({ days_to_close: 0, probability: 1 })).toEqual({ x: 100, y: 0 });
  });
  it("clamps orders beyond the horizon to the left edge", () => {
    expect(radarPosition({ days_to_close: 30, probability: 0 }).x).toBe(0);
  });
  it("separates orders closing the same day", () => {
    const a = radarPosition({ days_to_close: 5, probability: 0.1, order_number: "CTC-05001" });
    const b = radarPosition({ days_to_close: 5, probability: 0.1, order_number: "CTC-05002" });
    expect(a.x).not.toBe(b.x);
    expect(Math.abs(jitter("CTC-05001"))).toBeLessThanOrEqual(1 / 3);
  });
});

describe("riskY", () => {
  it("lines tier thresholds up with the band edges", () => {
    expect(riskY(0.6)).toBeCloseTo(40);
    expect(riskY(0.3)).toBeCloseTo(70);
    expect(riskY(0)).toBeCloseTo(100);
  });
  it("spreads low-risk orders above the axis", () => {
    expect(riskY(0.05)).toBeLessThan(90);
  });
  it("is monotonic", () => {
    const ys = [0, 0.1, 0.29, 0.31, 0.5, 0.61, 0.9].map(riskY);
    expect([...ys].sort((a, b) => b - a)).toEqual(ys);
  });
});

describe("placeLabels", () => {
  it("moves a clashing label to the left, then hides it", () => {
    const sides = placeLabels([
      { id: "a", x: 50, y: 50 },
      { id: "b", x: 50.5, y: 51 },
      { id: "c", x: 50.2, y: 50.5 },
    ]);
    expect([sides.get("a"), sides.get("b"), sides.get("c")]).toEqual(["right", "left", "none"]);
  });
  it("keeps labels inside the plot", () => {
    expect(placeLabels([{ id: "a", x: 98, y: 10 }]).get("a")).toBe("left");
  });
});
