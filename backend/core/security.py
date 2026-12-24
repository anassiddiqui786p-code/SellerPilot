"""
SellerPilot AI - Security & Application Protection Utilities
Provides path traversal defenses, spreadsheet formula injection sanitization,
owner authorization PIN verification with 600,000 PBKDF2 iterations,
enterprise PIN complexity rules, atomic attempt tracking, and persistent lockout.
"""

import re
import time
import secrets
import hashlib
import hmac
import threading
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Sequence, List, Optional, Dict, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session
from backend.core.logging import logger
from backend.models.system import OwnerAuth


FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def sanitize_formula_injection(value: Any) -> Any:
    """
    Sanitizes values exported to CSV or Excel to prevent CSV Injection (CWE-1236).
    If a string starts with a formula trigger (=, +, -, @, tab, cr),
    prepends a single quote (') so spreadsheet applications treat it as text.
    """
    if isinstance(value, str) and value:
        if value.startswith(FORMULA_PREFIXES):
            return "'" + value
    return value


def sanitize_csv_row(row: Sequence[Any]) -> List[Any]:
    """Applies formula sanitization to each cell in a row."""
    return [sanitize_formula_injection(cell) for cell in row]


def validate_safe_path(base_dir: Path, requested_path: str | Path) -> Path:
    """
    Guards against Directory/Path Traversal (CWE-22).
    Ensures that requested_path strictly resolves within base_dir.
    Raises HTTPException(400) if a traversal attempt is detected.
    """
    base = base_dir.resolve()
    target = Path(requested_path)
    if not target.is_absolute():
        target = (base / target).resolve()
    else:
        target = target.resolve()

    try:
        target.relative_to(base)
    except ValueError:
        logger.warning(f"Path traversal blocked: target '{target}' outside base '{base}'")
        raise HTTPException(
            status_code=400,
            detail="Access denied: Path traversal outside designated directory is prohibited."
        )

    return target


# Cryptographic work factor configuration (OWASP 2024+ recommendation)
DEFAULT_PBKDF2_ITERATIONS = 600000
DEFAULT_ALGORITHM = "pbkdf2-sha256"
LEGACY_PBKDF2_ITERATIONS = 100000
PBKDF2_ITERATIONS = DEFAULT_PBKDF2_ITERATIONS  # Backwards compatibility alias
MAX_FAILED_PIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15

# Concurrency mutex protecting SQLite attempt counter against race conditions
_PIN_LOCK = threading.Lock()


def benchmark_pin_hashing(iterations: int = DEFAULT_PBKDF2_ITERATIONS) -> Dict[str, Any]:
    """
    Benchmarks PBKDF2-HMAC-SHA256 hashing execution time on the local host.
    Verifies that the work factor provides adequate protection against brute force
    while maintaining acceptable local latency.
    """
    test_pin = "918273"
    test_salt = secrets.token_hex(16)
    salt_bytes = bytes.fromhex(test_salt)
    t0 = time.perf_counter()
    _ = hashlib.pbkdf2_hmac("sha256", test_pin.encode("utf-8"), salt_bytes, iterations)
    elapsed_sec = time.perf_counter() - t0
    return {
        "algorithm": DEFAULT_ALGORITHM,
        "iterations": iterations,
        "elapsed_seconds": round(elapsed_sec, 4),
        "elapsed_ms": round(elapsed_sec * 1000, 2),
    }


def validate_pin_strength(pin: str) -> None:
    """
    Validates PIN strength against enterprise security criteria:
    - Must consist of 6 to 16 numeric digits only (0-9)
    - Rejects empty, whitespace, or non-numeric characters
    - Rejects predictable repeated single digits (e.g. '000000', '111111')
    - Rejects predictable sequential patterns (e.g. '123456', '654321', etc.)
    """
    if not pin or not str(pin).strip():
        raise HTTPException(status_code=400, detail="PIN cannot be empty.")

    clean_pin = str(pin).strip()
    if not re.fullmatch(r"^\d{6,16}$", clean_pin):
        raise HTTPException(
            status_code=400,
            detail="PIN must consist of 6 to 16 numeric digits only."
        )

    # Reject identical repeated digits (e.g. '000000', '111111', ..., '999999')
    if len(set(clean_pin)) == 1:
        raise HTTPException(
            status_code=400,
            detail="PIN cannot consist of identical repeated digits (e.g., '111111')."
        )

    # Reject predictable ascending or descending arithmetic sequences
    diffs = [int(clean_pin[i+1]) - int(clean_pin[i]) for i in range(len(clean_pin) - 1)]
    if all(d == 1 for d in diffs):
        raise HTTPException(
            status_code=400,
            detail="PIN cannot be a predictable ascending sequential pattern (e.g., '123456')."
        )
    if all(d == -1 for d in diffs):
        raise HTTPException(
            status_code=400,
            detail="PIN cannot be a predictable descending sequential pattern (e.g., '654321')."
        )

    # Reject circular continuous sequences
    ascending_pattern = "01234567890123456789"
    descending_pattern = "98765432109876543210"
    if clean_pin in ascending_pattern or clean_pin in descending_pattern:
        raise HTTPException(
            status_code=400,
            detail="PIN cannot be a predictable sequential pattern."
        )


