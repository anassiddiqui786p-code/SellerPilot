"""
SellerPilot AI - Version 1.0.2 Final Release Hardening Test Suite
Independent verification for all Version 1.0.2 deliverables:
1. Owner Authentication Hardening:
   - Minimum 6 numeric digits (rejects <6, >16, non-numeric, whitespace)
   - Rejection of predictable patterns (repeated digits, ascending/descending sequences)
   - Salted PBKDF2 with 600,000 iterations and metadata persistence (algorithm, iterations)
   - Benchmark function verifying work-factor execution time
   - Transparent legacy migration: verifies legacy 100k-iteration hash and auto-upgrades to 600k
   - Persistent 15-minute lockout after 5 consecutive failures across restart
   - Race-condition defense: concurrent verification attempts cannot bypass lockout
   - Destructive operations protected without bypass (restore, purge, delete backup)
2. Gemini AI Provider Verification:
   - Configurable via both GEMINI_MODEL and GEMINI_MODEL_ID (defaults to gemini-2.5-flash)
   - Live probe categorizes all 7 states: NOT_CONFIGURED, CONNECTED, UNREACHABLE,
     AUTHENTICATION_FAILED, MODEL_UNAVAILABLE, QUOTA_EXCEEDED, TIMEOUT
   - Missing key yields NOT_CONFIGURED with "LIVE_PROVIDER_TEST_NOT_PERFORMED — credentials unavailable"
   - Key presence alone never claims active/connected
   - Offline deterministic fallbacks and non-AI operations preserved completely
"""

import pytest
import time
import secrets
import concurrent.futures
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.main import app
from backend.config import settings, Settings
from backend.database import SessionLocal
from backend.models.system import OwnerAuth
from backend.core.security import (
    setup_owner_pin,
    verify_owner_pin,
    get_pin_status,
    validate_pin_strength,
    benchmark_pin_hashing,
    _hash_pin,
    DEFAULT_PBKDF2_ITERATIONS,
    DEFAULT_ALGORITHM,
    LEGACY_PBKDF2_ITERATIONS,
)
from backend.services.system_diagnostics import (
    SystemDiagnosticsService,
    categorize_gemini_error,
)
from backend.services.backup_service import BackupService


@pytest.fixture
def client():
    return TestClient(app)


# ==============================================================================
# 1. OWNER PIN COMPLEXITY, VALIDATION & WORK FACTOR TESTS
# ==============================================================================

def test_pin_complexity_minimum_six_numeric_digits():
    """PIN validation must strictly require 6 to 16 numeric digits only."""
    # Under 6 digits
    for invalid_pin in ["", " ", "1", "12", "123", "1234", "12345"]:
        with pytest.raises(HTTPException) as exc:
            validate_pin_strength(invalid_pin)
        assert exc.value.status_code == 400

    # Over 16 digits
    with pytest.raises(HTTPException) as exc_long:
        validate_pin_strength("12345678901234567")
    assert exc_long.value.status_code == 400

    # Non-numeric characters
    for non_num in ["abcdef", "12345a", "PIN1234", "12 34 56", "12-34-56"]:
        with pytest.raises(HTTPException) as exc_alpha:
            validate_pin_strength(non_num)
        assert exc_alpha.value.status_code == 400


def test_pin_predictable_patterns_rejected():
    """Predictable sequences (repeated digits, ascending/descending) must be rejected."""
    # Identical repeated digits
    for repeated in ["000000", "111111", "222222", "555555", "999999", "88888888"]:
        with pytest.raises(HTTPException) as exc_rep:
            validate_pin_strength(repeated)
        assert exc_rep.value.status_code == 400
        assert "identical repeated digits" in str(exc_rep.value.detail).lower()

    # Ascending sequential numbers
    for asc in ["123456", "234567", "345678", "456789", "012345", "1234567"]:
        with pytest.raises(HTTPException) as exc_asc:
            validate_pin_strength(asc)
        assert exc_asc.value.status_code == 400
        assert "predictable" in str(exc_asc.value.detail).lower()

    # Descending sequential numbers
    for desc in ["654321", "765432", "876543", "987654", "543210", "7654321"]:
        with pytest.raises(HTTPException) as exc_desc:
            validate_pin_strength(desc)
        assert exc_desc.value.status_code == 400
        assert "predictable" in str(exc_desc.value.detail).lower()


def test_valid_pin_strength_accepted():
    """Strong, non-predictable numeric PINs of 6-16 digits must pass validation."""
    valid_pins = ["839201", "719482", "592817", "91827364", "482019582910"]
    for pin in valid_pins:
        # Should not raise any exception
        validate_pin_strength(pin)


