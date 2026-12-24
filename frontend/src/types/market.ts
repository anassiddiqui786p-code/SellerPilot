export interface Category {
  id: string;
  code: string;
  name: string;
  parent_id?: string | null;
  level: number;
  description?: string | null;
  children?: Category[];
  attributes?: AttributeDefinition[];
}

export interface AttributeDefinition {
  id: string;
  category_id: string;
  attribute_key: string;
  label: string;
  data_type: 'select' | 'multiselect' | 'text' | 'number' | 'boolean';
  options?: string[] | null;
  unit?: string | null;
  is_required: boolean;
  epistemic_level: string;
  help_text?: string | null;
  display_order: number;
}

export interface CompetitorPriceHistory {
  id: string;
  benchmark_id: string;
  observed_price: number;
  mrp?: number | null;
  pack_size: number;
  rating?: number | null;
  review_count: number;
  recorded_at: string;
}

export interface CompetitorEvidence {
  id: string;
  benchmark_id: string;
  evidence_type: string;
  file_path?: string | null;
  raw_payload?: Record<string, unknown> | null;
  captured_at: string;
}

export interface Competitor {
  id: string;
  category_id?: string | null;
  product_id?: string | null;
  category: string;
  sub_category: string;
  product_type?: string | null;
  marketplace: string;
  competitor_url?: string | null;
  title?: string | null;
  brand?: string | null;
  competitor_name?: string | null;
  description?: string | null;
  observed_price: number;
  mrp?: number | null;
  pack_size: number;
  rating?: number | null;
  review_count: number;
  features_observed?: string | null;
  category_attributes: Record<string, unknown>;
  image_urls: string[];
  data_source: string;
  snapshot_date: string;
  price_history: CompetitorPriceHistory[];
  evidence: CompetitorEvidence[];
}

export interface Keyword {
  id: string;
  category_id?: string | null;
  category: string;
  sub_category?: string | null;
  product_type?: string | null;
  keyword: string;
  language: string;
  source: string;
  search_intent: string;
  search_volume_indicator: string;
  competition_indicator: string;
  relevance_score: number;
  confidence: number;
  is_verified: boolean;
  evidence_notes?: string | null;
  created_at: string;
}

export interface Opportunity {
  id?: string;
  category_id?: string | null;
  category_name: string;
  sub_category?: string | null;
  product_type?: string | null;
  target_niche: string;
  demand_score: number;
  competition_score: number;
  margin_score: number;
  return_risk_score: number;
  composite_opportunity_score: number;
  data_completeness_pct: number;
  rationale: string;
  differentiation_opportunities: string[];
  pricing_position: Record<string, number>;
  missing_research: string[];
  risks_and_limitations: string[];
  calculated_at?: string;
}

export interface MarketSummary {
  category: string;
  sub_category: string;
  total_competitors: number;
  avg_price: number;
  median_price: number;
  min_price: number;
  max_price: number;
  avg_rating: number;
  total_keywords: number;
  total_opportunities: number;
  top_opportunities: Opportunity[];
}

export interface UrlExtractResult {
  success: boolean;
  status: 'SUCCESS' | 'MANUAL_ENTRY_REQUIRED' | 'FAILED';
  reason?: string | null;
  url: string;
  extracted_data: Partial<Competitor>;
}
