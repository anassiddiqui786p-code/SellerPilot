from datetime import date
from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, Date, DateTime, Text, JSON
from sqlalchemy.orm import relationship, foreign
from backend.database import Base
from backend.models.base import generate_uuid, utc_now

class SalesImportBatch(Base):
    """Tracks each sales/settlement/return file import batch for auditability and raw preservation."""
    __tablename__ = "sales_import_batches"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_number = Column(String(64), unique=True, nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(16), nullable=False) # CSV, XLSX
    report_type = Column(String(32), nullable=False, index=True) # ORDERS, SETTLEMENTS, RETURNS, ADVERTISING
    total_rows = Column(Integer, default=0, nullable=False)
    valid_rows = Column(Integer, default=0, nullable=False)
    imported_rows = Column(Integer, default=0, nullable=False)
    duplicate_rows = Column(Integer, default=0, nullable=False)
    error_rows = Column(Integer, default=0, nullable=False)
    status = Column(String(32), default="COMPLETED", nullable=False) # COMPLETED, PARTIAL, FAILED
    error_summary = Column(JSON, default=list) # Row-level validation errors
    column_mapping = Column(JSON, default=dict) # Applied header mapping
    raw_file_path = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    raw_records = relationship("ImportedSalesRecord", back_populates="batch", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="batch")
    settlements = relationship("SettlementRecord", back_populates="batch")
    returns = relationship("ReturnRecord", back_populates="batch")
    ad_reports = relationship("AdReportRecord", back_populates="batch")


class ImportedSalesRecord(Base):
    """Raw, immutable imported spreadsheet row preserved before normalization."""
    __tablename__ = "imported_sales_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_id = Column(String(36), ForeignKey("sales_import_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    row_index = Column(Integer, nullable=False)
    raw_data = Column(JSON, nullable=False) # Unadulterated row dictionary
    status = Column(String(32), default="PROCESSED", nullable=False) # PROCESSED, DUPLICATE, ERROR
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    batch = relationship("SalesImportBatch", back_populates="raw_records")


