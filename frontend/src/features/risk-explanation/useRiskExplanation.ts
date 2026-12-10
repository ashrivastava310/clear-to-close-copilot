import { useQuery } from "@tanstack/react-query";

import { fetchRiskExplanation } from "@/shared/api/assistant";
import { ApiError } from "@/shared/api/apiError";

export const explanationKey = (orderNumber: string, scoredAt: string) =>
  ["risk-explanation", orderNumber, scoredAt] as const;

/** True when the server says the feature is switched off: the panel then shows nothing. */
export const isFeatureOff = (error: unknown): boolean =>
  error instanceof ApiError && error.code === "FEATURE_DISABLED";

/** One explanation per order and scoring run; a re-score fetches a fresh one. */
export function useRiskExplanation(orderNumber: string, scoredAt: string) {
  return useQuery({
    queryKey: explanationKey(orderNumber, scoredAt),
    queryFn: ({ signal }) => fetchRiskExplanation(orderNumber, signal),
    staleTime: Infinity,
    retry: false,
  });
}
