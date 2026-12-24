"""
SellerPilot AI - Phase 5 Comprehensive Integration, Security & Release Test Suite
Covers:
1. Backup archive creation, manifest SHA-256 verification, and disaster recovery restoration with safety snapshot.
2. Protection against corrupted backup archives and PIN authorization enforcement.
3. Daily operational checklist evaluation, task severity categorization, and acknowledgment workflow.
4. Purchase order creation, single-explicit inwarding, stock ledger immutability, and over-receipt prevention.
5. Historical cost change invariance (Product purchase cost edits never rewrite historical Order costs).
6. Security defenses: CSV formula injection sanitization (CWE-1236) and path traversal prevention (CWE-22).
7. System diagnostics, SQLite WAL mode, PRAGMA integrity check, and operational dashboard KPI aggregation.
"""

import os
import zipfile
import json
import uuid
import pytest
from pathlib import Path
from datetime import date, datetime, timezone
from fastapi import HTTPException

from backend.config import settings
from backend.database import SessionLocal
from backend.models.product import Product, ProductVariant
from backend.models.sales import Order
from backend.models.inventory import StockMovement
from backend.models.system import OwnerAuth
from backend.services.backup_service import BackupService
from backend.services.operations_service import OperationsService
from backend.services.system_diagnostics import SystemDiagnosticsService
from backend.core.security import (
    sanitize_formula_injection,
    sanitize_csv_row,
    validate_safe_path,
    verify_owner_pin,
    setup_owner_pin,
)


def test_backup_and_disaster_recovery_workflow():
    """Verifies complete backup lifecycle: creation, manifest verification, and safe restoration."""
    from backend.database import SessionLocal
    from backend.models.system import OwnerAuth
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()
    finally:
        db.close()

    svc = BackupService()
    
    # 1. Create backup
    backup_meta = svc.create_backup(notes="Automated Phase 5 Test Backup")
    assert backup_meta["status"] == "VALID"
    assert backup_meta["size_bytes"] > 0
    assert "backup_" in backup_meta["backup_id"]
    zip_path = Path(backup_meta["file_path"])
    assert zip_path.exists()

    # 2. Verify archive contents and SHA-256 manifest
    verify_res = svc.verify_backup(backup_meta["backup_id"])
    assert verify_res["valid"] is True
    assert len(verify_res["discrepancies"]) == 0
    assert verify_res["manifest"]["app_name"] == "SellerPilot AI"
    assert "database/sellerpilot.db" in [f"database/{verify_res['manifest']['database']['filename']}"]

    # 3. Test PIN verification on restore before PIN configured -> blocked
    with pytest.raises(HTTPException) as exc_info:
        svc.restore_backup(backup_meta["backup_id"], owner_pin="1234")
    assert exc_info.value.status_code == 403
    assert "OWNER_PIN_NOT_CONFIGURED" in str(exc_info.value.detail)

    # Configure personal Owner PIN securely (6 numeric digits)
    setup_owner_pin(pin="839201", pin_confirm="839201")

    # Test wrong PIN rejection
    with pytest.raises(HTTPException) as exc_info:
        svc.restore_backup(backup_meta["backup_id"], owner_pin="WRONG_PIN")
    assert exc_info.value.status_code == 403
    assert "INVALID_PIN" in str(exc_info.value.detail)

    # 4. Safe restoration with correct configured personal PIN
    restore_res = svc.restore_backup(backup_meta["backup_id"], owner_pin="839201")
    assert restore_res["success"] is True
    assert "pre_restore_" in restore_res["pre_restore_snapshot"]
    
    # Verify pre-restore snapshot was generated
    snapshot_path = settings.BACKUPS_DIR / restore_res["pre_restore_snapshot"]
    assert snapshot_path.exists()

    # Clean up test backup and snapshot
    try:
        os.remove(zip_path)
        os.remove(snapshot_path)
    except Exception:
        pass


