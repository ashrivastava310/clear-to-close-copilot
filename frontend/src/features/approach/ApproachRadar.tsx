import { KeyRound } from "lucide-react";
import { Link } from "react-router-dom";

import type { QueueItem } from "@/shared/api/riskTypes";
import { closesLabel } from "@/shared/lib/format";
import { percent, type RiskTier } from "@/shared/lib/risk";

import styles from "./ApproachRadar.module.css";
import { BAND_SHARE, HORIZON_DAYS, placeLabels, radarPosition } from "./radarPosition";

const dotSize = (loanAmount: string) => 10 + Math.min(Number(loanAmount) / 55_000, 14);
const AXIS_TICKS = [
  { days: 14, label: "14 days" },
  { days: 10, label: "10 days" },
  { days: 7, label: "1 week" },
  { days: 3, label: "3 days" },
  { days: 0, label: "today" },
];
const HIGH_PCT = BAND_SHARE.high * 100;
const MEDIUM_PCT = BAND_SHARE.medium * 100;

interface ApproachRadarProps {
  items: QueueItem[];
  focusTier: RiskTier | undefined;
  /** Inside a panel that already shows the title and hint. */
  embedded?: boolean;
}

/** Every open order on approach to its closing day: further right is sooner, higher is riskier. */
export function ApproachRadar({ items, focusTier, embedded = false }: ApproachRadarProps) {
  const positioned = items.map((item) => ({ item, ...radarPosition(item) }));
  const labelled = positioned
    .filter(({ item }) => item.tier === "HIGH" && (focusTier === undefined || focusTier === "HIGH"))
    .sort((a, b) => b.item.probability - a.item.probability);
  const sides = placeLabels(labelled.map(({ item, x, y }) => ({ id: item.order_number, x, y })));

  return (
    <section
      className={embedded ? styles.embedded : styles.section}
      aria-labelledby={embedded ? undefined : "radar-title"}
      aria-label={embedded ? "Flat chart of open orders" : undefined}
    >
      {!embedded && (
        <div className={styles.head}>
          <h2 id="radar-title">On approach</h2>
          <span className={styles.hint}>
            Each dot is an order moving right towards its closing day. Higher means likelier to
            slip; bigger means a larger loan.
          </span>
        </div>
      )}
      <div className={styles.frame}>
        <div className={styles.field}>
          <div
            className={styles.band}
            style={{ top: 0, height: `${HIGH_PCT}%` }}
            data-tier="HIGH"
          />
          <div
            className={styles.band}
            style={{ top: `${HIGH_PCT}%`, height: `${MEDIUM_PCT}%` }}
            data-tier="MEDIUM"
          />
          <span className={styles.bandLabel} style={{ top: 4, color: "var(--risk-high-text)" }}>
            HIGH ≥ 60%
          </span>
          <span
            className={styles.bandLabel}
            style={{ top: `calc(${HIGH_PCT}% + 4px)`, color: "var(--risk-medium-text)" }}
          >
            MEDIUM 30–59%
          </span>
          <span
            className={styles.bandLabel}
            style={{ top: `calc(${HIGH_PCT + MEDIUM_PCT}% + 4px)`, color: "var(--risk-low-text)" }}
          >
            LOW &lt; 30%
          </span>
        </div>
        <div className={styles.closing} />
        <span className={styles.closingLabel}>
          <KeyRound size={14} aria-hidden="true" /> CLOSING DAY
        </span>
        <div className={styles.plot}>
          {positioned.map(({ item, x, y }) => {
            const side = sides.get(item.order_number) ?? "none";
            const size = dotSize(item.loan_amount);
            const dim = focusTier !== undefined && focusTier !== item.tier;
            return (
              <span key={item.order_number}>
                <Link
                  to={`/orders/${item.order_number}`}
                  className={styles.dot}
                  data-tier={item.tier}
                  data-dim={dim}
                  style={{ left: `${x}%`, top: `${y}%`, width: size, height: size }}
                  aria-label={`${item.order_number}, ${percent(item.probability)}% risk, ${closesLabel(item.days_to_close)}`}
                  title={`${item.order_number} · ${percent(item.probability)}% · ${item.top_reason}`}
                />
                {side !== "none" && (
                  <span
                    className={styles.label}
                    style={
                      side === "right"
                        ? { left: `calc(${x}% + ${size / 2 + 5}px)`, top: `calc(${y}% - 8px)` }
                        : {
                            right: `calc(${100 - x}% + ${size / 2 + 5}px)`,
                            top: `calc(${y}% - 8px)`,
                          }
                    }
                    aria-hidden="true"
                  >
                    {item.order_number.replace("CTC-0", "")}
                  </span>
                )}
              </span>
            );
          })}
        </div>
        <div className={styles.axis} aria-hidden="true">
          {AXIS_TICKS.map(({ days, label }) => (
            <span
              key={days}
              className={styles.tick}
              style={{ left: `${((HORIZON_DAYS - days) / HORIZON_DAYS) * 100}%` }}
            >
              {label}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
