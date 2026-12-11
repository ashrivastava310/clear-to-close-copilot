/** Mirrors backend api/schemas/insights.py (Phase 6). All figures are synthetic. */
import type { DelayCause } from "@/shared/lib/risk";

export interface RateRow {
  label: string;
  orders: number;
  delayed: number;
  delay_rate: number;
}

export interface Insights {
  as_of: string;
  history: {
    closed_orders: number;
    delayed_orders: number;
    delay_rate: number;
    causes: { cause: DelayCause; orders: number; share: number }[];
    by_loan_type: RateRow[];
    by_county: RateRow[];
    by_processor: RateRow[];
  };
  model: {
    version: string;
    trained_at: string;
    training_orders: number;
    test_orders: number;
    auc: number;
    precision_top_20pct: number;
    brier: number;
    base_delay_rate: number;
    cause_accuracy: number | null;
    cause_baseline: number | null;
    calibration: { low: number; high: number; orders: number; predicted: number; actual: number }[];
    drivers: { feature: string; label: string; share: number }[];
  } | null;
  pipeline: {
    week_start: string;
    high: number;
    medium: number;
    low: number;
    expected_delays: number;
  }[];
  processors: {
    processor: string;
    open_orders: number;
    high: number;
    medium: number;
    low: number;
    average_risk: number;
    historical_delay_rate: number | null;
  }[];
}
