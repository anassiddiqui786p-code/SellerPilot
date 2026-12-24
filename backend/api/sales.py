"""
SellerPilot AI - Sales Intelligence & Settlement API Router
Endpoints for CSV/XLSX imports, sales metrics, reconciliation, returns, velocity, and reports.
"""

from typing import List, Dict, Any, Optional
import os
import shutil
import tempfile
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from backend.database import get_db
from backend.models.sales import SalesImportBatch, Order, SettlementRecord, SettlementLineItem
from backend.models.product import Product, ProductVariant
from backend.schemas.sales import (
    ImportPreviewRequest,
    ImportPreviewResponse,
    ImportConfirmRequest,
    SalesImportBatchResponse,
    SalesOverviewResponse,
    ProductPerformanceItem,
    ReconciliationItem,
    ReconciliationSummaryResponse,
    UpdateDisputeRequest,
    ReturnAnalyticsResponse,
    InventoryForecastItem,
    BusinessReportResponse,
)
from backend.services.sales_importer import SalesDataImporter
from backend.services.settlement_reconciler import SettlementReconciler
from backend.services.return_analytics import ReturnAnalyticsService
from backend.services.sales_velocity_service import SalesVelocityService
from backend.services.report_generator import BusinessReportGenerator

router = APIRouter(prefix="/sales", tags=["Sales Intelligence"])

# In-memory temporary upload tracker: token -> temp_file_path
_TEMP_UPLOADS: Dict[str, Dict[str, Any]] = {}


