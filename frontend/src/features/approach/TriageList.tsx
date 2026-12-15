import { Search, X } from "lucide-react";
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
  /** When given, a search box filters the list (Orders page). */
  query?: string;
  onQueryChange?: (query: string) => void;
  /** Shown instead of the default when the list is empty. */
  emptyMessage?: string | undefined;
  /** Rows only: the page draws its own toolbar (Orders page, table view). */
  bare?: boolean;
}

/** Open orders as rules-separated rows; the whole row opens the order dossier. */
export function TriageList({
  items,
  tier,
  onTierChange,
  counts,
  title = "Triage",
  query,
  onQueryChange,
  emptyMessage,
  bare = false,
}: TriageListProps) {
  const searchable = onQueryChange !== undefined;
  return (
    <section
      className={styles.section}
      aria-labelledby={bare ? undefined : "triage-title"}
      aria-label={bare ? "Orders table" : undefined}
    >
      {!bare && (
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
          {searchable ? (
            <label className={styles.search}>
              <Search size={16} aria-hidden="true" />
              <input
                type="search"
                value={query ?? ""}
                placeholder="Search by order number, address, processor, cause…"
                aria-label="Search orders"
                onChange={(e) => {
                  onQueryChange(e.target.value);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Escape") onQueryChange("");
                }}
              />
              {query && (
                <button
                  type="button"
                  className={styles.clearSearch}
                  aria-label="Clear search"
                  onClick={() => {
                    onQueryChange("");
                  }}
                >
                  <X size={14} aria-hidden="true" />
                </button>
              )}
            </label>
          ) : (
            <span className={styles.note}>Sorted by risk and days to close</span>
          )}
        </div>
      )}
      {searchable && !bare && (
        <p className={styles.resultNote} aria-live="polite">
          {query?.trim()
            ? `${items.length} order${items.length === 1 ? "" : "s"} match “${query.trim()}”`
            : "Sorted by risk and days to close"}
        </p>
      )}

      <div className={`${styles.row} ${styles.header}`} aria-hidden="true">
        <span>RISK</span>
        <span>ORDER</span>
        <span className={styles.hideSm}>CLOSES</span>
        <span className={styles.hideSm}>LIKELY CAUSE</span>
        <span className={styles.hideSm}>BIGGEST ISSUE</span>
        <span />
      </div>
      {items.length === 0 && (
        <p className={styles.empty}>
          {emptyMessage ??
            (query?.trim()
              ? "No orders match your search. Try an order number such as 5038, a street, a city or a processor."
              : "No orders match this filter.")}
        </p>
      )}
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
            <span className={`${styles.orderMeta} ${styles.nowrap}`}>
              {" "}
              · {shortDate(item.scheduled_close)}
            </span>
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
