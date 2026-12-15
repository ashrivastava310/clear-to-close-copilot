import { useEffect, useRef, useState } from "react";

import styles from "./BarChart3D.module.css";
import { layoutBars, prism } from "./bars3d";

/** Face colours (front, side, lid) for the dark workbench stage. */
const TONES = {
  blue: ["#3a4cd8", "#26339a", "#8fa0ff"],
  red: ["#d22f4c", "#a3203a", "#ff8a9c"],
  amber: ["#d9861c", "#a3620f", "#ffc06a"],
  soft: ["#5b6bd8", "#3a4cb0", "#a9b6ff"],
} as const;
export type BarTone = keyof typeof TONES;

export interface Bar3DItem {
  key: string;
  /** Under the bar. */
  label: string;
  /** Used instead of `label` when the bars are too narrow for it. */
  shortLabel?: string;
  /** Above the bar. */
  value: string;
  segments: { value: number; tone: BarTone }[];
  /** Read by screen readers, shown in the readout on hover or focus. */
  description: string;
}

interface BarChart3DProps {
  items: Bar3DItem[];
  /** The value that reaches the full height (defaults to the tallest bar). */
  max?: number;
  reference?: { value: number; label: string };
  ariaLabel: string;
  onActive: (description: string | null) => void;
  /** Smaller labels for many bars. */
  dense?: boolean;
}

const H = 250;
const MAX_W = 720;
const MIN_W = 300;

/** Front-facing 3D bars from zero, with an optional dashed reference line. */
export function BarChart3D({
  items,
  max,
  reference,
  ariaLabel,
  onActive,
  dense = false,
}: BarChart3DProps) {
  // Lay out at the real width (up to 720px) so text stays at its set size on phones.
  const ref = useRef<SVGSVGElement>(null);
  const [W, setW] = useState(MAX_W);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver((entries) => {
      const w = entries.at(0)?.contentRect.width ?? MAX_W;
      setW(Math.round(Math.max(MIN_W, Math.min(MAX_W, w - 24))));
    });
    ro.observe(el);
    return () => {
      ro.disconnect();
    };
  }, []);
  const totals = items.map((b) => b.segments.reduce((a, s) => a + s.value, 0));
  const top = max ?? Math.max(Number.EPSILON, ...totals, reference?.value ?? 0);
  const layout = layoutBars(
    items.map((b) => b.segments.map((s) => s.value)),
    top,
    { width: W, height: H },
  );
  const refY = reference ? layout.yOf(reference.value) : 0;
  const step = W / Math.max(items.length, 1);
  // Angle the labels when the longest one would run into its neighbour (mono font, ~0.6em a
  // character).
  const charW = dense ? 6.9 : 7.8;
  const fits = (labels: string[]) =>
    Math.max(0, ...labels.map((l) => l.length)) * charW <= step - 8;
  const useShort = !fits(items.map((b) => b.label));
  const labelOf = (b: Bar3DItem) => (useShort ? (b.shortLabel ?? b.label) : b.label);
  const tilt = !fits(items.map(labelOf));
  const left = tilt ? 60 : 12;
  const below = tilt ? 64 : dense ? 34 : 40;
  const viewBox = `${-left} ${-H - layout.dy - 40} ${W + 12 + left} ${H + layout.dy + 40 + below}`;

  return (
    <svg
      ref={ref}
      className={styles.chart}
      viewBox={viewBox}
      role="group"
      aria-label={ariaLabel}
      onMouseLeave={() => {
        onActive(null);
      }}
    >
      <line className={styles.floor} x1={-12} x2={W + 12} y1={0.5} y2={0.5} />
      {items.map((item, i) => {
        const bar = layout.bars.at(i);
        if (!bar) return null;
        const last = bar.segments.length - 1;
        return (
          <g
            key={item.key}
            className={styles.bar}
            role="img"
            tabIndex={0}
            aria-label={item.description}
            style={{ animationDelay: `${i * (dense ? 0.04 : 0.1)}s` }}
            onMouseEnter={() => {
              onActive(item.description);
            }}
            onFocus={() => {
              onActive(item.description);
            }}
            onBlur={() => {
              onActive(null);
            }}
          >
            <title>{item.description}</title>
            {bar.segments.map((s, j) => {
              const seg = item.segments.at(j);
              if (!seg || s.h <= 0) return null;
              const [front, side, lid] = TONES[seg.tone];
              const p = prism(bar.x, bar.w, s.z0, s.h, layout.dx, layout.dy);
              return (
                <g key={j}>
                  <polygon points={p.side} fill={side} />
                  <polygon points={p.front} fill={front} />
                  {j === last && <polygon points={p.top} fill={lid} />}
                </g>
              );
            })}
            <text
              className={dense || step < 72 ? styles.valueDense : styles.value}
              x={bar.cx + layout.dx / 2}
              y={-bar.height - layout.dy - 10}
            >
              {item.value}
            </text>
            <text
              className={dense || tilt ? styles.labelDense : styles.label}
              x={bar.cx}
              y={tilt ? 16 : dense ? 22 : 26}
              textAnchor={tilt ? "end" : "middle"}
              transform={tilt ? `rotate(-40 ${bar.cx} 16)` : undefined}
            >
              {labelOf(item)}
            </text>
          </g>
        );
      })}
      {reference && (
        <g aria-hidden="true">
          <line className={styles.reference} x1={-12} x2={W + 12} y1={refY} y2={refY} />
        </g>
      )}
    </svg>
  );
}
