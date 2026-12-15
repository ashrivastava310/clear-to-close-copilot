/** Small pure helpers for the Insights page, kept apart so they are easy to test. */

/** "38%" for 0.3842. */
export const pct = (share: number): string => `${Math.round(share * 100)}%`;

/** "Week of 14 Dec" for a Monday. */
export function weekLabel(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number) as [number, number, number];
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
}

/** Largest total in a list, at least 1 so bars never divide by zero. */
export const maxOf = (values: number[]): number => Math.max(1, ...values);

/** "Conventional" for "CONVENTIONAL"; acronyms stay upper case. */
export function loanLabel(value: string): string {
  return ["FHA", "VA", "USDA"].includes(value) ? value : value[0] + value.slice(1).toLowerCase();
}

/** How far the model's said rate is from what happened, in points: "+3 pts" or "−12 pts". */
export function gapLabel(predicted: number, actual: number): string {
  const points = Math.round((actual - predicted) * 100);
  if (points === 0) return "spot on";
  return `${points > 0 ? "+" : "−"}${Math.abs(points)} pts`;
}

/** Difference between two shares as shown on screen ("34%" − "27%"): "+7 pts" or "−2 pts". */
export function pointsLabel(share: number, against: number): string {
  const points = Math.round(share * 100) - Math.round(against * 100);
  return `${points >= 0 ? "+" : "−"}${Math.abs(points)} pts`;
}

/** Drops empty weeks at the end of the horizon, keeping at least `min` weeks. */
export function trimEmptyWeeks<W extends { high: number; medium: number; low: number }>(
  weeks: W[],
  min = 3,
): W[] {
  let end = 0;
  weeks.forEach((w, i) => {
    if (w.high + w.medium + w.low > 0) end = i + 1;
  });
  return weeks.slice(0, Math.max(end, Math.min(min, weeks.length)));
}
