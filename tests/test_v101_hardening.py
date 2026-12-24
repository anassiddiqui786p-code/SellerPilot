"""
SellerPilot AI - Version 1.0.1 Final Release Hardening Test Suite
Independent verification for all 5 release blockers:
1. Owner PIN Security: PBKDF2 hash, salt, attempt tracking, lockout enforcement, fresh-install protection.
2. Gemini 2.5 Flash replacement and real authenticated provider verification.
3. GST TCS classification as recoverable credit via GST Electronic Cash Ledger (Form GSTR-8), NOT GSTR-2B.
4. Financial calculations: Net GST liability, separation of output GST from base revenue, zero double subtraction.
5. Settlement reconciliation: Pure marketplace contracted formulas, zero BOM/ad spend contamination, preservation of discrepancies.
"""

import pytest
import secrets
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from backend.main import app
from backend.config import settings
from backend.database import SessionLocal
from backend.models.system import OwnerAuth
from backend.models.sales import Order, SettlementRecord, SettlementLineItem
from backend.core.security import (
    setup_owner_pin,
    verify_owner_pin,
    get_pin_status,
)
from backend.core.tax_compliance import (
    get_gst_tcs_statutory_details,
    get_it_tds_statutory_details,
)
from backend.services.pricing_engine import PricingEngine, PricingInput
from backend.services.settlement_reconciler import SettlementReconciler
from backend.services.system_diagnostics import SystemDiagnosticsService


@pytest.fixture
def client():
    return TestClient(app)


# ==================== 1. OWNER PIN SECURITY ARCHITECTURE ====================

def test_fresh_install_blocks_destructive_operations_when_pin_unconfigured():
    """Fresh install with no PIN configured must safely block protected actions."""
    db = SessionLocal()
    try:
        # Wipe any existing owner auth record to simulate fresh installation
        db.query(OwnerAuth).delete()
        db.commit()

        # Check status
        status = get_pin_status(db=db)
        assert status["is_configured"] is False
        assert status["is_locked"] is False

        # Attempting verify must raise 403 with OWNER_PIN_NOT_CONFIGURED
        with pytest.raises(HTTPException) as exc_info:
            verify_owner_pin("1234", db=db)
        assert exc_info.value.status_code == 403
        assert "OWNER_PIN_NOT_CONFIGURED" in str(exc_info.value.detail)

        # Calling with None or empty PIN must also block
        with pytest.raises(HTTPException) as exc_info2:
            verify_owner_pin(None, db=db)
        assert exc_info2.value.status_code == 403
        assert "OWNER_PIN_NOT_CONFIGURED" in str(exc_info2.value.detail)
    finally:
        db.close()


def test_pin_setup_validation_and_confirmation():
    """PIN setup must require matching confirmation and minimum length."""
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()

        # Mismatch
        with pytest.raises(HTTPException) as exc_1:
            setup_owner_pin(pin="Secret123", pin_confirm="DifferentPin", db=db)
        assert exc_1.value.status_code == 400
        assert "confirmation does not match" in str(exc_1.value.detail).lower()

        # Too short / invalid digits
        with pytest.raises(HTTPException) as exc_2:
            setup_owner_pin(pin="12", pin_confirm="12", db=db)
        assert exc_2.value.status_code == 400
        assert ("between 4 and 32" in str(exc_2.value.detail).lower() or "6 to 16 numeric digits" in str(exc_2.value.detail).lower())

        # Valid setup
        res = setup_owner_pin(pin="849201", pin_confirm="849201", db=db)
        assert res["success"] is True

        # Inspect database record: salted hash only, never plaintext
        record = db.query(OwnerAuth).first()
        assert record is not None
        assert record.pin_hash != "849201"
        assert len(record.pin_hash) == 64 # SHA-256 hex string
        assert len(record.pin_salt) == 32 # 16 bytes hex
        assert record.failed_attempts == 0
        assert record.locked_until is None

        # Verify correct PIN succeeds
        assert verify_owner_pin("849201", db=db) is True
    finally:
        db.close()