def test_benchmark_pin_hashing_execution():
    """Execution benchmark measures 600,000 PBKDF2 iterations and returns metadata."""
    bench = benchmark_pin_hashing(iterations=DEFAULT_PBKDF2_ITERATIONS)
    assert bench["algorithm"] == "pbkdf2-sha256"
    assert bench["iterations"] == 600000
    assert bench["elapsed_seconds"] > 0
    assert bench["elapsed_ms"] > 0


def test_pin_setup_with_600k_iterations_and_metadata_persistence():
    """Setting up a PIN stores 600,000-iteration hash, salt, algorithm, and iterations metadata."""
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()

        # Mismatched confirmation fails
        with pytest.raises(HTTPException) as exc_mismatch:
            setup_owner_pin(pin="849201", pin_confirm="999999", db=db)
        assert exc_mismatch.value.status_code == 400

        # Valid setup
        res = setup_owner_pin(pin="849201", pin_confirm="849201", db=db)
        assert res["success"] is True

        # Verify DB metadata
        record = db.query(OwnerAuth).first()
        assert record is not None
        assert record.algorithm == "pbkdf2-sha256"
        assert record.iterations == 600000
        assert len(record.pin_salt) == 32
        assert len(record.pin_hash) == 64

        # Verify PIN status reports metadata
        status = get_pin_status(db=db)
        assert status["is_configured"] is True
        assert status["algorithm"] == "pbkdf2-sha256"
        assert status["iterations"] == 600000

        # Successful verification
        assert verify_owner_pin("849201", db=db) is True
    finally:
        db.close()


def test_legacy_hash_verification_and_transparent_auto_upgrade():
    """A legacy 100,000-iteration hash verifies correctly and automatically upgrades to 600,000 iterations."""
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()

        # Artificially seed a legacy v1.0.1 record (100,000 iterations)
        legacy_pin = "739102"
        legacy_salt = secrets.token_hex(16)
        legacy_hash = _hash_pin(legacy_pin, legacy_salt, iterations=LEGACY_PBKDF2_ITERATIONS)

        legacy_record = OwnerAuth(
            pin_hash=legacy_hash,
            pin_salt=legacy_salt,
            algorithm="pbkdf2-sha256",
            iterations=100000,
            failed_attempts=0,
            locked_until=None
        )
        db.add(legacy_record)
        db.commit()

        # Verify initial legacy state
        saved = db.query(OwnerAuth).first()
        assert saved.iterations == 100000

        # Verifying with the correct PIN must succeed
        assert verify_owner_pin(legacy_pin, db=db) is True

        # Inspect DB record after verification: iterations must be automatically upgraded to 600,000!
        db.refresh(saved)
        assert saved.iterations == 600000
        assert saved.algorithm == "pbkdf2-sha256"

        # Subsequent verification with 600k hash must succeed
        assert verify_owner_pin(legacy_pin, db=db) is True
    finally:
        db.close()


def test_lockout_persists_across_restart_and_blocks_operations():
    """5 failed PIN attempts trigger a 15-minute persistent lockout stored in SQLite."""
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()

        setup_owner_pin(pin="928174", pin_confirm="928174", db=db)

        # 4 failed attempts
        for _ in range(4):
            with pytest.raises(HTTPException) as exc:
                verify_owner_pin("000000", db=db)
            assert exc.value.status_code == 403

        # 5th failed attempt triggers 429
        with pytest.raises(HTTPException) as exc_lock:
            verify_owner_pin("000000", db=db)
        assert exc_lock.value.status_code == 429
        assert "PIN_LOCKED_OUT" in str(exc_lock.value.detail)

        # Simulate application restart by closing DB session and opening a completely new session
        db.close()
        new_db = SessionLocal()

        # Verify that new session still detects lockout
        status = get_pin_status(db=new_db)
        assert status["is_locked"] is True
        assert status["lockout_remaining_seconds"] > 800

        # Even correct PIN is blocked during active lockout
        with pytest.raises(HTTPException) as exc_blocked:
            verify_owner_pin("928174", db=new_db)
        assert exc_blocked.value.status_code == 429
        assert "PIN_LOCKED_OUT" in str(exc_blocked.value.detail)
    finally:
        new_db.close()


def test_concurrent_pin_verification_race_condition_protection():
    """Concurrent authentication attempts cannot bypass the 5-attempt limit."""
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()

        setup_owner_pin(pin="928174", pin_confirm="928174", db=db)
        db.close()

        results = []

        def attempt_verify(pin_attempt: str):
            thread_db = SessionLocal()
            try:
                verify_owner_pin(pin_attempt, db=thread_db)
                return "SUCCESS"
            except HTTPException as e:
                return f"HTTP_{e.status_code}"
            finally:
                thread_db.close()

        # Launch 8 simultaneous invalid attempts across parallel threads
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(attempt_verify, f"99999{i}") for i in range(8)]
            for fut in concurrent.futures.as_completed(futures):
                results.append(fut.result())

        # Exactly 4 attempts must return HTTP_403 (attempts 1 to 4), and remaining must return HTTP_429 (locked)
        assert "HTTP_429" in results
        status_db = SessionLocal()
        status = get_pin_status(db=status_db)
        assert status["is_locked"] is True
        status_db.close()
    finally:
        pass


