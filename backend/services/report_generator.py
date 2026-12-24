"""
SellerPilot AI - Business Report Generator
Generates comprehensive Weekly and Monthly Business Performance Reports
with distinct flagging of actual vs estimated figures, CSV/JSON export,
and AI-recommended priority checklists.
"""

from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta, timezone
import io
import csv
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from backend.models.sales import Order, SettlementLineItem, ReturnRecord, BusinessReport
from backend.models.product import Product
from backend.services.return_analytics import ReturnAnalyticsService
from backend.services.settlement_reconciler import SettlementReconciler
from backend.core.security import sanitize_csv_row


class BusinessReportGenerator:
    def __init__(self, db: Session):
        self.db = db
        self.return_service = ReturnAnalyticsService(db)
        self.reconciler = SettlementReconciler(db)

    def generate_report(self, report_type: str = "WEEKLY", reference_date: Optional[date] = None) -> BusinessReport:
        """
        Generate and persist a business report (WEEKLY or MONTHLY).
        Strictly flags actual settled payouts versus estimated metrics.
        """
        ref = reference_date or date.today()
        if report_type.upper() == "WEEKLY":
            period_start = ref - timedelta(days=7)
            period_end = ref
            title = f"Weekly Business Performance Report ({period_start.strftime('%d %b')} - {period_end.strftime('%d %b %Y')})"
        else:
            report_type = "MONTHLY"
            period_start = ref - timedelta(days=30)
            period_end = ref
            title = f"Monthly Executive Performance Report ({period_start.strftime('%d %b')} - {period_end.strftime('%d %b %Y')})"

        # Query orders in date range
        orders = self.db.execute(
            select(Order).filter(Order.order_date >= period_start, Order.order_date <= period_end)
        ).scalars().all()

        total_orders = len(orders)
        total_units = sum(o.quantity for o in orders)
        delivered_orders = [o for o in orders if o.order_status == "DELIVERED"]
        rto_orders = [o for o in orders if o.order_status in ("COURIER_RTO", "RTO")]
        return_orders = [o for o in orders if o.order_status in ("CUSTOMER_RETURN", "CUSTOMER_RETURNED")]
        cancelled_orders = [o for o in orders if o.order_status == "CANCELLED"]

        gross_sales = round(sum(o.selling_price for o in orders), 2)
        realized_sales = round(sum(o.realized_revenue for o in orders), 2)
        est_profit = round(sum(o.estimated_profit for o in orders), 2)

        # Query actual settlements for the period
        settlement_items = self.db.execute(
            select(SettlementLineItem).filter(
                SettlementLineItem.transaction_date >= period_start,
                SettlementLineItem.transaction_date <= period_end,
            )
        ).scalars().all()

        actual_settlement_sum = round(sum(s.net_amount for s in settlement_items), 2)
        actual_tcs = round(sum(s.tcs_deducted for s in settlement_items), 2)
        actual_tds = round(sum(s.tds_deducted for s in settlement_items), 2)

        # Denominators
        delivered_eligible = len(delivered_orders) + len(return_orders)
        cust_return_rate = round(len(return_orders) / delivered_eligible * 100, 2) if delivered_eligible > 0 else 0.0
        dispatched_count = len(orders) - len(cancelled_orders)
        rto_rate = round(len(rto_orders) / dispatched_count * 100, 2) if dispatched_count > 0 else 0.0

        # SKU performance analysis for top/bottom performers
        sku_map: Dict[str, Dict[str, Any]] = {}
        for o in orders:
            sku = o.variant_sku or "OTHER"
            if sku not in sku_map:
                sku_map[sku] = {
                    "sku": sku,
                    "product_name": o.product_name,
                    "units": 0,
                    "realized_revenue": 0.0,
                    "estimated_profit": 0.0,
                    "returns": 0,
                }
            sku_map[sku]["units"] += o.quantity
            sku_map[sku]["realized_revenue"] += o.realized_revenue
            sku_map[sku]["estimated_profit"] += o.estimated_profit
            if o.order_status in ("CUSTOMER_RETURN", "CUSTOMER_RETURNED"):
                sku_map[sku]["returns"] += 1

        sorted_skus = sorted(sku_map.values(), key=lambda x: x["estimated_profit"], reverse=True)
        top_performers = sorted_skus[:3]
        underperformers = sorted_skus[-3:] if len(sorted_skus) > 3 else []

        summary_metrics = {
            "total_orders": total_orders,
            "total_units": total_units,
            "delivered_orders": len(delivered_orders),
            "customer_returns": len(return_orders),
            "rto_orders": len(rto_orders),
            "cancelled_orders": len(cancelled_orders),
            "gross_sales": gross_sales,
            "realized_sales": realized_sales,
            "actual_settlement_received": actual_settlement_sum,
            "estimated_operating_profit": est_profit,
            "actual_tcs_recoverable": actual_tcs,
            "actual_tds_recoverable": actual_tds,
            "customer_return_rate_pct": cust_return_rate,
            "rto_rate_pct": rto_rate,
            "has_settled_records": len(settlement_items) > 0,
        }

        recommendations = [
            {
                "priority": "HIGH",
                "area": "Reconciliation",
                "action": f"Review {len([s for s in settlement_items if s.reconciliation_status == 'UNDERPAID'])} underpaid settlement lines for claim filing.",
            },
            {
                "priority": "MEDIUM",
                "area": "Inventory",
                "action": "Replenish core size inventory for top performing SKU: " + (top_performers[0]["sku"] if top_performers else "All"),
            },
            {
                "priority": "MEDIUM",
                "area": "Catalogue Quality",
                "action": f"Ensure size chart is updated to mitigate the {cust_return_rate}% customer return rate.",
            },
        ]

        content_json = {
            "top_performers": top_performers,
            "underperformers": underperformers,
            "summary_metrics": summary_metrics,
            "data_provenance": {
                "orders_source": "SQLite orders table (actual imports)",
                "settlements_source": "SQLite settlement_line_items table (bank reconciled)",
                "tax_treatment": "TCS (0.5%) and TDS (0.1%) separated as recoverable balance sheet assets",
            },
        }

        report = BusinessReport(
            report_type=report_type,
            period_start=period_start,
            period_end=period_end,
            title=title,
            summary_metrics=summary_metrics,
            content_json=content_json,
            recommendations=recommendations,
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report

    def list_reports(self, limit: int = 20) -> List[Dict[str, Any]]:
        """List generated business reports."""
        reports = self.db.execute(
            select(BusinessReport).order_by(desc(BusinessReport.created_at)).limit(limit)
        ).scalars().all()

        return [
            {
                "id": r.id,
                "report_type": r.report_type,
                "period_start": r.period_start.isoformat(),
                "period_end": r.period_end.isoformat(),
                "title": r.title,
                "summary_metrics": r.summary_metrics,
                "content_json": r.content_json,
                "recommendations": r.recommendations,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ]

    def export_report_csv(self, report_id: str) -> str:
        """Export report performance metrics as CSV string."""
        report = self.db.execute(select(BusinessReport).filter_by(id=report_id)).scalar_one_or_none()
        if not report:
            raise ValueError(f"Report not found: {report_id}")

        output = io.StringIO()
        raw_writer = csv.writer(output)
        def write_safe_row(r):
            raw_writer.writerow(sanitize_csv_row(r))

        write_safe_row(["SellerPilot AI - Business Performance Report"])
        write_safe_row(["Title", report.title])
        write_safe_row(["Period", f"{report.period_start} to {report.period_end}"])
        write_safe_row(["Generated At", report.created_at.isoformat()])
        write_safe_row([])

        write_safe_row(["Metric", "Value", "Status"])
        sm = report.summary_metrics or {}
        write_safe_row(["Total Orders", sm.get("total_orders", 0), "Actual"])
        write_safe_row(["Total Units", sm.get("total_units", 0), "Actual"])
        write_safe_row(["Delivered Orders", sm.get("delivered_orders", 0), "Actual"])
        write_safe_row(["Customer Returns", sm.get("customer_returns", 0), "Actual"])
        write_safe_row(["Courier RTO", sm.get("rto_orders", 0), "Actual"])
        write_safe_row(["Gross Sales (INR)", sm.get("gross_sales", 0.0), "Actual"])
        write_safe_row(["Realized Sales (INR)", sm.get("realized_sales", 0.0), "Actual"])
        write_safe_row(["Bank Settlement Received (INR)", sm.get("actual_settlement_received", 0.0), "Reconciled Actual"])
        write_safe_row(["Estimated Operating Profit (INR)", sm.get("estimated_operating_profit", 0.0), "Calculated Model"])
        write_safe_row(["Recoverable TCS Asset (INR)", sm.get("actual_tcs_recoverable", 0.0), "Tax Asset"])
        write_safe_row(["Recoverable TDS Asset (INR)", sm.get("actual_tds_recoverable", 0.0), "Tax Asset"])
        write_safe_row(["Customer Return Rate (%)", sm.get("customer_return_rate_pct", 0.0), "Actual"])
        write_safe_row(["Courier RTO Rate (%)", sm.get("rto_rate_pct", 0.0), "Actual"])
        write_safe_row([])

        # Top performers
        write_safe_row(["Top Performing SKUs"])
        write_safe_row(["SKU", "Product Name", "Units Sold", "Realized Revenue (INR)", "Est Profit (INR)"])
        cj = report.content_json or {}
        for tp in cj.get("top_performers", []):
            write_safe_row([tp.get("sku"), tp.get("product_name"), tp.get("units"), tp.get("realized_revenue"), tp.get("estimated_profit")])

        return output.getvalue()