def _hash_pin(pin: str, salt_hex: str, iterations: int = DEFAULT_PBKDF2_ITERATIONS) -> str:
    """Computes PBKDF2-HMAC-SHA256 salted hash of PIN with configurable iterations."""
    salt_bytes = bytes.fromhex(salt_hex)
    return hashlib.pbkdf2_hmac(
        "sha256",
        pin.strip().encode("utf-8"),
        salt_bytes,
        iterations
    ).hex()


def _get_active_session(db: Optional[Session] = None):
    """Returns provided session or opens a scoped SessionLocal."""
    if db is not None:
        return db, False
    from backend.database import SessionLocal
    return SessionLocal(), True


def get_pin_status(db: Optional[Session] = None) -> Dict[str, Any]:
    """
    Checks if an Owner PIN is configured, whether the account is currently locked out,
    and returns remaining lockout time. Zero PIN disclosure.
    """
    with _PIN_LOCK:
        session, should_close = _get_active_session(db)
        try:
            record = session.query(OwnerAuth).first()
            if not record or not record.pin_hash:
                return {
                    "is_configured": False,
                    "is_locked": False,
                    "failed_attempts": 0,
                    "lockout_remaining_seconds": 0,
                    "algorithm": DEFAULT_ALGORITHM,
                    "iterations": DEFAULT_PBKDF2_ITERATIONS
                }

            now = datetime.now(timezone.utc)
            is_locked = False
            remaining_seconds = 0
            if record.locked_until:
                locked_until_dt = record.locked_until
                if locked_until_dt.tzinfo is None:
                    locked_until_dt = locked_until_dt.replace(tzinfo=timezone.utc)
                if now < locked_until_dt:
                    is_locked = True
                    remaining_seconds = max(0, int((locked_until_dt - now).total_seconds()))
                else:
                    record.locked_until = None
                    record.failed_attempts = 0
                    session.commit()

            return {
                "is_configured": True,
                "is_locked": is_locked,
                "failed_attempts": record.failed_attempts,
                "lockout_remaining_seconds": remaining_seconds,
                "algorithm": record.algorithm or DEFAULT_ALGORITHM,
                "iterations": record.iterations or DEFAULT_PBKDF2_ITERATIONS
            }
        finally:
            if should_close:
                session.close()


def setup_owner_pin(
    pin: str,
    pin_confirm: str,
    current_pin: Optional[str] = None,
    db: Optional[Session] = None
) -> Dict[str, Any]:
    """
    Sets up a personal Owner PIN on first launch, or changes an existing PIN.
    Enforces minimum 6 numeric digits, predictable sequence rejection, and
    matching confirmation.
    Uses PBKDF2-HMAC-SHA256 with 600,000 iterations and 16-byte random salt.
    """
    if not pin or not pin_confirm:
        raise HTTPException(status_code=400, detail="PIN and PIN confirmation cannot be empty.")
    if pin != pin_confirm:
        raise HTTPException(status_code=400, detail="PIN confirmation does not match.")

    # Validate complexity and format
    validate_pin_strength(pin)

    with _PIN_LOCK:
        session, should_close = _get_active_session(db)
        try:
            record = session.query(OwnerAuth).first()
            now = datetime.now(timezone.utc)

            # If already configured, verify current PIN first
            if record and record.pin_hash:
                if not current_pin:
                    raise HTTPException(status_code=403, detail="Current PIN is required to change Owner PIN.")

                # Check lockout
                if record.locked_until:
                    l_dt = record.locked_until
                    if l_dt.tzinfo is None:
                        l_dt = l_dt.replace(tzinfo=timezone.utc)
                    if now < l_dt:
                        rem = int((l_dt - now).total_seconds())
                        raise HTTPException(status_code=429, detail=f"Account is locked out. Try again in {rem} seconds.")

                rec_iters = record.iterations or LEGACY_PBKDF2_ITERATIONS
                computed_current_hash = _hash_pin(current_pin, record.pin_salt, iterations=rec_iters)
                if not hmac.compare_digest(computed_current_hash, record.pin_hash):
                    record.failed_attempts += 1
                    if record.failed_attempts >= MAX_FAILED_PIN_ATTEMPTS:
                        record.locked_until = now + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
                        session.commit()
                        raise HTTPException(
                            status_code=429,
                            detail="Maximum failed attempts exceeded. Protected operations locked for 15 minutes."
                        )
                    rem_attempts = MAX_FAILED_PIN_ATTEMPTS - record.failed_attempts
                    session.commit()
                    raise HTTPException(
                        status_code=403,
                        detail=f"Current PIN is incorrect. {rem_attempts} attempt(s) remaining."
                    )

            # Generate fresh 16-byte salt and 600,000-iteration hash
            salt_hex = secrets.token_hex(16)
            pin_hash = _hash_pin(pin, salt_hex, iterations=DEFAULT_PBKDF2_ITERATIONS)

            if record:
                record.pin_hash = pin_hash
                record.pin_salt = salt_hex
                record.algorithm = DEFAULT_ALGORITHM
                record.iterations = DEFAULT_PBKDF2_ITERATIONS
                record.failed_attempts = 0
                record.locked_until = None
                record.updated_at = now
            else:
                record = OwnerAuth(
                    pin_hash=pin_hash,
                    pin_salt=salt_hex,
                    algorithm=DEFAULT_ALGORITHM,
                    iterations=DEFAULT_PBKDF2_ITERATIONS,
                    failed_attempts=0,
                    locked_until=None,
                    created_at=now,
                    updated_at=now
                )
                session.add(record)

            session.commit()
            logger.info(f"Owner authorization PIN secured with {DEFAULT_PBKDF2_ITERATIONS} PBKDF2 iterations.")
            return {
                "success": True,
                "message": "Owner PIN has been successfully secured."
            }
        finally:
            if should_close:
                session.close()