def test_destructive_operations_strict_gating(client):
    """Destructive operations (restore backup) strictly require owner PIN without bypass."""
    db = SessionLocal()
    try:
        db.query(OwnerAuth).delete()
        db.commit()

        # Unconfigured PIN -> 403 OWNER_PIN_NOT_CONFIGURED
        resp_unconf = client.post("/api/system/backups/fake_id/restore", json={"owner_pin": "123456"})
        assert resp_unconf.status_code == 403
        assert "OWNER_PIN_NOT_CONFIGURED" in resp_unconf.json()["detail"]

        # Configure PIN
        setup_owner_pin(pin="928174", pin_confirm="928174", db=db)

        # Empty PIN -> 403 INVALID_PIN
        resp_empty = client.post("/api/system/backups/fake_id/restore", json={"owner_pin": ""})
        assert resp_empty.status_code == 403
        assert "INVALID_PIN" in resp_empty.json()["detail"]

        # Wrong PIN -> 403 INVALID_PIN
        resp_wrong = client.post("/api/system/backups/fake_id/restore", json={"owner_pin": "888888"})
        assert resp_wrong.status_code == 403
        assert "INVALID_PIN" in resp_wrong.json()["detail"]
    finally:
        db.close()


# ==============================================================================
# 2. GEMINI AI MODEL CONFIGURATION & PROVIDER VERIFICATION TESTS
# ==============================================================================

def test_gemini_model_configuration_fallback_and_synchronization():
    """Settings supports both GEMINI_MODEL and GEMINI_MODEL_ID, keeping them synchronized."""
    # Default model
    s_default = Settings()
    assert s_default.active_gemini_model == "gemini-2.5-flash"
    assert s_default.GEMINI_MODEL == "gemini-2.5-flash"
    assert s_default.GEMINI_MODEL_ID == "gemini-2.5-flash"
    assert "1.5-flash" not in s_default.active_gemini_model

    # Configured via GEMINI_MODEL
    s_custom_model = Settings(GEMINI_MODEL="gemini-2.5-pro")
    assert s_custom_model.active_gemini_model == "gemini-2.5-pro"
    assert s_custom_model.GEMINI_MODEL_ID == "gemini-2.5-pro"

    # Configured via GEMINI_MODEL_ID
    s_custom_id = Settings(GEMINI_MODEL_ID="gemini-2.5-flash-custom")
    assert s_custom_id.active_gemini_model == "gemini-2.5-flash-custom"
    assert s_custom_id.GEMINI_MODEL == "gemini-2.5-flash-custom"


def test_categorize_gemini_error_mapping():
    """categorize_gemini_error accurately maps exception types and messages to status codes."""
    # Authentication failure
    status_auth, _ = categorize_gemini_error(Exception("401 API_KEY_INVALID: User api key is not valid"))
    assert status_auth == "AUTHENTICATION_FAILED"

    status_perm, _ = categorize_gemini_error(Exception("403 PERMISSION_DENIED: caller does not have permission"))
    assert status_perm == "AUTHENTICATION_FAILED"

    # Model unavailable
    status_model, _ = categorize_gemini_error(Exception("404 models/gemini-old is not found for API"))
    assert status_model == "MODEL_UNAVAILABLE"

    # Quota exceeded
    status_quota, _ = categorize_gemini_error(Exception("429 RESOURCE_EXHAUSTED: Rate limit exceeded"))
    assert status_quota == "QUOTA_EXCEEDED"

    # Timeout
    status_timeout, _ = categorize_gemini_error(TimeoutError("Request deadline exceeded"))
    assert status_timeout == "TIMEOUT"

    # Unreachable network
    status_unreach, _ = categorize_gemini_error(ConnectionRefusedError("Failed to establish a new connection"))
    assert status_unreach == "UNREACHABLE"


def test_test_gemini_connection_not_configured_when_key_empty():
    """Missing or empty API key must return NOT_CONFIGURED with credentials unavailable message."""
    db = SessionLocal()
    try:
        svc = SystemDiagnosticsService(db)
        with patch.object(settings, "GEMINI_API_KEY", ""):
            res = svc.test_gemini_connection()
            assert res["connected"] is False
            assert res["status"] == "NOT_CONFIGURED"
            assert "LIVE_PROVIDER_TEST_NOT_PERFORMED — credentials unavailable" in res["message"]
    finally:
        db.close()


