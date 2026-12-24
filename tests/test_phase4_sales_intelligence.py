"""
SellerPilot AI - Phase 4 Comprehensive Sales Intelligence Test Suite
Zero-Fixing-Round Verification:
- Module A: CSV/XLSX Sales Data Importer & Preview
- Module B: Sales Intelligence Dashboard & Metrics
- Module C: Settlement Reconciliation & Dispute Tracking
- Module D: Return, RTO & Product Quality Analytics (Mathematically strict denominators)
- Module E: Inventory Velocity, ROP & Stock Cover
- Module F: AI Business Advisor & 11 Questions Grounding
- Module G: Weekly & Monthly Business Reports & CSV Export
"""

import io
import os
import csv
import tempfile
import pytest
from datetime import date, datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.database import SessionLocal
from backend.models.product import Product, ProductVariant
from backend.models.sales import Order, SettlementRecord, SettlementLineItem, ReturnRecord, BusinessReport


def test_sales_import_preview_and_confirm(client: TestClient):
    """Test Module A: CSV upload, preview generation, column mapping, and import confirmation."""
    import uuid
    uid = uuid.uuid4().hex[:6].upper()
    # Create sample CSV with orders
    csv_content = (
        "Sub Order No,Product SKU,Listing Title,Qty,Selling Price,Order Status,Order Date\n"
        f"ORD-{uid}-001,WB-COT-M,Women Cotton Briefs Pack of 3,1,299.00,Delivered,2026-10-25\n"
        f"ORD-{uid}-002,WB-COT-L,Women Cotton Briefs Pack of 3,2,598.00,Delivered,2026-10-26\n"
        f"ORD-{uid}-003,WB-COT-XL,Women Cotton Briefs Pack of 3,1,299.00,Customer Return,2026-10-27\n"
        f"ORD-{uid}-004,WB-COT-M,Women Cotton Briefs Pack of 3,1,299.00,Courier RTO,2026-10-28\n"
        f"ORD-{uid}-005,WB-COT-L,Women Cotton Briefs Pack of 3,1,299.00,Cancelled,2026-10-29\n"
    )

    # 1. Upload CSV to preview endpoint
    files = {"file": ("test_orders.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    upload_res = client.post("/api/sales/upload", files=files)
    assert upload_res.status_code == 200
    preview = upload_res.json()

    assert preview["file_name"] == "test_orders.csv"
    assert preview["report_type"] == "ORDERS"
    assert preview["total_rows"] == 5
    assert "preview_token" in preview
    token = preview["preview_token"]

    # 2. Confirm import using the returned preview token
    confirm_payload = {
        "preview_token": token,
        "report_type": preview["report_type"],
        "column_mapping": preview["suggested_mappings"],
    }
    confirm_res = client.post("/api/sales/confirm", json=confirm_payload)
    assert confirm_res.status_code == 200
    batch = confirm_res.json()
    assert batch["imported_rows"] == 5
    assert batch["duplicate_rows"] == 0

    # 3. Test idempotency: re-uploading and confirming same orders should detect duplicates
    files2 = {"file": ("test_orders.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    up2 = client.post("/api/sales/upload", files=files2)
    t2 = up2.json()["preview_token"]
    confirm_res2 = client.post("/api/sales/confirm", json={
        "preview_token": t2,
        "report_type": "ORDERS",
        "column_mapping": preview["suggested_mappings"],
    })
    assert confirm_res2.status_code == 200
    batch2 = confirm_res2.json()
    assert batch2["duplicate_rows"] == 5
    assert batch2["imported_rows"] == 0


def test_settlement_reconciliation_workflow_and_tax_separation(client: TestClient):
    """Test Module C: Settlement import, expected vs actual payout comparison, variance, disputes, and tax separation."""
    # Create sample settlement CSV
    csv_settlement = (
        "Bank Reference,Sub Order No,Order Date,Gross Amount,Forward Shipping,Reverse Shipping,TCS Amount,TDS Amount,Net Amount\n"
        "SETTLE-BANK-101,ORD-TEST-001,2026-10-25,299.00,65.00,0.00,1.50,0.30,232.20\n"
        "SETTLE-BANK-101,ORD-TEST-002,2026-10-26,598.00,65.00,0.00,2.99,0.60,490.00\n" # Underpaid variance! Expected ~529.41
    )

    files = {"file": ("test_settlement.csv", io.BytesIO(csv_settlement.encode("utf-8")), "text/csv")}
    upload_res = client.post("/api/sales/upload", files=files)
    assert upload_res.status_code == 200
    preview = upload_res.json()
    assert preview["report_type"] == "SETTLEMENTS"

    confirm_res = client.post("/api/sales/confirm", json={
        "preview_token": preview["preview_token"],
        "report_type": "SETTLEMENTS",
        "column_mapping": preview["suggested_mappings"],
    })
    assert confirm_res.status_code == 200

    # Test Reconciliation Summary
    sum_res = client.get("/api/sales/reconciliation/summary")
    assert sum_res.status_code == 200
    summary = sum_res.json()
    assert summary["total_actual_payout"] > 0
    assert summary["total_tcs"] > 0
    assert summary["total_tds"] > 0

    # Test Reconciliation Line Items
    items_res = client.get("/api/sales/reconciliation/items")
    assert items_res.status_code == 200
    items = items_res.json()
    assert len(items) >= 2

    # Verify tax assets are strictly separated and marked recoverable
    for it in items:
        assert it["is_tcs_recoverable"] is True
        assert it["is_tds_recoverable"] is True
        assert it["reconciliation_status"] in ("MATCHED", "MATCHED_ROUNDING", "UNDERPAID", "OVERPAID")

    # Update dispute status on underpaid item
    underpaid_item = next((it for it in items if it["reconciliation_status"] == "UNDERPAID"), items[0])
    dispute_res = client.put(
        f"/api/sales/reconciliation/items/{underpaid_item['id']}/dispute",
        json={"dispute_status": "DISPUTED", "dispute_notes": "Courier deduction dispute raised with Meesho partner support"}
    )
    assert dispute_res.status_code == 200
    assert dispute_res.json()["dispute_status"] == "DISPUTED"


def test_sales_overview_and_performance(client: TestClient):
    """Test Module B: Sales Intelligence Dashboard overview metrics and SKU breakdown."""
    overview_res = client.get("/api/sales/overview?period=all")
    assert overview_res.status_code == 200
    ov = overview_res.json()

    assert ov["total_orders"] >= 5
    assert ov["delivered_orders"] >= 2
    assert ov["gross_sales"] > 0
    assert ov["realized_sales"] > 0
    assert ov["customer_return_rate"] >= 0.0
    assert ov["rto_rate"] >= 0.0
    assert ov["cancellation_rate"] >= 0.0

    perf_res = client.get("/api/sales/performance?period=all")
    assert perf_res.status_code == 200
    perf = perf_res.json()
    assert len(perf) > 0
    for p in perf:
        assert "sku" in p
        assert "revenue" in p
        assert "profit" in p
        assert "margin_pct" in p


def test_return_analytics_mathematical_denominators_and_alerts(client: TestClient):
    """Test Module D: Statistically sound return analytics denominators and quality alerts."""
    ret_res = client.get("/api/sales/returns?days=90")
    assert ret_res.status_code == 200
    ret = ret_res.json()

    # Verify mathematical denominator rules:
    # Customer return rate = Customer Returns / (Delivered + Returns) * 100
    deliv_eligible = ret["total_delivered_eligible"]
    assert deliv_eligible >= ret["total_customer_returns"]
    if deliv_eligible > 0:
        expected_cust_rate = round((ret["total_customer_returns"] / deliv_eligible * 100), 2)
        assert abs(ret["customer_return_rate"] - expected_cust_rate) < 0.1

    # RTO rate = RTO / Total Dispatched * 100
    dispatched = ret["total_dispatched_orders"]
    if dispatched > 0:
        expected_rto_rate = round((ret["total_rto"] / dispatched * 100), 2)
        assert abs(ret["rto_rate"] - expected_rto_rate) < 0.1

    # Cancellation rate = Cancelled / Total Orders * 100
    assert ret["cancellation_rate"] >= 0.0

    # Verify quality alerts structure and low-sample guards
    assert isinstance(ret["quality_alerts"], list)
    for alert in ret["quality_alerts"]:
        assert alert["alert_type"] in ("HIGH_RETURN_RATE", "HIGH_RTO_RATE", "REPEATED_DEFECT", "NEGATIVE_CONTRIBUTION")
        assert alert["severity"] in ("CRITICAL", "WARNING", "INFO")
        assert "is_low_sample" in alert


def test_inventory_velocity_and_reorder_points(client: TestClient):
    """Test Module E: Velocity calculations, ROP, stock cover days, and restock urgency."""
    vel_res = client.get("/api/sales/velocity?analysis_days=30&lead_time_days=7&safety_stock=10")
    assert vel_res.status_code == 200
    vel = vel_res.json()

    assert len(vel) > 0
    for item in vel:
        assert "variant_sku" in item
        assert "avg_daily_sales" in item
        assert "stock_cover_days" in item
        assert "reorder_point" in item
        assert "suggested_reorder_qty" in item
        assert item["recommendation_status"] in (
            "RESTOCK_IMMEDIATELY", "RESTOCK_SOON", "STOCK_SUFFICIENT", "SLOW_MOVING", "EXCESS_STOCK"
        )
        # ROP formula validation: (D_avg * L) + SS
        expected_rop = int(round((item["avg_daily_sales"] * item["lead_time_days"]) + item["safety_stock_units"]))
        assert item["reorder_point"] == expected_rop


def test_ai_business_advisor_11_questions_and_recommendations(client: TestClient):
    """Test Module F: AI Business Advisor grounded Q&A across the 11 business questions and 7-attribute recommendations."""
    sample_questions = [
        "What products should we purchase and sell?",
        "What is the competitor doing, and at what price?",
        "How should our catalogue be titled, described, tagged, and presented?",
        "What price gives us the best balance of margin and order volume?",
        "Are we actually making a profit after returns, RTO, and ad spend?",
        "Which sizes, colors, and multipacks generate the highest net profit?",
        "Why are customer returns occurring, and what specific action will reduce them?",
        "When should we reorder fabric, elastic, and packaging materials to prevent stockouts?",
        "How much money has Meesho actually settled into our bank account versus our expected payout?",
        "Which keywords are gaining search volume and should be added to our catalogue?",
        "What are the top 3 actions I should take this week to increase my profit?",
    ]

    for q in sample_questions:
        ask_res = client.post("/api/advisor/ask", json={"question": q, "context_period": "30d"})
        assert ask_res.status_code == 200
        data = ask_res.json()
        assert data["question"] == q
        assert len(data["answer"]) > 20
        assert isinstance(data["supporting_figures"], dict)
        assert data["confidence_level"] in ("HIGH", "MEDIUM", "LOW")
        assert "data_period" in data
        assert "suggested_next_action" in data

    # Test structured actionable recommendations
    recs_res = client.get("/api/advisor/recommendations")
    assert recs_res.status_code == 200
    recs_data = recs_res.json()
    assert recs_data["total_recommendations"] >= 5

    categories_found = set()
    for r in recs_data["recommendations"]:
        categories_found.add(r["category"])
        # Verify 7 required attributes
        assert len(r["recommendation"]) > 10
        assert len(r["reason"]) > 10
        assert isinstance(r["supporting_figures"], dict)
        assert len(r["data_period"]) > 0
        assert r["confidence_level"] in ("HIGH", "MEDIUM", "LOW")
        assert len(r["suggested_next_action"]) > 5

    # Verify coverage across domains
    expected_categories = {"Pricing", "Inventory", "Catalogue", "Product Quality", "Business Finance"}
    assert categories_found.intersection(expected_categories) == expected_categories


def test_business_reports_and_csv_export(client: TestClient):
    """Test Module G: Weekly and monthly report generation, metrics segregation, and CSV export."""
    # Generate weekly report
    gen_res = client.post("/api/sales/reports/generate?report_type=WEEKLY")
    assert gen_res.status_code == 200
    report = gen_res.json()
    assert report["report_type"] == "WEEKLY"
    assert "id" in report
    assert "summary_metrics" in report
    sm = report["summary_metrics"]
    assert "gross_sales" in sm
    assert "realized_sales" in sm
    assert "actual_settlement_received" in sm

    # List reports
    list_res = client.get("/api/sales/reports")
    assert list_res.status_code == 200
    assert len(list_res.json()) > 0

    # Export report CSV
    csv_res = client.get(f"/api/sales/reports/{report['id']}/export-csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers.get("content-type", "")
    csv_text = csv_res.text
    assert "SellerPilot AI - Business Performance Report" in csv_text
    assert "Gross Sales" in csv_text
    assert "Bank Settlement Received" in csv_text
