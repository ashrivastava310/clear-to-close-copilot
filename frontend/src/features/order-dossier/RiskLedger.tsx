import * as Switch from "@radix-ui/react-switch";

import type { Factor, ResolutionKey, WhatIf } from "@/shared/api/riskTypes";
import { signedPoints } from "@/shared/lib/format";
import { percent, TIER_LABEL } from "@/shared/lib/risk";
import { Button, RiskBadge } from "@/shared/ui";

import { AnimatedNumber } from "./AnimatedNumber";
import { canResolve, ledgerRows } from "./ledger";
import styles from "./RiskLedger.module.css";

interface RiskLedgerProps {
  baseRate: number;
  probability: number;
  factors: Factor[];
  resolved: ResolutionKey[];
  onToggle: (key: ResolutionKey) => void;
  onReset: () => void;
  whatIf: WhatIf | undefined;
  pending: boolean;
}

const clamp = (v: number) => Math.min(Math.max(v, 0), 100);

/** How the order got from an ordinary starting point to its score, with what-if switches. */
export function RiskLedger(props: RiskLedgerProps) {
  const { baseRate, probability, factors, resolved, onToggle, onReset, whatIf, pending } = props;
  const rows = ledgerRows(baseRate, factors);
  const active = resolved.length > 0 && whatIf !== undefined;
  const shown = active ? whatIf.after : probability;

  return (
    <section className={styles.ledger} aria-labelledby="ledger-title">
      <h2 id="ledger-title">Risk ledger</h2>
      <p className={styles.intro}>
        What moved this order from an ordinary starting point to its score. Switch on a fix to see
        the risk if that issue were resolved.
      </p>
      <div className={`${styles.row} ${styles.head}`} aria-hidden="true">
        <span>FIXED?</span>
        <span>FACTOR</span>
        <span>0% ─────────── 100%</span>
        <span style={{ textAlign: "right" }}>PTS</span>
      </div>
      <div className={styles.row}>
        <span />
        <span className={styles.label}>An order with nothing unusual</span>
        <span className={styles.track}>
          <span
            className={styles.bar}
            data-kind="base"
            style={{ left: 0, width: `${clamp(baseRate * 100)}%` }}
          />
        </span>
        <span className={styles.points}>{Math.round(baseRate * 100)}</span>
      </div>
      {rows.map((row) => {
        const off = row.resolution !== null && resolved.includes(row.resolution);
        const kind = row.points >= 0 ? "up" : "down";
        return (
          <div key={row.feature} className={styles.row}>
            {canResolve(row) && row.resolution ? (
              <Switch.Root
                className={styles.switch}
                checked={off}
                onCheckedChange={() => {
                  if (row.resolution) onToggle(row.resolution);
                }}
                aria-label={`Assume resolved: ${row.description}`}
              >
                <Switch.Thumb className={styles.thumb} />
              </Switch.Root>
            ) : (
              <span />
            )}
            <span className={styles.label} data-off={off}>
              {row.description}
            </span>
            <span className={styles.track}>
              <span
                className={styles.bar}
                data-kind={kind}
                data-off={off}
                style={{
                  left: `${clamp(Math.min(row.start, row.end))}%`,
                  width: `${Math.abs(row.points)}%`,
                }}
              />
            </span>
            <span className={styles.points} data-kind={kind}>
              {signedPoints(row.points)}
            </span>
          </div>
        );
      })}
      <div className={`${styles.row} ${styles.total}`}>
        <span />
        <span>{active ? "Risk if resolved (re-scored by the model)" : "Predicted delay risk"}</span>
        <span className={styles.track}>
          <span
            className={styles.bar}
            data-kind="total"
            style={{ left: 0, width: `${clamp(shown * 100)}%` }}
          />
        </span>
        <span className={styles.points}>
          <AnimatedNumber value={percent(shown)} />
        </span>
      </div>
      <div className={styles.whatIf} aria-live="polite">
        {pending && <span>Re-scoring…</span>}
        {!pending && active && (
          <>
            <span>
              What-if: <strong>{percent(probability)}%</strong> →{" "}
              <strong>{percent(whatIf.after)}%</strong>
            </span>
            <RiskBadge tier={whatIf.tier_after} />
            <span>{TIER_LABEL[whatIf.tier_after]} risk once these are resolved.</span>
            <Button variant="ghost" onClick={onReset}>
              Reset
            </Button>
          </>
        )}
        {!pending && !active && (
          <span>
            The model re-scores the order live when you switch a fix on. Nothing is saved.
          </span>
        )}
      </div>
    </section>
  );
}
