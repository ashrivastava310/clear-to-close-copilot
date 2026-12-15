import type { QueueItem } from "@/shared/api/riskTypes";
import type { RiskTier } from "@/shared/lib/risk";

import { HORIZON_DAYS, jitter } from "./radarPosition";

/** Isometric projection used by the 3D skyline: x runs along days, y across tier lanes, z up. */
export const ISO = { scale: 58, rise: 3.1, width: 0.42 } as const;
const COS30 = Math.cos(Math.PI / 6);

export const LANE_START: Record<RiskTier, number> = { HIGH: 0, MEDIUM: 1.1, LOW: 2.2 };

export function project(x: number, y: number, z: number): [number, number] {
  return [(x - y) * COS30 * ISO.scale, (x + y) * 0.5 * ISO.scale - z];
}

export const points = (corners: [number, number, number][]): string =>
  corners
    .map(([x, y, z]) =>
      project(x, y, z)
        .map((v) => v.toFixed(1))
        .join(","),
    )
    .join(" ");

export interface Tower {
  item: QueueItem;
  /** Distance from the left edge in days (closing day sits at HORIZON_DAYS). */
  x: number;
  y: number;
  height: number;
  left: string;
  right: string;
  top: string;
}

/**
 * One tower per order: further right closes sooner, the lane is the tier and the height is the
 * risk. Sorted back to front so nearer towers are painted over farther ones.
 */
export function buildTowers(items: QueueItem[]): Tower[] {
  const w = ISO.width;
  return items
    .map((item) => {
      const days = Math.min(Math.max(item.days_to_close, 0), HORIZON_DAYS);
      const x = HORIZON_DAYS - days;
      const y = LANE_START[item.tier] + 0.5 + jitter(item.order_number) * 0.9;
      const h = Math.max(item.probability * 100, 2) * ISO.rise;
      return {
        item,
        x,
        y,
        height: h,
        right: points([
          [x + w, y, 0],
          [x + w, y + w, 0],
          [x + w, y + w, h],
          [x + w, y, h],
        ]),
        left: points([
          [x, y + w, 0],
          [x + w, y + w, 0],
          [x + w, y + w, h],
          [x, y + w, h],
        ]),
        top: points([
          [x, y, h],
          [x + w, y, h],
          [x + w, y + w, h],
          [x, y + w, h],
        ]),
      };
    })
    .sort((a, b) => a.x + a.y - (b.x + b.y));
}

/** The high-risk orders closing soonest get a label; at most `limit` of them. */
export function labelledTowers(towers: Tower[], limit = 3): Tower[] {
  return towers
    .filter((t) => t.item.tier === "HIGH")
    .sort(
      (a, b) =>
        a.item.days_to_close - b.item.days_to_close || b.item.probability - a.item.probability,
    )
    .slice(0, limit);
}
