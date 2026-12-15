/**
 * Geometry for the Insights workbench's 3D bars: front-facing prisms with a little depth,
 * drawn in SVG. Screen y grows downwards, so a bar of height h on the floor spans y 0 to -h.
 */

export interface Prism {
  front: string;
  side: string;
  top: string;
}

const r = (n: number) => Math.round(n * 10) / 10;

/** Polygon point lists for a prism at x (width w), from height z0 to z0 + h. */
export function prism(x: number, w: number, z0: number, h: number, dx: number, dy: number): Prism {
  const p = (px: number, pz: number, back = false) =>
    `${r(px + (back ? dx : 0))},${r(-pz - (back ? dy : 0))}`;
  return {
    front: [p(x, z0), p(x + w, z0), p(x + w, z0 + h), p(x, z0 + h)].join(" "),
    side: [p(x + w, z0), p(x + w, z0, true), p(x + w, z0 + h, true), p(x + w, z0 + h)].join(" "),
    top: [p(x, z0 + h), p(x + w, z0 + h), p(x + w, z0 + h, true), p(x, z0 + h, true)].join(" "),
  };
}

export interface LaidOutBar {
  x: number;
  /** Centre of the front face. */
  cx: number;
  w: number;
  /** Total height in px. */
  height: number;
  segments: { z0: number; h: number }[];
}

export interface BarLayout {
  bars: LaidOutBar[];
  dx: number;
  dy: number;
  /** Screen y of a value on the same scale (negative is up). */
  yOf: (value: number) => number;
  width: number;
}

/**
 * Lays out bars of stacked segments across `width` px, scaled so `max` reaches `height` px.
 * Every bar starts from zero, so heights compare fairly.
 */
export function layoutBars(
  stacks: number[][],
  max: number,
  { width = 720, height = 250 }: { width?: number; height?: number } = {},
): BarLayout {
  const n = Math.max(stacks.length, 1);
  const step = width / n;
  const w = step * 0.68;
  const dx = Math.min(step * 0.18, 26);
  const dy = dx * 0.62;
  const scale = height / Math.max(max, Number.EPSILON);
  const bars = stacks.map((segs, i) => {
    const x = i * step + (step - w - dx) / 2;
    let z = 0;
    const segments = segs.map((v) => {
      const h = Math.max(v, 0) * scale;
      const s = { z0: z, h };
      z += h;
      return s;
    });
    return { x, cx: x + w / 2, w, height: z, segments };
  });
  return { bars, dx, dy, yOf: (v) => -v * scale, width };
}

/** "Fulton" for "Fulton, GA"; "Norfolk" for "Norfolk City, VA". */
export const shortPlace = (label: string): string =>
  (label.split(",")[0] ?? label).replace(/ City$/, "");
