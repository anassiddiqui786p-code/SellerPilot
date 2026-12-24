"""
SellerPilot AI - Enterprise Backup, Restore & Disaster Recovery Service
Provides cryptographic SHA-256 verified ZIP backups, automated startup snapshots,
safe pre-restore rollback protection, and SQLite integrity validation.
"""

import os
import io
import json
import shutil
import sqlite3
import zipfile
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from fastapi import HTTPException

from backend.config import settings
from backend.core.logging import logger
from backend.core.security import verify_owner_pin, validate_safe_path
from backend.database import engine, init_db


def compute_sha256_of_file(file_path: Path) -> str:
    """Computes SHA-256 hash of a file on disk."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_sha256_of_bytes(data: bytes) -> str:
    """Computes SHA-256 hash of an in-memory byte buffer."""
    return hashlib.sha256(data).hexdigest()


class BackupService:
    """
    Manages cold and warm backups of SQLite database and product media files.
    All backups include a cryptographic manifest.json with per-file SHA-256 hashes.
    """

    def __init__(self, backups_dir: Optional[Path] = None, data_dir: Optional[Path] = None):
        self.backups_dir = backups_dir or settings.BACKUPS_DIR
        self.data_dir = data_dir or settings.DATA_DIR
        self.images_dir = self.data_dir / "images"
        self.db_path = self.data_dir / "sellerpilot.db"
        self.backups_dir.mkdir(parents=True, exist_ok=True)

    def _checkpoint_and_copy_sqlite(self, target_dest: Path):
        """
        Safely copies the SQLite database using SQLite Online Backup API.
        Checkpoints WAL journal prior to backup to ensure zero uncommitted transactions.
        """
        if not self.db_path.exists():
            raise HTTPException(status_code=404, detail="Primary database file sellerpilot.db does not exist.")

        src_conn = sqlite3.connect(str(self.db_path))
        try:
            # Checkpoint WAL journal
            src_conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            dest_conn = sqlite3.connect(str(target_dest))
            try:
                src_conn.backup(dest_conn)
            finally:
                dest_conn.close()
        finally:
            src_conn.close()

    def create_backup(self, notes: Optional[str] = None) -> Dict[str, Any]:
        """
        Creates a complete verified ZIP archive of the database and media files.
        Includes manifest.json with SHA-256 hashes for tamper-evidence.
        """
        now = datetime.now(timezone.utc)
        timestamp = now.strftime("%Y%m%d_%H%M%S")
        backup_id = f"backup_{timestamp}"
        zip_filename = f"sellerpilot_{backup_id}.zip"
        zip_path = self.backups_dir / zip_filename

        temp_db_copy = self.backups_dir / f"temp_{timestamp}.db"
        try:
            self._checkpoint_and_copy_sqlite(temp_db_copy)
            db_hash = compute_sha256_of_file(temp_db_copy)
            db_size = temp_db_copy.stat().st_size

            # Gather image files
            image_records = []
            if self.images_dir.exists():
                for root, _, files in os.walk(self.images_dir):
                    for file in files:
                        full_p = Path(root) / file
                        rel_p = full_p.relative_to(self.images_dir).as_posix()
                        image_records.append({
                            "relative_path": rel_p,
                            "size_bytes": full_p.stat().st_size,
                            "sha256": compute_sha256_of_file(full_p),
                            "full_path": full_p
                        })

            manifest = {
                "manifest_version": "1.0.0",
                "backup_id": backup_id,
                "created_at": now.isoformat(),
                "app_name": settings.APP_NAME,
                "app_version": settings.APP_VERSION,
                "notes": notes or "Manual backup snapshot",
                "database": {
                    "filename": "sellerpilot.db",
                    "size_bytes": db_size,
                    "sha256": db_hash
                },
                "images": [
                    {
                        "relative_path": ir["relative_path"],
                        "size_bytes": ir["size_bytes"],
                        "sha256": ir["sha256"]
                    }
                    for ir in image_records
                ],
                "total_files": 1 + len(image_records),
                "total_size_bytes": db_size + sum(ir["size_bytes"] for ir in image_records)
            }

            # Write ZIP file
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                # Add database
                zf.write(temp_db_copy, arcname="database/sellerpilot.db")
                # Add images
                for ir in image_records:
                    zf.write(ir["full_path"], arcname=f"images/{ir['relative_path']}")
                # Add manifest
                zf.writestr("manifest.json", json.dumps(manifest, indent=2))

            zip_hash = compute_sha256_of_file(zip_path)
            zip_size = zip_path.stat().st_size

            logger.info(f"Created verified backup: {zip_filename} ({round(zip_size / 1024, 1)} KB, SHA256: {zip_hash[:10]}...)")

            return {
                "backup_id": backup_id,
                "filename": zip_filename,
                "file_path": str(zip_path),
                "size_bytes": zip_size,
                "size_kb": round(zip_size / 1024, 2),
                "sha256": zip_hash,
                "created_at": now.isoformat(),
                "total_files": manifest["total_files"],
                "notes": manifest["notes"],
                "status": "VALID"
            }
        finally:
            if temp_db_copy.exists():
                try:
                    os.remove(temp_db_copy)
                except Exception:
                    pass

    def list_backups(self) -> List[Dict[str, Any]]:
        """Lists all existing backup archives sorted from newest to oldest."""
        backups = []
        for p in self.backups_dir.glob("sellerpilot_backup_*.zip"):
            try:
                st = p.stat()
                notes = "Archive"
                created_at = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()
                file_count = 0
                db_size = 0

                # Peek into manifest
                if zipfile.is_zipfile(p):
                    with zipfile.ZipFile(p, "r") as zf:
                        if "manifest.json" in zf.namelist():
                            with zf.open("manifest.json") as mf:
                                data = json.load(mf)
                                notes = data.get("notes", notes)
                                created_at = data.get("created_at", created_at)
                                file_count = data.get("total_files", 0)
                                db_size = data.get("database", {}).get("size_bytes", 0)

                backups.append({
                    "backup_id": p.stem.replace("sellerpilot_", ""),
                    "filename": p.name,
                    "size_bytes": st.st_size,
                    "size_kb": round(st.st_size / 1024, 2),
                    "created_at": created_at,
                    "notes": notes,
                    "file_count": file_count,
                    "db_size_bytes": db_size
                })
            except Exception as e:
                logger.warning(f"Error inspecting backup file {p.name}: {e}")

        # Sort descending by created_at
        backups.sort(key=lambda x: x["created_at"], reverse=True)
        return backups

    def verify_backup(self, backup_id: str) -> Dict[str, Any]:
        """
        Validates backup archive structure and confirms SHA-256 hashes of all contents.
        Returns validation status and itemized discrepancies if any.
        """
        zip_path = self.backups_dir / f"sellerpilot_{backup_id}.zip"
        if not zip_path.exists():
            # Try direct filename
            zip_path = self.backups_dir / backup_id
            if not zip_path.exists():
                raise HTTPException(status_code=404, detail=f"Backup archive '{backup_id}' not found.")

        if not zipfile.is_zipfile(zip_path):
            return {
                "backup_id": backup_id,
                "valid": False,
                "error": "File is corrupted or not a valid ZIP archive."
            }

        discrepancies = []
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                if "manifest.json" not in zf.namelist():
                    return {
                        "backup_id": backup_id,
                        "valid": False,
                        "error": "Archive is missing required manifest.json."
                    }

                with zf.open("manifest.json") as mf:
                    manifest = json.load(mf)

                # Check database
                db_meta = manifest.get("database", {})
                if "database/sellerpilot.db" not in zf.namelist():
                    discrepancies.append("Missing database/sellerpilot.db inside archive.")
                else:
                    db_bytes = zf.read("database/sellerpilot.db")
                    computed_hash = compute_sha256_of_bytes(db_bytes)
                    if computed_hash != db_meta.get("sha256"):
                        discrepancies.append(
                            f"Database SHA256 mismatch: expected {db_meta.get('sha256')}, got {computed_hash}"
                        )

                # Check images
                for img_meta in manifest.get("images", []):
                    arc_name = f"images/{img_meta['relative_path']}"
                    if arc_name not in zf.namelist():
                        discrepancies.append(f"Missing image file: {arc_name}")
                    else:
                        img_bytes = zf.read(arc_name)
                        c_hash = compute_sha256_of_bytes(img_bytes)
                        if c_hash != img_meta.get("sha256"):
                            discrepancies.append(
                                f"Image SHA256 mismatch for {arc_name}: expected {img_meta.get('sha256')}, got {c_hash}"
                            )

            is_valid = len(discrepancies) == 0
            return {
                "backup_id": backup_id,
                "filename": zip_path.name,
                "valid": is_valid,
                "total_files_checked": manifest.get("total_files", 0),
                "manifest": manifest,
                "discrepancies": discrepancies,
                "verified_at": datetime.now(timezone.utc).isoformat()
            }
        except Exception as exc:
            logger.warning(f"Error verifying backup archive {zip_path.name}: {exc}")
            return {
                "backup_id": backup_id,
                "filename": zip_path.name,
                "valid": False,
                "error": f"Corrupted or invalid archive: {str(exc)}",
                "discrepancies": [str(exc)],
                "verified_at": datetime.now(timezone.utc).isoformat()
            }

    def restore_backup(
        self,
        backup_id: str,
        owner_pin: Optional[str] = None,
        db: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Executes safe disaster recovery restoration.
        1. Verifies Owner PIN.
        2. Validates backup integrity and hashes first.
        3. Creates safety rollback snapshot pre_restore_<timestamp>.db before altering live data.
        4. Closes active SQLite connection pool.
        5. Extracts database and verifies SQLite PRAGMA integrity_check.
        6. Restores media files into data/images.
        7. If any error occurs, rolls back cleanly from pre-restore snapshot.
        """
        # PIN Check
        verify_owner_pin(owner_pin, db=db)

        # Integrity Validation First
        verify_result = self.verify_backup(backup_id)
        if not verify_result["valid"]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot restore corrupted backup archive: {verify_result.get('error') or verify_result.get('discrepancies')}"
            )

        zip_path = self.backups_dir / f"sellerpilot_{backup_id}.zip"
        if not zip_path.exists():
            zip_path = self.backups_dir / backup_id

        now = datetime.now(timezone.utc)
        timestamp = now.strftime("%Y%m%d_%H%M%S")
        pre_restore_snapshot = self.backups_dir / f"pre_restore_{timestamp}.db"

        # Create Safety Rollback Snapshot
        if self.db_path.exists():
            self._checkpoint_and_copy_sqlite(pre_restore_snapshot)
            logger.info(f"Safety pre-restore rollback snapshot created: {pre_restore_snapshot.name}")

        temp_extracted_db = self.backups_dir / f"temp_restored_{timestamp}.db"
        try:
            # Dispose engine connections so files are unlocked on Windows
            engine.dispose()

            with zipfile.ZipFile(zip_path, "r") as zf:
                # Extract DB to temp location first
                with open(temp_extracted_db, "wb") as out_f:
                    out_f.write(zf.read("database/sellerpilot.db"))

                # Test integrity of extracted database before replacing live DB
                test_conn = sqlite3.connect(str(temp_extracted_db))
                try:
                    cursor = test_conn.cursor()
                    cursor.execute("PRAGMA integrity_check;")
                    check_rows = cursor.fetchall()
                    if not check_rows or check_rows[0][0] != "ok":
                        raise RuntimeError(f"Database PRAGMA integrity check failed: {check_rows}")
                finally:
                    test_conn.close()

                # Clean WAL files before replacement
                wal_file = self.db_path.parent / f"{self.db_path.name}-wal"
                shm_file = self.db_path.parent / f"{self.db_path.name}-shm"
                if wal_file.exists():
                    try:
                        os.remove(wal_file)
                    except Exception:
                        pass
                if shm_file.exists():
                    try:
                        os.remove(shm_file)
                    except Exception:
                        pass

                # Replace live database file
                shutil.copy2(temp_extracted_db, self.db_path)

                # Extract images
                restored_images_count = 0
                for member in zf.namelist():
                    if member.startswith("images/") and not member.endswith("/"):
                        rel_img = member[len("images/"):]
                        dest_img_path = self.images_dir / rel_img
                        dest_img_path.parent.mkdir(parents=True, exist_ok=True)
                        with open(dest_img_path, "wb") as img_out:
                            img_out.write(zf.read(member))
                        restored_images_count += 1

            # Re-init db to ensure WAL mode and active connection pool
            init_db()

            logger.info(f"Database successfully restored from backup {backup_id}. {restored_images_count} images restored.")

            return {
                "success": True,
                "backup_id": backup_id,
                "restored_at": now.isoformat(),
                "pre_restore_snapshot": pre_restore_snapshot.name,
                "images_restored": restored_images_count,
                "message": "Platform data successfully restored and verified with zero errors."
            }

        except Exception as exc:
            logger.error(f"Restoration failed, initiating automatic rollback: {exc}")
            # Rollback from safety snapshot if needed
            if pre_restore_snapshot.exists():
                try:
                    engine.dispose()
                    shutil.copy2(pre_restore_snapshot, self.db_path)
                    init_db()
                    logger.info("Successfully rolled back to pre-restore snapshot.")
                except Exception as rollback_err:
                    logger.critical(f"FATAL: Rollback also failed: {rollback_err}")
            raise HTTPException(
                status_code=500,
                detail=f"Restoration failed: {str(exc)}. Database rolled back to pre-restore snapshot."
            )
        finally:
            if temp_extracted_db.exists():
                try:
                    os.remove(temp_extracted_db)
                except Exception:
                    pass

    def delete_backup(
        self,
        backup_id: str,
        owner_pin: Optional[str] = None,
        db: Optional[Any] = None
    ) -> bool:
        """Permanently deletes a backup archive with Owner PIN verification."""
        verify_owner_pin(owner_pin, db=db)
        zip_path = self.backups_dir / f"sellerpilot_{backup_id}.zip"
        if not zip_path.exists():
            zip_path = self.backups_dir / backup_id
            if not zip_path.exists():
                raise HTTPException(status_code=404, detail="Backup file not found.")

        os.remove(zip_path)
        logger.info(f"Backup archive deleted: {zip_path.name}")
        return True
