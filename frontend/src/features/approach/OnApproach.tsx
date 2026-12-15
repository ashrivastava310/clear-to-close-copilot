import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import type { QueueItem } from "@/shared/api/riskTypes";
import { closesLabel, daysLabel } from "@/shared/lib/format";
import { percent, type RiskTier } from "@/shared/lib/risk";

import { ApproachRadar } from "./ApproachRadar";
import styles from "./OnApproach.module.css";
import { HORIZON_DAYS } from "./radarPosition";
import { buildTowers, ISO, labelledTowers, LANE_START, points, project } from "./skyline";

type View = "3d" | "2d";
const VIEW_KEY = "ctc-approach-view";

function savedView(): View {
  try {
    return localStorage.getItem(VIEW_KEY) === "2d" ? "2d" : "3d";
  } catch {
    return "3d";
  }
}

const TIER_FILL: Record<RiskTier, string> = { HIGH: "#ff5a6e", MEDIUM: "#ffb547", LOW: "#1fd1a5" };
const TICKS = [
  { days: 14, label: "14 days" },
  { days: 7, label: "1 week" },
  { days: 3, label: "3 days" },
  { days: 0, label: "closing day" },
];

function Skyline({ items, focusTier }: { items: QueueItem[]; focusTier: RiskTier | undefined }) {
  const navigate = useNavigate();
  const towers = useMemo(() => buildTowers(items), [items]);
  const labels = useMemo(() => labelledTowers(towers), [towers]);
  const lanes = (Object.keys(LANE_START) as RiskTier[]).map((tier) => {
    const y = LANE_START[tier];
    return {
      tier,
      pts: points([
        [0, y, 0],
        [HORIZON_DAYS + 1, y, 0],
        [HORIZON_DAYS + 1, y + 1, 0],
        [0, y + 1, 0],
      ]),
    };
  });
  const runway = points([
    [HORIZON_DAYS + 0.2, -0.2, 0],
    [HORIZON_DAYS + 1.2, -0.2, 0],
    [HORIZON_DAYS + 1.2, 3.4, 0],
    [HORIZON_DAYS + 0.2, 3.4, 0],
  ]);
  const high = items.filter((i) => i.tier === "HIGH").length;
  // Callouts: right of the tower top, else left, else stepped upwards, so no two overlap.
  const placed = useMemo(() => {
    const boxes: { bx: number; by: number }[] = [];
    const clear = (bx: number, by: number) =>
      boxes.every(
        (b) =>
          bx + 142 + 6 <= b.bx ||
          bx >= b.bx + 142 + 6 ||
          by + 42 + 6 <= b.by ||
          by >= b.by + 42 + 6,
      );
    return labels.map((t) => {
      const [x, y] = project(t.x + ISO.width / 2, t.y + ISO.width / 2, t.height);
      let spot = { bx: x + 10, by: y - 84 };
      for (let lift = 0; lift < 6; lift += 1) {
        const right = { bx: x + 10, by: y - 84 - lift * 50 };
        const left = { bx: x - 152, by: y - 84 - lift * 50 };
        if (clear(right.bx, right.by)) {
          spot = right;
          break;
        }
        if (clear(left.bx, left.by)) {
          spot = left;
          break;
        }
      }
      boxes.push(spot);
      return { t, x, y, ...spot };
    });
  }, [labels]);
  // Fit the picture to the tallest tower (plus room for its callout) instead of the worst case.
  const top = Math.min(-40, ...towers.map((t) => project(t.x, t.y, t.height)[1])) - 100;
  const viewBox = `-200 ${top.toFixed(0)} 1080 ${(580 - top).toFixed(0)}`;

  return (
    <svg
      viewBox={viewBox}
      className={styles.skyline}
      role="img"
      aria-label={`3D skyline of ${items.length} open orders: tower height is risk, distance to the runway is days to closing. ${high} are high risk.`}
    >
      {lanes.map((l) => (
        <polygon
          key={l.tier}
          points={l.pts}
          fill={TIER_FILL[l.tier]}
          fillOpacity={0.13}
          stroke="rgba(143,176,255,.22)"
        />
      ))}
      <polygon
        points={runway}
        fill="#8fb0ff"
        fillOpacity={0.16}
        stroke="#8fb0ff"
        strokeDasharray="6 6"
      />
      <polygon
        points={runway}
        fill="none"
        stroke="#bcd0ff"
        strokeWidth={2}
        className={styles.runway}
      />
      {TICKS.map((t) => {
        const [x, y] = project(HORIZON_DAYS - t.days, 3.6, 0);
        return (
          <text key={t.days} x={x - 30} y={y + 26} className={styles.tick}>
            {t.label}
          </text>
        );
      })}
      {(["HIGH", "MEDIUM", "LOW"] as RiskTier[]).map((tier) => {
        const [x, y] = project(HORIZON_DAYS + 1.5, LANE_START[tier] + 0.55, 0);
        return (
          <text key={tier} x={x + 6} y={y + 4} className={styles.laneLabel} fill={TIER_FILL[tier]}>
            {tier === "HIGH" ? "High" : tier === "MEDIUM" ? "Medium" : "Low"}
          </text>
        );
      })}
      {towers.map((t, i) => {
        const fill = TIER_FILL[t.item.tier];
        const dim = focusTier !== undefined && focusTier !== t.item.tier;
        return (
          <g
            key={t.item.order_number}
            className={styles.tower}
            data-dim={dim}
            style={{ animationDelay: `${(i * 0.02).toFixed(2)}s` }}
            onClick={() => {
              navigate(`/orders/${t.item.order_number}`);
            }}
          >
            <title>
              {`${t.item.order_number} · ${percent(t.item.probability)}% risk · ${closesLabel(t.item.days_to_close)} · ${t.item.top_reason}`}
            </title>
            <polygon points={t.right} fill={`${fill}b0`} stroke={fill} strokeWidth={0.8} />
            <polygon points={t.left} fill={`${fill}70`} stroke={fill} strokeWidth={0.8} />
            <polygon points={t.top} fill={fill} stroke="#ffffff66" strokeWidth={0.8} />
          </g>
        );
      })}
      {placed.map(({ t, x, y, bx, by }) => (
        <g key={t.item.order_number} className={styles.callout} aria-hidden="true">
          <line
            x1={x}
            y1={y}
            x2={bx < x ? bx + 142 : bx}
            y2={by + 42}
            stroke="rgba(255,255,255,.45)"
          />
          <rect x={bx} y={by} width={142} height={42} rx={10} />
          <text x={bx + 10} y={by + 18} className={styles.calloutId}>
            {t.item.order_number}
          </text>
          <text x={bx + 10} y={by + 34} className={styles.calloutSub}>
            {percent(t.item.probability)}% · {daysLabel(t.item.days_to_close)}
          </text>
        </g>
      ))}
    </svg>
  );
}

