import { describe, expect, it } from "vitest";

import { daysLabel, money, numberWord, shortDate, signedPoints, titleCase } from "./format";

describe("format", () => {
  it("uses words for small numbers in headlines", () => {
    expect(numberWord(6)).toBe("Six");
    expect(numberWord(24)).toBe("24");
  });
  it("formats money compactly", () => {
    expect(money("3970000.00")).toBe("$3.97M");
    expect(money(412000)).toBe("$412K");
  });
  it("never shifts calendar dates across time zones", () => {
    expect(shortDate("2026-12-17")).toBe("Thu, Dec 17");
  });
  it("labels days to close", () => {
    expect(daysLabel(0)).toBe("today");
    expect(daysLabel(1)).toBe("in 1 day");
    expect(daysLabel(6)).toBe("in 6 days");
  });
  it("shows signed points with a true minus sign", () => {
    expect(signedPoints(18.4)).toBe("+18");
    expect(signedPoints(-2.3)).toBe("−2");
    expect(signedPoints(0.2)).toBe("+<1");
  });
  it("title-cases statuses", () => {
    expect(titleCase("PENDING_CONDITIONS")).toBe("Pending Conditions");
  });
});
