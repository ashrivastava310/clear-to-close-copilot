/** Types mirroring backend/api/schemas/risk.py. Keep in sync with the OpenAPI schema. */
import type { DelayCause, RiskTier } from "@/shared/lib/risk";

export type ResolutionKey =
  "payoff" | "vesting" | "title_requirements" | "liens" | "tax_cert" | "conditions" | "documents";

export interface Briefing {
  as_of: string;
  open_orders: number;
  high: number;
  medium: number;
  low: number;
  high_closing_within_5_days: number;
  high_loan_volume: string;
  top_cause: DelayCause | null;
  top_cause_high_count: number;
  model_version: string | null;
  scored_at: string | null;
}

export interface QueueItem {
  order_number: string;
  property_address: string;
  loan_type: string;
  loan_purpose: string;
  loan_amount: string;
  processor: string;
  scheduled_close: string;
  days_to_close: number;
  current_status: string;
  probability: number;
  tier: RiskTier;
  cause: DelayCause;
  cause_confidence: number;
  top_reason: string;
}

export interface Factor {
  feature: string;
  description: string;
  points: number;
  resolution: ResolutionKey | null;
}

export interface WorkItem {
  category: DelayCause;
  description: string;
  opened_at: string;
  cleared_at: string | null;
  is_open: boolean;
}

export interface Dossier {
  summary: QueueItem;
  opened_at: string;
  base_rate: number;
  factors: Factor[];
  timeline: { status: string; entered_at: string }[];
  work_items: WorkItem[];
  recommendations: { title: string; detail: string; resolution: ResolutionKey }[];
  model_version: string;
  scored_at: string;
}

export interface WhatIf {
  order_number: string;
  resolved: ResolutionKey[];
  before: number;
  after: number;
  tier_after: RiskTier;
  factors_after: Factor[];
}
