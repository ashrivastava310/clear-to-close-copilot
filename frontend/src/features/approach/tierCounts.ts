import type { QueueItem } from "@/shared/api/riskTypes";
import type { RiskTier } from "@/shared/lib/risk";

export function tierCounts(items: QueueItem[]): Record<RiskTier | "ALL", number> {
  const counts = { ALL: items.length, HIGH: 0, MEDIUM: 0, LOW: 0 };
  for (const item of items) counts[item.tier] += 1;
  return counts;
}
