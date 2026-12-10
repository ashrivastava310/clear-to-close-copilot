import { useMemo, useState } from "react";

import { BandContent } from "@/app/layout/bandSlot";
import { Briefing } from "@/app/layout/Briefing";
import type { RiskTier } from "@/shared/lib/risk";
import { ErrorMessage } from "@/shared/ui";

import { tierCounts } from "./tierCounts";
import { TriageList } from "./TriageList";
import { useQueue } from "./useApproach";

/** Every open order in one list, filterable by risk. */
export function OrdersPage() {
  const queue = useQueue();
  const [tier, setTier] = useState<RiskTier | undefined>(undefined);
  const all = useMemo(() => queue.data ?? [], [queue.data]);
  const visible = tier ? all.filter((i) => i.tier === tier) : all;
  return (
    <>
      <BandContent>
        <Briefing
          overline="Orders"
          headline={`${all.length || "All"} open orders, riskiest first.`}
        />
      </BandContent>
      <div className="page" style={{ paddingBottom: 80 }}>
        {queue.error && <ErrorMessage error={queue.error} />}
        {queue.data && (
          <TriageList
            items={visible}
            tier={tier}
            onTierChange={setTier}
            counts={tierCounts(all)}
            title="All orders"
          />
        )}
      </div>
    </>
  );
}
