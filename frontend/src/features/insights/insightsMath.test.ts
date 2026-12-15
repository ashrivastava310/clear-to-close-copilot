import { describe, expect, it } from "vitest";

import {
  gapLabel,
  loanLabel,
  maxOf,
  pct,
  pointsLabel,
  trimEmptyWeeks,
  weekLabel,
} from "./insightsMath";

describe("insights helpers", () => {
  it("formats shares and weeks", () => {
    expect(pct(0.3842)).toBe("38%");
    expect(weekLabel("2026-12-14")).toBe("14 Dec");
  });
  it("never divides by zero", () => {
    expect(maxOf([])).toBe(1);
    expect(maxOf([0, 0])).toBe(1);
    expect(maxOf([3, 9])).toBe(9);
  });
  it("names loan types", () => {
    expect(loanLabel("CONVENTIONAL")).toBe("Conventional");
    expect(loanLabel("FHA")).toBe("FHA");
  });
  it("describes calibration gaps", () => {
    expect(gapLabel(0.6, 0.63)).toBe("+3 pts");
    expect(gapLabel(0.85, 0.7)).toBe("−15 pts");
    expect(gapLabel(0.43, 0.43)).toBe("spot on");
  });
  it("compares shares as they are shown", () => {
    expect(pointsLabel(0.3436, 0.269)).toBe("+7 pts");
    expect(pointsLabel(0.25, 0.269)).toBe("−2 pts");
  });
  it("drops empty weeks at the end but keeps three", () => {
    const w = (n: number) => ({ high: n, medium: 0, low: 0 });
    expect(trimEmptyWeeks([w(1), w(2), w(1), w(0), w(0), w(0)])).toHaveLength(3);
    expect(trimEmptyWeeks([w(1), w(0), w(0), w(0)])).toHaveLength(3);
    expect(trimEmptyWeeks([w(1), w(0), w(0), w(2)])).toHaveLength(4);
  });
});
