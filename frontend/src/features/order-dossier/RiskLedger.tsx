import * as Switch from "@radix-ui/react-switch";
import { useEffect, useId, useRef, useState } from "react";

import type { Factor, ResolutionKey, WhatIf } from "@/shared/api/riskTypes";
import { signedPoints } from "@/shared/lib/format";
import { percent, TIER_LABEL, tierFor } from "@/shared/lib/risk";
import { Button, RiskBadge } from "@/shared/ui";

import { AnimatedNumber } from "./AnimatedNumber";
import { FIELD, type ForceRow, forceRows, trackX } from "./forceField";
import { canResolve } from "./ledger";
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

const isOff = (f: Factor, resolved: ResolutionKey[]) =>
  canResolve(f) && f.resolution !== null && resolved.includes(f.resolution);

/**
 * The risk ledger as a force field: the order is an orb on a track from on time (0%) to delayed
 * (100%). Every factor is an arrow pulling it one way, as long as its points. Switching on a fix
 * retracts that arrow and the model re-scores the order; the orb glides to the new score.
 */
export function RiskLedger(props: RiskLedgerProps) {
  const { baseRate, probability, factors, resolved, onToggle, onReset, whatIf, pending } = props;
  const [hover, setHover] = useState<string | null>(null);
  const uid = useId().replace(/:/g, "");
  const active = resolved.length > 0 && whatIf !== undefined;
  const shown = active ? whatIf.after : probability;
  const shownTier = tierFor(shown);
  const field = forceRows(factors, probability);
  const orbX = trackX(shown);
  // On narrow screens the field scrolls sideways: keep the orb in view.
  const scroller = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = scroller.current;
    if (!el || el.scrollWidth <= el.clientWidth) return;
    el.scrollTo({
      left: (orbX / FIELD.width) * el.scrollWidth - el.clientWidth / 2,
      behavior: "smooth",
    });
  }, [orbX]);
  const startX = trackX(baseRate);
  const up = factors.filter((f) => f.points > 0).sort((a, b) => b.points - a.points);
  const down = factors.filter((f) => f.points < 0).sort((a, b) => a.points - b.points);

  const toggle = (f: Factor) => {
    if (canResolve(f) && f.resolution) onToggle(f.resolution);
  };

  const arrow = (r: ForceRow, side: "up" | "down") => {
    const off = isOff(r, resolved);
    const fixable = canResolve(r);
    return (
      <g
        key={r.feature}
        className={styles.arrow}
        data-side={side}
        data-off={off}
        data-fixable={fixable}
        data-hover={hover === r.feature}
        onMouseEnter={() => {
          setHover(r.feature);
        }}
        onMouseLeave={() => {
          setHover(null);
        }}
        onClick={() => {
          toggle(r);
        }}
      >
        <title>
          {`${r.description}: ${signedPoints(r.points)} points${fixable ? (off ? " · assumed resolved, click to undo" : " · click to assume resolved") : ""}`}
        </title>
        <line
          x1={0}
          y1={r.y}
          x2={r.length}
          y2={r.y}
          className={styles.beam}
          strokeWidth={4 + Math.min(Math.abs(r.points), 40) / 5}
          markerEnd={`url(#${uid}-${side})`}
        />
        <line x1={0} y1={r.y} x2={r.length} y2={r.y} className={styles.flow} />
        <text
          x={r.length + (side === "up" ? 12 : -12)}
          y={r.y + 4}
          textAnchor={side === "up" ? "start" : "end"}
          className={styles.pts}
        >
          {signedPoints(r.points)}
          {fixable ? (off ? " ✓" : " ✦") : ""}
        </text>
      </g>
    );
  };

  const row = (f: Factor) => {
    const off = isOff(f, resolved);
    const kind = f.points >= 0 ? "up" : "down";
    return (
      <li
        key={f.feature}
        className={styles.item}
        data-kind={kind}
        data-off={off}
        data-hover={hover === f.feature}
        onMouseEnter={() => {
          setHover(f.feature);
        }}
        onMouseLeave={() => {
          setHover(null);
        }}
      >
        {canResolve(f) && f.resolution ? (
          <Switch.Root
            className={styles.switch}
            checked={off}
            onCheckedChange={() => {
              toggle(f);
            }}
            aria-label={`Assume resolved: ${f.description}`}
          >
            <Switch.Thumb className={styles.thumb} />
          </Switch.Root>
        ) : (
          <span className={styles.noSwitch} aria-hidden="true" />
        )}
        <span className={styles.label}>{f.description}</span>
        <span className={styles.points}>{signedPoints(f.points)}</span>
      </li>
    );
  };

  return (
    <section className={styles.ledger} aria-labelledby="ledger-title">
      <div className={styles.head}>
        <h2 id="ledger-title">Risk ledger</h2>
        <p className={styles.intro}>
          The forces on this order. Red arrows pull it towards a late closing, green ones keep it on
          time, and each arrow is as long as its points. Switch on a fix (✦) to see the risk if that
          issue were resolved.
        </p>
      </div>

      <div className={styles.fieldScroll} ref={scroller}>
        <svg
          viewBox={`0 0 ${FIELD.width} ${field.height}`}
          className={styles.field}
          role="img"
          aria-label={`Force field: ${up.length} factors raise the risk and ${down.length} lower it, from a starting point of ${percent(baseRate)}% to ${percent(shown)}%.`}
        >
          <defs>
            <linearGradient id={`${uid}-track`} x1="0" x2="1">
              <stop offset="0" stopColor="#1fd1a5" />
              <stop offset=".5" stopColor="#ffb547" />
              <stop offset="1" stopColor="#ff5a6e" />
            </linearGradient>
            <radialGradient id={`${uid}-orb`} cx=".35" cy=".3">
              <stop offset="0" stopColor="#fff" />
              <stop
                offset=".35"
                stopColor={
                  shownTier === "LOW" ? "#b9f0dc" : shownTier === "MEDIUM" ? "#ffe0a8" : "#ffb3bf"
                }
              />
              <stop
                offset="1"
                stopColor={
                  shownTier === "LOW" ? "#1f8f6a" : shownTier === "MEDIUM" ? "#b26a00" : "#c2243f"
                }
              />
            </radialGradient>
            <marker
              id={`${uid}-up`}
              viewBox="0 0 10 10"
              refX="5"
              refY="5"
              markerWidth="16"
              markerHeight="16"
              markerUnits="userSpaceOnUse"
              orient="auto"
            >
              <path d="M0 0L10 5L0 10z" fill="#ff8a9c" />
            </marker>
            <marker
              id={`${uid}-down`}
              viewBox="0 0 10 10"
              refX="5"
              refY="5"
              markerWidth="16"
              markerHeight="16"
              markerUnits="userSpaceOnUse"
              orient="auto"
            >
              <path d="M0 0L10 5L0 10z" fill="#4ee3bd" />
            </marker>
          </defs>

          <rect
            x={FIELD.left}
            y={field.orbY + 26}
            width={FIELD.right - FIELD.left}
            height={6}
            rx={3}
            fill={`url(#${uid}-track)`}
            opacity={0.75}
          />
          <line
            x1={startX}
            x2={startX}
            y1={field.orbY + 18}
            y2={field.orbY + 40}
            stroke="#c7cee6"
            strokeWidth={2}
          />
          <g className={styles.axis}>
            <text x={FIELD.left} y={field.orbY + 56}>
              0% · ON TIME
            </text>
            <text x={startX} y={field.orbY + 74} textAnchor="middle">
              start {percent(baseRate)}%
            </text>
            <text x={(FIELD.left + FIELD.right) / 2} y={field.orbY + 56} textAnchor="middle">
              50%
            </text>
            <text x={FIELD.right} y={field.orbY + 56} textAnchor="end">
              DELAYED · 100%
            </text>
          </g>

          <g className={styles.mover} style={{ transform: `translateX(${orbX}px)` }}>
            <line
              x1={0}
              x2={0}
              y1={FIELD.top - 14}
              y2={field.orbY + 26}
              stroke="rgba(255,255,255,.18)"
              strokeDasharray="3 5"
            />
            {field.up.map((r) => arrow(r, "up"))}
            {field.down.map((r) => arrow(r, "down"))}
            <circle
              cx={0}
              cy={field.orbY}
              r={30}
              fill={`url(#${uid}-orb)`}
              className={styles.orb}
              data-tier={shownTier}
            />
            <text x={0} y={field.orbY + 6} textAnchor="middle" className={styles.orbText}>
              {percent(shown)}%
            </text>
          </g>
        </svg>
      </div>

      <div className={styles.lists}>
        <div>
          <h3 className={styles.listTitle} data-kind="up">
            Pulling towards delay
          </h3>
          <ul className={styles.list}>{up.map(row)}</ul>
        </div>
        <div>
          <h3 className={styles.listTitle} data-kind="down">
            Holding it on time
          </h3>
          <ul className={styles.list}>
            <li className={styles.item} data-kind="base">
              <span className={styles.noSwitch} aria-hidden="true" />
              <span className={styles.label}>An order with nothing unusual starts at</span>
              <span className={styles.points}>{percent(baseRate)}%</span>
            </li>
            {down.map(row)}
          </ul>
        </div>
      </div>

      <div className={styles.whatIf} aria-live="polite">
        <span className={styles.total}>
          {active ? "Risk if resolved (re-scored by the model)" : "Predicted delay risk"}:{" "}
          <strong>
            <AnimatedNumber value={percent(shown)} />%
          </strong>
        </span>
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
