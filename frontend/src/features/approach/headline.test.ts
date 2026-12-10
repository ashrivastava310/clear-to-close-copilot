import { describe, expect, it } from "vitest";

import type { Briefing } from "@/shared/api/riskTypes";

import { buildHeadline } from "./headline";

const base: Briefing = {
  as_of: "2026-12-11T08:00:00Z",
  open_orders: 50,
  high: 10,
  medium: 3,
  low: 37,
  high_closing_within_5_days: 3,
  high_loan_volume: "3970000.00",
  top_cause: "TITLE",
  top_cause_high_count: 5,
  model_version: "v1",
  scored_at: null,
};

describe("buildHeadline", () => {
  it("names the count and the leading cause", () => {
    const h = buildHeadline(base);
    expect(`${h.lead}${h.rest} ${h.causeSentence}`).toBe(
      "Ten closings are drifting. Five of them are stuck on title.",
    );
  });
  it("handles a single order", () => {
    const h = buildHeadline({ ...base, high: 1, top_cause_high_count: 1 });
    expect(`${h.lead}${h.rest} ${h.causeSentence}`).toBe(
      "One closing is drifting. It is stuck on title.",
    );
  });
  it("says so when nothing is high risk", () => {
    expect(buildHeadline({ ...base, high: 0 }).lead).toBe("No closings");
  });
});
