import { Link } from "react-router-dom";

import type { QueueItem } from "@/shared/api/riskTypes";
import { daysLabel, money, shortDate } from "@/shared/lib/format";
import { TIER_LABEL, type RiskTier } from "@/shared/lib/risk";
import { CauseTag, RiskValue } from "@/shared/ui";

import styles from "./TriageList.module.css";

const TIERS: (RiskTier | undefined)[] = [undefined, "HIGH", "MEDIUM", "LOW"];

interface TriageListProps {
  items: QueueItem[];
  tier: RiskTier | undefined;
  onTierChange: (tier: RiskTier | undefined) => void;
  counts: Record<RiskTier | "ALL", number>;
  title?: string;
}

/** Open orders as rules-separated rows; the whole row opens the order dossier. */
export function TriageList({
  items,
  tier,
  onTierChange,
  counts,
  title = "Triage",
}: TriageListProps) {
  return (
    <section className={styles.section} aria-labelledby="triage-title">
      <div className={styles.toolbar}>
        <h2 id="triage-title">{title}</h2>
        {TIERS.map((t) => (
          <button
            key={t ?? "ALL"}
            type="button"
            className={styles.pill}
            aria-pressed={tier === t}
            onClick={() => {
              onTierChange(t);
            }}
          >
            {t ? TIER_LABEL[t] : "All"}
            <span className={styles.count}>{counts[t ?? "ALL"]}</span>
          </button>
        ))}
        <span className={styles.spacer} />
        <span className={styles.note}>Sorted by risk and days to close</span>
      </div>

      <div className={`${styles.row} ${styles.header}`} aria-hidden="true">
        <span>RISK</span>
        <span>ORDER</span>
        <span className={styles.hideSm}>CLOSES</span>
        <span className={styles.hideSm}>LIKELY CAUSE</span>
        <span className={styles.hideSm}>BIGGEST ISSUE</span>
        <span />
      </div>
      {items.length === 0 && <p className={styles.empty}>No orders match this filter.</p>}
      {items.map((item) => (
        <Link key={item.order_number} to={`/orders/${item.order_number}`} className={styles.row}>
          <RiskValue probability={item.probability} />
          <span className={styles.order}>
            <span className={styles.orderId}>
              {item.order_number}{" "}
              <span className={styles.orderMeta}>
                · {item.loan_type} {money(item.loan_amount)}
              </span>
            </span>
            <span className={styles.address}>{item.property_address}</span>
          </span>
          <span className={`${styles.closes} ${styles.hideSm}`}>
            <b className={item.days_to_close <= 3 ? styles.soon : undefined}>
              {daysLabel(item.days_to_close)}
            </b>
            <span className={styles.orderMeta}> · {shortDate(item.scheduled_close)}</span>
          </span>
          <span className={styles.hideSm}>
            <CauseTag cause={item.tier === "LOW" ? "NONE" : item.cause} />
          </span>
          <span className={`${styles.reason} ${styles.hideSm}`}>{item.top_reason}</span>
          <span className={`${styles.go} ${styles.hideSm}`} aria-hidden="true">
            →
          </span>
        </Link>
      ))}
      <div className={styles.end} />
    </section>
  );
}
