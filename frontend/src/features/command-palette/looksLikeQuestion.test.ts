import { describe, expect, it } from "vitest";

import { looksLikeQuestion } from "./looksLikeQuestion";

describe("looksLikeQuestion", () => {
  it("treats several words or a question mark as a question", () => {
    expect(looksLikeQuestion("title orders this week")).toBe(true);
    expect(looksLikeQuestion("riskiest?")).toBe(true);
  });
  it("treats short lookups as search", () => {
    expect(looksLikeQuestion("5031")).toBe(false);
    expect(looksLikeQuestion("maple ave")).toBe(false);
  });
});
