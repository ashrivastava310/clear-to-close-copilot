import { ArrowLeft, House } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { BandContent } from "@/app/layout/bandSlot";
import { DraftEmailButton } from "@/features/email-drafts";
import { RiskExplanationPanel } from "@/features/risk-explanation";
import { TitleReaderPanel } from "@/features/title-reader";
import type { Dossier, ResolutionKey } from "@/shared/api/riskTypes";
import { dateTime, money, shortDate, titleCase } from "@/shared/lib/format";
import { CAUSE_LABEL, percent, tierFor } from "@/shared/lib/risk";
import { Button, CauseTag, ErrorMessage, RiskBadge } from "@/shared/ui";

import { AnimatedNumber } from "./AnimatedNumber";
import styles from "./OrderDossierPage.module.css";
import { RiskLedger } from "./RiskLedger";
import { useDossier, useWhatIf } from "./useDossier";

const DAY_MS = 86_400_000;
const STALL_DAYS = 5;
const RUNWAY = 14;
const daysWord = (n: number) => (n === 1 ? "1 day" : `${n} days`);

const daysBetween = (from: string, to: string) =>
  Math.max(0, Math.round((new Date(to).getTime() - new Date(from).getTime()) / DAY_MS));

function Header({ d, shownProbability }: { d: Dossier; shownProbability: number }) {
  const s = d.summary;
  const left = Math.max(0, s.days_to_close);
  const ticks = Array.from({ length: RUNWAY + 1 }, (_, i) => i);
  const tier = tierFor(shownProbability);
  return (
    <div className={`page ${styles.header}`}>
      <Link to="/" className={styles.back}>
        <ArrowLeft size={16} aria-hidden="true" /> Back to Approach
      </Link>
      <div className={styles.heroCard}>
        <div className={styles.who}>
          <p className={styles.overline}>
            {s.order_number} · {s.loan_type} {titleCase(s.loan_purpose)} · {money(s.loan_amount)} ·
            Processor {s.processor}
          </p>
          <h1 className={styles.address}>
            <span className={styles.house}>
              <House size={26} aria-hidden="true" />
            </span>
            {s.property_address}
          </h1>
          <div
            className={styles.runway}
            aria-label={`${left} days until closing on ${shortDate(s.scheduled_close)}`}
          >
            {ticks.map((i) => {
              const remaining = RUNWAY - i;
              const isClose = remaining === 0;
              const past = remaining > left;
              return (
                <span
                  key={i}
                  className={styles.tick}
                  data-state={isClose ? "close" : past ? "past" : "ahead"}
                  style={{ height: isClose ? 22 : remaining === left ? 18 : 12 }}
                />
              );
            })}
            <span className={styles.runwayText}>
              {s.days_to_close < 0 ? (
                <>
                  <b>{daysWord(-s.days_to_close)}</b> overdue
                </>
              ) : (
                <>
                  <b>{daysWord(left)}</b> to closing
                </>
              )}{" "}
              · {shortDate(s.scheduled_close)} · {titleCase(s.current_status)}
            </span>
          </div>
        </div>
        <div className={styles.score}>
          <div className={styles.orb} data-tier={tier} aria-hidden="true">
            <span>
              <AnimatedNumber value={percent(shownProbability)} />
              <small>%</small>
            </span>
          </div>
          <div className={styles.scoreMeta}>
            <div className={styles.scoreLabel}>PREDICTED DELAY RISK</div>
            <div className="visually-hidden">{percent(shownProbability)}%</div>
            <RiskBadge tier={tier} />
            <span>
              Likely cause: <b>{CAUSE_LABEL[s.cause]}</b> ({percent(s.cause_confidence)}%)
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

/** One order: why it is at risk, what to do next, and what the risk would be if fixed. */
export function OrderDossierPage() {
  const { orderNumber = "" } = useParams();
  const dossier = useDossier(orderNumber);
  const whatIf = useWhatIf(orderNumber);
  const [resolved, setResolved] = useState<ResolutionKey[]>([]);

  const update = (next: ResolutionKey[]) => {
    setResolved(next);
    if (next.length > 0) whatIf.mutate(next);
    else whatIf.reset();
  };
  const toggle = (key: ResolutionKey) => {
    update(resolved.includes(key) ? resolved.filter((k) => k !== key) : [...resolved, key]);
  };

  if (dossier.error) {
    return (
      <div className="page" style={{ paddingTop: 48 }}>
        <ErrorMessage error={dossier.error} />
      </div>
    );
  }
  const d = dossier.data;
  if (!d) {
    return (
      <p className="page caption" style={{ paddingTop: 48 }}>
        Loading {orderNumber}…
      </p>
    );
  }

  const shown = resolved.length > 0 && whatIf.data ? whatIf.data.after : d.summary.probability;
  const openWork = d.work_items.filter((w) => w.is_open);
  const cleared = d.work_items.length - openWork.length;

  return (
    <>
      <BandContent>
        <Header d={d} shownProbability={shown} />
      </BandContent>
      <div className={`page ${styles.body}`}>
        <div className={styles.main}>
          <RiskLedger
            baseRate={d.base_rate}
            probability={d.summary.probability}
            factors={d.factors}
            resolved={resolved}
            onToggle={toggle}
            onReset={() => {
              update([]);
            }}
            whatIf={whatIf.data}
            pending={whatIf.isPending}
          />
          {whatIf.error && <ErrorMessage error={whatIf.error} />}

          <RiskExplanationPanel orderNumber={d.summary.order_number} scoredAt={d.scored_at} />

          <section className={styles.card} aria-labelledby="moves-title">
            <h2 id="moves-title">Next moves</h2>
            {d.recommendations.length === 0 ? (
              <p className="caption">No open issues stand out. Keep the order moving.</p>
            ) : (
              <ol className={styles.moves}>
                {d.recommendations.map((r, i) => (
                  <li key={r.resolution} className={styles.move}>
                    <span className={styles.moveNumber}>{String(i + 1).padStart(2, "0")}</span>
                    <span>
                      <span className={styles.moveTitle}>{r.title}</span>
                      <span className={styles.moveDetail} style={{ display: "block" }}>
                        {r.detail}
                      </span>
                    </span>
                    <span className={styles.moveActions}>
                      <DraftEmailButton
                        orderNumber={d.summary.order_number}
                        action={r.resolution}
                        actionTitle={r.title}
                      />
                      <Button
                        variant="ghost"
                        onClick={() => {
                          toggle(r.resolution);
                        }}
                      >
                        {resolved.includes(r.resolution) ? "Undo what-if" : "What if done?"}
                      </Button>
                    </span>
                  </li>
                ))}
              </ol>
            )}
          </section>

          <TitleReaderPanel orderNumber={d.summary.order_number} />
        </div>

        <aside className={styles.side}>
          <section className={styles.card} aria-labelledby="work-title">
            <h2 id="work-title">Open work · {openWork.length}</h2>
            <ul className={styles.work}>
              {openWork.map((w) => {
                const age = daysBetween(w.opened_at, d.scored_at);
                return (
                  <li key={`${w.description}-${w.opened_at}`} className={styles.workItem}>
                    <span>
                      {w.description}
                      <span className={styles.workMeta}>
                        <CauseTag cause={w.category} />
                      </span>
                    </span>
                    <span className={styles.age} data-old={age > STALL_DAYS}>
                      {age}d open
                    </span>
                  </li>
                );
              })}
              {openWork.length === 0 && <li className={styles.workItem}>Nothing outstanding.</li>}
            </ul>
            <p className={styles.footnote}>{cleared} items already cleared.</p>
          </section>

          <section className={styles.card} aria-labelledby="rail-title">
            <h2 id="rail-title">Status rail</h2>
            <ol className={styles.rail}>
              {d.timeline.map((t, i) => {
                const until = d.timeline[i + 1]?.entered_at ?? d.scored_at;
                const days = daysBetween(t.entered_at, until);
                const current = i === d.timeline.length - 1;
                const stuck = current && days > STALL_DAYS;
                return (
                  <li key={`${t.status}-${t.entered_at}`} className={styles.step}>
                    <span className={styles.dot} data-stuck={stuck} />
                    <span>
                      <span className={styles.stepName} data-stuck={stuck}>
                        {titleCase(t.status)}
                        {current ? " · now" : ""}
                      </span>
                      <span className={styles.stepWhen}>{dateTime(t.entered_at)}</span>
                    </span>
                    <span className={styles.duration} data-stuck={stuck}>
                      {days}d
                    </span>
                  </li>
                );
              })}
            </ol>
            <p className={styles.footnote}>
              Scored {dateTime(d.scored_at)} by model {d.model_version}. Synthetic data.
            </p>
          </section>
        </aside>
      </div>
    </>
  );
}
