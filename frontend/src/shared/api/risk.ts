import type { DelayCause, RiskTier } from "@/shared/lib/risk";

import { http } from "./httpClient";
import type { Briefing, Dossier, QueueItem, ResolutionKey, WhatIf } from "./riskTypes";

export const riskKeys = {
  briefing: ["briefing"] as const,
  queue: (tier?: RiskTier, cause?: DelayCause) => ["queue", tier ?? "ALL", cause ?? "ALL"] as const,
  dossier: (orderNumber: string) => ["dossier", orderNumber] as const,
};

export const fetchBriefing = (signal?: AbortSignal) =>
  http.get<Briefing>("/api/v1/briefing", signal);

export function fetchQueue(tier?: RiskTier, cause?: DelayCause, signal?: AbortSignal) {
  const params = new URLSearchParams();
  if (tier) params.set("tier", tier);
  if (cause) params.set("cause", cause);
  const query = params.toString();
  return http.get<QueueItem[]>(`/api/v1/orders${query ? `?${query}` : ""}`, signal);
}

export const fetchDossier = (orderNumber: string, signal?: AbortSignal) =>
  http.get<Dossier>(`/api/v1/orders/${encodeURIComponent(orderNumber)}`, signal);

export const postWhatIf = (orderNumber: string, resolve: ResolutionKey[]) =>
  http.post<WhatIf>(`/api/v1/orders/${encodeURIComponent(orderNumber)}/what-if`, { resolve });
