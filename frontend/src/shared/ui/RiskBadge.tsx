import type { RiskTier } from "@/shared/lib/risk";

import styles from "./ui.module.css";

/** HIGH / MEDIUM / LOW as a word on a tint — never colour alone. */
export function RiskBadge({ tier }: { tier: RiskTier }) {
  return (
    <span className={styles.badge} data-tier={tier}>
      {tier}
    </span>
  );
}
