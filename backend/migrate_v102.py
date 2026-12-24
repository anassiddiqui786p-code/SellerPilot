"""
SellerPilot AI - Version 1.0.2 Database Schema Migration
Adds algorithm and iterations metadata columns to owner_auth table
to support cryptographic work-factor hardening (600,000 PBKDF2 iterations)
and seamless legacy hash evolution.
"""

import sqlite3
from backend.config import settings
from backend.core.logging import logger


def migrate_v102_db():
    db_path = settings.DATA_DIR / "sellerpilot.db"
    if not db_path.exists():
        return

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(owner_auth);")
        columns = [row[1] for row in cursor.fetchall()]

        if "algorithm" not in columns:
            cursor.execute("ALTER TABLE owner_auth ADD COLUMN algorithm VARCHAR(32) DEFAULT 'pbkdf2-sha256' NOT NULL;")
            logger.info("Migrated owner_auth: added algorithm column.")

        if "iterations" not in columns:
            cursor.execute("ALTER TABLE owner_auth ADD COLUMN iterations INTEGER DEFAULT 600000 NOT NULL;")
            logger.info("Migrated owner_auth: added iterations column.")

        conn.commit()
        logger.info("Version 1.0.2 database migration verified: owner_auth table metadata columns ready.")
    except Exception as e:
        logger.warning(f"Version 1.0.2 migration notice: {e}")
    finally:
        conn.close()