def test_pin_lockout_after_five_failed_attempts():
    """5 consecutive failed attempts must trigger a 15-minute lockout."""
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()

        # Setup PIN (6 numeric digits)
        setup_owner_pin(pin="849201", pin_confirm="849201", db=db)

        # Attempts 1 to 4 must fail with remaining count
        for attempt in range(1, 5):
            with pytest.raises(HTTPException) as exc:
                verify_owner_pin("WRONG_PIN", db=db)
            assert exc.value.status_code == 403
            expected_rem = 5 - attempt
            assert f"{expected_rem} attempt(s) remaining" in str(exc.value.detail)

        # 5th attempt must trigger 429 lockout
        with pytest.raises(HTTPException) as exc_5:
            verify_owner_pin("WRONG_PIN", db=db)
        assert exc_5.value.status_code == 429
        assert "PIN_LOCKED_OUT" in str(exc_5.value.detail)

        # Status must report locked out
        status = get_pin_status(db=db)
        assert status["is_locked"] is True
        assert status["lockout_remaining_seconds"] > 800

        # Even correct PIN must be rejected during lockout
        with pytest.raises(HTTPException) as exc_locked:
            verify_owner_pin("849201", db=db)
        assert exc_locked.value.status_code == 429
        assert "PIN_LOCKED_OUT" in str(exc_locked.value.detail)

        # Clean up
        db.query(OwnerAuth).delete()
        db.commit()
    finally:
        db.close()


# ==================== 2. GEMINI 2.5 FLASH & PROVIDER VERIFICATION ====================

def test_gemini_model_configuration_and_retirement():
    """Verifies that gemini-1.5-flash is retired and gemini-2.5-flash is configured."""
    assert settings.GEMINI_MODEL_ID == "gemini-2.5-flash"
    assert "1.5-flash" not in settings.GEMINI_MODEL_ID


def test_ai_provider_never_claims_active_merely_due_to_key():
    """System diagnostics must never report Gemini as ACTIVE without authentication test."""
    db = SessionLocal()
    try:
        svc = SystemDiagnosticsService(db)
        status = svc._check_ai_provider_status()

        gemini_info = status["gemini"]
        assert gemini_info["model"] == "gemini-2.5-flash"

        # When API key is not present or mock, status is NOT_CONFIGURED or CONFIGURED, NOT "ACTIVE"
        if not settings.GEMINI_API_KEY:
            assert gemini_info["status"] == "NOT_CONFIGURED"
        else:
            assert gemini_info["status"] in ["CONFIGURED", "NOT_CONFIGURED"]

        # Deterministic mock fallback must be active
        assert status["mock_fallback"]["status"] == "ACTIVE"
    finally:
        db.close()


def test_ai_test_connection_endpoint(client):
    """POST /api/system/ai/test-connection returns actionable result without leaking secret keys."""
    res = client.post("/api/system/ai/test-connection")
    assert res.status_code == 200
    data = res.json()
    assert data["provider"] == "gemini"
    assert data["model"] == "gemini-2.5-flash"
    assert "connected" in data
    assert "status" in data
    # No secret key in response
    assert "AIza" not in str(data)


# ==================== 3. GST TCS CREDIT CLASSIFICATION ====================

def test_gst_tcs_statutory_details_electronic_cash_ledger():
    """GST TCS must be classified under Section 52 as Electronic Cash Ledger credit, NOT GSTR-2B."""
    tcs = get_gst_tcs_statutory_details()
    assert tcs["section"] == "Section 52"
    assert tcs["default_rate"] == 0.0050 # 0.5%
    assert tcs["is_recoverable_credit"] is True

    # Critical statutory verification
    credit_type = tcs["credit_type"]
    assert "Electronic Cash Ledger" in credit_type
    assert "GSTR-2B" not in credit_type # TCS is NOT GSTR-2B ITC!

    description = tcs["description"]
    assert "Section 52 CGST Act" in description
    assert "GSTR-8" in description
    assert "NOT GSTR-2B" in description


