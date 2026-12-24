export interface ProductVariant {
  id?: string;
  variant_sku: string;
  size: string;
  cup_size?: string | null;
  color: string;
  stock_quantity: number;
  low_stock_threshold?: number;
  barcode?: string | null;
}

export interface ProductImage {
  id: string;
  file_path: string;
  thumbnail_path?: string | null;
  is_primary: boolean;
  display_order: number;
}

export interface Product {
  id: string;
  sku: string;
  title: string;
  category: string;
  sub_category: string;
  fabric: string;
  pattern: string;
  padding_type: string;
  wire_type: string;
  closure_type: string;
  coverage: string;
  multipack_count: number;
  hsn_code: string;
  purchase_cost: number;
  target_mrp: number;
  status: "DRAFT" | "ACTIVE" | "ARCHIVED";
  supplier_id?: string | null;
  visually_observed?: Record<string, any>;
  seller_confirmed?: Record<string, any>;
  ai_inferred?: Record<string, any>;
  variants?: ProductVariant[];
  images?: ProductImage[];
  created_at?: string;
  updated_at?: string;
}

export interface ProductCreatePayload {
  sku: string;
  title: string;
  category?: string;
  sub_category: string;
  fabric: string;
  pattern?: string;
  padding_type: string;
  wire_type: string;
  closure_type?: string;
  coverage?: string;
  multipack_count?: number;
  hsn_code?: string;
  purchase_cost: number;
  target_mrp: number;
  status?: "DRAFT" | "ACTIVE" | "ARCHIVED";
  supplier_id?: string | null;
  variants?: ProductVariant[];
  visually_observed?: Record<string, any>;
  seller_confirmed?: Record<string, any>;
  ai_inferred?: Record<string, any>;
}
