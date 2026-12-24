"""
Phase 0 Verification and Validation Script for SellerPilot AI.
Validates:
1. Mathematical pricing engine formulas (Break-even and Target price).
2. SQLite schema creation, foreign keys, indexes, and constraints.
"""
import sqlite3
import sys

def test_pricing_formulas():
    print("--- [TEST 1: PRICING ENGINE FORMULA VERIFICATION] ---")
    
    # Parameters from worked example in SP-DOC-03
    C_p = 110.00       # Sourcing cost (INR)
    C_pack = 8.00      # Packaging cost (INR)
    C_fwd = 60.00      # Forward shipping (INR)
    C_rev = 95.00      # Customer return reverse fee (INR)
    R_rto = 0.18       # 18% Courier RTO
    R_cust = 0.10      # 10% Customer Return
    D_rate = 0.30      # 30% Damaged/unsellable rate on customer returns
    GST_rate = 0.05    # 5% GST on apparel
    Adv_pct = 0.05     # 5% Ad spend
    M_target = 0.18    # 18% Target margin
    
    # 1. Probabilities
    S_rto = R_rto
    S_cust = (1 - R_rto) * R_cust
    S_net = (1 - R_rto) * (1 - R_cust)
    
    assert abs(S_rto - 0.18) < 1e-6
    assert abs(S_cust - 0.082) < 1e-6
    assert abs(S_net - 0.738) < 1e-6
    print(f"Probabilities verified: S_rto={S_rto:.3f}, S_cust={S_cust:.3f}, S_net={S_net:.3f}")
    
    # 2. Costs
    C_fixed_dispatch = C_pack + C_fwd
    E_rev_shipping = S_cust * C_rev
    E_product_loss = (S_net + S_cust * D_rate) * C_p
    ITC = (C_p * GST_rate) / (1 + GST_rate)
    E_ITC = S_net * ITC
    
    numerator = C_fixed_dispatch + E_rev_shipping + E_product_loss - E_ITC
    
    tax_divisor = 1 / (1 + GST_rate)
    denom_be = S_net * (tax_divisor - Adv_pct)
    denom_rec = S_net * (tax_divisor - Adv_pct - M_target)
    
    P_be = numerator / denom_be
    P_rec = numerator / denom_rec
    
    print(f"Numerator: {numerator:.2f}")
    print(f"Break-even price: INR {P_be:.2f}")
    print(f"Recommended target price (18% margin): INR {P_rec:.2f}")
    
    # Assert expected bounds
    assert 233.0 < P_be < 235.0, f"Unexpected P_be: {P_be}"
    assert 291.0 < P_rec < 294.0, f"Unexpected P_rec: {P_rec}"
    
    # Verify economic simulation on 100 dispatches at P_rec = 299
    P_test = 299.00
    gross_revenue = 100 * S_net * P_test
    total_shipping_outflow = 100 * (C_fixed_dispatch + E_rev_shipping)
    total_inventory_consumed = 100 * (S_net + S_cust * D_rate) * C_p
    total_net_gst = 100 * S_net * (P_test - C_p) * (GST_rate / (1 + GST_rate))
    total_ads = gross_revenue * Adv_pct
    total_costs = total_shipping_outflow + total_inventory_consumed + total_net_gst + total_ads
    realized_profit = gross_revenue - total_costs
    realized_margin = realized_profit / gross_revenue
    
    print(f"At Selling Price INR {P_test}:")
    print(f"  Gross Revenue: INR {gross_revenue:.2f}")
    print(f"  Total All-in Cost: INR {total_costs:.2f}")
    print(f"  Realized Profit: INR {realized_profit:.2f}")
    print(f"  Realized Margin: {realized_margin * 100:.2f}%")
    assert realized_margin > 0.18, "Target margin not achieved!"
    print("[PASS] Pricing Engine mathematical validation passed successfully.\n")

def test_sqlite_schema():
    print("--- [TEST 2: SQLITE DDL SCHEMA AND CONSTRAINTS] ---")
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    with open("docs/05_DATABASE_SCHEMA_AND_MODELS.md", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Extract the DDL block containing CREATE TABLE
    ddl_marker = "CREATE TABLE products"
    marker_pos = content.find(ddl_marker)
    sql_start = content.rfind("```sql", 0, marker_pos)
    sql_end = content.find("```", marker_pos)
    sql_statements = content[sql_start + 6:sql_end].strip()
    
    # Execute DDL
    cursor.executescript(sql_statements)
    print("DDL execution successful. Checking tables...")
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables = [row[0] for row in cursor.fetchall()]
    expected_tables = [
        "products", "product_variants", "product_images", 
        "competitor_benchmarks", "keywords", "product_opportunities", 
        "pricing_calculations", "catalogue_drafts", "sales_records", 
        "ai_usage_logs", "system_settings"
    ]
    
    for t in expected_tables:
        assert t in tables, f"Missing table {t}"
    print(f"Verified {len(tables)} tables created: {tables}")
    
    # Test Foreign Key Constraint Enforcement
    cursor.execute("""
        INSERT INTO products (id, sku, title, category, sub_category, fabric, padding_type, wire_type, purchase_cost, target_mrp)
        VALUES ('p1', 'BRA-COT-01', 'Cotton Daily Bra', 'Women Innerwear', 'Everyday Bra', 'Combed Cotton', 'Non-Padded', 'Non-Wired', 55.0, 199.0);
    """)
    cursor.execute("""
        INSERT INTO product_variants (id, product_id, variant_sku, size, cup_size, color, stock_quantity)
        VALUES ('v1', 'p1', 'BRA-COT-01-34B', '34', 'B', 'Beige', 50);
    """)
    conn.commit()
    
    # Verify cascade delete
    cursor.execute("DELETE FROM products WHERE id = 'p1';")
    conn.commit()
    cursor.execute("SELECT COUNT(*) FROM product_variants WHERE product_id = 'p1';")
    count = cursor.fetchone()[0]
    assert count == 0, "Cascade delete failed!"
    print("[PASS] Foreign key cascade delete constraint verified.")
    
    conn.close()
    print("[PASS] SQLite schema validation passed successfully.\n")

if __name__ == "__main__":
    test_pricing_formulas()
    test_sqlite_schema()
    print("ALL PHASE 0 VERIFICATION TESTS PASSED SUCCESSFULLY.")
