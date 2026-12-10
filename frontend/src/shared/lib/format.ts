/** Formatting helpers so every screen shows numbers, money and dates the same way. */

const NUMBER_WORDS = [
  "No",
  "One",
  "Two",
  "Three",
  "Four",
  "Five",
  "Six",
  "Seven",
  "Eight",
  "Nine",
  "Ten",
  "Eleven",
  "Twelve",
  "Thirteen",
  "Fourteen",
  "Fifteen",
  "Sixteen",
  "Seventeen",
  "Eighteen",
  "Nineteen",
  "Twenty",
];

/** "Six" for 6, "24" for 24 — words read better in headlines. */
export function numberWord(n: number): string {
  return NUMBER_WORDS[n] ?? String(n);
}

export function money(amount: number | string): string {
  const value = typeof amount === "string" ? Number(amount) : amount;
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(2)}M`;
  if (value >= 1_000) return `$${Math.round(value / 1_000)}K`;
  return `$${value.toFixed(0)}`;
}

/** Parse an ISO date ("2026-12-17") as a calendar date, never shifted by time zone. */
function calendarDate(iso: string): Date {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number) as [number, number, number];
  return new Date(Date.UTC(y, m - 1, d));
}

export function shortDate(iso: string): string {
  return calendarDate(iso).toLocaleDateString("en-US", {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
}

export function dateTime(iso: string): string {
  return new Date(iso).toLocaleString("en-US", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
  });
}

export function daysLabel(days: number): string {
  if (days <= 0) return "today";
  return days === 1 ? "in 1 day" : `in ${days} days`;
}

export function titleCase(value: string): string {
  return value
    .toLowerCase()
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function signedPoints(points: number): string {
  const rounded = Math.round(points);
  if (rounded === 0) return points >= 0 ? "+<1" : "−<1";
  return rounded > 0 ? `+${rounded}` : `−${Math.abs(rounded)}`;
}

/** "08:00" in UTC (the demo clock is UTC). */
export function timeOfDay(iso: string): string {
  return new Date(iso).toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
  });
}
