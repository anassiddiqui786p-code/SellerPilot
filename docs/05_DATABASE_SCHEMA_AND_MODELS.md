# 05. DATABASE SCHEMA AND DATA MODELS (EXPANDED ARCHITECTURE)
**Document:** `SP-DOC-05`  
**Phase:** Phase 0 (Research & Architecture)  
**Revision:** 2.0.0 (Post-Audit 24-Table Architecture)  
**Database Engine:** SQLite 3 (WAL Mode) via SQLAlchemy 2.0 & Alembic  
**Target Capabilities Supported:** All 9 Core Platform Modules  

---

## 1. ARCHITECTURAL TOPOLOGY & MODULE SUPPORT

The expanded 24-table database schema is structured to support the long-term roadmap across all nine planned capabilities while maintaining high operational speed on local hardware:

```
+----------------------------------------------------------------------------------------------------+
|                                    24-TABLE DOMAIN MAPPING                                         |
+----------------------------------------------------------------------------------------------------+
| 1. Product Research & Competitor Intel: `competitor_benchmarks`, `competitor_evidence`, `keywords`,|
|                                         `product_opportunities`                                    |
| 2. Product Vision & Garment Catalog:    `products`, `product_variants`, `product_bundles`,         |
|                                         `product_images`, `image_versions`                         |
| 3. Inventory & Purchasing:              `suppliers`, `purchase_orders`, `stock_movements`          |
| 4. Pricing Intelligence:                `pricing_configs`, `pricing_history`, `tax_rules`          |
| 5. Catalogue Creation & SEO:            `catalogue_drafts`, `catalogue_exports`                    |
| 6. Image Studio:                        `product_images`, `image_versions`                         |
| 7. Sales & Settlement Analytics:        `orders`, `order_events`, `settlement_records`,            |
|                                         `settlement_line_items`                                    |
| 8. AI Business Advisor & System Ops:    `ai_provider_configs`, `ai_usage_logs`, `experiments`,     |
|                                         `system_settings`                                          |
+----------------------------------------------------------------------------------------------------+
```

---

## 2. COMPREHENSIVE RELATIONAL SCHEMA (DDL)

