import type { DelayCause } from "@/shared/lib/risk";
import { CAUSE_LABEL } from "@/shared/lib/risk";

import { pct } from "./insightsMath";
import styles from "./Rings.module.css";

const CAUSE_GLOW: Record<DelayCause, string> = {
  TITLE: "#8fa0ff",
  CONDITIONS: "#4ee3bd",
  DOCUMENTS: "#c7cee6",
  TAXES: "#b49cf0",
};

/** One glowing ring per delay cause, outermost first; the arc is the cause's share. */
export function CauseRings({
  causes,
  onActive,
}: {
  causes: { cause: DelayCause; orders: number; share: number }[];
  onActive: (description: string | null) => void;
}) {
  const rings = causes.slice(0, 5).map((c, i) => ({
    ...c,
    r: 86 - i * 18,
    color: CAUSE_GLOW[c.cause],
    description: `${CAUSE_LABEL[c.cause]}: ${pct(c.share)} of late closings (${c.orders.toLocaleString("en-US")})`,
  }));
  return (
    <div className={styles.causes}>
      <svg
        className={styles.causeSvg}
        viewBox="0 0 200 200"
        role="group"
        aria-label="Causes of late closings"
        onMouseLeave={() => {
          onActive(null);
        }}
      >
        {rings.map((ring, i) => {
          const c = 2 * Math.PI * ring.r;
          return (
            <g
              key={ring.cause}
              className={styles.orbit}
              role="img"
              tabIndex={0}
              aria-label={ring.description}
              onMouseEnter={() => {
                onActive(ring.description);
              }}
              onFocus={() => {
                onActive(ring.description);
              }}
              onBlur={() => {
                onActive(null);
              }}
            >
              <title>{ring.description}</title>
              <circle cx={100} cy={100} r={ring.r} className={styles.track} strokeWidth={13} />
              <circle
                cx={100}
                cy={100}
                r={ring.r}
                className={styles.arc}
                stroke={ring.color}
                strokeWidth={13}
                strokeDasharray={`${(ring.share * c).toFixed(1)} ${c.toFixed(1)}`}
                transform="rotate(-90 100 100)"
                style={{
                  filter: `drop-shadow(0 0 6px ${ring.color})`,
                  animationDelay: `${i * 0.15}s`,
                }}
              />
            </g>
          );
        })}
      </svg>
      <ul className={styles.key} aria-hidden="true">
        {rings.map((ring) => (
          <li key={ring.cause}>
            <i style={{ background: ring.color, boxShadow: `0 0 8px ${ring.color}` }} />
            {CAUSE_LABEL[ring.cause]} <b>{pct(ring.share)}</b>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A glowing score ring: `fill` (0–1) sets the arc, `value` is the text in the middle. */
export function ScoreRing({
  value,
  label,
  note,
  fill,
  color,
  delay = 0,
}: {
  value: string;
  label: string;
  note?: string;
  fill: number;
  color: string;
  delay?: number;
}) {
  const c = 2 * Math.PI * 40;
  return (
    <figure className={styles.score}>
      <svg viewBox="0 0 100 100" className={styles.scoreSvg} aria-hidden="true">
        <circle cx={50} cy={50} r={40} className={styles.track} strokeWidth={8} />
        <circle
          cx={50}
          cy={50}
          r={40}
          className={styles.arc}
          stroke={color}
          strokeWidth={8}
          strokeDasharray={`${(Math.max(0, Math.min(1, fill)) * c).toFixed(1)} ${c.toFixed(1)}`}
          transform="rotate(-90 50 50)"
          style={{ filter: `drop-shadow(0 0 8px ${color})`, animationDelay: `${delay}s` }}
        />
        <text x={50} y={57} className={styles.scoreValue}>
          {value}
        </text>
      </svg>
      <figcaption>
        <span className="visually-hidden">{value} </span>
        {label}
        {note && <small>{note}</small>}
      </figcaption>
    </figure>
  );
}
