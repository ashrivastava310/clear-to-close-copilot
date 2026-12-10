import { useMemo, useState } from "react";

import { BandContent } from "@/app/layout/bandSlot";
import { Briefing } from "@/app/layout/Briefing";
import { shortDate } from "@/shared/lib/format";
import type { RiskTier } from "@/shared/lib/risk";
import { ErrorMessage } from "@/shared/ui";

import { ApproachBento } from "./ApproachBento";
import { ApproachRadar } from "./ApproachRadar";
import { tierCounts } from "./tierCounts";
import { TriageList } from "./TriageList";
import { useBriefing, useQueue } from "./useApproach";

/** True when the scores are "as of" a fixed demo date rather than today. */
const isDemoDay = (asOf: string) => new Date(asOf).toDateString() !== new Date().toDateString();

/** The morning briefing: headline, radar of open orders, and the triage list. */
export function ApproachPage() {
  const briefing = useBriefing();
  const queue = useQueue();
  const [tier, setTier] = useState<RiskTier | undefined>(undefined);
  const all = useMemo(() => queue.data ?? [], [queue.data]);
  const visible = useMemo(() => (tier ? all.filter((i) => i.tier === tier) : all), [all, tier]);
  const riskiest = all.at(0);

  const b = briefing.data;

  return (
    <>
      <BandContent>
        <Briefing
          compact
          overline={
            b
              ? `${shortDate(b.as_of)}${isDemoDay(b.as_of) ? " (demo day)" : ""} · ${b.open_orders} open orders`
              : "Today"
          }
          headline="Good morning, Dana"
        />
      </BandContent>
      <div className="page" style={{ paddingBottom: 80 }}>
        {(briefing.error ?? queue.error) && (
          <div style={{ marginTop: 32 }}>
            <ErrorMessage error={briefing.error ?? queue.error} />
          </div>
        )}
        {queue.isPending && (
          <p className="caption" style={{ marginTop: 32 }}>
            Loading orders…
          </p>
        )}
        {b && <ApproachBento briefing={b} riskiest={riskiest} tier={tier} onTierChange={setTier} />}
        {queue.data && (
          <>
            <ApproachRadar items={all} focusTier={tier} />
            <TriageList
              items={visible}
              tier={tier}
              onTierChange={setTier}
              counts={tierCounts(all)}
            />
          </>
        )}
      </div>
    </>
  );
}