```sql
-- PRAGMAS FOR RELIABLE CONCURRENCY
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA busy_timeout = 5000;

-- 1. SUPPLIERS MASTER
CREATE TABLE suppliers (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    contact_person VARCHAR(128),
    phone VARCHAR(32),
    email VARCHAR(128),
    gstin VARCHAR(32),
    address TEXT,
    payment_terms VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. PRODUCTS (Master Garment Catalog)
CREATE TABLE products (
    id VARCHAR(36) PRIMARY KEY,
    sku VARCHAR(64) UNIQUE NOT NULL,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(64) NOT NULL DEFAULT 'Women Innerwear',
    sub_category VARCHAR(64) NOT NULL, -- Everyday Bra, Padded Bra, Panty, Camisole, etc.
    fabric VARCHAR(64) NOT NULL,        -- Combed Cotton, Cotton Blend, Polyamide, Modal
    pattern VARCHAR(64) DEFAULT 'Solid',-- Solid, Printed, Lace, Striped
    padding_type VARCHAR(64) NOT NULL,  -- Non-Padded, Lightly Padded, Padded
    wire_type VARCHAR(64) NOT NULL,     -- Non-Wired, Wired
    closure_type VARCHAR(64) DEFAULT 'Back Hook', -- Back Hook, Slip-On, Front Open
    coverage VARCHAR(64) DEFAULT 'Full Coverage', -- Full Coverage, Demi, Plunge
    multipack_count INTEGER NOT NULL DEFAULT 1,
    hsn_code VARCHAR(16) DEFAULT '6108',
    purchase_cost DECIMAL(10, 2) NOT NULL,
    target_mrp DECIMAL(10, 2) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'DRAFT', -- DRAFT, ACTIVE, ARCHIVED
    supplier_id VARCHAR(36) REFERENCES suppliers(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_sku ON products(sku);
CREATE INDEX idx_products_sub_category ON products(sub_category);

-- 3. PRODUCT VARIANTS (Physical Stock Keeping Units)
CREATE TABLE product_variants (
    id VARCHAR(36) PRIMARY KEY,
    product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    variant_sku VARCHAR(64) UNIQUE NOT NULL,
    size VARCHAR(32) NOT NULL,       -- S, M, L, XL or 32, 34, 36, 38
    cup_size VARCHAR(8),             -- B, C, D (NULL for panties/camisoles)
    color VARCHAR(64) NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    low_stock_threshold INTEGER NOT NULL DEFAULT 5,
    barcode VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_variants_sku ON product_variants(variant_sku);

-- 4. PRODUCT BUNDLES (Bill of Materials for Multipacks)
CREATE TABLE product_bundles (
    id VARCHAR(36) PRIMARY KEY,
    bundle_product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    constituent_variant_id VARCHAR(36) NOT NULL REFERENCES product_variants(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL DEFAULT 1
);

-- 5. PURCHASE ORDERS
CREATE TABLE purchase_orders (
    id VARCHAR(36) PRIMARY KEY,
    supplier_id VARCHAR(36) REFERENCES suppliers(id) ON DELETE RESTRICT,
    po_number VARCHAR(64) UNIQUE NOT NULL,
    order_date DATE NOT NULL,
    invoice_number VARCHAR(64),
    total_amount DECIMAL(10, 2) NOT NULL,
    gst_paid DECIMAL(10, 2) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'RECEIVED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. STOCK MOVEMENTS (Auditable Inventory Ledger)
CREATE TABLE stock_movements (
    id VARCHAR(36) PRIMARY KEY,
    variant_id VARCHAR(36) NOT NULL REFERENCES product_variants(id) ON DELETE CASCADE,
    movement_type VARCHAR(32) NOT NULL, -- INWARD, DISPATCH, RTO_RESTOCK, RETURN_RESTOCK, DAMAGE_WRITEOFF
    quantity INTEGER NOT NULL,          -- Positive for in, negative for out
    unit_cost DECIMAL(10, 2),
    reference_id VARCHAR(64),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_stock_movements_variant ON stock_movements(variant_id);

-- 7. PRODUCT IMAGES (Master Assets)
CREATE TABLE product_images (
    id VARCHAR(36) PRIMARY KEY,
    product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    file_path VARCHAR(512) NOT NULL,
    is_primary BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. IMAGE VERSIONS (Image Studio History)
CREATE TABLE image_versions (
    id VARCHAR(36) PRIMARY KEY,
    image_id VARCHAR(36) NOT NULL REFERENCES product_images(id) ON DELETE CASCADE,
    version_type VARCHAR(32) NOT NULL, -- RAW, BG_REMOVED, ENHANCED, SIZE_CHART, THUMBNAIL
    file_path VARCHAR(512) NOT NULL,
    width INTEGER,
    height INTEGER,
    transformation_params JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. COMPETITOR BENCHMARKS
CREATE TABLE competitor_benchmarks (
    id VARCHAR(36) PRIMARY KEY,
    product_id VARCHAR(36) REFERENCES products(id) ON DELETE SET NULL,
    competitor_url VARCHAR(1024),
    competitor_name VARCHAR(128),
    observed_price DECIMAL(10, 2) NOT NULL,
    mrp DECIMAL(10, 2),
    pack_size INTEGER DEFAULT 1,
    rating DECIMAL(3, 2),
    rating_count INTEGER,
    review_count INTEGER,
    snapshot_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_source VARCHAR(32) NOT NULL DEFAULT 'MANUAL' -- MANUAL, URL_PARSE, CSV_IMPORT
);

-- 10. COMPETITOR EVIDENCE (Screenshots & Raw Snapshots)
CREATE TABLE competitor_evidence (
    id VARCHAR(36) PRIMARY KEY,
    benchmark_id VARCHAR(36) NOT NULL REFERENCES competitor_benchmarks(id) ON DELETE CASCADE,
    evidence_type VARCHAR(32) NOT NULL, -- SCREENSHOT, HTML_SNAPSHOT, JSON_DUMP
    file_path VARCHAR(512),
    raw_payload JSON,
    captured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 11. KEYWORDS (Keyword Intelligence)
CREATE TABLE keywords (
    id VARCHAR(36) PRIMARY KEY,
    keyword VARCHAR(128) UNIQUE NOT NULL,
    category VARCHAR(64) NOT NULL,
    language VARCHAR(16) DEFAULT 'EN', -- EN, HI, HINGLISH
    source VARCHAR(32) NOT NULL,       -- MEESHO_AUTOSUGGEST, GOOGLE_TRENDS, AI_SUGGESTED
    search_intent VARCHAR(32) DEFAULT 'COMMERCIAL',
    relevance_score INTEGER DEFAULT 50,
    is_verified BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 12. PRODUCT OPPORTUNITY SCORES
CREATE TABLE product_opportunities (
    id VARCHAR(36) PRIMARY KEY,
    product_id VARCHAR(36) REFERENCES products(id) ON DELETE CASCADE,
    demand_score DECIMAL(5, 2) NOT NULL,
    competition_score DECIMAL(5, 2) NOT NULL,
    margin_score DECIMAL(5, 2) NOT NULL,
    return_risk_score DECIMAL(5, 2) NOT NULL,
    composite_opportunity_score DECIMAL(5, 2) NOT NULL,
    rationale TEXT NOT NULL,
    data_completeness_pct DECIMAL(5, 2) NOT NULL,
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 13. PRICING CONFIGS (Configurable Shipping & Return Assumptions)
CREATE TABLE pricing_configs (
    id VARCHAR(36) PRIMARY KEY,
    config_name VARCHAR(64) UNIQUE NOT NULL,
    forward_shipping_slabs JSON NOT NULL,
    reverse_shipping_slabs JSON NOT NULL,
    default_rto_rate DECIMAL(5, 4) DEFAULT 0.18,
    default_cr_rate DECIMAL(5, 4) DEFAULT 0.10,
    default_damage_rate DECIMAL(5, 4) DEFAULT 0.30,
    is_active BOOLEAN DEFAULT 1,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 14. PRICING HISTORY (Historical Simulation Records)
CREATE TABLE pricing_history (
    id VARCHAR(36) PRIMARY KEY,
    product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    purchase_cost DECIMAL(10, 2) NOT NULL,
    packaging_cost DECIMAL(10, 2) NOT NULL,
    forward_shipping DECIMAL(10, 2) NOT NULL,
    breakeven_price DECIMAL(10, 2) NOT NULL,
    recommended_price DECIMAL(10, 2) NOT NULL,
    projected_margin DECIMAL(10, 2) NOT NULL,
    assumptions JSON NOT NULL,
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 15. CATALOGUE DRAFTS (Listings & Compliance)
CREATE TABLE catalogue_drafts (
    id VARCHAR(36) PRIMARY KEY,
    product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    title_options JSON NOT NULL,
    selected_title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    bullet_points JSON NOT NULL,
    meesho_attributes JSON NOT NULL,
    legal_metrology JSON NOT NULL,
    quality_check_status VARCHAR(32) DEFAULT 'PENDING',
    is_approved BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 16. CATALOGUE EXPORTS
CREATE TABLE catalogue_exports (
    id VARCHAR(36) PRIMARY KEY,
    draft_id VARCHAR(36) NOT NULL REFERENCES catalogue_drafts(id) ON DELETE CASCADE,
    export_format VARCHAR(16) NOT NULL, -- CSV, XLSX, PDF
    file_path VARCHAR(512) NOT NULL,
    exported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 17. ORDERS (Ingested Marketplace Orders)
CREATE TABLE orders (
    id VARCHAR(36) PRIMARY KEY,
    sub_order_id VARCHAR(64) UNIQUE NOT NULL,
    variant_sku VARCHAR(64) REFERENCES product_variants(variant_sku),
    order_date DATE NOT NULL,
    customer_state VARCHAR(64),
    payment_mode VARCHAR(16) DEFAULT 'COD',
    order_status VARCHAR(32) NOT NULL, -- DELIVERED, RTO, CUSTOMER_RETURNED, CANCELLED
    selling_price DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_orders_sub_order ON orders(sub_order_id);
CREATE INDEX idx_orders_status ON orders(order_status);

-- 18. ORDER EVENTS (Lifecycle Milestones)
CREATE TABLE order_events (
    id VARCHAR(36) PRIMARY KEY,
    order_id VARCHAR(36) NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    event_type VARCHAR(32) NOT NULL, -- DISPATCHED, OUT_FOR_DELIVERY, DELIVERED, RTO_INITIATED, RETURN_REQUESTED
    event_timestamp TIMESTAMP NOT NULL,
    details TEXT
);

-- 19. SETTLEMENT RECORDS (Bank Payout Batches)
CREATE TABLE settlement_records (
    id VARCHAR(36) PRIMARY KEY,
    settlement_date DATE NOT NULL,
    bank_reference VARCHAR(64) UNIQUE NOT NULL,
    total_deposited DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 20. SETTLEMENT LINE ITEMS (Detailed Reconciliation)
CREATE TABLE settlement_line_items (
    id VARCHAR(36) PRIMARY KEY,
    settlement_id VARCHAR(36) REFERENCES settlement_records(id) ON DELETE CASCADE,
    sub_order_id VARCHAR(64) REFERENCES orders(sub_order_id),
    forward_shipping_deducted DECIMAL(10, 2) DEFAULT 0.00,
    reverse_shipping_deducted DECIMAL(10, 2) DEFAULT 0.00,
    tcs_deducted DECIMAL(10, 2) DEFAULT 0.00,
    tds_deducted DECIMAL(10, 2) DEFAULT 0.00,
    net_amount DECIMAL(10, 2) NOT NULL
);

-- 21. EXPERIMENTS (A/B & Performance Tracking)
CREATE TABLE experiments (
    id VARCHAR(36) PRIMARY KEY,
    product_id VARCHAR(36) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    experiment_type VARCHAR(32) NOT NULL, -- PRICE_CHANGE, TITLE_CHANGE, IMAGE_CHANGE
    start_date DATE NOT NULL,
    end_date DATE,
    pre_metrics JSON NOT NULL,
    post_metrics JSON,
    conclusion TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 22. AI PROVIDER CONFIGS
CREATE TABLE ai_provider_configs (
    id VARCHAR(36) PRIMARY KEY,
    provider_name VARCHAR(32) NOT NULL, -- GEMINI, OLLAMA, OPENAI
    model_identifier VARCHAR(64) NOT NULL,
    api_key_ref VARCHAR(128),
    is_active BOOLEAN DEFAULT 0,
    temperature DECIMAL(3, 2) DEFAULT 0.2,
    max_tokens INTEGER DEFAULT 1000,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 23. AI USAGE LOGS
CREATE TABLE ai_usage_logs (
    id VARCHAR(36) PRIMARY KEY,
    agent_name VARCHAR(64) NOT NULL,
    provider VARCHAR(32) NOT NULL,
    model_name VARCHAR(64) NOT NULL,
    prompt_hash VARCHAR(64) NOT NULL,
    tokens_input INTEGER DEFAULT 0,
    tokens_output INTEGER DEFAULT 0,
    estimated_cost_usd DECIMAL(10, 6) DEFAULT 0.00,
    execution_time_ms INTEGER NOT NULL,
    status VARCHAR(32) DEFAULT 'SUCCESS',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 24. TAX RULES (Configurable Statutory Master)
CREATE TABLE tax_rules (
    id VARCHAR(36) PRIMARY KEY,
    tax_code VARCHAR(32) UNIQUE NOT NULL,
    tax_name VARCHAR(128) NOT NULL,
    rate DECIMAL(6, 4) NOT NULL,
    effective_date DATE NOT NULL,
    expiry_date DATE,
    official_source VARCHAR(255) NOT NULL,
    is_recoverable_credit BOOLEAN NOT NULL DEFAULT 0,
    last_verified_date DATE NOT NULL
);
```
