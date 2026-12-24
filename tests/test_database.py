import pytest
from sqlalchemy import text, select
from backend.database import SessionLocal, engine
from backend.models.pricing import TaxRule
from backend.models.product import Product

def test_database_connection_and_wal():
    db = SessionLocal()
    try:
        # Check SQLite Pragmas
        journal = db.execute(text("PRAGMA journal_mode;")).scalar()
        assert str(journal).upper() == "WAL", f"Expected WAL mode, got {journal}"
        
        fk = db.execute(text("PRAGMA foreign_keys;")).scalar()
        assert fk == 1, "Foreign keys must be ON"
        
        # Check that tables exist
        tables = db.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")).fetchall()
        table_names = [t[0] for t in tables]
        assert "products" in table_names
        assert "tax_rules" in table_names
        assert "product_variants" in table_names
        assert "stock_movements" in table_names
        assert len(table_names) >= 20
    finally:
        db.close()

def test_seeded_tax_rules():
    db = SessionLocal()
    try:
        rules = db.execute(select(TaxRule)).scalars().all()
        assert len(rules) >= 4
        
        rule_map = {r.tax_code: r for r in rules}
        assert "GST_TCS" in rule_map
        assert rule_map["GST_TCS"].rate == 0.0050 # 0.5%
        assert rule_map["GST_TCS"].is_recoverable_credit is True
        
        # Verify TDS rule (either current 2025 Act code or historical 194-O code)
        has_tds = ("IT_TDS_SEC_393_1_TAB_8V" in rule_map) or ("IT_TDS_194O" in rule_map)
        assert has_tds, "Must contain statutory TDS rule"
        tds_rule = rule_map.get("IT_TDS_SEC_393_1_TAB_8V") or rule_map.get("IT_TDS_194O")
        assert tds_rule.rate == 0.0010 # 0.1%
        assert tds_rule.is_recoverable_credit is True
        
        assert "GST_APPAREL_5" in rule_map
        assert rule_map["GST_APPAREL_5"].rate == 0.0500 # 5%
    finally:
        db.close()
