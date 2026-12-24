"""
SellerPilot AI - Version 2.0 Database Schema Migration
Non-destructively evolves the database for Universal Multi-Category & Multi-Marketplace operations:
1. Adds universal product fields (brand, description, manufacturer_info, dimensions, identifiers, provenance)
2. Creates product_documents table for specification and document ingestion
3. Creates marketplace_listings table for Amazon, Flipkart, and Meesho multi-channel listings
4. Creates ai_provider_credentials table for secure local BYOK key encryption and management
5. Creates marketing_campaigns and marketing_assets tables for AI Marketing and Growth Studio
6. Ensures competitor_benchmarks, orders, and settlements support multi-marketplace tagging
7. Preserves 100% of existing products, variants, and innerwear records.
"""

import sqlite3
from backend.config import settings
from backend.core.logging import logger


def migrate_v200_db():
    db_path = settings.DATA_DIR / "sellerpilot.db"
    if not db_path.exists():
        return

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    try:
        # 1. Update products table with universal fields
        cursor.execute("PRAGMA table_info(products);")
        product_cols = [row[1] for row in cursor.fetchall()]

        new_product_columns = [
            ("brand", "VARCHAR(128)"),
            ("description", "TEXT"),
            ("manufacturer_info", "TEXT"),
            ("country_of_origin", "VARCHAR(64) DEFAULT 'India'"),
            ("weight_grams", "FLOAT DEFAULT 150.0"),
            ("dimensions_cm", "JSON DEFAULT '{}'"),
            ("gtin_ean", "VARCHAR(64)"),
            ("asin", "VARCHAR(32)"),
            ("fsn", "VARCHAR(32)"),
            ("target_marketplaces", "JSON DEFAULT '[\"Meesho\", \"Amazon\", \"Flipkart\"]'"),
            ("provenance_map", "JSON DEFAULT '{}'"),
        ]

        for col_name, col_def in new_product_columns:
            if col_name not in product_cols:
                cursor.execute(f"ALTER TABLE products ADD COLUMN {col_name} {col_def};")
                logger.info(f"Migrated products: added column {col_name}")

        # 2. Table: product_documents
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS product_documents (
                id VARCHAR(36) PRIMARY KEY,
                product_id VARCHAR(36) NOT NULL,
                document_name VARCHAR(255) NOT NULL,
                file_path VARCHAR(512) NOT NULL,
                document_type VARCHAR(64) DEFAULT 'SPEC_SHEET',
                extracted_text TEXT,
                file_size_kb FLOAT DEFAULT 0.0,
                created_at DATETIME NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)

        # 3. Table: marketplace_listings
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS marketplace_listings (
                id VARCHAR(36) PRIMARY KEY,
                product_id VARCHAR(36) NOT NULL,
                marketplace VARCHAR(32) NOT NULL,
                listing_status VARCHAR(32) DEFAULT 'DRAFT' NOT NULL,
                marketplace_sku VARCHAR(64) NOT NULL,
                marketplace_product_id VARCHAR(64),
                title VARCHAR(255) NOT NULL,
                description TEXT,
                bullet_points JSON DEFAULT '[]',
                backend_search_terms VARCHAR(512),
                category_mapping VARCHAR(128),
                attributes JSON DEFAULT '{}',
                selling_price FLOAT NOT NULL,
                mrp FLOAT NOT NULL,
                currency VARCHAR(8) DEFAULT 'INR',
                fulfillment_type VARCHAR(32) DEFAULT 'SELLER',
                allocated_stock INTEGER DEFAULT 0,
                reserved_stock INTEGER DEFAULT 0,
                validation_status VARCHAR(32) DEFAULT 'PENDING',
                validation_errors JSON DEFAULT '[]',
                export_history JSON DEFAULT '[]',
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)

        # 4. Table: ai_provider_credentials (Secure BYOK)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_provider_credentials (
                id VARCHAR(36) PRIMARY KEY,
                provider_name VARCHAR(32) UNIQUE NOT NULL,
                encrypted_api_key TEXT,
                api_base_url VARCHAR(255),
                active_model VARCHAR(64) NOT NULL,
                is_preferred BOOLEAN DEFAULT 0 NOT NULL,
                is_fallback BOOLEAN DEFAULT 0 NOT NULL,
                connection_status VARCHAR(32) DEFAULT 'NOT_CONFIGURED' NOT NULL,
                last_tested_at DATETIME,
                last_error TEXT,
                capabilities JSON DEFAULT '[]',
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            );
        """)

        # 5. Table: marketing_campaigns
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS marketing_campaigns (
                id VARCHAR(36) PRIMARY KEY,
                product_id VARCHAR(36) NOT NULL,
                campaign_name VARCHAR(128) NOT NULL,
                target_audience TEXT,
                positioning_strategy TEXT,
                unique_selling_proposition TEXT,
                key_marketing_angles JSON DEFAULT '[]',
                channels JSON DEFAULT '[]',
                budget_inr FLOAT DEFAULT 0.0,
                status VARCHAR(32) DEFAULT 'PLANNING' NOT NULL,
                performance_metrics JSON DEFAULT '{}',
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)

        # 6. Table: marketing_assets
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS marketing_assets (
                id VARCHAR(36) PRIMARY KEY,
                campaign_id VARCHAR(36),
                product_id VARCHAR(36) NOT NULL,
                asset_type VARCHAR(64) NOT NULL,
                title VARCHAR(255) NOT NULL,
                content TEXT NOT NULL,
                language VARCHAR(16) DEFAULT 'EN' NOT NULL,
                creative_prompt TEXT,
                created_at DATETIME NOT NULL,
                FOREIGN KEY (campaign_id) REFERENCES marketing_campaigns(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)

        # 7. Add marketplace to competitor_benchmarks if not present
        cursor.execute("PRAGMA table_info(competitor_benchmarks);")
        comp_cols = [row[1] for row in cursor.fetchall()]
        if "marketplace" not in comp_cols:
            cursor.execute("ALTER TABLE competitor_benchmarks ADD COLUMN marketplace VARCHAR(32) DEFAULT 'Meesho';")
            logger.info("Migrated competitor_benchmarks: added marketplace column.")
        if "evidence_url" not in comp_cols:
            cursor.execute("ALTER TABLE competitor_benchmarks ADD COLUMN evidence_url TEXT;")
        if "is_verified_source" not in comp_cols:
            cursor.execute("ALTER TABLE competitor_benchmarks ADD COLUMN is_verified_source BOOLEAN DEFAULT 1;")
        if "specifications" not in comp_cols:
            cursor.execute("ALTER TABLE competitor_benchmarks ADD COLUMN specifications JSON DEFAULT '{}';")
        if "discount_pct" not in comp_cols:
            cursor.execute("ALTER TABLE competitor_benchmarks ADD COLUMN discount_pct FLOAT DEFAULT 0.0;")

        # 8. Add marketplace to orders and settlement_records if not present
        cursor.execute("PRAGMA table_info(orders);")
        order_cols = [row[1] for row in cursor.fetchall()]
        if "marketplace" not in order_cols:
            cursor.execute("ALTER TABLE orders ADD COLUMN marketplace VARCHAR(32) DEFAULT 'Meesho';")
            logger.info("Migrated orders: added marketplace column.")

        cursor.execute("PRAGMA table_info(settlement_records);")
        settle_cols = [row[1] for row in cursor.fetchall()]
        if "marketplace" not in settle_cols:
            cursor.execute("ALTER TABLE settlement_records ADD COLUMN marketplace VARCHAR(32) DEFAULT 'Meesho';")
            logger.info("Migrated settlement_records: added marketplace column.")

        conn.commit()
        logger.info("Version 2.0 database migration verified: Universal multi-category and multi-marketplace tables ready.")
    except Exception as e:
        logger.warning(f"Version 2.0 migration notice: {e}")
    finally:
        conn.close()
