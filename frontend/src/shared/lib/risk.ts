/** Risk vocabulary shared by every feature. Mirrors backend/domain (enums.py, risk.py). */

export type RiskTier = "LOW" | "MEDIUM" | "HIGH";
export type DelayCause = "TITLE" | "CONDITIONS" | "TAXES" | "DOCUMENTS";

export const RISK_THRESHOLDS = { mediumFrom: 0.3, highFrom: 0.6 } as const;

export function tierFor(probability: number): RiskTier {
  if (probability >= RISK_THRESHOLDS.highFrom) return "HIGH";
  if (probability >= RISK_THRESHOLDS.mediumFrom) return "MEDIUM";
  return "LOW";
}

export const TIER_LABEL: Record<RiskTier, string> = { HIGH: "High", MEDIUM: "Medium", LOW: "Low" };

export const CAUSE_LABEL: Record<DelayCause | "NONE", string> = {
  TITLE: "Title",
  CONDITIONS: "Conditions",
  TAXES: "Taxes",
  DOCUMENTS: "Documents",
  NONE: "On track",
};

export const percent = (probability: number): number => Math.round(probability * 100);
