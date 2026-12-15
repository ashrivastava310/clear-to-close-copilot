import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarClock } from "lucide-react";
import { type KeyboardEvent, type MouseEvent, useEffect, useRef } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { DraftEmailButton } from "@/features/email-drafts";
import { fetchDossier, riskKeys } from "@/shared/api/risk";
import type { QueueItem } from "@/shared/api/riskTypes";
import {
  closesLabel,
  daysLabel,
  money,
  shortDate,
  signedPoints,
  titleCase,
} from "@/shared/lib/format";
import { percent } from "@/shared/lib/risk";
import { CauseTag } from "@/shared/ui";

import styles from "./OrdersInspector.module.css";

const capitalise = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
const RUNWAY = 14;
/** Below this width there is no room for the panel: a row simply opens its order. */
const WIDE = "(min-width: 1101px)";

const loanType = (t: string) => (t.length <= 4 ? t : titleCase(t));

/** The preview panel: what the list already knows, plus top factors and next move from the dossier. */
function Inspector({ item }: { item: QueueItem }) {
  const dossier = useQuery({
    queryKey: riskKeys.dossier(item.order_number),
    queryFn: ({ signal }) => fetchDossier(item.order_number, signal),
    staleTime: 60_000,
  });
  const left = Math.min(Math.max(item.days_to_close, 0), RUNWAY);
  const factors = (dossier.data?.factors ?? [])
    .filter((f) => f.points > 0)
    .sort((a, b) => b.points - a.points)
    .slice(0, 3);
  const maxPoints = Math.max(1, ...factors.map((f) => f.points));
  const move = dossier.data?.recommendations[0];

  return (
    <aside
      key={item.order_number}
      className={styles.panel}
      data-tier={item.tier}
      aria-label={`Preview of ${item.order_number}`}
    >
      <div className={styles.panelHead}>
        <span className={styles.panelId}>
          {item.order_number} · {money(item.loan_amount)} {loanType(item.loan_type)}
        </span>
        <CauseTag cause={item.tier === "LOW" ? "NONE" : item.cause} />
      </div>

      <div className={styles.hero}>
        <div className={styles.orb} aria-hidden="true">
          <span>{percent(item.probability)}%</span>
        </div>
        <div className={styles.heroText}>
          <h2>{item.property_address}</h2>
          <p className={styles.closes} data-soon={item.days_to_close <= 3}>
            <CalendarClock size={15} aria-hidden="true" />{" "}
            {capitalise(closesLabel(item.days_to_close))} · {shortDate(item.scheduled_close)}
          </p>
          <p className={styles.meta}>
            {titleCase(item.loan_purpose)} · {titleCase(item.current_status)} · {item.processor}
          </p>
        </div>
      </div>

      <div className={styles.runway} aria-hidden="true">
        {Array.from({ length: RUNWAY + 1 }, (_, i) => {
          const remaining = RUNWAY - i;
          return (
            <i
              key={i}
              data-state={remaining === 0 ? "close" : remaining > left ? "past" : "ahead"}
              data-now={remaining === left}
            />
          );
        })}
      </div>

      <div className={styles.block}>
        <p className={styles.label}>Biggest issue</p>
        <p className={styles.issue}>{item.top_reason}</p>
      </div>

      <div className={styles.block}>
        <p className={styles.label}>What drives the risk</p>
        {dossier.isPending && <p className={styles.muted}>Loading factors…</p>}
        {dossier.isError && <p className={styles.muted}>Factors are not available right now.</p>}
        {factors.length > 0 && (
          <ul className={styles.factors}>
            {factors.map((f, i) => (
              <li key={f.feature}>
                <span className={styles.factorText}>{f.description}</span>
                <span className={styles.factorBar}>
                  <i
                    style={{
                      width: `${(f.points / maxPoints) * 100}%`,
                      animationDelay: `${0.1 + i * 0.08}s`,
                    }}
                  />
                </span>
                <span className={styles.factorPts}>{signedPoints(f.points)}</span>
              </li>
            ))}
          </ul>
        )}
        {dossier.data && factors.length === 0 && (
          <p className={styles.muted}>Nothing unusual is pushing this order late.</p>
        )}
      </div>

      {move && (
        <div className={styles.block}>
          <p className={styles.label}>Next move</p>
          <p className={styles.moveTitle}>{move.title}</p>
          <p className={styles.muted}>{move.detail}</p>
        </div>
      )}

      <div className={styles.actions}>
        <Link to={`/orders/${item.order_number}`} className={styles.open}>
          Open order <ArrowRight size={16} aria-hidden="true" />
        </Link>
        {move && (
          <DraftEmailButton
            orderNumber={item.order_number}
            action={move.resolution}
            actionTitle={move.title}
          />
        )}
      </div>
    </aside>
  );
}

