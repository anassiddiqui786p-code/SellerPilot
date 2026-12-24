"""
Phase 4 Database Migration:
Ensures all Phase 4 sales intelligence, raw import preservation, return analytics,
settlement reconciliation, and inventory forecasting tables and columns exist.
"""
import sqlite3
from backend.config import settings
from backend.core.logging import logger
from backend.database import engine, Base
import backend.models # Ensure all models are registered

def migrate_phase4_db():
    # 1. Create any missing tables defined in Phase 4
    Base.metadata.create_all(bind=engine)

    # 2. Add columns to pre-existing SQLite tables if needed
    db_file = settings.DATA_DIR / "sellerpilot.db"
    if not db_file.exists():
        return

    con = sqlite3.connect(db_file)
    cur = con.cursor()

    def check_and_add(table, col, col_type):
        try:
            cols = [r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]
            if col not in cols:
                cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_type};")
                logger.info(f"Phase 4 Migration: Added {col} to {table}")
        except Exception as e:
            logger.warning(f"Column check for {table}.{col}: {e}")

    # Add columns to 'orders'
    check_and_add("orders", "batch_id", "VARCHAR(36)")
    check_and_add("orders", "order_id", "VARCHAR(64)")
    check_and_add("orders", "product_id", "VARCHAR(36)")
    check_and_add("orders", "product_name", "VARCHAR(255)")
    check_and_add("orders", "quantity", "INTEGER DEFAULT 1")
    check_and_add("orders", "dispatch_date", "DATE")
    check_and_add("orders", "delivery_date", "DATE")
    check_and_add("orders", "size", "VARCHAR(32)")
    check_and_add("orders", "color", "VARCHAR(64)")
    check_and_add("orders", "purchase_cost", "FLOAT DEFAULT 0.0")
    check_and_add("orders", "forward_shipping_fee", "FLOAT DEFAULT 65.0")
    check_and_add("orders", "rto_shipping_fee", "FLOAT DEFAULT 0.0")
    check_and_add("orders", "customer_return_shipping_fee", "FLOAT DEFAULT 60.0")
    check_and_add("orders", "realized_revenue", "FLOAT DEFAULT 0.0")
    check_and_add("orders", "estimated_profit", "FLOAT DEFAULT 0.0")
    check_and_add("orders", "actual_settlement_amount", "FLOAT")

    # Add columns to 'settlement_records'
    check_and_add("settlement_records", "batch_id", "VARCHAR(36)")
    check_and_add("settlement_records", "settlement_id", "VARCHAR(64)")
    check_and_add("settlement_records", "total_shipping_deductions", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_records", "total_adjustments", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_records", "total_tcs", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_records", "total_tds", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_records", "status", "VARCHAR(32) DEFAULT 'RECONCILED'")

    # Add columns to 'settlement_line_items'
    check_and_add("settlement_line_items", "transaction_date", "DATE")
    check_and_add("settlement_line_items", "gross_amount", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_line_items", "marketplace_adjustments", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_line_items", "refund_amount", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_line_items", "other_deductions", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_line_items", "expected_net_amount", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_line_items", "variance", "FLOAT DEFAULT 0.0")
    check_and_add("settlement_line_items", "reconciliation_status", "VARCHAR(32) DEFAULT 'MATCHED'")
    check_and_add("settlement_line_items", "dispute_status", "VARCHAR(32) DEFAULT 'PENDING_INVESTIGATION'")
    check_and_add("settlement_line_items", "dispute_notes", "TEXT")

    con.commit()
    con.close()
    logger.info("Database migration for Phase 4 successfully completed.")

if __name__ == "__main__":
    migrate_phase4_db()
