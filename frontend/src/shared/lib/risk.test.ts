import { describe, expect, it } from "vitest";

import { percent, tierFor } from "./risk";

describe("tierFor", () => {
  it.each([
    [0, "LOW"],
    [0.299, "LOW"],
    [0.3, "MEDIUM"],
    [0.599, "MEDIUM"],
    [0.6, "HIGH"],
    [1, "HIGH"],
  ] as const)("maps %s to %s", (p, tier) => {
    expect(tierFor(p)).toBe(tier);
  });

  it("rounds percentages", () => {
    expect(percent(0.786)).toBe(79);
  });
});