/** Open orders on approach to their closing day, as a 3D skyline or the flat chart. */
export function OnApproach({
  items,
  focusTier,
}: {
  items: QueueItem[];
  focusTier: RiskTier | undefined;
}) {
  const [view, setView] = useState<View>(savedView);
  const choose = (next: View) => {
    setView(next);
    try {
      localStorage.setItem(VIEW_KEY, next);
    } catch {
      // Storage can be unavailable; the choice still applies for this visit.
    }
  };
  const is3d = view === "3d";

  return (
    <section className={styles.panel} data-view={view} aria-labelledby="approach-title">
      <div className={styles.head}>
        <h2 id="approach-title">On approach</h2>
        <span className={styles.hint}>
          {is3d
            ? "Each tower is an order. Taller is riskier; nearer the runway closes sooner. Hover a tower for details, click to open it."
            : "Each dot is an order moving right towards its closing day. Higher means likelier to slip."}
        </span>
        <div className={styles.toggle} role="group" aria-label="Chart view">
          <button
            type="button"
            aria-pressed={is3d}
            onClick={() => {
              choose("3d");
            }}
          >
            3D skyline
          </button>
          <button
            type="button"
            aria-pressed={!is3d}
            onClick={() => {
              choose("2d");
            }}
          >
            2D chart
          </button>
        </div>
      </div>
      {is3d ? (
        <>
          <Skyline items={items} focusTier={focusTier} />
          <div className={styles.key} aria-hidden="true">
            <span data-tier="HIGH">High ≥ 60%</span>
            <span data-tier="MEDIUM">Medium 30–59%</span>
            <span data-tier="LOW">Low &lt; 30%</span>
          </div>
        </>
      ) : (
        <ApproachRadar items={items} focusTier={focusTier} embedded />
      )}
    </section>
  );
}
