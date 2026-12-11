import { useQuery } from "@tanstack/react-query";

import { BandContent } from "@/app/layout/bandSlot";
import { Briefing } from "@/app/layout/Briefing";
import { fetchInsights, insightsKey } from "@/shared/api/insights";
import type { Insights, RateRow } from "@/shared/api/insightsTypes";
import { CAUSE_LABEL, TIER_LABEL, type RiskTier } from "@/shared/lib/risk";
import { ErrorMessage } from "@/shared/ui";

import styles from "./InsightsPage.module.css";
import { gapLabel, loanLabel, maxOf, pct, trimEmptyWeeks, weekLabel } from "./insightsMath";

const TIERS: RiskTier[] = ["HIGH", "MEDIUM", "LOW"];
const tierKey = { HIGH: "high", MEDIUM: "medium", LOW: "low" } as const;

/** Phase 6: where delays come from, which weeks are in trouble and how far to trust the model. */
export function InsightsPage() {
  const insights = useQuery({
    queryKey: insightsKey,
    queryFn: ({ signal }) => fetchInsights(signal),
  });
  const data = insights.data;

  return (
    <>
      <BandContent>
        <Briefing
          overline="Insights"
          headline={
            data
              ? `${pct(data.history.delay_rate)} of ${data.history.closed_orders.toLocaleString("en-US")} closed orders closed late. ${headlineCause(data)}`
              : "Where delays come from, and how far to trust the model."
          }
        />
      </BandContent>
      <div className={`page ${styles.page}`}>
        {insights.error && <ErrorMessage error={insights.error} />}
        {!data && !insights.error && <p className={styles.muted}>Loading insights…</p>}
        {data && (
          <>
            <Pipeline data={data} />
            <DelaySources data={data} />
            <ModelQuality data={data} />
            <Processors data={data} />
            <p className={styles.footnote}>
              All figures come from synthetic orders. History:{" "}
              {data.history.closed_orders.toLocaleString("en-US")} closed orders. Model figures are
              measured on the newest 20% of orders, held out from training.
            </p>
          </>
        )}
      </div>
    </>
  );
}

function headlineCause(data: Insights): string {
  const top = data.history.causes.at(0);
  return top ? `${CAUSE_LABEL[top.cause]} caused ${pct(top.share)} of them.` : "";
}

function Panel({
  title,
  subtitle,
  wide = false,
  children,
}: {
  title: string;
  subtitle: string;
  wide?: boolean;
  children: React.ReactNode;
}) {
  const id = `panel-${title.toLowerCase().replace(/\W+/g, "-")}`;
  return (
    <section aria-labelledby={id} className={styles.panel} data-wide={wide || undefined}>
      <h2 id={id} className={styles.title}>
        {title}
      </h2>
      <p className={styles.subtitle}>{subtitle}</p>
      {children}
    </section>
  );
}

function TierLegend() {
  return (
    <ul className={styles.legend} aria-label="Legend">
      {TIERS.map((t) => (
        <li key={t}>
          <span className={styles.swatch} data-tier={t} aria-hidden="true" /> {TIER_LABEL[t]} risk
        </li>
      ))}
    </ul>
  );
}

// ------------------------------------------------------------------ open pipeline

function Pipeline({ data }: { data: Insights }) {
  const weeks = trimEmptyWeeks(data.pipeline);
  const top = maxOf(weeks.map((w) => w.high + w.medium + w.low));
  // The API always returns six weeks.
  const worst = weeks.reduce((a, b) => (b.high > a.high ? b : a));
  return (
    <Panel
      title="Open pipeline by closing week"
      subtitle={
        worst.high > 0
          ? `Week of ${weekLabel(worst.week_start)} carries the most high-risk closings (${worst.high}). Overdue orders count in this week.`
          : "No high-risk closings in the next six weeks. Overdue orders count in this week."
      }
      wide
    >
      <TierLegend />
      <div
        className={styles.columns}
        role="list"
        style={{ gridTemplateColumns: `repeat(${weeks.length}, minmax(0, 1fr))` }}
      >
        {weeks.map((w) => {
          const total = w.high + w.medium + w.low;
          const label = `Week of ${weekLabel(w.week_start)}: ${total} closings, ${w.high} high, ${w.medium} medium, ${w.low} low risk; about ${w.expected_delays.toFixed(1)} expected to slip`;
          return (
            <div
              key={w.week_start}
              className={styles.column}
              role="listitem"
              aria-label={label}
              title={label}
            >
              <span className={styles.columnTotal}>{total}</span>
              <div className={styles.stack} style={{ height: `${(total / top) * 100}%` }}>
                {TIERS.map((t) =>
                  w[tierKey[t]] > 0 ? (
                    <span key={t} data-tier={t} style={{ flexGrow: w[tierKey[t]] }} />
                  ) : null,
                )}
              </div>
              <span className={styles.columnLabel}>{weekLabel(w.week_start)}</span>
              <span className={styles.columnSub}>
                {total > 0 ? `~${w.expected_delays.toFixed(1)} expected late` : "none due"}
              </span>
            </div>
          );
        })}
      </div>
    </Panel>
  );
}

