import { percent, tierFor, TIER_LABEL } from "@/shared/lib/risk";

import styles from "./ui.module.css";

/** Percentage in the tier colour plus a three-segment meter. */
export function RiskValue({ probability }: { probability: number }) {
  const tier = tierFor(probability);
  const filled = tier === "HIGH" ? 3 : tier === "MEDIUM" ? 2 : 1;
  return (
    <span className={styles.value} data-tier={tier}>
      <span
        className={styles.valueNumber}
        aria-label={`${percent(probability)}% delay risk, ${TIER_LABEL[tier]}`}
      >
        {percent(probability)}%
      </span>
      <span className={styles.meter} aria-hidden="true">
        {[1, 2, 3].map((n) => (
          <span key={n} className={styles.segment} data-on={n <= filled} />
        ))}
      </span>
    </span>
  );
}
