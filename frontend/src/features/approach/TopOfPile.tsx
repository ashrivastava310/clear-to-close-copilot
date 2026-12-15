import { RotateCw } from "lucide-react";
import { type CSSProperties, type MouseEvent, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import type { QueueItem } from "@/shared/api/riskTypes";
import { daysLabel } from "@/shared/lib/format";
import { CAUSE_LABEL, percent } from "@/shared/lib/risk";

import styles from "./TopOfPile.module.css";

const DECK_SIZE = 4;
/** How long a reshuffle takes; hovers during it are ignored so the stack cannot ping-pong. */
const SETTLE_MS = 480;

/** Small cursor-following tilt for the front card; plain CSS variables, no re-render. */
function tilt(e: MouseEvent<HTMLAnchorElement>) {
  const el = e.currentTarget;
  const r = el.getBoundingClientRect();
  el.style.setProperty("--rx", `${(-((e.clientY - r.top) / r.height - 0.5) * 6).toFixed(2)}deg`);
  el.style.setProperty("--ry", `${(((e.clientX - r.left) / r.width - 0.5) * 8).toFixed(2)}deg`);
}
function untilt(e: MouseEvent<HTMLAnchorElement>) {
  for (const v of ["--rx", "--ry"]) e.currentTarget.style.removeProperty(v);
}

/**
 * The riskiest orders as a stack of cards. Hovering (or focusing) a card behind brings it to the
 * front while the old front card slides back; clicking any card opens that card's own order.
 */
export function TopOfPile({ items }: { items: QueueItem[] }) {
  const deck = items.slice(0, DECK_SIZE);
  const [front, setFront] = useState(0);
  const lockedUntil = useRef(0);
  // Where the pointer was at the last reshuffle: cards sliding under a pointer that has not
  // moved must not trigger another reshuffle.
  const pointer = useRef({ x: -1, y: -1 });
  const pointerAtShuffle = useRef({ x: -1, y: -1 });
  const timer = useRef<number | undefined>(undefined);
  useEffect(
    () => () => {
      window.clearTimeout(timer.current);
    },
    [],
  );
  if (deck.length === 0) return null;
  const count = deck.length;

  const bringToFront = (index: number) => {
    if (index === front || Date.now() < lockedUntil.current) return;
    lockedUntil.current = Date.now() + SETTLE_MS;
    pointerAtShuffle.current = { ...pointer.current };
    setFront(index);
  };
  // Hover intent: the card comes forward once the pointer rests on it, so sweeping the pointer
  // across the stack does not shuffle it.
  const hoverIntent = (index: number) => {
    window.clearTimeout(timer.current);
    const moved =
      Math.abs(pointer.current.x - pointerAtShuffle.current.x) +
      Math.abs(pointer.current.y - pointerAtShuffle.current.y);
    if (moved < 4) return;
    timer.current = window.setTimeout(() => {
      bringToFront(index);
    }, 160);
  };

  return (
    <section className={styles.panel} aria-labelledby="pile-title">
      <div className={styles.head}>
        <div>
          <h2 id="pile-title">Top of the pile</h2>
          <span className={styles.hint}>Hover to bring a card forward · click to open</span>
        </div>
        {count > 1 && (
          <button
            type="button"
            className={styles.next}
            onClick={() => {
              lockedUntil.current = 0;
              bringToFront((front + 1) % count);
            }}
            aria-label="Next card: bring the next order to the front"
          >
            <RotateCw size={14} aria-hidden="true" /> Next card
          </button>
        )}
      </div>

      <div
        className={styles.stage}
        style={{ "--count": count } as CSSProperties}
        onPointerMove={(e) => {
          pointer.current = { x: e.clientX, y: e.clientY };
        }}
      >
        <ol className={styles.deck} aria-label="Riskiest orders">
          {deck.map((item, i) => {
            const rank = (i - front + count) % count; // 0 = front
            return (
              <li
                key={item.order_number}
                className={styles.slot}
                data-rank={rank}
                style={{ "--rank": rank, zIndex: count - rank } as CSSProperties}
              >
                <Link
                  to={`/orders/${item.order_number}`}
                  className={styles.card}
                  data-front={rank === 0}
                  onMouseEnter={(e) => {
                    pointer.current = { x: e.clientX, y: e.clientY };
                    if (rank !== 0) hoverIntent(i);
                  }}
                  onMouseMove={(e) => {
                    if (rank === 0) tilt(e);
                    else hoverIntent(i);
                  }}
                  onMouseLeave={(e) => {
                    window.clearTimeout(timer.current);
                    untilt(e);
                  }}
                  onFocus={() => {
                    lockedUntil.current = 0;
                    bringToFront(i);
                  }}
                >
                  <span className={styles.row}>
                    <span className={styles.id}>{item.order_number}</span>
                    <span className={styles.due} data-tier={item.tier}>
                      {daysLabel(item.days_to_close)}
                    </span>
                  </span>
                  <span className={styles.body}>
                    <span className={styles.big}>
                      <span className={styles.pct} data-tier={item.tier}>
                        {percent(item.probability)}%
                      </span>
                      <span className={styles.cause}>{CAUSE_LABEL[item.cause]}</span>
                    </span>
                    <span className={styles.addr}>{item.property_address}</span>
                    <span className={styles.issue}>{item.top_reason}</span>
                  </span>
                </Link>
              </li>
            );
          })}
        </ol>
        {count > 1 && (
          <div className={styles.dots} role="group" aria-label="Choose the front card">
            {deck.map((item, i) => (
              <button
                key={item.order_number}
                type="button"
                className={styles.dot}
                aria-pressed={i === front}
                aria-label={`Show ${item.order_number} in front`}
                onClick={() => {
                  lockedUntil.current = 0;
                  bringToFront(i);
                }}
              />
            ))}
            <span className={styles.counter}>
              {front + 1} of {count}
            </span>
          </div>
        )}
      </div>
    </section>
  );
}
