import type { RiskTier } from "@/shared/lib/risk";

/** Cards further than this from the front one keep the same angle and depth. */
const MAX_OFFSET = 6;

export const LANE_TITLE: Record<RiskTier, string> = {
  HIGH: "High risk",
  MEDIUM: "Medium risk",
  LOW: "Low risk",
};

/** Position of a card relative to the one in front: 0 is the front card. */
export function coverflow(offset: number) {
  const d = Math.max(-MAX_OFFSET, Math.min(MAX_OFFSET, offset));
  const a = Math.abs(d);
  return {
    x: d * 22,
    z: offset === 0 ? 90 : -a * 40,
    rotate: offset === 0 ? 0 : d < 0 ? 38 : -38,
    scale: offset === 0 ? 1.06 : 1,
    opacity: Math.max(0.45, 1 - a * 0.12),
    layer: 100 - Math.abs(offset),
  };
}