def verify_owner_pin(provided_pin: Optional[str], db: Optional[Session] = None) -> bool:
    """
    Protects destructive operations (such as database restore, hard reset).
    Strictly verifies against salted PBKDF2 hash.
    Enforces lockout after 5 consecutive failures.
    Blocks operations if PIN is unconfigured. Never falls back to default 1234.
    Automatically upgrades legacy 100,000-iteration hashes to 600,000 iterations on verification.
    """
    with _PIN_LOCK:
        session, should_close = _get_active_session(db)
        try:
            record = session.query(OwnerAuth).first()
            if not record or not record.pin_hash:
                logger.warning("Protected operation blocked: Owner PIN has not been configured.")
                raise HTTPException(
                    status_code=403,
                    detail="OWNER_PIN_NOT_CONFIGURED: Owner PIN must be set up before enabling protected operations."
                )

            now = datetime.now(timezone.utc)

            # Lockout enforcement
            if record.locked_until:
                l_dt = record.locked_until
                if l_dt.tzinfo is None:
                    l_dt = l_dt.replace(tzinfo=timezone.utc)
                if now < l_dt:
                    remaining = max(1, int((l_dt - now).total_seconds()))
                    logger.warning(f"Protected operation blocked: PIN locked out for {remaining}s.")
                    raise HTTPException(
                        status_code=429,
                        detail=f"PIN_LOCKED_OUT: Too many failed attempts. Protected operations are locked. Try again in {remaining} seconds."
                    )
                else:
                    record.locked_until = None
                    record.failed_attempts = 0
                    session.commit()

            if not provided_pin or not str(provided_pin).strip():
                logger.warning("Protected operation rejected: Owner PIN was not provided.")
                raise HTTPException(
                    status_code=403,
                    detail="INVALID_PIN: Owner authorization PIN is required."
                )

            # Constant-time comparison using stored work-factor iterations
            rec_iters = record.iterations or LEGACY_PBKDF2_ITERATIONS
            computed_hash = _hash_pin(str(provided_pin), record.pin_salt, iterations=rec_iters)

            if hmac.compare_digest(computed_hash, record.pin_hash):
                # Automatic transparent upgrade of legacy hash work factor
                if rec_iters < DEFAULT_PBKDF2_ITERATIONS:
                    new_salt = secrets.token_hex(16)
                    new_hash = _hash_pin(str(provided_pin), new_salt, iterations=DEFAULT_PBKDF2_ITERATIONS)
                    record.pin_hash = new_hash
                    record.pin_salt = new_salt
                    record.algorithm = DEFAULT_ALGORITHM
                    record.iterations = DEFAULT_PBKDF2_ITERATIONS
                    logger.info(f"Owner PIN transparently upgraded from {rec_iters} to {DEFAULT_PBKDF2_ITERATIONS} iterations.")

                if record.failed_attempts > 0:
                    record.failed_attempts = 0
                    record.locked_until = None
                session.commit()
                return True

            # Failed attempt tracking
            record.failed_attempts += 1
            if record.failed_attempts >= MAX_FAILED_PIN_ATTEMPTS:
                record.locked_until = now + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
                session.commit()
                logger.warning(f"Owner PIN lockout triggered: {MAX_FAILED_PIN_ATTEMPTS} failed attempts.")
                raise HTTPException(
                    status_code=429,
                    detail="PIN_LOCKED_OUT: Maximum 5 failed attempts exceeded. Protected operations locked for 15 minutes."
                )

            remaining_attempts = MAX_FAILED_PIN_ATTEMPTS - record.failed_attempts
            session.commit()
            logger.warning(f"Owner PIN verification failed: {remaining_attempts} attempts remaining.")
            raise HTTPException(
                status_code=403,
                detail=f"INVALID_PIN: Invalid authorization PIN. {remaining_attempts} attempt(s) remaining before lockout."
            )
        finally:
            if should_close:
                session.close()


def mask_sensitive_value(val: Optional[str]) -> str:
    """Masks secret keys for safe diagnostic reports."""
    if not val:
        return "<NOT CONFIGURED>"
    val_str = str(val).strip()
    if len(val_str) <= 8:
        return "********"
    return f"{val_str[:4]}...{val_str[-4:]}"
