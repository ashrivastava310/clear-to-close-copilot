import { ChevronDown, Layers3, List, Search, X } from "lucide-react";
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { money } from "@/shared/lib/format";
import { TIER_LABEL, type RiskTier } from "@/shared/lib/risk";
import { ErrorMessage } from "@/shared/ui";

import styles from "./OrdersPage.module.css";
import { LANE_TITLE } from "./coverflow";
import { OrdersInspector } from "./OrdersInspector";
import { RiskLane } from "./RiskLane";
import { searchOrders } from "./searchOrders";
import { tierCounts } from "./tierCounts";
import { useQueue } from "./useApproach";

const TIERS: RiskTier[] = ["HIGH", "MEDIUM", "LOW"];
type View = "lanes" | "list";

/**
 * Every open order. "Lanes" shows each risk level as a 3D lane of cards (low risk folded away
 * until asked for); "List" is a compact list with a preview of the selected order. Search, risk filter and view live in
 * the address (?q=…&tier=…&view=list&order=…) so a view can be shared or bookmarked.
 */
export function OrdersPage() {
  const queue = useQueue();
  const [params, setParams] = useSearchParams();
  const [lowOpen, setLowOpen] = useState(false);
  const query = params.get("q") ?? "";
  const tier = TIERS.find((t) => t === params.get("tier"));
  const view: View = params.get("view") === "list" ? "list" : "lanes";

  const all = useMemo(() => queue.data ?? [], [queue.data]);
  const found = useMemo(() => searchOrders(all, query), [all, query]);
  const counts = tierCounts(found);
  const byTier = (t: RiskTier) => found.filter((i) => i.tier === t);
  const visible = tier ? found.filter((i) => i.tier === tier) : found;
  const highVolume = all
    .filter((i) => i.tier === "HIGH")
    .reduce((sum, i) => sum + Number(i.loan_amount), 0);
  const searching = query.trim() !== "";

  const update = (next: Record<string, string | undefined>) => {
    const p = new URLSearchParams(params);
    for (const [key, value] of Object.entries(next)) {
      if (value) p.set(key, value);
      else p.delete(key);
    }
    setParams(p, { replace: true });
  };

  const lanes = TIERS.filter((t) => !tier || t === tier);
  // Low risk is folded away unless asked for, filtered to, or found by a search.
  const lowShown = lowOpen || tier === "LOW" || searching;

  return (
    <div className="page" style={{ paddingBottom: 80 }}>
      <section className={styles.stage} aria-labelledby="orders-title">
        <div className={styles.top}>
          <div className={styles.titles}>
            <p className={styles.overline}>Orders · risk lanes</p>
            <h1 id="orders-title" className={styles.headline}>
              {all.length || "All"} open orders.{" "}
              <em>{all.length ? "Glide through the riskiest." : ""}</em>
            </h1>
            {all.length > 0 && (
              <p className={styles.sub}>
                {all.filter((i) => i.tier === "HIGH").length} high risk · {money(highVolume)} of
                loans flagged high
              </p>
            )}
          </div>
          <div className={styles.controls}>
            <label className={styles.search}>
              <Search size={17} aria-hidden="true" />
              <input
                type="search"
                value={query}
                placeholder="Search orders, addresses, processors…"
                aria-label="Search orders"
                onChange={(e) => {
                  update({ q: e.target.value });
                }}
                onKeyDown={(e) => {
                  if (e.key === "Escape") update({ q: undefined });
                }}
              />
              {query && (
                <button
                  type="button"
                  className={styles.clear}
                  aria-label="Clear search"
                  onClick={() => {
                    update({ q: undefined });
                  }}
                >
                  <X size={14} aria-hidden="true" />
                </button>
              )}
            </label>
            <div className={styles.views} role="group" aria-label="View">
              <button
                type="button"
                aria-pressed={view === "lanes"}
                onClick={() => {
                  update({ view: undefined });
                }}
              >
                <Layers3 size={15} aria-hidden="true" /> Lanes
              </button>
              <button
                type="button"
                aria-pressed={view === "list"}
                onClick={() => {
                  update({ view: "list" });
                }}
              >
                <List size={15} aria-hidden="true" /> List
              </button>
            </div>
          </div>
        </div>

        <div className={styles.filters} role="group" aria-label="Risk level">
          {([undefined, ...TIERS] as (RiskTier | undefined)[]).map((t) => (
            <button
              key={t ?? "ALL"}
              type="button"
              data-tier={t ?? "ALL"}
              aria-pressed={tier === t}
              onClick={() => {
                update({ tier: t });
              }}
            >
              <i aria-hidden="true" />
              {t ? TIER_LABEL[t] : "All"} <span>{counts[t ?? "ALL"]}</span>
            </button>
          ))}
          <span className={styles.result} aria-live="polite">
            {searching
              ? `${visible.length} order${visible.length === 1 ? "" : "s"} match “${query.trim()}”`
              : ""}
          </span>
        </div>

        {queue.error && <ErrorMessage error={queue.error} />}
        {queue.isPending && <p className={styles.loading}>Loading orders…</p>}

        {queue.data && visible.length === 0 && (
          <div className={styles.empty}>
            <Search size={26} aria-hidden="true" />
            <p>
              {tier && found.length > 0
                ? `No ${tier.toLowerCase()}-risk orders match. ${found.length} match at other risk levels.`
                : searching
                  ? "No orders match your search. Try an order number such as 5038, a street, a city or a processor."
                  : "No orders match this filter."}
            </p>
            <button
              type="button"
              onClick={() => {
                update({ q: undefined, tier: undefined });
              }}
            >
              Clear search and filter
            </button>
          </div>
        )}

        {queue.data && visible.length > 0 && view === "lanes" && (
          <>
            {lanes
              .filter((t) => t !== "LOW" || lowShown)
              .map((t) => (
                <RiskLane key={`${t}|${query}`} tier={t} items={sortLane(byTier(t))} />
              ))}
            {lanes.includes("LOW") && !lowShown && counts.LOW > 0 && (
              <button
                type="button"
                className={styles.lowStrip}
                aria-expanded={false}
                onClick={() => {
                  setLowOpen(true);
                }}
              >
                <i aria-hidden="true" />
                <b>
                  {LANE_TITLE.LOW} · {counts.LOW} orders
                </b>
                <span>On track. Show the lane</span>
                <ChevronDown size={18} aria-hidden="true" />
              </button>
            )}
          </>
        )}
      </section>

      {queue.data && visible.length > 0 && view === "list" && <OrdersInspector items={visible} />}
    </div>
  );
}

/** Inside a lane the order closing soonest comes first, riskier first on the same day. */
function sortLane<T extends { days_to_close: number; probability: number }>(items: T[]): T[] {
  return [...items].sort(
    (a, b) => a.days_to_close - b.days_to_close || b.probability - a.probability,
  );
}