def test_corrupted_backup_archive_rejection():
    """Verifies that a tampered or corrupted backup archive is rejected before restoration."""
    svc = BackupService()
    
    # Create valid backup first
    meta = svc.create_backup(notes="Tamper Test Backup")
    zip_path = Path(meta["file_path"])
    
    # Tamper with the zip file (corrupt bytes)
    corrupted_zip_path = settings.BACKUPS_DIR / f"corrupted_{zip_path.name}"
    with open(zip_path, "rb") as f_in:
        content = f_in.read()
    
    # Overwrite middle bytes
    tampered_content = content[:500] + b"CORRUPTED_PAYLOAD_TAMPERED" + content[600:]
    with open(corrupted_zip_path, "wb") as f_out:
        f_out.write(tampered_content)

    # Verification must fail or return valid=False
    chk = svc.verify_backup(corrupted_zip_path.name)
    assert chk["valid"] is False

    # Restoration must be blocked due to corruption (with valid PIN)
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()
    finally:
        db.close()
    setup_owner_pin(pin="839201", pin_confirm="839201")
    with pytest.raises(HTTPException) as exc_info:
        svc.restore_backup(corrupted_zip_path.name, owner_pin="839201")
    assert exc_info.value.status_code == 400

    # Cleanup
    try:
        os.remove(zip_path)
        os.remove(corrupted_zip_path)
    except Exception:
        pass


def test_daily_operational_checklist_and_acknowledgment(client):
    """Verifies that operational checklist identifies actionable tasks and processes acknowledgments."""
    db = SessionLocal()
    uid = uuid.uuid4().hex[:6]
    sku = f"TEST-PANTY-CHK-{uid}"
    v_sku = f"{sku}-M"
    prod = None
    try:
        # Create a zero-stock variant to trigger CRITICAL alert
        prod = Product(
            sku=sku,
            title="Operational Test Hipster Brief",
            category="Women Innerwear",
            sub_category="Women's Briefs & Panties",
            fabric="Cotton Elastane",
            padding_type="Non-Padded",
            wire_type="Non-Wired",
            target_mrp=199.0,
            multipack_count=1,
            purchase_cost=42.0,
            status="ACTIVE"
        )
        db.add(prod)
        db.flush()

        v = ProductVariant(
            product_id=prod.id,
            variant_sku=v_sku,
            size="M",
            color="Black",
            stock_quantity=0, # Stockout!
            low_stock_threshold=20
        )
        db.add(v)
        db.commit()

        # Query checklist API
        res = client.get("/api/operations/checklist")
        assert res.status_code == 200
        data = res.json()
        assert data["total_tasks"] >= 1
        
        stockout_task = next((t for t in data["tasks"] if t["id"] == f"stock_zero_{v.id}"), None)
        assert stockout_task is not None
        assert stockout_task["severity"] == "CRITICAL"
        assert stockout_task["category"] == "INVENTORY"
        assert stockout_task["is_acknowledged"] is False

        # Acknowledge the task
        ack_res = client.post("/api/operations/checklist/ack", json={"item_id": stockout_task["id"], "notes": "PO placed"})
        assert ack_res.status_code == 200
        assert ack_res.json()["success"] is True

        # Verify it now shows as acknowledged
        res_after = client.get("/api/operations/checklist")
        task_after = next((t for t in res_after.json()["tasks"] if t["id"] == f"stock_zero_{v.id}"), None)
        assert task_after["is_acknowledged"] is True

        # Reset checklist
        reset_res = client.post("/api/operations/checklist/reset")
        assert reset_res.status_code == 200

    finally:
        if prod:
            try:
                db.delete(prod)
                db.commit()
            except Exception:
                pass
        db.close()


