"""
SellerPilot AI - Phase 5 Database Schema Migration
Adds items_data to purchase_orders, packaging_components to pricing_configs,
and ensures operational_checklist_acks table exists.
"""

import sqlite3
from backend.config import settings
from backend.core.logging import logger


def migrate_phase5_db():
    db_path = settings.DATA_DIR / "sellerpilot.db"
    if not db_path.exists():
        return

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    try:
        # Check purchase_orders columns
        cursor.execute("PRAGMA table_info(purchase_orders);")
        po_cols = [row[1] for row in cursor.fetchall()]
        if "items_data" not in po_cols:
            cursor.execute("ALTER TABLE purchase_orders ADD COLUMN items_data JSON DEFAULT '[]';")
            logger.info("Migrated purchase_orders: added items_data column.")

        # Check pricing_configs columns
        cursor.execute("PRAGMA table_info(pricing_configs);")
        pc_cols = [row[1] for row in cursor.fetchall()]
        if "packaging_components" not in pc_cols:
            cursor.execute("ALTER TABLE pricing_configs ADD COLUMN packaging_components JSON DEFAULT '{}';")
            logger.info("Migrated pricing_configs: added packaging_components column.")

        # Checklist acknowledgments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS operational_checklist_acks (
                id VARCHAR(36) PRIMARY KEY,
                item_id VARCHAR(128) UNIQUE NOT NULL,
                acknowledged_at DATETIME NOT NULL,
                notes TEXT
            );
        """)
        conn.commit()
        logger.info("Phase 5 database migrations verified successfully.")
    except Exception as e:
        logger.warning(f"Phase 5 migration notice: {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    migrate_phase5_db()
