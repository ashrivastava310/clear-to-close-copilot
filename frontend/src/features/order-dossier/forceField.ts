import type { Factor } from "@/shared/api/riskTypes";

/** Geometry of the force-field ledger, in SVG user units. */
export const FIELD = {
  width: 1000,
  left: 60,
  right: 940,
  rowGap: 34,
  top: 34,
  maxScale: 6,
} as const;

export const trackX = (probability: number): number =>
  FIELD.left + Math.min(Math.max(probability, 0), 1) * (FIELD.right - FIELD.left);

export interface ForceRow extends Factor {
  /** Arrow length in user units: positive pulls right (towards delay), negative pulls left. */
  length: number;
  y: number;
}

/**
 * Lays out one arrow per factor. Factors that add risk pull right, factors that lower it pull
 * left; both sides are sorted strongest first and interleaved in rows. One scale (user units per
 * point) is used for every arrow so lengths stay comparable, chosen so the arrows fit beside the
 * orb on either side.
 */
export function forceRows(factors: Factor[], probability: number) {
  const up = factors.filter((f) => f.points > 0).sort((a, b) => b.points - a.points);
  const down = factors.filter((f) => f.points < 0).sort((a, b) => a.points - b.points);
  const maxUp = Math.max(0, ...up.map((f) => f.points));
  const maxDown = Math.max(0, ...down.map((f) => -f.points));
  const roomRight = FIELD.width - 70 - trackX(probability); // room for the points label
  // Leave room on the left even if a what-if moves the orb down to about 10%.
  const roomLeft = trackX(Math.min(probability, 0.1)) - 10;
  const scale = Math.min(
    FIELD.maxScale,
    maxUp > 0 ? roomRight / maxUp : FIELD.maxScale,
    maxDown > 0 ? roomLeft / maxDown : FIELD.maxScale,
  );
  const rows = Math.max(up.length, down.length, 1);
  const place = (list: Factor[], offset: number): ForceRow[] =>
    list.map((f, i) => ({
      ...f,
      length: f.points * scale,
      y: FIELD.top + i * FIELD.rowGap + offset,
    }));
  const upRows = place(up, 0);
  const downRows = place(down, FIELD.rowGap / 2);
  const orbY = FIELD.top + rows * FIELD.rowGap + 40;
  return { up: upRows, down: downRows, scale, orbY, height: orbY + 84 };
}
