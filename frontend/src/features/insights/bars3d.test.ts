import { describe, expect, it } from "vitest";

import { layoutBars, prism, shortPlace } from "./bars3d";

describe("3D bars", () => {
  it("scales from zero so the tallest bar reaches the full height", () => {
    const l = layoutBars([[10], [20], [5]], 20, { width: 600, height: 200 });
    expect(l.bars.map((b) => b.height)).toEqual([100, 200, 50]);
    expect(l.yOf(20)).toBe(-200);
  });
  it("stacks segments on top of each other", () => {
    const bar = layoutBars([[3, 1]], 4, { height: 100 }).bars.at(0);
    expect(bar?.segments).toEqual([
      { z0: 0, h: 75 },
      { z0: 75, h: 25 },
    ]);
  });
  it("keeps every bar and its depth inside the width", () => {
    const l = layoutBars(
      Array.from({ length: 12 }, () => [1]),
      1,
      { width: 720 },
    );
    const last = l.bars.at(-1);
    expect(l.bars.at(0)?.x).toBeGreaterThanOrEqual(0);
    expect((last?.x ?? 0) + (last?.w ?? 0) + l.dx).toBeLessThanOrEqual(720);
  });
  it("draws a prism's faces", () => {
    const p = prism(0, 10, 0, 20, 4, 2);
    expect(p.front).toBe("0,0 10,0 10,-20 0,-20");
    expect(p.top).toBe("0,-20 10,-20 14,-22 4,-22");
  });
  it("shortens county names", () => {
    expect(shortPlace("Norfolk City, VA")).toBe("Norfolk");
    expect(shortPlace("Duval, FL")).toBe("Duval");
  });
});
