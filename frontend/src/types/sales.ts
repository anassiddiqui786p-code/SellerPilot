export interface ImportPreviewResponse {
  file_name: string;
  report_type: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  duplicate_rows: number;
  unmatched_skus: string[];
  missing_required_fields: string[];
  unrecognized_columns: string[];
  detected_columns: string[];
  suggested_mappings: Record<string, string>;
  sample_rows: Record<string, any>[];
  error_preview: { row: number; errors: string[]; sample: Record<string, any> }[];
  preview_token: string;
}

export interface ImportConfirmRequest {
  preview_token: string;
  report_type: string;
  column_mapping: Record<string, string>;
}

export interface SalesImportBatch {
  id: string;
  batch_number: string;
  file_name: string;
  file_type: string;
  report_type: string;
  total_rows: number;
  valid_rows: number;
  imported_rows: number;
  duplicate_rows: number;
  error_rows: number;
  status: string;
  created_at: string;
}

export interface SalesOverview {
  total_orders: number;
  total_units: number;
  delivered_orders: number;
  pending_orders: number;
  cancelled_orders: number;
  customer_returns: number;
  courier_rto: number;
  gross_sales: number;
  realized_sales: number;
  actual_settlement_received: number;
  estimated_operating_profit: number;
  actual_operating_profit: number | null;
  customer_return_rate: number;
  rto_rate: number;
  cancellation_rate: number;
  data_completeness_pct: number;
  period_label: string;
}

export interface ProductPerformanceItem {
  product_id?: string;
  product_name: string;
  sku: string;
  category: string;
  orders: number;
  units_sold: number;
  delivered: number;
  returns: number;
  rto: number;
  revenue: number;
  purchase_cost: number;
  logistics_cost: number;
  other_costs: number;
  profit: number;
  margin_pct: number;
  return_rate_pct: number;
}

export interface ReconciliationItem {
  id: string;
  settlement_id: string;
  sub_order_id: string;
  order_date: string | null;
  transaction_date: string | null;
  gross_amount: number;
  forward_shipping: number;
  reverse_shipping: number;
  marketplace_adjustments: number;
  refund_amount: number;
  tcs: number;
  tds: number;
  net_payout: number;
  expected_net_payout: number;
  variance: number;
  reconciliation_status: "MATCHED" | "MATCHED_ROUNDING" | "UNDERPAID" | "OVERPAID" | "UNEXPECTED_DEDUCTION" | "UNMATCHED";
  dispute_status: "PENDING_INVESTIGATION" | "VERIFIED" | "DISPUTED" | "EXPLAINED";
  dispute_notes: string | null;
  is_tcs_recoverable: boolean;
  is_tds_recoverable: boolean;
}

export interface ReconciliationSummary {
  total_expected_payout: number;
  total_actual_payout: number;
  total_matched_amount: number;
  total_unmatched_amount: number;
  total_unexplained_deductions: number;
  total_tcs: number;
  total_tds: number;
  total_refunds: number;
  total_adjustments: number;
  matched_count: number;
  disputed_count: number;
  underpaid_count: number;
}

export interface ReturnQualityAlert {
  alert_type: string;
  severity: "CRITICAL" | "WARNING" | "INFO";
  entity_name: string;
  metric_value: number;
  threshold_value: number;
  message: string;
  sample_size: number;
  is_low_sample: boolean;
}

export interface ReturnAnalytics {
  customer_return_rate: number;
  rto_rate: number;
  cancellation_rate: number;
  combined_non_delivery_rate: number;
  total_delivered_eligible: number;
  total_dispatched_orders: number;
  total_customer_returns: number;
  total_rto: number;
  total_cancellations: number;
  return_reasons_breakdown: { reason_category: string; count: number; percentage: number }[];
  sku_breakdown: {
    sku: string;
    product_name: string;
    size: string;
    color: string;
    orders: number;
    dispatched: number;
    delivered: number;
    customer_returns: number;
    rto: number;
    customer_return_rate: number;
    rto_rate: number;
    is_low_sample: boolean;
  }[];
  size_breakdown: {
    size: string;
    dispatched: number;
    delivered: number;
    returns: number;
    rto: number;
    customer_return_rate: number;
    rto_rate: number;
  }[];
  quality_alerts: ReturnQualityAlert[];
  low_sample_warning: string | null;
}

export interface InventoryVelocityItem {
  product_id: string;
  product_name: string;
  variant_id?: string;
  variant_sku: string;
  size: string;
  color: string;
  current_stock: number;
  avg_daily_sales: number;
  stock_cover_days: number;
  reorder_point: number;
  suggested_reorder_qty: number;
  estimated_stockout_date: string | null;
  recommendation_status: "RESTOCK_IMMEDIATELY" | "RESTOCK_SOON" | "STOCK_SUFFICIENT" | "SLOW_MOVING" | "EXCESS_STOCK";
  lead_time_days: number;
  safety_stock_units: number;
}

export interface BusinessReport {
  id: string;
  report_type: "WEEKLY" | "MONTHLY";
  period_start: string;
  period_end: string;
  title: string;
  summary_metrics: Record<string, any>;
  content_json: Record<string, any>;
  recommendations: { priority: string; area: string; action: string }[];
  created_at: string;
}
