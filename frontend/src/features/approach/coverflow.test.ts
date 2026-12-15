import { describe, expect, it } from "vitest";

import { coverflow } from "./coverflow";

describe("coverflow", () => {
  it("brings the front card forward, flat and on top", () => {
    const front = coverflow(0);
    expect(front).toMatchObject({ x: 0, z: 90, rotate: 0, scale: 1.06 });
    expect(front.layer).toBeGreaterThan(coverflow(1).layer);
  });
  it("angles cards away on each side", () => {
    expect(coverflow(-2).rotate).toBeGreaterThan(0);
    expect(coverflow(2).rotate).toBeLessThan(0);
    expect(coverflow(2).z).toBeLessThan(coverflow(1).z);
  });
  it("stops pushing far cards further back", () => {
    expect(coverflow(20).z).toBe(coverflow(6).z);
    expect(coverflow(20).opacity).toBeGreaterThanOrEqual(0.45);
  });
});
