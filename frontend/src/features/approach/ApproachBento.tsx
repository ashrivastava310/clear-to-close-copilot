import { ArrowRight, Clock3, Sparkles } from "lucide-react";
import { motion } from "motion/react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { openCommandPalette } from "@/features/command-palette";
import type { Briefing, QueueItem } from "@/shared/api/riskTypes";
import { money, timeOfDay } from "@/shared/lib/format";
import { CAUSE_LABEL, type RiskTier } from "@/shared/lib/risk";
import { buttonClass, CauseTag } from "@/shared/ui";

import styles from "./ApproachBento.module.css";
import { buildHeadline } from "./headline";

interface Props {
  briefing: Briefing;
  riskiest: QueueItem | undefined;
  tier: RiskTier | undefined;
  onTierChange: (tier: RiskTier | undefined) => void;
}

const TIERS: { tier: RiskTier; label: string; key: "high" | "medium" | "low" }[] = [
  { tier: "HIGH", label: "High", key: "high" },
  { tier: "MEDIUM", label: "Medium", key: "medium" },
  { tier: "LOW", label: "Low", key: "low" },
];

function Tile({
  index,
  className,
  children,
}: {
  index: number;
  className?: string;
  children: ReactNode;
}) {
  return (
    <motion.div
      className={[styles.tile, className].filter(Boolean).join(" ")}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: 0.05 * index, ease: [0.2, 0.8, 0.2, 1] }}
    >
      {children}
    </motion.div>
  );
}

/** The morning overview as a bento grid: the story first, then the numbers behind it. */
export function ApproachBento({ briefing: b, riskiest, tier, onTierChange }: Props) {
  const headline = buildHeadline(b);
  const total = Math.max(b.open_orders, 1);

  return (
    <section className={styles.bento} aria-label="Today at a glance">
      <Tile index={0} className={styles.hero}>
        <p className={styles.heroLabel}>Today&apos;s briefing</p>
        <h2 className={styles.heroHeadline}>
          <em>{headline.lead}</em>
          {headline.rest}
          {headline.causeSentence && (
            <>
              <br />
              {headline.causeSentence}
            </>
          )}
        </h2>
        {riskiest && (
          <Link
            to={`/orders/${riskiest.order_number}`}
            className={buttonClass}
            data-variant="onBrand"
          >
            Start with {riskiest.order_number} <ArrowRight size={16} aria-hidden="true" />
          </Link>
        )}
      </Tile>

      <Tile index={1}>
        <p className={styles.label}>High risk, closing within 5 days</p>
        <p
          className={styles.value}
          data-tone={b.high_closing_within_5_days > 0 ? "high" : undefined}
        >
          {b.high_closing_within_5_days}
        </p>
        <p className={styles.sub}>act on these first</p>
      </Tile>

      <Tile index={2}>
        <p className={styles.label}>Loan volume flagged high</p>
        <p className={styles.value}>{money(b.high_loan_volume)}</p>
        <p className={styles.sub}>
          across {b.high} high-risk order{b.high === 1 ? "" : "s"}
        </p>
      </Tile>

      <Tile index={3} className={styles.wide}>
        <div className={styles.mixHead}>
          <p className={styles.label}>Risk mix · {b.open_orders} open orders</p>
          {tier && (
            <button
              type="button"
              className={styles.clear}
              onClick={() => {
                onTierChange(undefined);
              }}
            >
              Show all
            </button>
          )}
        </div>
        <div className={styles.mixBar} role="group" aria-label="Filter the triage list by risk">
          {TIERS.map(({ tier: t, label, key }) =>
            b[key] > 0 ? (
              <button
                key={t}
                type="button"
                className={styles.mixSegment}
                data-tier={t}
                aria-pressed={tier === t}
                style={{ flexGrow: b[key] / total }}
                title={`Show ${label.toLowerCase()} risk in the triage list`}
                onClick={() => {
                  onTierChange(tier === t ? undefined : t);
                }}
              >
                <span>{b[key]}</span>
              </button>
            ) : null,
          )}
        </div>
        <div className={styles.legend}>
          {TIERS.map(({ tier: t, label, key }) => (
            <span key={t} data-tier={t}>
              <i /> {label} {b[key]}
            </span>
          ))}
        </div>
      </Tile>

      <Tile index={4}>
        <p className={styles.label}>Most common cause</p>
        {b.top_cause ? (
          <>
            <div className={styles.cause}>
              <CauseTag cause={b.top_cause} />
            </div>
            <p className={styles.sub}>
              {b.top_cause_high_count} of {b.high} high-risk orders are stuck on{" "}
              {CAUSE_LABEL[b.top_cause].toLowerCase()}
            </p>
          </>
        ) : (
          <p className={styles.sub}>No high-risk orders today</p>
        )}
      </Tile>

      <Tile index={5} className={styles.ask}>
        <button type="button" className={styles.askButton} onClick={openCommandPalette}>
          <span className={styles.label}>
            <Sparkles size={14} aria-hidden="true" /> Ask the Copilot
          </span>
          <span className={styles.askPrompt}>
            &ldquo;Which high-risk title orders close this week?&rdquo;
          </span>
          <span className={styles.sub}>Press Ctrl K anywhere</span>
        </button>
      </Tile>

      <Tile index={6}>
        <p className={styles.label}>
          <Clock3 size={14} aria-hidden="true" /> Last scored
        </p>
        <p className={styles.value}>{b.scored_at ? timeOfDay(b.scored_at) : "—"}</p>
        <p className={styles.sub}>UTC · model {b.model_version ?? "not trained"}</p>
      </Tile>
    </section>
  );
}
