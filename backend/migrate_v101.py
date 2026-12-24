"""
SellerPilot AI - Version 1.0.1 Database Schema Migration
Ensures the owner_auth table exists with salted PBKDF2 hash, salt, attempt tracking, and lockout timestamp.
"""

import sqlite3
from backend.config import settings
from backend.core.logging import logger


def migrate_v101_db():
    db_path = settings.DATA_DIR / "sellerpilot.db"
    if not db_path.exists():
        return

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS owner_auth (
                id VARCHAR(36) PRIMARY KEY,
                pin_hash VARCHAR(128) NOT NULL,
                pin_salt VARCHAR(64) NOT NULL,
                failed_attempts INTEGER DEFAULT 0 NOT NULL,
                locked_until DATETIME,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            );
        """)
        conn.commit()
        logger.info("Version 1.0.1 database migration verified: owner_auth table is ready.")
    except Exception as e:
        logger.warning(f"Version 1.0.1 migration notice: {e}")
    finally:
        conn.close()
