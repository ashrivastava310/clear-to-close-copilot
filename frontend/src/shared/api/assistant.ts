import type {
  AssistantStatus,
  CopilotAnswer,
  EmailDraft,
  RiskExplanation,
  TitleRead,
} from "./assistantTypes";
import { http } from "./httpClient";
import type { ResolutionKey } from "./riskTypes";

const order = (orderNumber: string) => `/api/v1/orders/${encodeURIComponent(orderNumber)}`;

export const assistantKeys = { status: ["assistant-status"] as const };

export const fetchAssistantStatus = (signal?: AbortSignal) =>
  http.get<AssistantStatus>("/api/v1/assistant/status", signal);

export const fetchSampleCommitment = (orderNumber: string) =>
  http.getText(`${order(orderNumber)}/sample-commitment`);

export function uploadCommitment(orderNumber: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  return http.post<TitleRead>(`${order(orderNumber)}/title-commitment`, form);
}

export const postDraft = (orderNumber: string, action: ResolutionKey) =>
  http.post<EmailDraft>(`${order(orderNumber)}/drafts`, { action });

export const postAsk = (question: string) =>
  http.post<CopilotAnswer>("/api/v1/copilot/ask", { question });

/** ADR-0012. Answers 404 FEATURE_DISABLED while the feature is switched off. */
export const fetchRiskExplanation = (orderNumber: string, signal?: AbortSignal) =>
  http.get<RiskExplanation>(`${order(orderNumber)}/risk-explanation`, signal);
