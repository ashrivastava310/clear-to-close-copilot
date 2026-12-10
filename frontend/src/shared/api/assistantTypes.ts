/** Types mirroring backend/api/schemas/assistant.py (ADR-0010). */

export type TitleItemType = "REQUIREMENT" | "EXCEPTION" | "LIEN" | "JUDGMENT" | "TAX_LIEN";

export interface AssistantStatus {
  engine: string;
  external: boolean;
}

export interface ExtractedItem {
  item_type: TitleItemType;
  description: string;
  amount: string | null;
}

export interface TitleRead {
  order_number: string;
  document_id: number;
  file_name: string;
  items: ExtractedItem[];
  new_items: number;
  engine: string;
  probability_before: number | null;
  probability_after: number | null;
}

export interface EmailDraft {
  recipient: string;
  subject: string;
  body: string;
  engine: string;
}

export interface CopilotAnswer {
  answer: string;
  order_numbers: string[];
  engine: string;
}

/** ADR-0012: plain-English reasons an order is at risk. The score itself is the model's. */
export interface ReferenceNote {
  key: string;
  title: string;
  source: string;
}

export interface RiskExplanation {
  order_number: string;
  summary: string;
  next_step: string;
  sources: ReferenceNote[];
  engine: string;
}