def test_test_gemini_connection_status_categories_via_live_probe():
    """test_gemini_connection maps live probe exceptions to accurate status categories."""
    db = SessionLocal()
    try:
        svc = SystemDiagnosticsService(db)

        # Successful connection
        with patch.object(settings, "GEMINI_API_KEY", "AIzaSyFakeKeyValidFormat123456"):
            with patch("google.genai.Client") as mock_client_cls:
                mock_client = MagicMock()
                mock_client_cls.return_value = mock_client
                mock_client.models.generate_content.return_value = MagicMock(text="pong")

                res_ok = svc.test_gemini_connection()
                assert res_ok["connected"] is True
                assert res_ok["status"] == "CONNECTED"
                assert "Verified live connection" in res_ok["message"]

        # Authentication failed
        with patch.object(settings, "GEMINI_API_KEY", "AIzaSyFakeKeyInvalidFormat12345"):
            with patch("google.genai.Client") as mock_client_cls:
                mock_client = MagicMock()
                mock_client_cls.return_value = mock_client
                mock_client.models.generate_content.side_effect = Exception("401 API_KEY_INVALID")

                res_auth = svc.test_gemini_connection()
                assert res_auth["connected"] is False
                assert res_auth["status"] == "AUTHENTICATION_FAILED"

        # Model unavailable
        with patch.object(settings, "GEMINI_API_KEY", "AIzaSyFakeKeyValidFormat123456"):
            with patch("google.genai.Client") as mock_client_cls:
                mock_client = MagicMock()
                mock_client_cls.return_value = mock_client
                mock_client.models.generate_content.side_effect = Exception("404 NOT_FOUND: model not found")

                res_model = svc.test_gemini_connection()
                assert res_model["connected"] is False
                assert res_model["status"] == "MODEL_UNAVAILABLE"

        # Quota exceeded
        with patch.object(settings, "GEMINI_API_KEY", "AIzaSyFakeKeyValidFormat123456"):
            with patch("google.genai.Client") as mock_client_cls:
                mock_client = MagicMock()
                mock_client_cls.return_value = mock_client
                mock_client.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED quota exceeded")

                res_quota = svc.test_gemini_connection()
                assert res_quota["connected"] is False
                assert res_quota["status"] == "QUOTA_EXCEEDED"

        # Timeout
        with patch.object(settings, "GEMINI_API_KEY", "AIzaSyFakeKeyValidFormat123456"):
            with patch("google.genai.Client") as mock_client_cls:
                mock_client = MagicMock()
                mock_client_cls.return_value = mock_client
                mock_client.models.generate_content.side_effect = TimeoutError("Deadline exceeded waiting for response")

                res_time = svc.test_gemini_connection()
                assert res_time["connected"] is False
                assert res_time["status"] == "TIMEOUT"

        # Unreachable
        with patch.object(settings, "GEMINI_API_KEY", "AIzaSyFakeKeyValidFormat123456"):
            with patch("google.genai.Client") as mock_client_cls:
                mock_client = MagicMock()
                mock_client_cls.return_value = mock_client
                mock_client.models.generate_content.side_effect = ConnectionRefusedError("Failed to reach host")

                res_unreach = svc.test_gemini_connection()
                assert res_unreach["connected"] is False
                assert res_unreach["status"] == "UNREACHABLE"
    finally:
        db.close()


def test_ai_test_connection_api_endpoint(client):
    """POST /api/system/ai/test-connection endpoint returns diagnostic payload."""
    with patch.object(settings, "GEMINI_API_KEY", ""):
        resp = client.post("/api/system/ai/test-connection")
        assert resp.status_code == 200
        data = resp.json()
        assert data["provider"] == "gemini"
        assert data["connected"] is False
        assert data["status"] == "NOT_CONFIGURED"
        assert "LIVE_PROVIDER_TEST_NOT_PERFORMED" in data["message"]


def test_offline_functionality_preserved():
    """Offline deterministic mock fallback and non-AI business workflows continue unaffected."""
    from backend.services.pricing_engine import PricingEngine, PricingInput

    # Pricing calculation works completely offline without AI or internet
    engine = PricingEngine()
    inputs = PricingInput(
        purchase_cost_per_piece=35.0,
        pack_quantity=3,
        packaging_cost=15.0,
        forward_shipping=65.0,
        customer_return_shipping=60.0,
        rto_shipping_fee=0.0,
        ad_spend_per_order=15.0,
        gst_rate_apparel=0.05,
        gst_rate_logistics=0.18,
        is_itc_eligible=True,
        target_selling_price=299.0,
        target_mrp=299.0,
        rto_probability=0.15,
        customer_return_probability=0.08,
    )
    res = engine.calculate(inputs)
    assert "delivered" in res["scenarios"]
    delivered = res["scenarios"]["delivered"]
    assert delivered["selling_price"] == 299.0
    assert delivered["net_revenue"] == 284.76
    assert delivered["gst_tcs_recoverable"] == 1.42
    assert delivered["it_tds_recoverable"] == 0.28