def test_purchase_order_creation_and_goods_receipt_workflow(client):
    """
    Verifies purchase order lifecycle:
    - Creation does NOT inflate inventory.
    - Physical goods receipt atomically increases inventory.
    - Prevents over-receiving beyond ordered quantity.
    """
    db = SessionLocal()
    uid = uuid.uuid4().hex[:6]
    sku = f"TEST-PO-GARMENT-{uid}"
    v_sku = f"{sku}-L"
    po_number = f"PO-TEST-{uid}"
    prod = None
    try:
        # Create test variant
        prod = Product(
            sku=sku,
            title="PO Test Modal Cotton Panty",
            category="Women Innerwear",
            sub_category="Women's Briefs & Panties",
            fabric="Modal Cotton",
            padding_type="Non-Padded",
            wire_type="Non-Wired",
            target_mrp=249.0,
            multipack_count=1,
            purchase_cost=40.0,
            status="ACTIVE"
        )
        db.add(prod)
        db.flush()

        variant = ProductVariant(
            product_id=prod.id,
            variant_sku=v_sku,
            size="L",
            color="Navy",
            stock_quantity=10, # Initial stock
            low_stock_threshold=15
        )
        db.add(variant)
        db.commit()

        initial_stock = variant.stock_quantity

        # 1. Create Purchase Order (100 units @ Rs 38.00)
        po_payload = {
            "po_number": po_number,
            "items": [
                {"variant_id": variant.id, "ordered_quantity": 100, "unit_cost": 38.0}
            ],
            "notes": "Test supplier order"
        }
        create_res = client.post("/api/operations/purchase-orders", json=po_payload)
        assert create_res.status_code == 201
        po_data = create_res.json()
        assert po_data["status"] == "ORDERED"
        assert po_data["total_amount"] == 3800.0

        # Verify stock has NOT increased yet
        db.refresh(variant)
        assert variant.stock_quantity == initial_stock

        # 2. Over-receipt attempt (attempting to receive 150 units on 100 ordered)
        over_receive_payload = {
            "received_items": [{"variant_id": variant.id, "received_quantity": 150}],
            "invoice_number": "INV-OVER-01"
        }
        bad_rec = client.post(f"/api/operations/purchase-orders/{po_data['id']}/receive", json=over_receive_payload)
        assert bad_rec.status_code == 400
        assert "remaining" in bad_rec.json()["detail"].lower()

        # 3. Valid partial goods receipt (60 units received)
        partial_payload = {
            "received_items": [{"variant_id": variant.id, "received_quantity": 60}],
            "invoice_number": "CHALLAN-2026-PARTIAL"
        }
        partial_res = client.post(f"/api/operations/purchase-orders/{po_data['id']}/receive", json=partial_payload)
        assert partial_res.status_code == 200
        assert partial_res.json()["status"] == "PARTIALLY_RECEIVED"

        # Verify stock incremented by exactly 60
        db.refresh(variant)
        assert variant.stock_quantity == initial_stock + 60

        # Verify StockMovement ledger entry
        mov = db.execute(
            StockMovement.__table__.select().filter_by(reference_id=po_number, movement_type="INWARD")
        ).fetchone()
        assert mov is not None
        assert mov.quantity == 60

        # 4. Complete remaining 40 units
        final_payload = {
            "received_items": [{"variant_id": variant.id, "received_quantity": 40}],
            "invoice_number": "CHALLAN-2026-FINAL"
        }
        final_res = client.post(f"/api/operations/purchase-orders/{po_data['id']}/receive", json=final_payload)
        assert final_res.status_code == 200
        assert final_res.json()["status"] == "RECEIVED"

        # Final stock check
        db.refresh(variant)
        assert variant.stock_quantity == initial_stock + 100

        # 5. Subsequent receipt on already fulfilled PO must be rejected
        dup_res = client.post(f"/api/operations/purchase-orders/{po_data['id']}/receive", json=final_payload)
        assert dup_res.status_code == 409

    finally:
        if prod:
            try:
                db.delete(prod)
                db.commit()
            except Exception:
                pass
        db.close()


def test_cost_change_historical_invariance(client):
    """
    Verifies that changing current Product.purchase_cost updates the master product,
    but all historical Order records preserve their original purchase cost basis.
    """
    db = SessionLocal()
    uid = uuid.uuid4().hex[:6]
    sku = f"TEST-COST-INVAR-{uid}"
    prod = None
    try:
        # Create product with purchase cost Rs 35
        prod = Product(
            sku=sku,
            title="Cost Invariance Hipster Brief",
            category="Women Innerwear",
            sub_category="Women's Briefs & Panties",
            fabric="Cotton",
            padding_type="Non-Padded",
            wire_type="Non-Wired",
            target_mrp=299.0,
            multipack_count=1,
            purchase_cost=35.0,
            status="ACTIVE"
        )
        db.add(prod)
        db.flush()

        # Create historical order recorded at purchase cost Rs 35.0
        historical_order = Order(
            sub_order_id=f"ORD-HIST-COST-{uid}",
            product_id=prod.id,
            variant_sku=f"{sku}-S",
            product_name=prod.title,
            quantity=2,
            order_date=date(2026, 8, 1),
            order_status="DELIVERED",
            selling_price=299.0,
            realized_revenue=299.0,
            purchase_cost=70.0, # 2 * 35.0
            estimated_profit=110.0
        )
        db.add(historical_order)
        db.commit()

        # Update product purchase cost via API to Rs 48.0 (e.g. yarn price increase)
        update_res = client.put(f"/api/products/{prod.id}", json={
            "title": prod.title,
            "sub_category": prod.sub_category,
            "fabric": prod.fabric,
            "purchase_cost": 48.0
        })
        assert update_res.status_code == 200
        assert update_res.json()["purchase_cost"] == 48.0

        # Confirm historical order is strictly UNTOUCHED
        db.refresh(historical_order)
        assert historical_order.purchase_cost == 70.0
        assert historical_order.realized_revenue == 299.0
        assert historical_order.estimated_profit == 110.0

    finally:
        if prod:
            try:
                db.delete(prod)
                db.commit()
            except Exception:
                pass
        db.close()


