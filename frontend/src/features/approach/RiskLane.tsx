import { ChevronLeft, ChevronRight } from "lucide-react";
import { type CSSProperties, type KeyboardEvent, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import type { QueueItem } from "@/shared/api/riskTypes";
import { daysLabel, money } from "@/shared/lib/format";
import { CAUSE_LABEL, percent, type RiskTier } from "@/shared/lib/risk";

import { coverflow, LANE_TITLE } from "./coverflow";
import styles from "./RiskLane.module.css";

/** How long a swing takes; hovers during it are ignored so the lane cannot ping-pong. */
const SETTLE_MS = 450;
const INTENT_MS = 110;
interface RiskLaneProps {
  tier: RiskTier;
  items: QueueItem[];
}

/**
 * One risk level as a 3D lane of cards. Resting the pointer on a card (or focusing it, or using
 * the arrows) swings it to the front; clicking a card opens that order.
 */
export function RiskLane({ tier, items }: RiskLaneProps) {
  const [front, setFront] = useState(0);
  const track = useRef<HTMLDivElement>(null);
  const cards = useRef<(HTMLAnchorElement | null)[]>([]);
  const lockedUntil = useRef(0);
  const timer = useRef<number | undefined>(undefined);
  const pointer = useRef({ x: -1, y: -1 });
  const pointerAtSwing = useRef({ x: -1, y: -1 });
  const current = Math.min(front, Math.max(items.length - 1, 0));

  useEffect(
    () => () => {
      window.clearTimeout(timer.current);
    },
    [],
  );
  // Keep the front card in view when the lane is wider than the screen.
  useEffect(() => {
    const el = track.current;
    const card = cards.current[current];
    if (!el || !card || el.scrollWidth <= el.clientWidth) return;
    const left = card.offsetLeft + card.offsetWidth / 2 - el.clientWidth / 2;
    el.scrollTo({ left, behavior: "smooth" });
  }, [current]);

  if (items.length === 0) return null;

  const swing = (index: number) => {
    const next = Math.max(0, Math.min(items.length - 1, index));
    if (next === current) return;
    lockedUntil.current = Date.now() + SETTLE_MS;
    pointerAtSwing.current = { ...pointer.current };
    setFront(next);
  };
  const hoverIntent = (index: number) => {
    window.clearTimeout(timer.current);
    if (Date.now() < lockedUntil.current) return;
    const moved =
      Math.abs(pointer.current.x - pointerAtSwing.current.x) +
      Math.abs(pointer.current.y - pointerAtSwing.current.y);
    if (moved < 4) return;
    timer.current = window.setTimeout(() => {
      swing(index);
    }, INTENT_MS);
  };
  const onKey = (e: KeyboardEvent) => {
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      const next = current + (e.key === "ArrowRight" ? 1 : -1);
      swing(next);
      cards.current[Math.max(0, Math.min(items.length - 1, next))]?.focus({ preventScroll: true });
    }
  };

  return (
    <section
      className={styles.lane}
      data-tier={tier}
      aria-label={`${LANE_TITLE[tier]}, ${items.length} orders`}
    >
      <div className={styles.head}>
        <span className={styles.dot} aria-hidden="true" />
        <h2>{LANE_TITLE[tier]}</h2>
        <span className={styles.count}>
          {items.length} order{items.length === 1 ? "" : "s"}
          {items.length > 1 ? " · hover a card to bring it forward" : ""}
        </span>
        {items.length > 1 && (
          <span className={styles.arrows}>
            <span className={styles.position} aria-live="polite">
              {current + 1} / {items.length}
            </span>
            <button
              type="button"
              aria-label="Previous order"
              disabled={current === 0}
              onClick={() => {
                lockedUntil.current = 0;
                swing(current - 1);
              }}
            >
              <ChevronLeft size={18} aria-hidden="true" />
            </button>
            <button
              type="button"
              aria-label="Next order"
              disabled={current === items.length - 1}
              onClick={() => {
                lockedUntil.current = 0;
                swing(current + 1);
              }}
            >
              <ChevronRight size={18} aria-hidden="true" />
            </button>
          </span>
        )}
      </div>

      <div
        ref={track}
        className={styles.track}
        onPointerMove={(e) => {
          pointer.current = { x: e.clientX, y: e.clientY };
        }}
        onKeyDown={onKey}
      >
        <div className={styles.flow}>
          {items.map((item, i) => {
            const pos = coverflow(i - current);
            const isFront = i === current;
            return (
              <Link
                key={item.order_number}
                ref={(el) => {
                  cards.current[i] = el;
                }}
                to={`/orders/${item.order_number}`}
                className={styles.card}
                data-front={isFront}
                style={
                  {
                    "--x": `${pos.x}px`,
                    "--z": `${pos.z}px`,
                    "--ry": `${pos.rotate}deg`,
                    "--s": pos.scale,
                    opacity: pos.opacity,
                    zIndex: pos.layer,
                  } as CSSProperties
                }
                onMouseEnter={(e) => {
                  pointer.current = { x: e.clientX, y: e.clientY };
                  if (!isFront) hoverIntent(i);
                }}
                onMouseMove={() => {
                  if (!isFront) hoverIntent(i);
                }}
                onMouseLeave={() => {
                  window.clearTimeout(timer.current);
                }}
                onFocus={() => {
                  lockedUntil.current = 0;
                  swing(i);
                }}
              >
                <span className={styles.row}>
                  <span className={styles.id}>{item.order_number}</span>
                  <span className={styles.due} data-soon={item.days_to_close <= 3}>
                    {daysLabel(item.days_to_close)}
                  </span>
                </span>
                <span className={styles.pct}>{percent(item.probability)}%</span>
                <span className={styles.addr}>{item.property_address}</span>
                <span className={styles.issue}>
                  {CAUSE_LABEL[tier === "LOW" ? "NONE" : item.cause]} · {item.top_reason}
                </span>
                <span className={styles.loan}>
                  {money(item.loan_amount)} · {item.loan_type}
                </span>
                <span className={styles.glow} aria-hidden="true" />
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}
