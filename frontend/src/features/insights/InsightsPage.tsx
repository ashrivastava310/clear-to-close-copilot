import { useQuery } from "@tanstack/react-query";
import { useRef, useState, type KeyboardEvent } from "react";
import { useSearchParams } from "react-router-dom";

import { BandContent } from "@/app/layout/bandSlot";
import { fetchInsights, insightsKey } from "@/shared/api/insights";
import type { Insights } from "@/shared/api/insightsTypes";
import { ErrorMessage } from "@/shared/ui";

import { BarChart3D, type Bar3DItem } from "./BarChart3D";
import { shortPlace } from "./bars3d";
import { InsightsHero } from "./InsightsHero";
import styles from "./InsightsPage.module.css";
import { gapLabel, loanLabel, pct, pointsLabel, trimEmptyWeeks, weekLabel } from "./insightsMath";
import { takeaways, type InsightsTab } from "./insightsTakeaways";
import { CauseRings, ScoreRing } from "./Rings";

const TABS: { id: InsightsTab; label: string; title: string }[] = [
  { id: "pipeline", label: "Pipeline", title: "What closes in the next few weeks" },
  { id: "causes", label: "Causes", title: "Why closings slip" },
  { id: "regions", label: "Regions", title: "Where closings slip" },
  { id: "model", label: "Model", title: "Can you trust the model?" },
  { id: "team", label: "Team", title: "Who is carrying the risk" },
];
const isTab = (v: string | null): v is InsightsTab => TABS.some((t) => t.id === v);

type SetActive = (description: string | null) => void;

