export interface CatalogueDraft {
  id: string;
  product_id: string;
  selected_title: string;
  title_options: string[];
  description: string;
  bullet_points: string[];
  meesho_attributes: Record<string, any>;
  legal_metrology: Record<string, string>;
  quality_check_status: "EXCELLENT" | "GOOD" | "WARNING" | "CRITICAL";
  quality_issues: string[];
  is_approved: boolean;
  created_at: string;
  updated_at: string;
}

export interface GenerateCataloguePayload {
  product_id: string;
  custom_instructions?: string;
  use_ai?: boolean;
  save_draft?: boolean;
}

export interface UpdateCataloguePayload {
  selected_title: string;
  description: string;
  bullet_points: string[];
  meesho_attributes: Record<string, any>;
  legal_metrology: Record<string, string>;
  is_approved?: boolean;
}
