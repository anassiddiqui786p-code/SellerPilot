export interface ImageVersion {
  id: string;
  image_id: string;
  version_type: "ORIGINAL" | "ENHANCED" | "SIZE_CHART" | "MULTIPACK_GRID";
  file_path: string;
  width?: number;
  height?: number;
  transformation_params?: Record<string, unknown>;
  created_at: string;
}

export interface StudioImage {
  id: string;
  product_id: string;
  file_path: string;
  thumbnail_path: string;
  is_primary: boolean;
  display_order: number;
  versions: ImageVersion[];
}

export interface EnhanceImagePayload {
  image_id: string;
  brightness: number;
  contrast: number;
  sharpness: number;
  standardize_square: boolean;
}

export interface SizeChartPayload {
  product_id: string;
  sizes_data?: Array<{
    size: string;
    waist_in: string;
    waist_cm: string;
  }>;
  provenance?: "SELLER_CONFIRMED" | "TEMPLATE_EXAMPLE" | "AI_SUGGESTED";
  is_seller_confirmed?: boolean;
}

export interface MultipackGridPayload {
  image_ids: string[];
}