def test_income_tax_tds_vs_gst_tcs_separation():
    """TDS (Form 26AS) and TCS (Electronic Cash Ledger) must be segregated from purchase ITC."""
    tds = get_it_tds_statutory_details(datetime.now(timezone.utc).date())
    tcs = get_gst_tcs_statutory_details()

    # Both are recoverable balance sheet assets
    assert tds["is_recoverable_credit"] is True
    assert tcs["is_recoverable_credit"] is True

    # Segregated statutory ledgers
    assert "Form 26AS" in tds["credit_type"]
    assert "Electronic Cash Ledger" in tcs["credit_type"]


# ==================== 4. FINANCIAL CALCULATIONS & TAX INTEGRITY ====================

def test_profit_calculation_separates_output_gst_and_applies_logistics_itc():
    """
    Verifies that:
    1. Output GST is separated from base taxable revenue.
    2. Forward logistics GST (18%) is claimable as ITC.
    3. Net GST to Govt = Output GST - Logistics ITC.
    4. There is ZERO double subtraction of GST or statutory tax withholdings.
    """
    engine = PricingEngine()
    inputs = PricingInput(
        purchase_cost_per_piece=35.0,
        pack_quantity=3, # BOM = ₹105.00
        packaging_cost=12.0,
        forward_shipping=65.0, # Gross shipping (incl 18% GST)
        customer_return_shipping=65.0,
        rto_shipping_fee=0.0,
        ad_spend_per_order=15.0,
        gst_rate_apparel=0.05, # 5%
        gst_rate_logistics=0.18, # 18%
        is_itc_eligible=True,
        target_selling_price=299.0,
        target_mrp=299.0
    )

    res = engine.calculate(inputs)
    scenarios = res["scenarios"]
    delivered = scenarios["delivered"]

    # Selling price ₹299.00
    # Taxable base value = 299 / 1.05 = ₹284.76
    # Output GST (5%) = 299 - 284.76 = ₹14.24
    assert delivered["gst_liability"] == 14.24
    assert delivered["net_revenue"] == 284.76

    # Forward logistics: ₹65.00 gross (incl 18% GST)
    # Net logistics cost = 65 / 1.18 = ₹55.08
    assert delivered["net_logistics_cost"] == 55.08

    # Net GST Remittance to Government = Output GST (14.24) - Logistics ITC (9.92) = ₹4.32
    assert delivered["net_gst_remittance"] == 4.32

    # Recoverable Statutory Tax Assets (Balance sheet assets, NOT operating expenses):
    # TCS 0.5% on taxable turnover (284.76 * 0.005) = ₹1.42 (Cash Ledger)
    # TDS 0.1% on taxable turnover (284.76 * 0.001) = ₹0.28 (Form 26AS)
    assert delivered["gst_tcs_recoverable"] == 1.42
    assert delivered["it_tds_recoverable"] == 0.28

    # Operating Profit = Base Revenue (284.76) - BOM (105.00) - Packaging (12.00) - Base Freight (55.08) - Ad Spend (15.00)
    # 284.76 - 105.00 - 12.00 - 55.08 - 15.00 = ₹97.68
    assert delivered["net_profit"] == 97.68

    # Cash Settlement Check:
    # Bank payout = 299.00 - 65.00 (gross shipping) - 1.42 (TCS) - 0.28 (TDS) = ₹232.30
    assert delivered["meesho_bank_payout"] == 232.30

    # Net cash retained after paying ₹4.32 Net GST to government = ₹232.30 - ₹4.32 = ₹227.98
    assert delivered["reconciled_net_cash"] == 227.98


# ==================== 5. SETTLEMENT RECONCILIATION INTEGRITY ====================

