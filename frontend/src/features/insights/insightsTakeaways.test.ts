import { describe, expect, it } from "vitest";

import type { Insights } from "@/shared/api/insightsTypes";

import { openCounts, takeaways } from "./insightsTakeaways";

const rate = (label: string, delay_rate: number) => ({
  label,
  orders: 100,
  delayed: delay_rate * 100,
  delay_rate,
});

const data: Insights = {
  as_of: "2026-12-14",
  history: {
    closed_orders: 5000,
    delayed_orders: 1345,
    delay_rate: 0.27,
    causes: [
      { cause: "TITLE", orders: 538, share: 0.4 },
      { cause: "CONDITIONS", orders: 430, share: 0.32 },
    ],
    by_loan_type: [rate("CONVENTIONAL", 0.24), rate("USDA", 0.33), rate("FHA", 0.32)],
    by_county: [rate("Duval, FL", 0.34), rate("Fulton, GA", 0.34), rate("Ada, ID", 0.28)],
    by_processor: [],
  },
  model: {
    version: "v1",
    trained_at: "2026-12-10",
    training_orders: 4000,
    test_orders: 1000,
    auc: 0.88,
    precision_top_20pct: 0.7,
    brier: 0.13,
    base_delay_rate: 0.27,
    cause_accuracy: 0.76,
    cause_baseline: 0.45,
    calibration: [
      { low: 0, high: 0.1, orders: 300, predicted: 0.05, actual: 0.06 },
      { low: 0.7, high: 1, orders: 80, predicted: 0.84, actual: 0.7 },
    ],
    drivers: [],
  },
  pipeline: [
    { week_start: "2026-12-07", high: 0, medium: 1, low: 8, expected_delays: 0.7 },
    { week_start: "2026-12-14", high: 4, medium: 3, low: 12, expected_delays: 4 },
    { week_start: "2026-12-21", high: 2, medium: 1, low: 19, expected_delays: 4.7 },
  ],
  processors: [
    {
      processor: "Tomás Reyes",
      open_orders: 5,
      high: 4,
      medium: 0,
      low: 1,
      average_risk: 0.32,
      historical_delay_rate: 0.31,
    },
    {
      processor: "Owen Fletcher",
      open_orders: 3,
      high: 2,
      medium: 1,
      low: 0,
      average_risk: 0.45,
      historical_delay_rate: 0.24,
    },
    {
      processor: "Hana Sato",
      open_orders: 7,
      high: 0,
      medium: 0,
      low: 7,
      average_risk: 0.02,
      historical_delay_rate: null,
    },
  ],
};

const bigs = (tab: keyof typeof takeaways, d: Insights = data) =>
  takeaways[tab](d).map((t) => t.big);

describe("insights takeaways", () => {
  it("counts open orders from the processor workload", () => {
    expect(openCounts(data)).toEqual({ open: 15, high: 6, medium: 1, low: 8 });
  });
  it("finds the riskiest and busiest weeks", () => {
    const t = takeaways.pipeline(data);
    expect(t[0]?.text).toBe("orders close the week of 14 Dec, 4 of them high risk");
    expect(bigs("pipeline")).toEqual(["19", "~9", "22"]);
  });
  it("names the current week when the riskiest week is also the busiest", () => {
    const pipeline = data.pipeline.map((w, i) => (i === 2 ? { ...w, high: 5 } : w));
    expect(takeaways.pipeline({ ...data, pipeline }).map((t) => t.text)).toEqual([
      "orders close the week of 21 Dec, 5 of them high risk",
      "of the 53 orders due are expected to close late",
      "close the week of 7 Dec, overdue orders included",
    ]);
  });
  it("names the top cause and the loan types at both ends", () => {
    expect(takeaways.causes(data).map((t) => t.text)).toEqual([
      "of late closings were held up by title",
      "late rate on USDA loans, the highest loan type",
      "late rate on Conventional loans, below the 27% average",
    ]);
  });
  it("names tied hottest counties together", () => {
    const r = takeaways.regions(data);
    const [first, second, third] = [r.at(0), r.at(1), r.at(2)];
    expect(first?.text).toBe("late in Duval, FL and Fulton, GA, the hottest counties");
    expect(second?.big).toBe("+7 pts");
    expect(third?.big).toBe("All 3");
  });
  it("points at the worst calibration band", () => {
    expect(bigs("model")).toEqual(["2.6×", "76%", "−14 pts"]);
  });
  it("copes with no trained model", () => {
    expect(bigs("model", { ...data, model: null })).toEqual(["—"]);
  });
  it("summarises the team", () => {
    expect(takeaways.team(data).map((t) => t.text)).toEqual([
      "processors hold all 6 high-risk orders",
      "average risk for Owen Fletcher, the highest",
      "open orders for Hana Sato, the most, at 2% average risk",
    ]);
  });
});