@router.post("/upload")
async def upload_sales_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Accept CSV or XLSX file, perform safety checks, auto-detect report type,
    and return an initial preview with column mapping suggestions and a preview token.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise HTTPException(status_code=400, detail="Only .csv and .xlsx files are supported")

    # Save to a temporary file
    temp_dir = tempfile.gettempdir()
    temp_path = os.path.join(temp_dir, f"sellerpilot_upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    importer = SalesDataImporter(db)
    try:
        preview = importer.generate_preview(file_path=temp_path, file_name=file.filename)
        # Store temporary file path for confirmation step
        _TEMP_UPLOADS[preview["preview_token"]] = {
            "temp_path": temp_path,
            "file_name": file.filename,
        }
        return preview
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise HTTPException(status_code=400, detail=f"Failed to process file: {str(e)}")


@router.post("/preview", response_model=ImportPreviewResponse)
async def update_preview(
    preview_token: str = Query(...),
    req: ImportPreviewRequest = ...,
    db: Session = Depends(get_db),
):
    """Regenerate preview with custom column mapping overrides."""
    upload_info = _TEMP_UPLOADS.get(preview_token)
    if not upload_info or not os.path.exists(upload_info["temp_path"]):
        raise HTTPException(status_code=404, detail="Upload session expired. Please re-upload the file.")

    importer = SalesDataImporter(db)
    try:
        preview = importer.generate_preview(
            file_path=upload_info["temp_path"],
            file_name=upload_info["file_name"],
            user_mapping=req.column_mapping,
            forced_report_type=req.report_type,
        )
        # Refresh token mapping
        _TEMP_UPLOADS[preview["preview_token"]] = upload_info
        return preview
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Preview generation failed: {str(e)}")


@router.post("/confirm", response_model=SalesImportBatchResponse)
async def confirm_import(
    req: ImportConfirmRequest,
    db: Session = Depends(get_db),
):
    """Commit the imported dataset into normalized tables with duplicate detection and BOM stock sync."""
    upload_info = _TEMP_UPLOADS.get(req.preview_token)
    if not upload_info or not os.path.exists(upload_info["temp_path"]):
        raise HTTPException(status_code=404, detail="Upload session expired. Please re-upload the file.")

    importer = SalesDataImporter(db)
    try:
        batch = importer.execute_import(
            preview_token=req.preview_token,
            report_type=req.report_type,
            column_mapping=req.column_mapping,
        )
        # Clean up temporary file
        try:
            os.remove(upload_info["temp_path"])
            del _TEMP_UPLOADS[req.preview_token]
        except Exception:
            pass

        return batch
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Import execution failed: {str(e)}")


@router.get("/batches", response_model=List[SalesImportBatchResponse])
def get_import_batches(
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """List recent import batches."""
    batches = db.execute(
        select(SalesImportBatch).order_by(desc(SalesImportBatch.created_at)).limit(limit)
    ).scalars().all()
    return batches


@router.get("/overview", response_model=SalesOverviewResponse)
def get_sales_overview(
    period: str = Query("30d", pattern="^(7d|30d|90d|all)$"),
    db: Session = Depends(get_db),
):
    """Aggregate dashboard overview KPIs with strict financial and rate calculations."""
    query = select(Order)
    if period == "7d":
        query = query.filter(Order.order_date >= date.today() - timedelta(days=7))
        period_label = "Last 7 Days"
    elif period == "30d":
        query = query.filter(Order.order_date >= date.today() - timedelta(days=30))
        period_label = "Last 30 Days"
    elif period == "90d":
        query = query.filter(Order.order_date >= date.today() - timedelta(days=90))
        period_label = "Last 90 Days"
    else:
        period_label = "All Time"

    orders = db.execute(query).scalars().all()

    total_orders = len(orders)
    total_units = sum(o.quantity for o in orders)
    delivered = sum(1 for o in orders if o.order_status == "DELIVERED")
    pending = sum(1 for o in orders if o.order_status in ("PENDING", "SHIPPED"))
    cancelled = sum(1 for o in orders if o.order_status == "CANCELLED")
    returns = sum(1 for o in orders if o.order_status in ("CUSTOMER_RETURN", "CUSTOMER_RETURNED"))
    rto = sum(1 for o in orders if o.order_status in ("COURIER_RTO", "RTO"))

    gross_sales = sum(o.selling_price for o in orders)
    realized_sales = sum(o.realized_revenue for o in orders)
    est_profit = sum(o.estimated_profit for o in orders)

    # Actual settlements received in this period
    settlement_query = select(func.sum(SettlementLineItem.net_amount))
    if period == "7d":
        settlement_query = settlement_query.filter(SettlementLineItem.transaction_date >= date.today() - timedelta(days=7))
    elif period == "30d":
        settlement_query = settlement_query.filter(SettlementLineItem.transaction_date >= date.today() - timedelta(days=30))
    elif period == "90d":
        settlement_query = settlement_query.filter(SettlementLineItem.transaction_date >= date.today() - timedelta(days=90))

    actual_settlement = db.execute(settlement_query).scalar() or 0.0

    # Denominators
    deliv_eligible = delivered + returns
    cust_return_rate = round((returns / deliv_eligible * 100), 2) if deliv_eligible > 0 else 0.0
    dispatched = total_orders - cancelled
    rto_rate = round((rto / dispatched * 100), 2) if dispatched > 0 else 0.0
    cancellation_rate = round((cancelled / total_orders * 100), 2) if total_orders > 0 else 0.0

    return {
        "total_orders": total_orders,
        "total_units": total_units,
        "delivered_orders": delivered,
        "pending_orders": pending,
        "cancelled_orders": cancelled,
        "customer_returns": returns,
        "courier_rto": rto,
        "gross_sales": round(gross_sales, 2),
        "realized_sales": round(realized_sales, 2),
        "actual_settlement_received": round(actual_settlement, 2),
        "estimated_operating_profit": round(est_profit, 2),
        "actual_operating_profit": None, # Provided when all orders are fully reconciled
        "customer_return_rate": cust_return_rate,
        "rto_rate": rto_rate,
        "cancellation_rate": cancellation_rate,
        "data_completeness_pct": 100.0 if total_orders > 0 else 0.0,
        "period_label": period_label,
    }


@router.get("/performance", response_model=List[ProductPerformanceItem])
def get_product_performance(
    period: str = Query("30d", pattern="^(7d|30d|90d|all)$"),
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Return product and variant level sales performance breakdown."""
    query = select(Order)
    if period == "7d":
        query = query.filter(Order.order_date >= date.today() - timedelta(days=7))
    elif period == "30d":
        query = query.filter(Order.order_date >= date.today() - timedelta(days=30))
    elif period == "90d":
        query = query.filter(Order.order_date >= date.today() - timedelta(days=90))

    orders = db.execute(query).scalars().all()

    sku_map: Dict[str, Dict[str, Any]] = {}
    for o in orders:
        sku = o.variant_sku or "UNASSIGNED"
        if sku not in sku_map:
            sku_map[sku] = {
                "product_id": o.product_id,
                "product_name": o.product_name,
                "sku": sku,
                "category": "Women's Innerwear",
                "orders": 0,
                "units_sold": 0,
                "delivered": 0,
                "returns": 0,
                "rto": 0,
                "revenue": 0.0,
                "purchase_cost": 0.0,
                "logistics_cost": 0.0,
                "other_costs": 0.0,
                "profit": 0.0,
            }

        s = sku_map[sku]
        s["orders"] += 1
        s["units_sold"] += o.quantity
        s["revenue"] += o.realized_revenue
        s["purchase_cost"] += o.purchase_cost
        s["logistics_cost"] += o.forward_shipping_fee or 65.0
        s["other_costs"] += 15.0 # Packaging & GST
        s["profit"] += o.estimated_profit

        if o.order_status == "DELIVERED":
            s["delivered"] += 1
        elif o.order_status in ("CUSTOMER_RETURN", "CUSTOMER_RETURNED"):
            s["returns"] += 1
        elif o.order_status in ("COURIER_RTO", "RTO"):
            s["rto"] += 1

    items = []
    for s in sku_map.values():
        margin = round((s["profit"] / s["revenue"] * 100), 2) if s["revenue"] > 0 else 0.0
        deliv_el = s["delivered"] + s["returns"]
        ret_rate = round((s["returns"] / deliv_el * 100), 2) if deliv_el > 0 else 0.0

        items.append({
            "product_id": s["product_id"],
            "product_name": s["product_name"],
            "sku": s["sku"],
            "category": s["category"],
            "orders": s["orders"],
            "units_sold": s["units_sold"],
            "delivered": s["delivered"],
            "returns": s["returns"],
            "rto": s["rto"],
            "revenue": round(s["revenue"], 2),
            "purchase_cost": round(s["purchase_cost"], 2),
            "logistics_cost": round(s["logistics_cost"], 2),
            "other_costs": round(s["other_costs"], 2),
            "profit": round(s["profit"], 2),
            "margin_pct": margin,
            "return_rate_pct": ret_rate,
        })

    return sorted(items, key=lambda x: x["revenue"], reverse=True)


@router.get("/reconciliation/summary", response_model=ReconciliationSummaryResponse)
def get_reconciliation_summary(db: Session = Depends(get_db)):
    """Summary of settlement reconciliation, variance breakdown, and recoverable taxes."""
    reconciler = SettlementReconciler(db)
    return reconciler.get_reconciliation_summary()


@router.get("/reconciliation/items", response_model=List[ReconciliationItem])
def get_reconciliation_items(
    status: Optional[str] = Query(None),
    dispute_status: Optional[str] = Query(None),
    limit: int = Query(200, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List reconciled settlement line items with variance indicators and dispute workflow state."""
    reconciler = SettlementReconciler(db)
    return reconciler.get_reconciliation_items(status=status, dispute_status=dispute_status, limit=limit, offset=offset)


@router.put("/reconciliation/items/{item_id}/dispute")
def update_item_dispute(
    item_id: str,
    req: UpdateDisputeRequest,
    db: Session = Depends(get_db),
):
    """Update dispute status and notes for a settlement line item."""
    reconciler = SettlementReconciler(db)
    try:
        updated = reconciler.update_dispute(item_id, req.dispute_status, req.dispute_notes)
        if not updated:
            raise HTTPException(status_code=404, detail="Settlement line item not found")
        return {"status": "SUCCESS", "id": item_id, "dispute_status": updated.dispute_status}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reconciliation/audit")
def run_reconciliation_audit(db: Session = Depends(get_db)):
    """Run an on-demand audit recalculating expected net payouts using Phase 3 pricing logic."""
    reconciler = SettlementReconciler(db)
    return reconciler.run_reconciliation_audit()


@router.get("/returns", response_model=ReturnAnalyticsResponse)
def get_return_analytics(
    product_id: Optional[str] = None,
    category: Optional[str] = None,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Return quality analytics with exact mathematical denominators and low-sample guards."""
    service = ReturnAnalyticsService(db)
    return service.get_return_analytics(product_id=product_id, category=category, days=days)


@router.get("/velocity", response_model=List[InventoryForecastItem])
def get_inventory_velocity(
    analysis_days: int = Query(30, ge=7, le=90),
    lead_time_days: int = Query(7, ge=1, le=60),
    safety_stock: int = Query(10, ge=0, le=500),
    db: Session = Depends(get_db),
):
    """Get sales velocity, stock cover days, reorder points, and restock urgency for all variants."""
    service = SalesVelocityService(db)
    return service.calculate_velocity_and_forecasts(
        analysis_days=analysis_days,
        default_lead_time_days=lead_time_days,
        default_safety_stock=safety_stock,
    )


@router.get("/reports", response_model=List[BusinessReportResponse])
def get_business_reports(
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """List generated weekly and monthly executive business performance reports."""
    generator = BusinessReportGenerator(db)
    return generator.list_reports(limit=limit)


@router.post("/reports/generate", response_model=BusinessReportResponse)
def generate_business_report(
    report_type: str = Query("WEEKLY", pattern="^(WEEKLY|MONTHLY)$"),
    db: Session = Depends(get_db),
):
    """Generate a new weekly or monthly business report and persist to database."""
    generator = BusinessReportGenerator(db)
    report = generator.generate_report(report_type=report_type)
    return {
        "id": report.id,
        "report_type": report.report_type,
        "period_start": report.period_start.isoformat(),
        "period_end": report.period_end.isoformat(),
        "title": report.title,
        "summary_metrics": report.summary_metrics,
        "content_json": report.content_json,
        "recommendations": report.recommendations,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/reports/{report_id}/export-csv")
def export_report_csv(
    report_id: str,
    db: Session = Depends(get_db),
):
    """Download executive performance report as CSV."""
    generator = BusinessReportGenerator(db)
    try:
        csv_data = generator.export_report_csv(report_id)
        return PlainTextResponse(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=sellerpilot_report_{report_id[:8]}.csv"},
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
