import { describe, expect, it } from "vitest";

import type { QueueItem } from "@/shared/api/riskTypes";

import { buildTowers, labelledTowers, project } from "./skyline";

const item = (order_number: string, days: number, probability: number, tier: QueueItem["tier"]) =>
  ({ order_number, days_to_close: days, probability, tier }) as QueueItem;

describe("skyline", () => {
  it("projects the origin to the origin", () => {
    expect(project(0, 0, 0)).toEqual([0, 0]);
  });
  it("puts sooner closings further right and riskier orders taller", () => {
    const [soon, later] = buildTowers([item("A", 1, 0.7, "HIGH"), item("B", 10, 0.2, "LOW")])
      .slice()
      .sort((a, b) => a.item.order_number.localeCompare(b.item.order_number));
    expect(soon.x).toBeGreaterThan(later.x);
    expect(soon.height).toBeGreaterThan(later.height);
  });
  it("labels only high-risk orders, soonest first", () => {
    const towers = buildTowers([
      item("A", 6, 0.9, "HIGH"),
      item("B", 1, 0.65, "HIGH"),
      item("C", 0, 0.2, "LOW"),
    ]);
    expect(labelledTowers(towers, 2).map((t) => t.item.order_number)).toEqual(["B", "A"]);
  });
});
