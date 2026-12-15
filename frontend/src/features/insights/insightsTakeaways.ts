/** Plain-English findings for each Insights tab, worked out from the live figures. */
import type { Insights } from "@/shared/api/insightsTypes";
import { CAUSE_LABEL } from "@/shared/lib/risk";

import { gapLabel, loanLabel, pct, pointsLabel, trimEmptyWeeks, weekLabel } from "./insightsMath";

export type Tone = "blue" | "red" | "amber" | "green";
export interface Takeaway {
  big: string;
  text: string;
  tone: Tone;
}
export type InsightsTab = "pipeline" | "causes" | "regions" | "model" | "team";

const plural = (n: number, one: string, many = `${one}s`) => (n === 1 ? one : many);
const total = (r: { high: number; medium: number; low: number }) => r.high + r.medium + r.low;

/** Open orders and their tiers, counted from the processor workload (it covers every open order). */
export function openCounts(data: Insights) {
  const sum = (k: "high" | "medium" | "low") => data.processors.reduce((a, p) => a + p[k], 0);
  const high = sum("high");
  const medium = sum("medium");
  const low = sum("low");
  return { open: high + medium + low, high, medium, low };
}

function pipeline(data: Insights): Takeaway[] {
  const weeks = trimEmptyWeeks(data.pipeline);
  if (weeks.every((w) => total(w) === 0)) {
    return [{ big: "0", text: "orders are due to close in the next few weeks", tone: "green" }];
  }
  const worst = weeks.reduce((a, b) => (b.high > a.high ? b : a));
  const busiest = weeks.reduce((a, b) => (total(b) > total(a) ? b : a));
  const expected = data.pipeline.reduce((a, w) => a + w.expected_delays, 0);
  const due = data.pipeline.reduce((a, w) => a + total(w), 0);
  const out: Takeaway[] = [];
  if (worst.high > 0) {
    out.push({
      big: String(total(worst)),
      text: `orders close the week of ${weekLabel(worst.week_start)}, ${worst.high} of them high risk`,
      tone: "red",
    });
  }
  out.push({
    big: `~${Math.round(expected)}`,
    text: `of the ${due} orders due are expected to close late`,
    tone: "amber",
  });
  if (busiest !== worst || worst.high === 0) {
    out.push({
      big: String(total(busiest)),
      text: `close the week of ${weekLabel(busiest.week_start)}, the busiest week`,
      tone: "blue",
    });
  } else {
    const first = weeks.at(0);
    if (first && first !== worst) {
      out.push({
        big: String(total(first)),
        text: `close the week of ${weekLabel(first.week_start)}, overdue orders included`,
        tone: "blue",
      });
    }
  }
  return out;
}

function causes(data: Insights): Takeaway[] {
  const h = data.history;
  const out: Takeaway[] = [];
  const top = h.causes.at(0);
  if (top) {
    out.push({
      big: pct(top.share),
      text: `of late closings were held up by ${CAUSE_LABEL[top.cause].toLowerCase()}`,
      tone: "blue",
    });
  }
  const loans = [...h.by_loan_type].sort((a, b) => b.delay_rate - a.delay_rate);
  const worst = loans.at(0);
  const best = loans.at(-1);
  if (worst) {
    out.push({
      big: pct(worst.delay_rate),
      text: `late rate on ${loanLabel(worst.label)} loans, the highest loan type`,
      tone: "red",
    });
  }
  if (best && best !== worst) {
    const side = best.delay_rate < h.delay_rate ? "below" : "above";
    out.push({
      big: pct(best.delay_rate),
      text: `late rate on ${loanLabel(best.label)} loans, ${side} the ${pct(h.delay_rate)} average`,
      tone: "green",
    });
  }
  return out;
}

