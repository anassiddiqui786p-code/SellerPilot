"""
SellerPilot AI - System Health, Diagnostics & Disaster Recovery API Router
Provides system diagnostic endpoints, SQLite maintenance, automated and manual backups,
cryptographic verification, and safe rollback-protected restoration.
"""

from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Query, Body, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database import get_db
from backend.services.system_diagnostics import SystemDiagnosticsService
from backend.services.backup_service import BackupService
from backend.core.security import validate_safe_path
from backend.config import settings

router = APIRouter(prefix="/system", tags=["System & Operations"])


class CreateBackupRequest(BaseModel):
    notes: Optional[str] = "Manual operational backup"


class RestoreBackupRequest(BaseModel):
    owner_pin: Optional[str] = None


class DeleteBackupRequest(BaseModel):
    owner_pin: Optional[str] = None


class SetupOwnerPinRequest(BaseModel):
    pin: str
    pin_confirm: str
    current_pin: Optional[str] = None


# ==================== OWNER AUTHORIZATION PIN ====================

@router.get("/pin/status")
def get_owner_pin_status(db: Session = Depends(get_db)):
    """Returns whether an Owner PIN is configured, lockout status, and remaining seconds."""
    from backend.core.security import get_pin_status
    return get_pin_status(db=db)


@router.post("/pin/setup")
def setup_pin_endpoint(payload: SetupOwnerPinRequest, db: Session = Depends(get_db)):
    """
    Configures initial Owner PIN or updates existing PIN.
    Enforces confirmation match, minimum length, and PBKDF2 salted hash.
    """
    from backend.core.security import setup_owner_pin
    return setup_owner_pin(
        pin=payload.pin,
        pin_confirm=payload.pin_confirm,
        current_pin=payload.current_pin,
        db=db
    )


# ==================== AI PROVIDER CONNECTIVITY TEST ====================

@router.post("/ai/test-connection")
def test_ai_connection(db: Session = Depends(get_db)):
    """Verifies live connectivity to configured Gemini AI provider. Never assumes connected from key presence alone."""
    svc = SystemDiagnosticsService(db)
    return svc.test_gemini_connection()



@router.get("/diagnostics")
def get_system_diagnostics(db: Session = Depends(get_db)):
    """Comprehensive hardware, SQLite WAL engine, database record count, and AI status."""
    svc = SystemDiagnosticsService(db)
    return svc.get_full_diagnostics()


@router.get("/integrity-check")
def run_sqlite_integrity(db: Session = Depends(get_db)):
    """Runs low-level PRAGMA integrity_check on the live SQLite database."""
    svc = SystemDiagnosticsService(db)
    return svc.run_sqlite_integrity_check()


@router.post("/vacuum")
def vacuum_and_optimize_db(db: Session = Depends(get_db)):
    """Runs VACUUM and WAL checkpoint to compact and optimize database pages."""
    svc = SystemDiagnosticsService(db)
    return svc.vacuum_and_optimize()


@router.post("/clear-temp")
def clear_temporary_files(db: Session = Depends(get_db)):
    """Cleans up temporary export files and reclaims storage."""
    svc = SystemDiagnosticsService(db)
    return svc.clear_temp_files()


@router.get("/export-diagnostics")
def export_diagnostics_json(db: Session = Depends(get_db)):
    """Returns sanitized platform diagnostic data with credentials masked."""
    svc = SystemDiagnosticsService(db)
    data = svc.export_sanitized_diagnostics()
    return data


# ==================== BACKUP & DISASTER RECOVERY ====================

@router.get("/backups")
def list_backups():
    """Lists all cryptographic backup archives available on disk."""
    svc = BackupService()
    return svc.list_backups()


@router.post("/backups", status_code=201)
def create_backup(payload: CreateBackupRequest):
    """Creates a verified ZIP backup containing SQLite DB, media, and SHA-256 manifest."""
    svc = BackupService()
    return svc.create_backup(notes=payload.notes)


@router.get("/backups/{backup_id}/verify")
def verify_backup(backup_id: str):
    """Cryptographically verifies archive structure and checks SHA-256 hashes against manifest."""
    svc = BackupService()
    return svc.verify_backup(backup_id)


@router.post("/backups/{backup_id}/restore")
def restore_backup(backup_id: str, payload: RestoreBackupRequest, db: Session = Depends(get_db)):
    """
    Safely restores platform data from a backup archive.
    Requires Owner PIN, validates archive first, and creates a pre-restore rollback snapshot.
    """
    svc = BackupService()
    return svc.restore_backup(backup_id=backup_id, owner_pin=payload.owner_pin, db=db)


@router.delete("/backups/{backup_id}")
def delete_backup(backup_id: str, payload: DeleteBackupRequest, db: Session = Depends(get_db)):
    """Deletes an archived backup file. Requires Owner PIN."""
    svc = BackupService()
    success = svc.delete_backup(backup_id=backup_id, owner_pin=payload.owner_pin, db=db)
    return {"success": success, "message": f"Backup '{backup_id}' removed."}


@router.get("/backups/{backup_id}/download")
def download_backup_zip(backup_id: str):
    """Safely downloads the backup ZIP archive with path traversal protection."""
    zip_path = settings.BACKUPS_DIR / f"sellerpilot_{backup_id}.zip"
    if not zip_path.exists():
        zip_path = settings.BACKUPS_DIR / backup_id
    
    # Path traversal validation
    safe_path = validate_safe_path(settings.BACKUPS_DIR, zip_path)
    if not safe_path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found.")

    return FileResponse(
        str(safe_path),
        media_type="application/zip",
        filename=safe_path.name
    )
