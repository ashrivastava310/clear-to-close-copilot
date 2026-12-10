import { describe, expect, it } from "vitest";

import { ApiError } from "@/shared/api/apiError";

import { explanationKey, isFeatureOff } from "./useRiskExplanation";

const problem = (code: string, status = 404) =>
  new ApiError({ title: "x", status, detail: "x", code });

describe("risk explanation", () => {
  it("treats only FEATURE_DISABLED as switched off", () => {
    expect(isFeatureOff(problem("FEATURE_DISABLED"))).toBe(true);
    expect(isFeatureOff(problem("ORDER_NOT_FOUND"))).toBe(false);
    expect(isFeatureOff(new Error("boom"))).toBe(false);
  });
  it("keys by order and scoring run, so a re-score fetches a new one", () => {
    expect(explanationKey("CTC-05001", "a")).not.toEqual(explanationKey("CTC-05001", "b"));
  });
});