// ------------------------------------------------------------------ where delays come from

function Bars({
  rows,
  scaleTo,
  reference,
  ariaLabel,
}: {
  rows: { label: string; share: number; detail: string }[];
  scaleTo?: number;
  reference?: { value: number; label: string };
  ariaLabel: string;
}) {
  const top = scaleTo ?? maxOf(rows.map((r) => r.share));
  return (
    <ul className={styles.bars} aria-label={ariaLabel}>
      {rows.map((r) => (
        <li key={r.label} className={styles.barRow} title={`${r.label}: ${r.detail}`}>
          <span className={styles.barLabel}>{r.label}</span>
          <span className={styles.barTrack}>
            <span className={styles.bar} style={{ width: `${(r.share / top) * 100}%` }} />
            {reference && (
              <span
                className={styles.reference}
                style={{ left: `${(reference.value / top) * 100}%` }}
                aria-hidden="true"
              />
            )}
          </span>
          <span className={styles.barValue}>{pct(r.share)}</span>
        </li>
      ))}
      {reference && (
        <li className={styles.referenceNote}>
          <span className={styles.referenceMark} aria-hidden="true" /> {reference.label}
        </li>
      )}
    </ul>
  );
}

const rateRows = (rows: RateRow[], name: (label: string) => string = (l) => l) =>
  rows.map((r) => ({
    label: name(r.label),
    share: r.delay_rate,
    detail: `${r.delayed} of ${r.orders} closed late (${pct(r.delay_rate)})`,
  }));

function DelaySources({ data }: { data: Insights }) {
  const h = data.history;
  const overall = { value: h.delay_rate, label: `All orders: ${pct(h.delay_rate)} late` };
  const top = maxOf([...h.by_loan_type, ...h.by_county].map((r) => r.delay_rate));
  return (
    <>
      <Panel
        title="What caused late closings"
        subtitle={`Share of the ${h.delayed_orders.toLocaleString("en-US")} late closings, by the last item to clear.`}
      >
        <Bars
          ariaLabel="Causes of late closings"
          rows={h.causes.map((c) => ({
            label: CAUSE_LABEL[c.cause],
            share: c.share,
            detail: `${c.orders} late closings (${pct(c.share)})`,
          }))}
        />
      </Panel>
      <Panel
        title="Late rate by loan type"
        subtitle="Government loans carry more lender conditions."
      >
        <Bars
          ariaLabel="Late rate by loan type"
          rows={rateRows(h.by_loan_type, loanLabel)}
          scaleTo={top}
          reference={overall}
        />
      </Panel>
      <Panel
        wide
        title="Counties with the highest late rate"
        subtitle={`Top ${h.by_county.length} counties with at least 25 closed orders.`}
      >
        <Bars
          ariaLabel="Late rate by county"
          rows={rateRows(h.by_county)}
          scaleTo={top}
          reference={overall}
        />
      </Panel>
    </>
  );
}

// ------------------------------------------------------------------ model quality

