import { describe, expect, it } from "vitest";

import { briefingLine, greetingFor } from "./briefingLine";

const IST = "Asia/Kolkata";
// 15 Dec 2026, 1:55 PM in India.
const NOW = new Date("2026-12-15T08:25:00Z");

describe("briefing line", () => {
  it("greets by the local time of day", () => {
    expect(greetingFor(6)).toBe("Good morning");
    expect(greetingFor(11)).toBe("Good morning");
    expect(greetingFor(12)).toBe("Good afternoon");
    expect(greetingFor(16)).toBe("Good afternoon");
    expect(greetingFor(17)).toBe("Good evening");
    expect(greetingFor(2)).toBe("Good evening");
  });

  it("live clock: today's local date, local scoring time, nothing stale", () => {
    const line = briefingLine("2026-12-15T08:24:58Z", "2026-12-15T08:20:00Z", NOW, IST);
    expect(line).toEqual({
      greeting: "Good afternoon",
      day: "Tue, Dec 15",
      scored: "1:50 PM",
      staleSince: null,
    });
  });

  it("live clock with data built yesterday: says so", () => {
    const line = briefingLine("2026-12-15T08:24:58Z", "2026-12-14T03:30:00Z", NOW, IST);
    expect(line.scored).toBe("Mon, Dec 14, 9:00 AM");
    expect(line.staleSince).toBe("Mon, Dec 14");
  });

  it("fixed clock (CTC_DEMO_AS_OF): the snapshot date, never 'stale'", () => {
    const line = briefingLine("2026-12-11T08:00:00Z", "2026-12-11T08:00:00Z", NOW, IST);
    expect(line.day).toBe("Fri, Dec 11 (demo snapshot)");
    expect(line.scored).toBe("1:30 PM");
    expect(line.staleSince).toBeNull();
  });

  it("uses the viewer's local date, not UTC's (after midnight in India)", () => {
    const lateNight = new Date("2026-12-15T19:00:00Z"); // 16 Dec, 12:30 AM in India
    const line = briefingLine("2026-12-15T19:00:00Z", "2026-12-15T18:45:00Z", lateNight, IST);
    expect(line.day).toBe("Wed, Dec 16");
    expect(line.greeting).toBe("Good evening");
  });
});
