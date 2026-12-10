import { useQuery } from "@tanstack/react-query";

import { fetchBriefing, fetchQueue, riskKeys } from "@/shared/api/risk";
import type { DelayCause, RiskTier } from "@/shared/lib/risk";

export function useBriefing() {
  return useQuery({ queryKey: riskKeys.briefing, queryFn: ({ signal }) => fetchBriefing(signal) });
}

export function useQueue(tier?: RiskTier, cause?: DelayCause) {
  return useQuery({
    queryKey: riskKeys.queue(tier, cause),
    queryFn: ({ signal }) => fetchQueue(tier, cause, signal),
  });
}
