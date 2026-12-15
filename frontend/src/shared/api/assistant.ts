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

/**
 * AI calls can wait on a slow local model; the backend gives up and falls back well before this,
 * so the limit only guards against a server that stopped answering.
 */
export const AI_TIMEOUT_MS = 90_000;

export function uploadCommitment(orderNumber: string, file: File, signal?: AbortSignal) {
  const form = new FormData();
  form.append("file", file);
  return http.post<TitleRead>(`${order(orderNumber)}/title-commitment`, form, {
    timeoutMs: AI_TIMEOUT_MS,
    ...(signal ? { signal } : {}),
  });
}

/** ``quick`` returns the instant template instead of waiting for the AI model. */
export const postDraft = (
  orderNumber: string,
  action: ResolutionKey,
  { quick = false, signal }: { quick?: boolean; signal?: AbortSignal } = {},
) =>
  http.post<EmailDraft>(
    `${order(orderNumber)}/drafts`,
    { action, quick },
    { timeoutMs: AI_TIMEOUT_MS, ...(signal ? { signal } : {}) },
  );

export const postAsk = (question: string) =>
  http.post<CopilotAnswer>("/api/v1/copilot/ask", { question }, { timeoutMs: AI_TIMEOUT_MS });

/** ADR-0012. Answers 404 FEATURE_DISABLED while the feature is switched off. */
export const fetchRiskExplanation = (orderNumber: string, signal?: AbortSignal) =>
  http.get<RiskExplanation>(`${order(orderNumber)}/risk-explanation`, signal);