/** Phase 6, Liquid Depth option E: a headline in the band and a dark 3D workbench with tabs. */
export function InsightsPage() {
  const insights = useQuery({
    queryKey: insightsKey,
    queryFn: ({ signal }) => fetchInsights(signal),
  });
  const data = insights.data;
  const [params, setParams] = useSearchParams();
  const raw = params.get("tab");
  const tab: InsightsTab = isTab(raw) ? raw : "pipeline";
  const [active, setActive] = useState<string | null>(null);
  const tabRefs = useRef<Partial<Record<InsightsTab, HTMLButtonElement | null>>>({});

  const pick = (id: InsightsTab, focus = false) => {
    setActive(null);
    setParams(
      (p) => {
        const next = new URLSearchParams(p);
        if (id === "pipeline") next.delete("tab");
        else next.set("tab", id);
        return next;
      },
      { replace: true },
    );
    if (focus) tabRefs.current[id]?.focus();
  };
  const onTabKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const i = TABS.findIndex((t) => t.id === tab);
    const to =
      e.key === "ArrowRight"
        ? (i + 1) % TABS.length
        : e.key === "ArrowLeft"
          ? (i - 1 + TABS.length) % TABS.length
          : e.key === "Home"
            ? 0
            : e.key === "End"
              ? TABS.length - 1
              : -1;
    const next = TABS.at(to);
    if (to < 0 || !next) return;
    e.preventDefault();
    pick(next.id, true);
  };
  const current = TABS.find((t) => t.id === tab) ?? TABS.at(0);

  return (
    <>
      <BandContent>
        <InsightsHero data={data} />
      </BandContent>
      <div className={`page ${styles.page}`}>
        {insights.error && <ErrorMessage error={insights.error} />}
        {!data && !insights.error && <p className={styles.muted}>Loading insights…</p>}
        {data && current && (
          <>
            <section className={styles.stage} aria-labelledby="workbench-title">
              <div className={styles.top}>
                <div className={styles.titles}>
                  <p className={styles.overline}>Workbench</p>
                  <h2 id="workbench-title" className={styles.title}>
                    {current.title}
                  </h2>
                </div>
                <div
                  className={styles.tabs}
                  role="tablist"
                  aria-label="Insights views"
                  onKeyDown={onTabKey}
                >
                  {TABS.map((t) => (
                    <button
                      key={t.id}
                      ref={(el) => {
                        tabRefs.current[t.id] = el;
                      }}
                      type="button"
                      role="tab"
                      id={`tab-${t.id}`}
                      aria-selected={t.id === tab}
                      aria-controls="insights-panel"
                      tabIndex={t.id === tab ? 0 : -1}
                      className={styles.tab}
                      onClick={() => {
                        pick(t.id);
                      }}
                    >
                      {t.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className={styles.bench}>
                <div
                  key={tab}
                  className={styles.pane}
                  role="tabpanel"
                  id="insights-panel"
                  aria-labelledby={`tab-${tab}`}
                >
                  <div className={styles.paneHead}>
                    <span className={styles.subtitle}>{subtitle(tab, data)}</span>
                    {tab !== "model" && (
                      <span className={styles.readout} aria-live="polite">
                        {active ?? "Hover or tab to a bar for details"}
                      </span>
                    )}
                  </div>
                  {tab === "pipeline" && <PipelineView data={data} onActive={setActive} />}
                  {tab === "causes" && <CausesView data={data} onActive={setActive} />}
                  {tab === "regions" && <RegionsView data={data} onActive={setActive} />}
                  {tab === "model" && <ModelView data={data} />}
                  {tab === "team" && <TeamView data={data} onActive={setActive} />}
                </div>

                <aside className={styles.notes} aria-label="Key takeaways">
                  <p className={styles.overline}>Key takeaways</p>
                  {takeaways[tab](data).map((n, i) => (
                    <div
                      key={`${tab}-${n.text}`}
                      className={styles.note}
                      data-tone={n.tone}
                      style={{ animationDelay: `${i * 0.08}s` }}
                    >
                      <strong className={styles.noteBig}>{n.big}</strong>
                      <span className={styles.noteText}>{n.text}</span>
                    </div>
                  ))}
                </aside>
              </div>
            </section>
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

function subtitle(tab: InsightsTab, data: Insights): string {
  const h = data.history;
  switch (tab) {
    case "pipeline":
      return "Open orders by closing week. Overdue orders count in this week.";
    case "causes":
      return `Share of the ${h.delayed_orders.toLocaleString("en-US")} late closings, by the last item to clear.`;
    case "regions":
      return `Top ${h.by_county.length} counties with at least 25 closed orders.`;
    case "model":
      return data.model
        ? `Model ${data.model.version}, tested on ${data.model.test_orders.toLocaleString("en-US")} orders it never saw.`
        : "No trained model yet.";
    case "team":
      return `${data.processors.length} processors, most high-risk first.`;
  }
}

function Legend({ items }: { items: { label: string; color: string; dashed?: boolean }[] }) {
  return (
    <ul className={styles.legend} aria-label="Legend">
      {items.map((i) => (
        <li key={i.label}>
          <span
            aria-hidden="true"
            className={i.dashed ? styles.dash : styles.swatch}
            style={
              i.dashed
                ? { borderColor: i.color }
                : { background: i.color, boxShadow: `0 0 8px ${i.color}` }
            }
          />
          {i.label}
        </li>
      ))}
    </ul>
  );
}

// ------------------------------------------------------------------ tabs

function PipelineView({ data, onActive }: { data: Insights; onActive: SetActive }) {
  const items: Bar3DItem[] = trimEmptyWeeks(data.pipeline).map((w) => {
    const total = w.high + w.medium + w.low;
    const late = Math.min(w.expected_delays, total);
    return {
      key: w.week_start,
      label: `Week of ${weekLabel(w.week_start)}`,
      shortLabel: weekLabel(w.week_start),
      value: String(total),
      segments: [
        { value: total - late, tone: "blue" },
        { value: late, tone: "red" },
      ],
      description: `Week of ${weekLabel(w.week_start)}: ${total} closing (${w.high} high, ${w.medium} medium, ${w.low} low risk); about ${w.expected_delays.toFixed(1)} expected late`,
    };
  });
  return (
    <>
      <BarChart3D items={items} ariaLabel="Open orders by closing week" onActive={onActive} />
      <Legend
        items={[
          { label: "Closing on time", color: "#3a4cd8" },
          { label: "Expected late (red top)", color: "#d22f4c" },
        ]}
      />
    </>
  );
}

function CausesView({ data, onActive }: { data: Insights; onActive: SetActive }) {
  const h = data.history;
  const items: Bar3DItem[] = h.by_loan_type.map((r) => ({
    key: r.label,
    label: loanLabel(r.label),
    value: pct(r.delay_rate),
    segments: [{ value: r.delay_rate, tone: r.delay_rate > h.delay_rate ? "red" : "blue" }],
    description: `${loanLabel(r.label)} loans: ${r.delayed} of ${r.orders} closed late (${pct(r.delay_rate)})`,
  }));
  return (
    <div className={styles.split}>
      <CauseRings causes={h.causes} onActive={onActive} />
      <div className={styles.splitChart}>
        <h3 className={styles.h3}>
          Late rate by loan type <span>· government loans carry more lender conditions</span>
        </h3>
        <BarChart3D
          items={items}
          reference={{ value: h.delay_rate, label: `${pct(h.delay_rate)} average` }}
          ariaLabel="Late rate by loan type"
          onActive={onActive}
        />
        <Legend
          items={[
            { label: "Above average", color: "#d22f4c" },
            { label: "Below average", color: "#3a4cd8" },
            { label: `${pct(h.delay_rate)} average, all orders`, color: "#bcd0ff", dashed: true },
          ]}
        />
      </div>
    </div>
  );
}

function RegionsView({ data, onActive }: { data: Insights; onActive: SetActive }) {
  const h = data.history;
  if (h.by_county.length === 0)
    return <p className={styles.muted}>No county has 25 closed orders yet.</p>;
  const items: Bar3DItem[] = h.by_county.map((r) => ({
    key: r.label,
    label: shortPlace(r.label),
    value: pct(r.delay_rate),
    segments: [{ value: r.delay_rate, tone: r.delay_rate - h.delay_rate >= 0.03 ? "red" : "soft" }],
    description: `${r.label}: ${r.delayed} of ${r.orders} closed late (${pct(r.delay_rate)}), ${pointsLabel(r.delay_rate, h.delay_rate)} against the ${pct(h.delay_rate)} average`,
  }));
  return (
    <>
      <BarChart3D
        items={items}
        reference={{ value: h.delay_rate, label: `${pct(h.delay_rate)} average` }}
        ariaLabel="Late rate by county"
        onActive={onActive}
        dense={items.length > 9}
      />
      <Legend
        items={[
          { label: "3+ points above average", color: "#d22f4c" },
          { label: "Near average", color: "#5b6bd8" },
          { label: `${pct(h.delay_rate)} average, all orders`, color: "#bcd0ff", dashed: true },
        ]}
      />
    </>
  );
}

function ModelView({ data }: { data: Insights }) {
  const m = data.model;
  if (!m) return <p className={styles.muted}>Train the model to see its test results.</p>;
  const lift = m.precision_top_20pct / Math.max(m.base_delay_rate, 0.01);
  const gapScale = Math.max(0.15, ...m.calibration.map((b) => Math.abs(b.actual - b.predicted)));
  const topDriver = Math.max(0.01, ...m.drivers.map((d) => d.share));
  return (
    <>
      <div className={styles.rings}>
        <ScoreRing
          value={pct(m.precision_top_20pct)}
          label="of the riskiest 20% really slipped"
          note={`${lift.toFixed(1)}× the ${pct(m.base_delay_rate)} average`}
          fill={m.precision_top_20pct}
          color="#ff5a6e"
        />
        <ScoreRing
          value={m.auc.toFixed(2)}
          label="ranking score (AUC)"
          note="1.00 is perfect, 0.50 a coin toss"
          fill={m.auc}
          color="#8fa0ff"
          delay={0.12}
        />
        {m.cause_accuracy !== null && (
          <ScoreRing
            value={pct(m.cause_accuracy)}
            label="delay cause named correctly"
            {...(m.cause_baseline !== null
              ? { note: `vs ${pct(m.cause_baseline)} by guessing` }
              : {})}
            fill={m.cause_accuracy}
            color="#4ee3bd"
            delay={0.24}
          />
        )}
        <ScoreRing
          value={m.brier.toFixed(2)}
          label="Brier score"
          note="average squared error; lower is better"
          fill={1 - m.brier}
          color="#ffb547"
          delay={0.36}
        />
      </div>
      <div className={styles.modelGrid}>
        <div>
          <h3 className={styles.h3}>
            Said versus happened <span>· gap in points</span>
          </h3>
          {m.calibration.length === 0 ? (
            <p className={styles.muted}>Retrain the model once to see this chart.</p>
          ) : (
            <ul className={styles.gaps} aria-label="Model said versus really slipped, by risk band">
              {m.calibration.map((b) => {
                const gap = b.actual - b.predicted;
                const band = `${pct(b.low)}–${pct(b.high)}`;
                const detail = `${band} band, ${b.orders} orders: model said ${pct(b.predicted)}, ${pct(b.actual)} slipped (${gapLabel(b.predicted, b.actual)})`;
                const w = (Math.abs(gap) / gapScale) * 50;
                return (
                  <li key={b.low} className={styles.gap} title={detail} aria-label={detail}>
                    <span className={styles.gapBand}>{band}</span>
                    <span className={styles.gapTrack}>
                      <i
                        data-big={Math.abs(gap) >= 0.1 || undefined}
                        style={{
                          left: gap >= 0 ? "50%" : `${50 - w}%`,
                          width: `${Math.max(w, 1)}%`,
                        }}
                      />
                    </span>
                    <b className={styles.gapValue} data-big={Math.abs(gap) >= 0.1 || undefined}>
                      {gapLabel(b.predicted, b.actual)}
                    </b>
                  </li>
                );
              })}
            </ul>
          )}
          <p className={styles.hint}>Right of the line: more slipped than the model said.</p>
        </div>
        <div>
          <h3 className={styles.h3}>
            What the model leans on <span>· share of its decisions</span>
          </h3>
          {m.drivers.length === 0 ? (
            <p className={styles.muted}>Retrain the model once to see this chart.</p>
          ) : (
            <ul className={styles.drivers} aria-label="Model drivers">
              {m.drivers.map((d) => (
                <li key={d.feature} title={`${d.label}: ${pct(d.share)} of split gain`}>
                  <span className={styles.driverRow}>
                    <span className={styles.driverName}>{d.label}</span>
                    <b>{pct(d.share)}</b>
                  </span>
                  <span className={styles.neon}>
                    <i style={{ width: `${(d.share / topDriver) * 100}%` }} />
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}

function TeamView({ data, onActive }: { data: Insights; onActive: SetActive }) {
  if (data.processors.length === 0)
    return <p className={styles.muted}>No open orders right now.</p>;
  const items: Bar3DItem[] = data.processors.map((p) => ({
    key: p.processor,
    label: p.processor.split(" ")[0] ?? p.processor,
    value: String(p.open_orders),
    segments: [
      { value: p.low, tone: "blue" },
      { value: p.medium, tone: "amber" },
      { value: p.high, tone: "red" },
    ],
    description: `${p.processor}: ${p.open_orders} open (${p.high} high, ${p.medium} medium, ${p.low} low), ${pct(p.average_risk)} average risk, ${p.historical_delay_rate === null ? "no past closings" : `${pct(p.historical_delay_rate)} late before`}`,
  }));
  return (
    <>
      <BarChart3D
        items={items}
        ariaLabel="Open orders per processor"
        onActive={onActive}
        dense={items.length > 8}
      />
      <Legend
        items={[
          { label: "Low risk", color: "#3a4cd8" },
          { label: "Medium risk", color: "#d9861c" },
          { label: "High risk (on top)", color: "#d22f4c" },
        ]}
      />
      <details className={styles.details}>
        <summary>Show as a table</summary>
        <div className={styles.tableWrap} data-scroll="x">
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Processor</th>
                <th scope="col" className={styles.num}>
                  Open
                </th>
                <th scope="col" className={styles.num}>
                  High
                </th>
                <th scope="col" className={styles.num}>
                  Medium
                </th>
                <th scope="col" className={styles.num}>
                  Low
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
                  <td className={styles.num}>{p.high}</td>
                  <td className={styles.num}>{p.medium}</td>
                  <td className={styles.num}>{p.low}</td>
                  <td className={styles.num}>{pct(p.average_risk)}</td>
                  <td className={styles.num}>
                    {p.historical_delay_rate === null ? "—" : pct(p.historical_delay_rate)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