function ModelQuality({ data }: { data: Insights }) {
  const m = data.model;
  if (!m) {
    return (
      <Panel title="How good the model is" subtitle="No trained model yet." wide>
        <p className={styles.muted}>Train the model to see its test results.</p>
      </Panel>
    );
  }
  const lift = m.precision_top_20pct / Math.max(m.base_delay_rate, 0.01);
  return (
    <>
      <Panel
        title="How good the model is"
        subtitle={`Model ${m.version}, tested on ${m.test_orders.toLocaleString("en-US")} orders it never saw.`}
        wide
      >
        <div className={styles.kpis}>
          <Kpi
            value={pct(m.precision_top_20pct)}
            label="of the riskiest 20% really slipped"
            note={`${lift.toFixed(1)}× the ${pct(m.base_delay_rate)} average`}
          />
          <Kpi
            value={m.auc.toFixed(2)}
            label="ranking score (AUC)"
            note="1.00 is perfect, 0.50 is a coin toss"
          />
          {m.cause_accuracy !== null && (
            <Kpi
              value={pct(m.cause_accuracy)}
              label="delay cause named correctly"
              note={
                m.cause_baseline !== null
                  ? `vs ${pct(m.cause_baseline)} always guessing the commonest`
                  : ""
              }
            />
          )}
          <Kpi
            value={m.brier.toFixed(2)}
            label="Brier score"
            note="average squared error; lower is better"
          />
        </div>
      </Panel>
      <Panel
        title="Said versus happened"
        subtitle="Held-out orders grouped by the risk the model gave them."
      >
        {m.calibration.length === 0 ? (
          <p className={styles.muted}>Retrain the model once to see this chart.</p>
        ) : (
          <>
            <ul className={styles.legend} aria-label="Legend">
              <li>
                <span className={styles.swatch} data-series="said" aria-hidden="true" /> Model said
              </li>
              <li>
                <span className={styles.swatch} data-series="happened" aria-hidden="true" /> Really
                slipped
              </li>
            </ul>
            <ul
              className={styles.pairs}
              aria-label="Model said versus really slipped, by risk band"
            >
              {m.calibration.map((b) => {
                const band = `${pct(b.low)}–${pct(b.high)}`;
                const detail = `${band} band, ${b.orders} orders: model said ${pct(b.predicted)}, ${pct(b.actual)} slipped (${gapLabel(b.predicted, b.actual)})`;
                return (
                  <li key={b.low} className={styles.pair} title={detail} aria-label={detail}>
                    <span className={styles.barLabel}>{band}</span>
                    <span className={styles.pairBars}>
                      <span
                        className={styles.pairBar}
                        data-series="said"
                        style={{ width: `${b.predicted * 100}%` }}
                      />
                      <span
                        className={styles.pairBar}
                        data-series="happened"
                        style={{ width: `${b.actual * 100}%` }}
                      />
                    </span>
                    <span className={styles.barValue}>{gapLabel(b.predicted, b.actual)}</span>
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </Panel>
      <Panel
        title="What the model leans on"
        subtitle="Share of the model's decisions each signal drives, across all orders."
      >
        {m.drivers.length === 0 ? (
          <p className={styles.muted}>Retrain the model once to see this chart.</p>
        ) : (
          <Bars
            ariaLabel="Model drivers"
            rows={m.drivers.map((d) => ({
              label: d.label,
              share: d.share,
              detail: `${pct(d.share)} of split gain`,
            }))}
          />
        )}
      </Panel>
    </>
  );
}

function Kpi({ value, label, note }: { value: string; label: string; note: string }) {
  return (
    <div className={styles.kpi}>
      <span className={styles.kpiValue}>{value}</span>
      <span className={styles.kpiLabel}>{label}</span>
      {note && <span className={styles.kpiNote}>{note}</span>}
    </div>
  );
}

// ------------------------------------------------------------------ processors

function Processors({ data }: { data: Insights }) {
  const top = maxOf(data.processors.map((p) => p.open_orders));
  return (
    <Panel
      title="Processor workload"
      subtitle="Open orders per processor, most high-risk first."
      wide
    >
      <TierLegend />
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Processor</th>
            <th scope="col" className={styles.num}>
              Open
            </th>
            <th scope="col">Risk mix</th>
            <th scope="col" className={styles.num}>
              High
            </th>
            <th scope="col" className={styles.num}>
              Avg risk
            </th>
            <th scope="col" className={styles.num}>
              Past late rate
            </th>
          </tr>
        </thead>
        <tbody>
          {data.processors.map((p) => (
            <tr key={p.processor}>
              <th scope="row">{p.processor}</th>
              <td className={styles.num}>{p.open_orders}</td>
              <td>
                <span
                  className={styles.mix}
                  style={{ width: `${(p.open_orders / top) * 100}%` }}
                  title={`${p.high} high, ${p.medium} medium, ${p.low} low`}
                  aria-label={`${p.high} high, ${p.medium} medium, ${p.low} low`}
                >
                  {TIERS.map((t) =>
                    p[tierKey[t]] > 0 ? (
                      <span key={t} data-tier={t} style={{ flexGrow: p[tierKey[t]] }} />
                    ) : null,
                  )}
                </span>
              </td>
              <td className={styles.num}>{p.high}</td>
              <td className={styles.num}>{pct(p.average_risk)}</td>
              <td className={styles.num}>
                {p.historical_delay_rate === null ? "—" : pct(p.historical_delay_rate)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </Panel>
  );
}
