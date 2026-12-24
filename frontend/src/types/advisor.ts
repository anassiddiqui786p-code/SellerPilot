export interface AdvisorAskResponse {
  question: string;
  answer: string;
  supporting_figures: Record<string, any>;
  data_period: string;
  confidence_level: "HIGH" | "MEDIUM" | "LOW";
  missing_information: string | null;
  suggested_next_action: string | null;
  is_fallback: boolean;
}

export interface ActionableRecommendation {
  category: "Pricing" | "Inventory" | "Catalogue" | "Product Quality" | "Business Finance";
  recommendation: string;
  reason: string;
  supporting_figures: Record<string, any>;
  data_period: string;
  confidence_level: "HIGH" | "MEDIUM" | "LOW";
  missing_information: string | null;
  suggested_next_action: string;
}

export interface AdvisorRecommendationsResponse {
  recommendations: ActionableRecommendation[];
  total_recommendations: number;
  evaluated_at: string;
  data_completeness_pct: number;
}
