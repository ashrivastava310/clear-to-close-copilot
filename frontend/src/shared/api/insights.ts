import { http } from "./httpClient";
import type { Insights } from "./insightsTypes";

export const insightsKey = ["insights"] as const;

export const fetchInsights = (signal?: AbortSignal) =>
  http.get<Insights>("/api/v1/insights", signal);
