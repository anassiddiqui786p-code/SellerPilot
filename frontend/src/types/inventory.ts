export interface ProductBundleItem {
  id: string;
  constituent_variant_id: string;
  quantity: number;
  constituent_sku: string;
  constituent_size: string;
  constituent_color: string;
  available_stock: number;
}

export interface InventorySummary {
  total_variants: number;
  total_units: number;
  total_valuation: number;
  low_stock_variants_count: number;
  recent_movements_count: number;
}

export interface VariantInventoryItem {
  id: string;
  product_id: string;
  product_title: string;
  variant_sku: string;
  size: string;
  color: string;
  stock_quantity: number;
  low_stock_threshold?: number;
  purchase_cost?: number;
  is_low_stock?: boolean;
  is_out_of_stock?: boolean;
}

export interface StockMovement {
  id: string;
  variant_id: string;
  movement_type: "INWARD" | "DISPATCH" | "RETURN_RESTOCK" | "DAMAGE_WRITEOFF" | "ADJUSTMENT";
  quantity_change: number;
  balance_after: number;
  reference_id?: string;
  notes?: string;
  created_at: string;
  variant_sku?: string;
}

export interface ConfigureBOMPayload {
  bundle_product_id: string;
  components: Array<{
    constituent_variant_id: string;
    quantity: number;
  }>;
}

export interface DeductSalePayload {
  product_id: string;
  packs_sold: number;
  order_reference: string;
}

export interface ProcessReturnPayload {
  order_reference: string;
  product_id: string;
  items_condition: Record<string, "SELLABLE" | "DAMAGED">;
  packs_returned: number;
}

export interface InwardStockPayload {
  variant_id: string;
  quantity: number;
  purchase_cost_per_unit: number;
  supplier_name?: string;
  batch_reference?: string;
}