def test_formula_injection_sanitization():
    """Verifies that formulas are sanitized to prevent CSV Injection (CWE-1236)."""
    # Individual formulas
    assert sanitize_formula_injection("=SUM(1,2)") == "'=SUM(1,2)"
    assert sanitize_formula_injection("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert sanitize_formula_injection("-2+3") == "'-2+3"
    assert sanitize_formula_injection("@SUM(A1:A5)") == "'@SUM(A1:A5)"
    assert sanitize_formula_injection("\talert(1)") == "'\talert(1)"
    
    # Safe text remains unaffected
    assert sanitize_formula_injection("Cotton Brief") == "Cotton Brief"
    assert sanitize_formula_injection(123) == 123
    assert sanitize_formula_injection(49.99) == 49.99

    # Row sanitization
    row = ["SKU-001", "=2+2", "Safe Name", "@malicious"]
    sanitized = sanitize_csv_row(row)
    assert sanitized[0] == "SKU-001"
    assert sanitized[1] == "'=2+2"
    assert sanitized[2] == "Safe Name"
    assert sanitized[3] == "'@malicious"


def test_path_traversal_prevention():
    """Verifies that path traversal attacks outside allowed directories are blocked (CWE-22)."""
    base_dir = settings.DATA_DIR

    # Valid relative path inside base_dir
    safe = validate_safe_path(base_dir, "images/sample.jpg")
    assert safe == (base_dir / "images" / "sample.jpg").resolve()

    # Traversal attack attempts
    with pytest.raises(HTTPException) as exc_1:
        validate_safe_path(base_dir, "../../../Windows/System32/calc.exe")
    assert exc_1.value.status_code == 400

    with pytest.raises(HTTPException) as exc_2:
        validate_safe_path(base_dir, "..\\..\\sensitive.txt")
    assert exc_2.value.status_code == 400


def test_system_diagnostics_and_integrity_check(client):
    """Verifies /api/system/diagnostics, integrity check, and dashboard overview endpoints."""
    # 1. System Diagnostics
    diag_res = client.get("/api/system/diagnostics")
    assert diag_res.status_code == 200
    diag = diag_res.json()
    assert diag["app_name"] == "SellerPilot AI"
    assert diag["app_version"] in ("1.0.1", "1.0.2")
    assert diag["status"] in ["HEALTHY", "DEGRADED"]
    assert diag["database"]["journal_mode"] == "WAL"
    assert diag["database"]["foreign_keys"] == "ON"
    assert diag["database"]["is_healthy"] is True
    assert "products" in diag["table_record_counts"]

    # 2. SQLite PRAGMA Integrity Check
    integ_res = client.get("/api/system/integrity-check")
    assert integ_res.status_code == 200
    assert integ_res.json()["status"] == "ok"
    assert "ok" in integ_res.json()["messages"]

    # 3. Database Vacuum & WAL Checkpoint
    vac_res = client.post("/api/system/vacuum")
    assert vac_res.status_code == 200
    assert vac_res.json()["success"] is True

    # 4. Packaging Config
    pkg_res = client.get("/api/operations/packaging-config")
    assert pkg_res.status_code == 200
    pkg_data = pkg_res.json()
    assert "polybag" in pkg_data["components"]
    assert pkg_data["logistics"]["forward_shipping"] == 65.0

    # 5. Dashboard Summary
    dash_res = client.get("/api/operations/dashboard")
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert "products" in dash
    assert "inventory" in dash
    assert "sales" in dash
    assert "financials" in dash
    assert "checklist_summary" in dash
