import type { Insights } from "@/shared/api/insightsTypes";
import { CAUSE_LABEL } from "@/shared/lib/risk";

import styles from "./InsightsHero.module.css";
import { pct } from "./insightsMath";
import { openCounts } from "./insightsTakeaways";

interface Tile {
  label: string;
  value: string;
  note: string;
}

function tiles(data: Insights): Tile[] {
  const o = openCounts(data);
  const out: Tile[] = [
    {
      label: "Open now",
      value: String(o.open),
      note: `${o.high} high · ${o.medium} medium · ${o.low} low`,
    },
  ];
  const m = data.model;
  if (!m) return out;
  const lift = m.precision_top_20pct / Math.max(m.base_delay_rate, 0.01);
  out.push(
    {
      label: "Riskiest 20% really slipped",
      value: pct(m.precision_top_20pct),
      note: `${lift.toFixed(1)}× the ${pct(m.base_delay_rate)} average`,
    },
    {
      label: "Ranking score (AUC)",
      value: m.auc.toFixed(2),
      note: "1.00 is perfect, 0.50 a coin toss",
    },
  );
  out.push(
    m.cause_accuracy !== null
      ? {
          label: "Delay cause named correctly",
          value: pct(m.cause_accuracy),
          note: m.cause_baseline !== null ? `vs ${pct(m.cause_baseline)} by guessing` : "",
        }
      : { label: "Brier score", value: m.brier.toFixed(2), note: "lower is better" },
  );
  return out;
}

/** The Insights headline in the page band: a ring for the late rate, the headline and four tiles. */
export function InsightsHero({ data }: { data: Insights | undefined }) {
  const h = data?.history;
  const top = h?.causes.at(0);
  const C = 2 * Math.PI * 62;
  return (
    <section className={`page ${styles.hero}`} aria-label="Briefing">
      <div className={styles.card}>
        <div className={styles.ring} aria-hidden="true">
          <svg viewBox="0 0 160 160">
            <circle cx={80} cy={80} r={62} className={styles.track} />
            {h && (
              <circle
                cx={80}
                cy={80}
                r={62}
                className={styles.arc}
                strokeDasharray={`${(h.delay_rate * C).toFixed(1)} ${C.toFixed(1)}`}
                transform="rotate(-90 80 80)"
              />
            )}
            <text x={80} y={86} className={styles.ringValue}>
              {h ? pct(h.delay_rate) : "…"}
            </text>
            <text x={80} y={106} className={styles.ringLabel}>
              CLOSED LATE
            </text>
          </svg>
        </div>
        <div className={styles.text}>
          <p className={styles.overline}>
            Insights
            {h && (
              <>
                {" "}
                · {h.closed_orders.toLocaleString("en-US")} closed orders · {openCounts(data).open}{" "}
                open
              </>
            )}
          </p>
          <h1 className={styles.headline}>
            {h ? (
              <>
                {h.delayed_orders.toLocaleString("en-US")} of{" "}
                {h.closed_orders.toLocaleString("en-US")} closings slipped.{" "}
                {top && (
                  <em>
                    {CAUSE_LABEL[top.cause]} caused {pct(top.share)} of them.
                  </em>
                )}
              </>
            ) : (
              "Where delays come from, and how far to trust the model."
            )}
          </h1>
          {data && (
            <ul className={styles.tiles}>
              {tiles(data).map((t, i) => (
                <li
                  key={t.label}
                  className={styles.tile}
                  style={{ animationDelay: `${0.1 + i * 0.06}s` }}
                >
                  <span className={styles.tileLabel}>{t.label}</span>
                  <strong className={styles.tileValue}>{t.value}</strong>
                  {t.note && <span className={styles.tileNote}>{t.note}</span>}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  );
}
