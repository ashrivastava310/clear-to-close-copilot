import { describe, expect, it } from "vitest";

import { canResolve, ledgerRows } from "./ledger";

describe("ledgerRows", () => {
  it("accumulates points from the starting rate", () => {
    const rows = ledgerRows(0.05, [
      { feature: "a", description: "", points: 20, resolution: "payoff" },
      { feature: "b", description: "", points: -3, resolution: null },
    ]);
    expect(rows.map((r) => [Math.round(r.start), Math.round(r.end)])).toEqual([
      [5, 25],
      [25, 22],
    ]);
  });
  it("offers switches only for resolvable issues that add risk", () => {
    expect(canResolve({ feature: "a", description: "", points: 4, resolution: "payoff" })).toBe(
      true,
    );
    expect(canResolve({ feature: "a", description: "", points: -4, resolution: "payoff" })).toBe(
      false,
    );
    expect(canResolve({ feature: "a", description: "", points: 4, resolution: null })).toBe(false);
  });
});