function regions(data: Insights): Takeaway[] {
  const h = data.history;
  const rows = h.by_county;
  const top = rows.at(0);
  if (!top) return [{ big: "—", text: "No county has enough closed orders yet", tone: "blue" }];
  const hottest = rows.filter(
    (r) => Math.round(r.delay_rate * 100) === Math.round(top.delay_rate * 100),
  );
  const names = hottest.map((r) => r.label);
  const list =
    names.length > 2
      ? `${names.slice(0, -1).join("; ")} and ${names.at(-1) ?? ""}`
      : names.join(" and ");
  const above = rows.filter((r) => r.delay_rate > h.delay_rate).length;
  return [
    {
      big: pct(top.delay_rate),
      text: `late in ${list}, the ${plural(names.length, "hottest county", "hottest counties")}`,
      tone: "red",
    },
    {
      big: pointsLabel(top.delay_rate, h.delay_rate),
      text: `against the ${pct(h.delay_rate)} average in the hottest ${plural(names.length, "county", "counties")}`,
      tone: "amber",
    },
    {
      big: above === rows.length ? `All ${rows.length}` : `${above} of ${rows.length}`,
      text: `of the top counties run above the ${pct(h.delay_rate)} average`,
      tone: "blue",
    },
  ];
}

function model(data: Insights): Takeaway[] {
  const m = data.model;
  if (!m) return [{ big: "—", text: "Train the model to see how well it works", tone: "blue" }];
  const lift = m.precision_top_20pct / Math.max(m.base_delay_rate, 0.01);
  const out: Takeaway[] = [
    {
      big: `${lift.toFixed(1)}×`,
      text: "better than average at finding orders that slip",
      tone: "blue",
    },
  ];
  if (m.cause_accuracy !== null) {
    out.push({
      big: pct(m.cause_accuracy),
      text:
        m.cause_baseline !== null
          ? `of delay causes named correctly, vs ${pct(m.cause_baseline)} by guessing`
          : "of delay causes named correctly",
      tone: "green",
    });
  }
  const worst = [...m.calibration]
    .sort((a, b) => Math.abs(b.actual - b.predicted) - Math.abs(a.actual - a.predicted))
    .at(0);
  if (worst && Math.abs(worst.actual - worst.predicted) >= 0.05) {
    const over = worst.actual < worst.predicted;
    out.push({
      big: gapLabel(worst.predicted, worst.actual),
      text: `in the ${pct(worst.low)}–${pct(worst.high)} band: the model ${over ? "overstates" : "understates"} risk there`,
      tone: "red",
    });
  } else {
    out.push({
      big: m.auc.toFixed(2),
      text: "ranking score (AUC); 1.00 is perfect",
      tone: "amber",
    });
  }
  return out;
}

function team(data: Insights): Takeaway[] {
  const ps = data.processors;
  if (ps.length === 0) return [{ big: "0", text: "processors have open orders", tone: "green" }];
  const { high } = openCounts(data);
  const holders = ps.filter((p) => p.high > 0);
  const byRisk = [...ps].sort((a, b) => b.average_risk - a.average_risk).at(0);
  const busiest = [...ps].sort((a, b) => total(b) - total(a)).at(0);
  const out: Takeaway[] = [];
  out.push(
    high > 0
      ? {
          big: String(holders.length),
          text: `${plural(holders.length, "processor holds", "processors hold")} all ${high} high-risk ${plural(high, "order")}`,
          tone: "red",
        }
      : { big: "0", text: "high-risk orders open right now", tone: "green" },
  );
  if (byRisk) {
    out.push({
      big: pct(byRisk.average_risk),
      text: `average risk for ${byRisk.processor}, the highest`,
      tone: "amber",
    });
  }
  if (busiest) {
    out.push({
      big: String(total(busiest)),
      text: `open orders for ${busiest.processor}, the most, at ${pct(busiest.average_risk)} average risk`,
      tone: "green",
    });
  }
  return out;
}

export const takeaways: Record<InsightsTab, (data: Insights) => Takeaway[]> = {
  pipeline,
  causes,
  regions,
  model,
  team,
};
