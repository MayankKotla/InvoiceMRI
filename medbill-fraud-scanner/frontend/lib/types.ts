export type FlagType =
  | "price_outlier"
  | "duplicate"
  | "unbundling"
  | "upcoding"
  | "quantity_mismatch"
  | "phantom_charge";

export type Confidence = "high" | "medium" | "low";

export interface Flag {
  type: FlagType;
  confidence: Confidence;
  reason: string;
}

export interface AnalyzedLineItem {
  id: string;
  raw_text: string;
  description: string;
  billing_code: string | null;
  quantity: number;
  unit_price: number;
  total_price: number;
  plain_english_explanation: string;
  expected_price_low: number;
  expected_price_high: number;
  pricing_source: string | null;
  variance_pct: number;
  flags: Flag[];
}

export interface AnalysisResult {
  document_id: string;
  provider_name: string | null;
  date_of_service: string | null;
  line_items: AnalyzedLineItem[];
  total_billed: number;
  total_expected: number;
  estimated_overbilling: number;
  summary_narrative: string;
  report_url: string | null;
}

export interface UploadResponse {
  document_id: string;
  filename: string;
  raw_text_preview: string;
  page_count: number;
}