def test_settlement_reconciler_pure_marketplace_contract_formulas():
    """
    Settlement reconciliation must calculate expected payout strictly from marketplace components:
    Gross - Shipping - Commission/Adjustments - TCS - TDS.
    It must NEVER subtract garment manufacturing BOM or ad spend!
    """
    db = SessionLocal()
    try:
        # Create a mock order
        order_uid = f"TEST-ORD-{secrets.token_hex(4)}"
        order = Order(
            sub_order_id=order_uid,
            order_id=order_uid,
            order_date=datetime.now(timezone.utc).date(),
            product_name="Women's Cotton Brief 3-Pack",
            quantity=3,
            selling_price=299.0,
            order_status="DELIVERED",
            purchase_cost=105.0, # Internal BOM
            forward_shipping_fee=65.0,
            realized_revenue=299.0,
            estimated_profit=97.68,
        )
        db.add(order)
        db.commit()

        # Create a parent settlement record
        settle_rec = SettlementRecord(
            settlement_date=datetime.now(timezone.utc).date(),
            bank_reference=f"REF-{secrets.token_hex(4)}",
            total_deposited=232.30,
        )
        db.add(settle_rec)
        db.commit()

        # Create a matching settlement line item
        settle_item = SettlementLineItem(
            settlement_id=settle_rec.id,
            sub_order_id=order_uid,
            gross_amount=299.0,
            net_amount=232.30, # Actual deposited
            forward_shipping_deducted=65.0,
            tcs_deducted=1.42,
            tds_deducted=0.28,
            reconciliation_status="PENDING",
        )
        db.add(settle_item)
        db.commit()

        reconciler = SettlementReconciler(db)
        audit_res = reconciler.run_reconciliation_audit()
        assert audit_res["status"] == "COMPLETED"

        db.refresh(settle_item)
        # Expected payout = 299 - 65 - 1.42 - 0.28 = ₹232.30
        # If BOM (105) or ad spend (15) were subtracted, it would be ₹112.30!
        assert settle_item.expected_net_amount == 232.30
        assert settle_item.variance == 0.0
        assert settle_item.reconciliation_status == "MATCHED"

        # Cleanup
        db.delete(settle_item)
        db.delete(settle_rec)
        db.delete(order)
        db.commit()
    finally:
        db.close()


def test_settlement_reconciler_preserves_unmatched_and_underpaid():
    """Unexplained deductions must be marked UNDERPAID, and unknown orders must be UNMATCHED."""
    db = SessionLocal()
    try:
        # Create parent settlement record
        settle_rec = SettlementRecord(
            settlement_date=datetime.now(timezone.utc).date(),
            bank_reference=f"REF-DISP-{secrets.token_hex(4)}",
            total_deposited=382.30,
        )
        db.add(settle_rec)
        db.commit()

        # 1. Unmatched line item: missing order and zero gross
        item_unmatched = SettlementLineItem(
            settlement_id=settle_rec.id,
            sub_order_id=None,
            gross_amount=0.0,
            net_amount=200.0,
            reconciliation_status="PENDING",
        )
        db.add(item_unmatched)

        # 2. Underpaid item: unexplained deduction of ₹50
        order_uid = f"TEST-ORD-UNDER-{secrets.token_hex(4)}"
        order = Order(
            sub_order_id=order_uid,
            order_id=order_uid,
            order_date=datetime.now(timezone.utc).date(),
            product_name="Underwear",
            selling_price=299.0,
            order_status="DELIVERED",
            forward_shipping_fee=65.0,
        )
        db.add(order)

        item_underpaid = SettlementLineItem(
            settlement_id=settle_rec.id,
            sub_order_id=order_uid,
            gross_amount=299.0,
            net_amount=182.30, # Expecting 232.30, so underpaid by ₹50
            reconciliation_status="PENDING",
        )
        db.add(item_underpaid)
        db.commit()

        reconciler = SettlementReconciler(db)
        reconciler.run_reconciliation_audit()

        db.refresh(item_unmatched)
        db.refresh(item_underpaid)

        assert item_unmatched.reconciliation_status == "UNMATCHED"
        assert item_underpaid.reconciliation_status == "UNDERPAID"
        assert item_underpaid.variance == -50.0

        # Cleanup
        db.delete(item_unmatched)
        db.delete(item_underpaid)
        db.delete(settle_rec)
        db.delete(order)
        db.commit()
    finally:
        db.close()
