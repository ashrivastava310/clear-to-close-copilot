import type { QueueItem } from "@/shared/api/riskTypes";
import { RISK_THRESHOLDS } from "@/shared/lib/risk";

export const HORIZON_DAYS = 14;

/** Vertical share of the plot for each tier, top to bottom: high, medium, low. */
export const BAND_SHARE = { high: 0.4, medium: 0.3, low: 0.3 } as const;

/**
 * Height (0 = top, 100 = bottom) for a probability. Each tier fills its own band; inside the low
 * band a square-root scale spreads the many near-zero orders instead of stacking them on the axis.
 */
export function riskY(probability: number): number {
  const p = Math.min(Math.max(probability, 0), 1);
  const { mediumFrom, highFrom } = RISK_THRESHOLDS;
  const { high, medium, low } = BAND_SHARE;
  if (p >= highFrom) return ((1 - p) / (1 - highFrom)) * high * 100;
  if (p >= mediumFrom) return (high + ((highFrom - p) / (highFrom - mediumFrom)) * medium) * 100;
  return (high + medium + (1 - Math.sqrt(p / mediumFrom)) * low) * 100;
}

/** Small, stable sideways offset (± a third of a day) so orders closing the same day separate. */
export function jitter(orderNumber: string): number {
  let hash = 0;
  for (const ch of orderNumber) hash = (hash * 31 + ch.charCodeAt(0)) % 1000;
  return (hash / 1000 - 0.5) * (2 / 3);
}

/** Position as percentages of the plot: x by days to close (closing day at the right), y by risk. */
export function radarPosition(
  item: Pick<QueueItem, "days_to_close" | "probability"> & { order_number?: string },
) {
  const offset = item.order_number ? jitter(item.order_number) : 0;
  const days = Math.min(Math.max(item.days_to_close + offset, 0), HORIZON_DAYS);
  return { x: ((HORIZON_DAYS - days) / HORIZON_DAYS) * 100, y: riskY(item.probability) };
}

export type LabelSide = "right" | "left" | "none";

interface Point {
  id: string;
  x: number;
  y: number;
}

/**
 * Greedy label placement: try right of the dot, then left; hide when both overlap a label
 * already placed. Sizes are in percent of the plot.
 */
export function placeLabels(
  points: Point[],
  labelWidth = 5,
  labelHeight = 6,
): Map<string, LabelSide> {
  const placed: { x0: number; x1: number; y: number }[] = [];
  const result = new Map<string, LabelSide>();
  const free = (x0: number, x1: number, y: number) =>
    x0 >= 0 &&
    x1 <= 100 &&
    placed.every((b) => Math.abs(b.y - y) >= labelHeight || x1 <= b.x0 || x0 >= b.x1);
  for (const p of points) {
    const right = { x0: p.x + 1, x1: p.x + 1 + labelWidth, y: p.y };
    const left = { x0: p.x - 1 - labelWidth, x1: p.x - 1, y: p.y };
    if (free(right.x0, right.x1, right.y)) {
      placed.push(right);
      result.set(p.id, "right");
    } else if (free(left.x0, left.x1, left.y)) {
      placed.push(left);
      result.set(p.id, "left");
    } else {
      result.set(p.id, "none");
    }
  }
  return result;
}
