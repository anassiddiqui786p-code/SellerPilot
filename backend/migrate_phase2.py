import sqlite3
from backend.config import settings

def migrate_phase2_db():
    db_file = settings.DATA_DIR / "sellerpilot.db"
    con = sqlite3.connect(db_file)
    cur = con.cursor()

    def check_and_add(table, col, col_type):
        cols = [r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]
        if col not in cols:
            print(f"Adding {col} to {table}...")
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_type};")

    check_and_add("products", "category_id", "VARCHAR(36)")
    check_and_add("products", "product_type", "VARCHAR(64)")

    check_and_add("competitor_benchmarks", "category_id", "VARCHAR(36)")
    check_and_add("competitor_benchmarks", "category", "VARCHAR(64) DEFAULT 'Women Innerwear'")
    check_and_add("competitor_benchmarks", "sub_category", "VARCHAR(64) DEFAULT 'Womens Briefs and Panties'")
    check_and_add("competitor_benchmarks", "product_type", "VARCHAR(64)")
    check_and_add("competitor_benchmarks", "marketplace", "VARCHAR(32) DEFAULT 'MEESHO'")
    check_and_add("competitor_benchmarks", "title", "VARCHAR(255)")
    check_and_add("competitor_benchmarks", "brand", "VARCHAR(128)")
    check_and_add("competitor_benchmarks", "description", "TEXT")
    check_and_add("competitor_benchmarks", "category_attributes", "JSON")
    check_and_add("competitor_benchmarks", "image_urls", "JSON")

    check_and_add("keywords", "category_id", "VARCHAR(36)")
    check_and_add("keywords", "sub_category", "VARCHAR(64)")
    check_and_add("keywords", "product_type", "VARCHAR(64)")
    check_and_add("keywords", "search_volume_indicator", "VARCHAR(32) DEFAULT 'UNKNOWN'")
    check_and_add("keywords", "competition_indicator", "VARCHAR(32) DEFAULT 'UNKNOWN'")
    check_and_add("keywords", "confidence", "FLOAT DEFAULT 1.0")
    check_and_add("keywords", "evidence_notes", "TEXT")

    check_and_add("product_opportunities", "category_id", "VARCHAR(36)")
    check_and_add("product_opportunities", "category_name", "VARCHAR(64) DEFAULT 'Women Innerwear'")
    check_and_add("product_opportunities", "sub_category", "VARCHAR(64)")
    check_and_add("product_opportunities", "product_type", "VARCHAR(64)")
    check_and_add("product_opportunities", "target_niche", "VARCHAR(128) DEFAULT 'General Niche'")
    check_and_add("product_opportunities", "differentiation_opportunities", "JSON")
    check_and_add("product_opportunities", "pricing_position", "JSON")
    check_and_add("product_opportunities", "missing_research", "JSON")
    check_and_add("product_opportunities", "risks_and_limitations", "JSON")

    con.commit()
    con.close()
    print("Database migration for Phase 2 successfully completed!")

if __name__ == "__main__":
    migrate_phase2_db()
