from typing import List, Dict, Any, Optional
from pydantic import BaseModel, ConfigDict
from datetime import date, datetime

class ImportPreviewRequest(BaseModel):
    report_type: Optional[str] = None # Auto-detect if omitted
    column_mapping: Optional[Dict[str, str]] = None

class ImportPreviewResponse(BaseModel):
    file_name: str
    report_type: str
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    unmatched_skus: List[str]
    missing_required_fields: List[str]
    unrecognized_columns: List[str]
    detected_columns: List[str]
    suggested_mappings: Dict[str, str]
    sample_rows: List[Dict[str, Any]]
    error_preview: List[Dict[str, Any]]
    preview_token: str # Token used to execute confirm_import

class ImportConfirmRequest(BaseModel):
    preview_token: str
    report_type: str
    column_mapping: Dict[str, str]

class SalesImportBatchResponse(BaseModel):
    id: str
    batch_number: str
    file_name: str
    file_type: str
    report_type: str
    total_rows: int
    valid_rows: int
    imported_rows: int
    duplicate_rows: int
    error_rows: int
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class SalesOverviewResponse(BaseModel):
    total_orders: int
    total_units: int
    delivered_orders: int
    pending_orders: int
    cancelled_orders: int
    customer_returns: int
    courier_rto: int
    gross_sales: float
    realized_sales: float
    actual_settlement_received: float
    estimated_operating_profit: float
    actual_operating_profit: Optional[float] = None
    customer_return_rate: float
    rto_rate: float
    cancellation_rate: float
    data_completeness_pct: float
    period_label: str

class ProductPerformanceItem(BaseModel):
    product_id: Optional[str] = None
    product_name: str
    sku: str
    category: str
    orders: int
    units_sold: int
    delivered: int
    returns: int
    rto: int
    revenue: float
    purchase_cost: float
    logistics_cost: float
    other_costs: float
    profit: float
    margin_pct: float
    return_rate_pct: float

class ReconciliationItem(BaseModel):
    id: str
    settlement_id: str
    sub_order_id: str
    order_date: Optional[str] = None
    transaction_date: Optional[str] = None
    gross_amount: float
    forward_shipping: float
    reverse_shipping: float
    marketplace_adjustments: float
    refund_amount: float
    tcs: float
    tds: float
    net_payout: float
    expected_net_payout: float
    variance: float
    reconciliation_status: str # MATCHED, MATCHED_ROUNDING, UNDERPAID, OVERPAID, UNEXPECTED_DEDUCTION, UNMATCHED
    dispute_status: str # PENDING_INVESTIGATION, VERIFIED, DISPUTED, EXPLAINED
    dispute_notes: Optional[str] = None
    is_tcs_recoverable: bool = True
    is_tds_recoverable: bool = True

class ReconciliationSummaryResponse(BaseModel):
    total_expected_payout: float
    total_actual_payout: float
    total_matched_amount: float
    total_unmatched_amount: float
    total_unexplained_deductions: float
    total_tcs: float
    total_tds: float
    total_refunds: float
    total_adjustments: float
    matched_count: int
    disputed_count: int
    underpaid_count: int

class UpdateDisputeRequest(BaseModel):
    dispute_status: str # PENDING_INVESTIGATION, VERIFIED, DISPUTED, EXPLAINED
    dispute_notes: Optional[str] = None

class ReturnQualityAlert(BaseModel):
    alert_type: str # HIGH_RETURN_RATE, HIGH_RTO_RATE, REPEATED_DEFECT, NEGATIVE_CONTRIBUTION
    severity: str # CRITICAL, WARNING, INFO
    entity_name: str
    metric_value: float
    threshold_value: float
    message: str
    sample_size: int
    is_low_sample: bool

class ReturnAnalyticsResponse(BaseModel):
    customer_return_rate: float
    rto_rate: float
    cancellation_rate: float
    combined_non_delivery_rate: float
    total_delivered_eligible: int
    total_dispatched_orders: int
    total_customer_returns: int
    total_rto: int
    total_cancellations: int
    return_reasons_breakdown: List[Dict[str, Any]]
    sku_breakdown: List[Dict[str, Any]]
    size_breakdown: List[Dict[str, Any]]
    quality_alerts: List[ReturnQualityAlert]
    low_sample_warning: Optional[str] = None

class InventoryForecastItem(BaseModel):
    product_id: str
    product_name: str
    variant_id: Optional[str] = None
    variant_sku: str
    size: str
    color: str
    current_stock: int
    avg_daily_sales: float
    stock_cover_days: float
    reorder_point: int
    suggested_reorder_qty: int
    estimated_stockout_date: Optional[str] = None
    recommendation_status: str # RESTOCK_IMMEDIATELY, RESTOCK_SOON, STOCK_SUFFICIENT, SLOW_MOVING, EXCESS_STOCK
    lead_time_days: int = 7
    safety_stock_units: int = 10

class BusinessReportResponse(BaseModel):
    id: str
    report_type: str
    period_start: str
    period_end: str
    title: str
    summary_metrics: Dict[str, Any]
    content_json: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    created_at: str