class Order(Base):
    """Normalized customer sales order record."""
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_id = Column(String(36), ForeignKey("sales_import_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    sub_order_id = Column(String(64), unique=True, nullable=False, index=True)
    order_id = Column(String(64), nullable=True, index=True) # Marketplace master order ID
    product_id = Column(String(36), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    variant_sku = Column(String(64), nullable=True, index=True)
    product_name = Column(String(255), nullable=True)
    quantity = Column(Integer, default=1, nullable=False)
    order_date = Column(Date, nullable=False, index=True)
    dispatch_date = Column(Date, nullable=True)
    delivery_date = Column(Date, nullable=True)
    customer_state = Column(String(64), nullable=True)
    payment_mode = Column(String(16), default="COD", nullable=False) # COD, PREPAID
    order_status = Column(String(32), nullable=False, index=True) # DELIVERED, SHIPPED, PENDING, CANCELLED, RTO, CUSTOMER_RETURNED
    selling_price = Column(Float, nullable=False)
    size = Column(String(32), nullable=True)
    color = Column(String(64), nullable=True)
    
    # Financial line item estimates & actuals
    purchase_cost = Column(Float, default=0.0, nullable=False) # Cached garment purchase cost basis
    forward_shipping_fee = Column(Float, default=65.0, nullable=False)
    rto_shipping_fee = Column(Float, default=0.0, nullable=False)
    customer_return_shipping_fee = Column(Float, default=60.0, nullable=False)
    realized_revenue = Column(Float, default=0.0, nullable=False) # selling_price if DELIVERED, 0 if RTO/RETURN
    estimated_profit = Column(Float, default=0.0, nullable=False)
    actual_settlement_amount = Column(Float, nullable=True) # Linked when settlement reconciled
    created_at = Column(DateTime, default=utc_now, nullable=False)

    batch = relationship("SalesImportBatch", back_populates="orders")
    product = relationship("Product")
    events = relationship("OrderEvent", back_populates="order", cascade="all, delete-orphan")
    settlement_items = relationship("SettlementLineItem", primaryjoin="Order.sub_order_id == foreign(SettlementLineItem.sub_order_id)", back_populates="order")
    return_records = relationship("ReturnRecord", primaryjoin="Order.id == foreign(ReturnRecord.order_id)", back_populates="order")


class OrderEvent(Base):
    """Chronological lifecycle events for an order."""
    __tablename__ = "order_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    order_id = Column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(32), nullable=False) # DISPATCHED, OUT_FOR_DELIVERY, DELIVERED, RTO_INITIATED, RETURN_REQUESTED
    event_timestamp = Column(DateTime, nullable=False)
    details = Column(Text, nullable=True)

    order = relationship("Order", back_populates="events")


class SettlementRecord(Base):
    """Settlement batch / payout statement from marketplace."""
    __tablename__ = "settlement_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_id = Column(String(36), ForeignKey("sales_import_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    settlement_id = Column(String(64), nullable=True, index=True) # Marketplace settlement ID
    settlement_date = Column(Date, nullable=False, index=True)
    bank_reference = Column(String(64), nullable=False, index=True)
    total_deposited = Column(Float, nullable=False)
    total_shipping_deductions = Column(Float, default=0.0, nullable=False)
    total_adjustments = Column(Float, default=0.0, nullable=False)
    total_tcs = Column(Float, default=0.0, nullable=False) # Recoverable GST Electronic Cash Ledger asset (Section 52(7) CGST Act / Form GSTR-8)
    total_tds = Column(Float, default=0.0, nullable=False) # Recoverable Form 26AS/AIS asset
    status = Column(String(32), default="RECONCILED", nullable=False) # RECONCILED, DISCREPANCY_FOUND, PENDING
    created_at = Column(DateTime, default=utc_now, nullable=False)

    batch = relationship("SalesImportBatch", back_populates="settlements")
    line_items = relationship("SettlementLineItem", back_populates="settlement", cascade="all, delete-orphan")


class SettlementLineItem(Base):
    """Order-level line item within a marketplace settlement."""
    __tablename__ = "settlement_line_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    settlement_id = Column(String(36), ForeignKey("settlement_records.id", ondelete="CASCADE"), nullable=False, index=True)
    sub_order_id = Column(String(64), nullable=True, index=True)
    transaction_date = Column(Date, nullable=True)
    gross_amount = Column(Float, default=0.0, nullable=False)
    forward_shipping_deducted = Column(Float, default=0.0, nullable=False)
    reverse_shipping_deducted = Column(Float, default=0.0, nullable=False)
    marketplace_adjustments = Column(Float, default=0.0, nullable=False)
    refund_amount = Column(Float, default=0.0, nullable=False)
    other_deductions = Column(Float, default=0.0, nullable=False)
    tcs_deducted = Column(Float, default=0.0, nullable=False)
    tds_deducted = Column(Float, default=0.0, nullable=False)
    net_amount = Column(Float, nullable=False) # Actual bank payout
    
    # Financial reconciliation comparisons against Phase 3 pricing model
    expected_net_amount = Column(Float, default=0.0, nullable=False)
    variance = Column(Float, default=0.0, nullable=False) # net_amount - expected_net_amount
    reconciliation_status = Column(String(32), default="MATCHED", nullable=False, index=True)
    # MATCHED, MATCHED_ROUNDING, UNDERPAID, OVERPAID, UNEXPECTED_DEDUCTION, UNMATCHED
    
    # Audit & dispute tracking
    dispute_status = Column(String(32), default="PENDING_INVESTIGATION", nullable=False, index=True)
    # PENDING_INVESTIGATION, VERIFIED, DISPUTED, EXPLAINED
    dispute_notes = Column(Text, nullable=True)

    settlement = relationship("SettlementRecord", back_populates="line_items")
    order = relationship("Order", primaryjoin="foreign(SettlementLineItem.sub_order_id) == Order.sub_order_id", back_populates="settlement_items")


class ReturnRecord(Base):
    """Normalized customer return and courier RTO tracking."""
    __tablename__ = "return_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_id = Column(String(36), ForeignKey("sales_import_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    sub_order_id = Column(String(64), nullable=True, index=True)
    order_id = Column(String(36), ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True)
    variant_sku = Column(String(64), nullable=True, index=True)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    return_type = Column(String(32), nullable=False, index=True) # CUSTOMER_RETURN, COURIER_RTO, CANCELLATION
    return_date = Column(Date, nullable=False, index=True)
    return_reason_raw = Column(String(255), nullable=True) # Exact text from marketplace
    return_reason_category = Column(String(64), default="UNKNOWN", nullable=False, index=True)
    # SIZE_TOO_SMALL, SIZE_TOO_LARGE, FIT_ISSUE, FABRIC_QUALITY, STITCHING_ELASTIC,
    # COLOR_MISMATCH, WRONG_ITEM, MULTIPACK_MISMATCH, TRANSIT_DAMAGE, OTHER, UNKNOWN
    refund_amount = Column(Float, default=0.0, nullable=False)
    reverse_shipping_fee = Column(Float, default=0.0, nullable=False)
    item_condition = Column(String(32), default="UNKNOWN", nullable=False) # SELLABLE, DAMAGED, DEFECTIVE, UNKNOWN
    restocked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    batch = relationship("SalesImportBatch", back_populates="returns")
    order = relationship("Order", primaryjoin="foreign(ReturnRecord.order_id) == Order.id", back_populates="return_records")
    product = relationship("Product")


class AdReportRecord(Base):
    """Marketplace advertising campaign performance record."""
    __tablename__ = "ad_reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_id = Column(String(36), ForeignKey("sales_import_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    campaign_id = Column(String(64), nullable=False, index=True)
    campaign_name = Column(String(128), nullable=False)
    report_date = Column(Date, nullable=False, index=True)
    spend = Column(Float, default=0.0, nullable=False)
    attributed_sales = Column(Float, default=0.0, nullable=False)
    clicks = Column(Integer, default=0, nullable=False)
    impressions = Column(Integer, default=0, nullable=False)
    conversions = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    batch = relationship("SalesImportBatch", back_populates="ad_reports")


class BusinessReport(Base):
    """Archived weekly and monthly business intelligence reports."""
    __tablename__ = "business_reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    report_type = Column(String(32), nullable=False, index=True) # WEEKLY, MONTHLY, CUSTOM
    period_start = Column(Date, nullable=False, index=True)
    period_end = Column(Date, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    summary_metrics = Column(JSON, nullable=False) # Orders, revenue, returns, profit, margin
    content_json = Column(JSON, nullable=False) # Detailed tables & breakdowns
    recommendations = Column(JSON, default=list)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class InventoryForecast(Base):
    """Sales velocity and inventory reorder forecasts per SKU/product."""
    __tablename__ = "inventory_forecasts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    variant_id = Column(String(36), ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=True, index=True)
    forecast_date = Column(Date, nullable=False, index=True)
    current_stock = Column(Integer, default=0, nullable=False)
    avg_daily_sales = Column(Float, default=0.0, nullable=False)
    stock_cover_days = Column(Float, default=0.0, nullable=False)
    reorder_point = Column(Integer, default=0, nullable=False)
    suggested_reorder_qty = Column(Integer, default=0, nullable=False)
    estimated_stockout_date = Column(Date, nullable=True)
    recommendation_status = Column(String(32), default="STOCK_SUFFICIENT", nullable=False, index=True)
    # RESTOCK_IMMEDIATELY, RESTOCK_SOON, STOCK_SUFFICIENT, SLOW_MOVING, EXCESS_STOCK, REVIEW_DISCONTINUE
    created_at = Column(DateTime, default=utc_now, nullable=False)

    product = relationship("Product")
    variant = relationship("ProductVariant")