/**
 * List view of the Orders page: compact rows on the left and, on wide screens, a preview of the
 * selected order on the right. The selection lives in the address (?order=…). Arrow keys move
 * through the list; Enter or "Open order" opens the full page.
 */
export function OrdersInspector({ items }: { items: QueueItem[] }) {
  const [params, setParams] = useSearchParams();
  const wanted = params.get("order");
  const selected = items.find((i) => i.order_number === wanted) ?? items.at(0);
  const rows = useRef<(HTMLAnchorElement | null)[]>([]);
  const index = selected ? items.indexOf(selected) : -1;

  const select = (orderNumber: string) => {
    const p = new URLSearchParams(params);
    p.set("order", orderNumber);
    setParams(p, { replace: true });
  };

  // Keep the selected row visible when moving with the keyboard.
  useEffect(() => {
    rows.current[index]?.scrollIntoView({ block: "nearest" });
  }, [index]);

  if (!selected) return null;

  const onRowClick = (e: MouseEvent<HTMLAnchorElement>, item: QueueItem) => {
    // On wide screens a click previews; modified clicks and narrow screens open the order.
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
    if (!window.matchMedia(WIDE).matches) return;
    if (item.order_number === selected.order_number) return; // second click opens it
    e.preventDefault();
    select(item.order_number);
  };
  const onKey = (e: KeyboardEvent) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const next = Math.max(0, Math.min(items.length - 1, index + (e.key === "ArrowDown" ? 1 : -1)));
    const item = items.at(next);
    if (!item) return;
    select(item.order_number);
    rows.current[next]?.focus();
  };

  return (
    <div className={styles.layout}>
      <ul className={styles.list} aria-label="Orders" onKeyDown={onKey}>
        {items.map((item, i) => {
          const on = item.order_number === selected.order_number;
          return (
            <li key={item.order_number}>
              <Link
                ref={(el) => {
                  rows.current[i] = el;
                }}
                to={`/orders/${item.order_number}`}
                className={styles.row}
                data-tier={item.tier}
                aria-current={on ? "true" : undefined}
                onClick={(e) => {
                  onRowClick(e, item);
                }}
                style={{ animationDelay: `${Math.min(i, 14) * 25}ms` }}
              >
                <span className={styles.badge}>{percent(item.probability)}</span>
                <span className={styles.rowMain}>
                  <span className={styles.rowMeta}>
                    {item.order_number} · {money(item.loan_amount)} {loanType(item.loan_type)}
                  </span>
                  <span className={styles.rowAddr}>{item.property_address}</span>
                  <span className={styles.rowIssue}>{item.top_reason}</span>
                </span>
                <span className={styles.rowSide}>
                  <span className={styles.rowDue} data-soon={item.days_to_close <= 3}>
                    {daysLabel(item.days_to_close)} · {shortDate(item.scheduled_close)}
                  </span>
                  <CauseTag cause={item.tier === "LOW" ? "NONE" : item.cause} />
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
      <Inspector item={selected} />
    </div>
  );
}
