import { useMemo, useState } from "react";

import type { RiskTier } from "@/shared/lib/risk";
import { ErrorMessage } from "@/shared/ui";

import { ApproachBento } from "./ApproachBento";
import { briefingLine } from "./briefingLine";
import styles from "./ApproachPage.module.css";
import { OnApproach } from "./OnApproach";
import { TopOfPile } from "./TopOfPile";
import { useBriefing, useQueue } from "./useApproach";

/** The morning briefing: headline, the riskiest order and the skyline of open orders. The full
 * list lives on the Orders page. */
export function ApproachPage() {
  const briefing = useBriefing();
  const queue = useQueue();
  const [tier, setTier] = useState<RiskTier | undefined>(undefined);
  const all = useMemo(() => queue.data ?? [], [queue.data]);
  const riskiest = all.at(0);

  const b = briefing.data;

  return (
    <div className="page" style={{ paddingBottom: 80 }}>
      {(briefing.error ?? queue.error) && (
        <div style={{ marginTop: 32 }}>
          <ErrorMessage error={briefing.error ?? queue.error} />
        </div>
      )}
      {(briefing.isPending || queue.isPending) && (
        <p className="caption" style={{ marginTop: 32 }}>
          Loading orders…
        </p>
      )}
      {b && (
        <ApproachBento
          briefing={b}
          riskiest={riskiest}
          tier={tier}
          onTierChange={setTier}
          line={briefingLine(b.as_of, b.scored_at)}
        />
      )}
      {queue.data && (
        <div className={styles.middle}>
          <OnApproach items={all} focusTier={tier} />
          <TopOfPile items={all} />
        </div>
      )}
    </div>
  );
}
