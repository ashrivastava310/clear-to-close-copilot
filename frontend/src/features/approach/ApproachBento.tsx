import {
  ArrowRight,
  BadgeDollarSign,
  FileWarning,
  Layers,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import type { CSSProperties, ReactNode } from "react";
import { Link } from "react-router-dom";

import { openCommandPalette } from "@/features/command-palette";
import type { Briefing, QueueItem } from "@/shared/api/riskTypes";
import { closesLabel, money, shortDate } from "@/shared/lib/format";
import { CAUSE_LABEL, percent, type RiskTier } from "@/shared/lib/risk";
import { buttonClass, CauseTag } from "@/shared/ui";

import styles from "./ApproachBento.module.css";
import type { BriefingLine } from "./briefingLine";
import { buildHeadline } from "./headline";

interface Props {
  briefing: Briefing;
  riskiest: QueueItem | undefined;
  tier: RiskTier | undefined;
  onTierChange: (tier: RiskTier | undefined) => void;
  /** The greeting line: greeting, date, scoring time and a refresh hint (briefingLine.ts). */
  line: BriefingLine;
}

const TIERS: { tier: RiskTier; label: string; key: "high" | "medium" | "low" }[] = [
  { tier: "HIGH", label: "High", key: "high" },
  { tier: "MEDIUM", label: "Medium", key: "medium" },
  { tier: "LOW", label: "Low", key: "low" },
];

type Tone = "high" | "accent" | "violet" | "low";

/** A filled share bar under a tile's number: the parts grow in one after another on load. */
function Meter({ parts, label }: { parts: { size: number; tone: string }[]; label: string }) {
  return (
    <span className={styles.meter} role="img" aria-label={label}>
      {parts.map((p, i) => (
        <span
          key={i}
          className={styles.meterPart}
          data-tone={p.tone}
          style={{ flexGrow: p.size, animationDelay: `${0.45 + i * 0.08}s` }}
        />
      ))}
    </span>
  );
}

function Tile({
  index,
  tone,
  icon,
  label,
  value,
  sub,
  urgent,
  children,
}: {
  index: number;
  tone: Tone;
  icon: ReactNode;
  label: string;
  value: ReactNode;
  sub: ReactNode;
  urgent?: boolean;
  children?: ReactNode;
}) {
  const delay = 0.12 + index * 0.06;
  return (
    <div
      className={styles.tile}
      data-tone={tone}
      style={{ "--delay": `${delay}s` } as CSSProperties}
    >
      <span className={styles.glow} aria-hidden="true" />
      <span className={styles.sheen} aria-hidden="true" />
      <div className={styles.tileHead}>
        <p className={styles.label}>{label}</p>
        <span className={styles.icon} data-urgent={urgent ? "true" : undefined} aria-hidden="true">
          {icon}
        </span>
      </div>
      <div className={styles.valueWrap}>
        <div className={styles.value}>{value}</div>
      </div>
      <div className={styles.sub}>{sub}</div>
      {children}
    </div>
  );
}

/** The morning overview: the story and the riskiest order first, then the numbers behind them. */
export function ApproachBento({ briefing: b, riskiest, tier, onTierChange, line }: Props) {
  const headline = buildHeadline(b);
  const total = Math.max(b.open_orders, 1);
  const high = Math.max(b.high, 1);

  return (
    <section className={styles.bento} aria-label="Today at a glance">
      <div className={styles.top}>
        <div className={styles.hero}>
          <p className={styles.heroLabel}>
            {line.greeting}, Dana · {line.day}
            {line.scored ? ` · scored ${line.scored}` : ""}
          </p>
          {line.staleSince && (
            <p className={styles.stale} role="note">
              This data was built on {line.staleSince}. Run scripts\demo-reset.cmd to rebuild it
              around today.
            </p>
          )}
          <h1 className={styles.heroHeadline}>
            <em>{headline.lead}</em>
            {headline.rest}
            {headline.causeSentence && <> {headline.causeSentence}</>}
          </h1>
          {riskiest && (
            <p className={styles.heroText}>
              Start with {riskiest.order_number}: it {closesLabel(riskiest.days_to_close)}.{" "}
              {riskiest.top_reason}.
            </p>
          )}
          <div className={styles.actions}>
            {riskiest && (
              <Link
                to={`/orders/${riskiest.order_number}`}
                className={buttonClass}
                data-variant="onBrand"
              >
                Start with {riskiest.order_number} <ArrowRight size={16} aria-hidden="true" />
              </Link>
            )}
            <Link to="/orders" className={buttonClass} data-variant="secondary">
              See all orders
            </Link>
            <button
              type="button"
              className={buttonClass}
              data-variant="ghost"
              onClick={openCommandPalette}
              aria-keyshortcuts="Control+K Meta+K"
            >
              <Sparkles size={16} aria-hidden="true" /> Ask the Copilot
            </button>
          </div>
          <p className={styles.model}>Model {b.model_version ?? "not trained"} · synthetic data</p>
        </div>

        {riskiest && (
          <Link to={`/orders/${riskiest.order_number}`} className={styles.orbCard}>
            <span className={styles.orbLabel}>On final approach</span>
            <span className={styles.orb} data-tier={riskiest.tier}>
              <span>{percent(riskiest.probability)}%</span>
            </span>
            <span className={styles.orbTitle}>
              {riskiest.order_number} · {closesLabel(riskiest.days_to_close)}
            </span>
            <span className={styles.orbSub}>
              {riskiest.property_address} · likely cause:{" "}
              {CAUSE_LABEL[riskiest.cause].toLowerCase()}
            </span>
          </Link>
        )}
      </div>

      <div className={styles.tiles}>
        <Tile
          index={0}
          tone="high"
          icon={<TriangleAlert size={18} />}
          urgent={b.high_closing_within_5_days > 0}
          label="High risk, closing within 5 days"
          value={
            <span data-tone={b.high_closing_within_5_days > 0 ? "high" : undefined}>
              {b.high_closing_within_5_days}
            </span>
          }
          sub="act on these first"
        >
          <Meter
            label={`${b.high_closing_within_5_days} of ${b.high} high-risk orders close within 5 days`}
            parts={[
              { size: b.high_closing_within_5_days, tone: "high" },
              { size: Math.max(b.high - b.high_closing_within_5_days, 0), tone: "rest" },
            ]}
          />
        </Tile>

        <Tile
          index={1}
          tone="accent"
          icon={<BadgeDollarSign size={18} />}
          label="Loan volume flagged high"
          value={money(b.high_loan_volume)}
          sub={`across ${b.high} high-risk order${b.high === 1 ? "" : "s"}`}
        >
          <Meter
            label={`${b.high} flagged orders`}
            parts={Array.from({ length: Math.min(b.high, 16) }, () => ({ size: 1, tone: "high" }))}
          />
        </Tile>

        <Tile
          index={2}
          tone="violet"
          icon={<FileWarning size={18} />}
          label="Most common cause"
          value={b.top_cause ? <CauseTag cause={b.top_cause} /> : "None"}
          sub={
            b.top_cause
              ? `${b.top_cause_high_count} of ${b.high} high-risk orders`
              : "No high-risk orders today"
          }
        >
          <Meter
            label={`${b.top_cause_high_count} of ${b.high} high-risk orders share the top cause`}
            parts={[
              { size: b.top_cause_high_count, tone: "violet" },
              { size: Math.max(high - b.top_cause_high_count, 0), tone: "rest" },
            ]}
          />
        </Tile>

        <Tile
          index={3}
          tone="low"
          icon={<Layers size={18} />}
          label="Open orders"
          value={<span data-tone="accent">{b.open_orders}</span>}
          sub={
            <span className={styles.mixHead}>
              <span>Click a colour to highlight it on the skyline</span>
              {tier ? (
                <span className={styles.mixLinks}>
                  <Link to={`/orders?tier=${tier}`} className={styles.clear}>
                    List them
                  </Link>
                  <button
                    type="button"
                    className={styles.clear}
                    onClick={() => {
                      onTierChange(undefined);
                    }}
                  >
                    Show all
                  </button>
                </span>
              ) : (
                <Link to="/orders" className={styles.clear}>
                  All orders →
                </Link>
              )}
            </span>
          }
        >
          <div
            className={styles.mixBar}
            role="group"
            aria-label="Highlight a risk level on the skyline"
          >
            {TIERS.map(({ tier: t, label, key }, i) =>
              b[key] > 0 ? (
                <button
                  key={t}
                  type="button"
                  className={styles.mixSegment}
                  data-tier={t}
                  aria-pressed={tier === t}
                  aria-label={`${label} ${b[key]}: highlight ${label.toLowerCase()} risk on the skyline`}
                  title={`Highlight ${label.toLowerCase()} risk on the skyline`}
                  style={{
                    flexGrow: b[key] / total,
                    animationDelay: `${0.45 + i * 0.08}s`,
                  }}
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
              <span key={t} className={styles.legendItem} data-tier={t}>
                <i /> {label} {b[key]}
              </span>
            ))}
          </div>
        </Tile>
      </div>
      <p className="visually-hidden">Scores as of {shortDate(b.as_of)}.</p>
    </section>
  );
}
