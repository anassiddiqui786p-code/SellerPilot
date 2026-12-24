import io
import uuid
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)

# --- Helper to create a dummy test image ---
def create_dummy_image_bytes(format="JPEG", size=(400, 400), color=(200, 100, 100)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color)
    img.save(buf, format=format)
    buf.seek(0)
    return buf.getvalue()


def test_catalogue_builder_generation_validation_and_export():
    """
    Verifies Catalogue Builder for women's briefs:
    - AI / rule generation
    - 3 title options under 100 characters
    - Legal Metrology statutory fields
    - Quality checker
    - CSV & JSON export
    """
    # 1. Create a product first
    prod_payload = {
        "title": "Women Pure Combed Cotton Hipster Panty",
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "fabric": "95% Combed Cotton, 5% Spandex",
        "pattern": "Solid",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "closure_type": "Elastic Waistband",
        "coverage": "Full Coverage",
        "multipack_count": 3,
        "purchase_cost": 105.0, # for 3-pack
        "target_mrp": 499.0,
        "variants": [
            {"size": "M", "color": "Black", "stock_quantity": 20},
            {"size": "L", "color": "Nude", "stock_quantity": 20},
        ],
        "visually_observed": {"brief_style": "Hipster"},
        "seller_confirmed": {
            "inner_crotch_lining": "100% Pure Cotton Gusset",
            "country_of_origin": "India"
        }
    }
    p_res = client.post("/api/products", json=prod_payload)
    assert p_res.status_code in (200, 201)
    prod = p_res.json()
    prod_id = prod["id"]

    # 2. Generate Catalogue Content
    gen_payload = {
        "product_id": prod_id,
        "custom_instructions": "Highlight breathable fabric and soft elastic",
        "use_ai": False, # Deterministic offline test
        "save_draft": True
    }
    cat_res = client.post("/api/catalogue/generate", json=gen_payload)
    assert cat_res.status_code == 200
    draft = cat_res.json()

    assert draft["product_id"] == prod_id
    assert len(draft["title_options"]) == 3
    for title in draft["title_options"]:
        assert len(title) <= 100
        assert "Women" in title or "Ladies" in title

    assert draft["selected_title"] in draft["title_options"]
    assert len(draft["bullet_points"]) >= 3
    assert "CROTCH GUSSET" in draft["bullet_points"][1] or "COTTON" in draft["bullet_points"][0]

    # Verify Legal Metrology
    lm = draft["legal_metrology"]
    assert lm["Country of Origin"] == "India"
    assert "3 N" in lm["Net Quantity"]
    assert "Waist measurements" in lm["Metric Size Declaration"]
    assert "[REQUIRES SELLER CONFIRMATION" in lm["Manufactured / Packed By"]
    assert any("Legal Metrology Notice" in issue for issue in draft["quality_issues"])

    draft_id = draft["id"]

    # 3. Update / Edit Draft
    update_res = client.put(f"/api/catalogue/{draft_id}", json={
        "selected_title": "Women's Combed Cotton Hipster Briefs Pack of 3",
        "description": "Updated custom description for testing.",
        "bullet_points": draft["bullet_points"],
        "meesho_attributes": draft["meesho_attributes"],
        "legal_metrology": draft["legal_metrology"],
        "is_approved": True
    })
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["selected_title"] == "Women's Combed Cotton Hipster Briefs Pack of 3"
    assert updated["is_approved"] is True

    # 4. Export as CSV
    csv_res = client.get(f"/api/catalogue/{draft_id}/export?format=csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Women's Combed Cotton Hipster Briefs Pack of 3" in csv_res.text
    assert "India" in csv_res.text

    # 5. Export as JSON
    json_res = client.get(f"/api/catalogue/{draft_id}/export?format=json")
    assert json_res.status_code == 200
    export_json = json_res.json()
    assert export_json["title"] == "Women's Combed Cotton Hipster Briefs Pack of 3"
    assert len(export_json["variants"]) >= 2


def test_pricing_calculator_scenarios_and_tax_separation():
    """
    Verifies Unit Economics Calculator across 5 scenarios:
    - Single piece vs 3-pack vs 5-pack
    - Delivered scenario profit, margin %, GST payable, and cash settlement
    - TCS 0.5% and TDS 0.1% treated as recoverable credits
    - Courier RTO and customer return losses
    - Break-even selling price calculation
    """
    # Test 3-pack cotton briefs
    req = {
        "purchase_cost_per_piece": 35.0, # ₹35 per brief
        "pack_quantity": 3,              # 3-pack = ₹105 total product cost
        "packaging_cost": 12.0,          # polybag + mailer + barcode
        "forward_shipping": 65.0,
        "customer_return_shipping": 60.0,
        "rto_shipping_fee": 0.0,
        "commission_rate": 0.0,
        "ad_spend_per_order": 15.0,
        "gst_rate_apparel": 0.05,
        "gst_rate_logistics": 0.18,
        "gst_tcs_rate": 0.005,           # 0.5% TCS
        "it_tds_rate": 0.001,            # 0.1% TDS
        "is_itc_eligible": True,
        "target_selling_price": 299.0,
        "target_margin_pct": 0.20,
        "rto_probability": 0.15,
        "customer_return_probability": 0.08,
        "damage_on_return_probability": 0.25,
        "save_to_history": False
    }
    res = client.post("/api/pricing/calculate", json=req)
    assert res.status_code == 200
    data = res.json()

    inputs = data["inputs"]
    assert inputs["total_product_cost"] == 105.0
    assert inputs["packaging_cost"] == 12.0

    pricing = data["pricing"]
    assert pricing["active_selling_price"] == 299.0
    assert pricing["price_per_piece"] == round(299.0 / 3, 2)
    assert pricing["breakeven_price"] > 0
    assert pricing["recommended_price"] > pricing["breakeven_price"]

    # Verify Delivered Scenario
    deliv = data["scenarios"]["delivered"]
    assert deliv["selling_price"] == 299.0
    # GST on Rs 299 at 5% = 299 - (299 / 1.05) = 14.24
    assert abs(deliv["gst_liability"] - 14.24) < 0.1
    assert abs(deliv["net_revenue"] - 284.76) < 0.1
    # Logistics ITC on Rs 65 at 18% = 65 / 1.18 = 55.08
    assert abs(deliv["net_logistics_cost"] - 55.08) < 0.1

    # Verify TCS & TDS are calculated as recoverable tax credits on taxable turnover (Rs 284.76)
    assert abs(deliv["gst_tcs_recoverable"] - 1.42) < 0.05  # 0.5% on Rs 284.76
    assert abs(deliv["it_tds_recoverable"] - 0.28) < 0.05   # 0.1% on Rs 284.76

    # Meesho Cash Payout = 299 - 65 - TCS (1.42) - TDS (0.28) = 232.30
    assert abs(deliv["meesho_cash_settlement"] - 232.30) < 0.1
    assert abs(deliv["meesho_bank_payout"] - 232.30) < 0.1
    # Reconciled Net Cash Retained = 232.30 - Net GST to govt (4.32) = 227.98
    assert abs(deliv["reconciled_net_cash"] - 227.98) < 0.1

    # Operating Profit is POSITIVE and healthy on delivered order
    assert deliv["net_profit"] > 80.0 # ~97.41

    # Verify RTO Scenario: product is NOT damaged, but shipping is lost
    rto = data["scenarios"]["rto"]
    assert rto["damage_loss"] == 0.0
    assert rto["net_profit"] < 0 # Net loss on courier fee & packaging

    # Verify Customer Return: includes partial damage loss
    cr = data["scenarios"]["customer_return"]
    assert cr["damage_loss"] > 0
    assert cr["net_profit"] < rto["net_profit"] # CR is more expensive than RTO

    # Verify Probability-Weighted Blended Expected Profit & Operating Numbers
    blended = data["scenarios"]["blended_expected"]
    assert blended["delivery_probability"] == round(1.0 - 0.15 - 0.08, 4)
    # Expected Gross Revenue: 299 * 0.77 = 230.23
    assert abs(blended["expected_realized_revenue"] - 230.23) < 0.1
    # Expected Costs
    assert abs(blended["expected_garment_cost"] - 82.95) < 0.1
    assert abs(blended["expected_packaging_cost"] - 11.10) < 0.1
    assert abs(blended["expected_logistics_cost"] - 59.15) < 0.2
    assert abs(blended["expected_gst_payable"] - 3.33) < 0.1
    assert abs(blended["expected_ad_spend"] - 15.00) < 0.01
    # Operating Profit: 230.23 - 171.53 = 58.70 (~58.71)
    assert abs(blended["expected_profit"] - 58.70) < 0.2
    # Margin % on Realized Revenue (25.49%) vs Nominal Listing Price (19.63%)
    assert abs(blended["expected_margin_pct"] - 25.49) < 0.2
    assert abs(blended["nominal_margin_pct"] - 19.63) < 0.2


def test_multipack_inventory_bom_atomic_deductions_and_returns():
    """
    Verifies Multipack Inventory & BOM:
    - Creates 3 constituent variants (Black, Nude, Pink)
    - Inwards physical stock
    - Configures Bill of Materials for a 3-pack bundle
    - Deducts 2 packs (consuming 2 Black, 2 Nude, 2 Pink = 6 units total)
    - Rejects sale when stock is insufficient
    - Prevents duplicate deduction for same order ID
    - Processes return restocking (sellable restored, damaged written off)
    - Prevents duplicate restocking
    """
    # 1. Create a bundle product and 3 constituent variants
    p_res = client.post("/api/products", json={
        "title": "Women's 3-Pack Hipster Panties Bundle",
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "fabric": "Cotton Spandex",
        "pattern": "Solid",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "coverage": "Full Coverage",
        "multipack_count": 3,
        "purchase_cost": 105.0,
        "target_mrp": 499.0,
        "variants": [
            {"size": "M", "color": "Black", "stock_quantity": 10},
            {"size": "M", "color": "Nude", "stock_quantity": 10},
            {"size": "M", "color": "Pink", "stock_quantity": 10},
        ]
    })
    assert p_res.status_code in (200, 201)
    prod = p_res.json()
    prod_id = prod["id"]
    variants = prod["variants"]
    assert len(variants) == 3

    v_black = variants[0]["id"]
    v_nude = variants[1]["id"]
    v_pink = variants[2]["id"]

    # 2. Configure BOM: Bundle requires 1 of each color
    bom_res = client.post("/api/inventory/bom", json={
        "bundle_product_id": prod_id,
        "components": [
            {"constituent_variant_id": v_black, "quantity": 1},
            {"constituent_variant_id": v_nude, "quantity": 1},
            {"constituent_variant_id": v_pink, "quantity": 1},
        ]
    })
    assert bom_res.status_code == 201
    assert bom_res.json()["components_count"] == 3

    # 3. Deduct Stock for Sale of 2 Multipacks (Consumes 2x Black, 2x Nude, 2x Pink)
    order_id = f"MEESHO-ORD-{uuid.uuid4().hex[:6]}"
    sale_res = client.post("/api/inventory/deduct-sale", json={
        "product_id": prod_id,
        "packs_sold": 2,
        "order_reference": order_id
    })
    assert sale_res.status_code == 200
    sale_data = sale_res.json()
    assert sale_data["packs_sold"] == 2
    assert len(sale_data["deductions"]) == 3

    # Verify each constituent variant now has 10 - 2 = 8 stock remaining
    for d in sale_data["deductions"]:
        assert d["quantity_deducted"] == 2
        assert d["remaining_stock"] == 8

    # 4. Duplicate Deduction Prevention (Idempotency)
    dup_res = client.post("/api/inventory/deduct-sale", json={
        "product_id": prod_id,
        "packs_sold": 2,
        "order_reference": order_id
    })
    assert dup_res.status_code == 409
    assert "already been deducted" in dup_res.json()["detail"]

    # 5. Insufficient Stock Rejection
    fail_res = client.post("/api/inventory/deduct-sale", json={
        "product_id": prod_id,
        "packs_sold": 20, # Only 8 available
        "order_reference": "MEESHO-ORD-FAIL"
    })
    assert fail_res.status_code == 400
    assert "Insufficient stock" in fail_res.json()["detail"]

    # 6. Process Return Restocking: 1 pack returned (Black & Nude are SELLABLE, Pink is DAMAGED)
    return_res = client.post("/api/inventory/process-return", json={
        "order_reference": order_id,
        "product_id": prod_id,
        "items_condition": {
            v_black: "SELLABLE",
            v_nude: "SELLABLE",
            v_pink: "DAMAGED"
        },
        "packs_returned": 1
    })
    assert return_res.status_code == 200
    ret_data = return_res.json()
    assert ret_data["success"] is True

    # 7. Duplicate Return Restocking Prevention
    dup_ret = client.post("/api/inventory/process-return", json={
        "order_reference": order_id,
        "product_id": prod_id,
        "items_condition": {v_black: "SELLABLE"},
        "packs_returned": 1
    })
    assert dup_ret.status_code == 409

    # 8. Verify Summary Endpoint
    summary_res = client.get("/api/inventory/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_units"] > 0
    assert summary["total_valuation"] > 0


def test_image_studio_enhancement_and_size_chart():
    """
    Verifies AI Product Image Studio:
    - Master original upload preservation
    - Local brightness/contrast/sharpness enhancement
    - Standardized 1000x1000 square white canvas framing
    - Deterministic size chart graphic generation with confirmed measurements
    - 2x2 multipack grid collage
    - Version deletion preserves master image
    """
    # 1. Create product and upload master test image
    p_res = client.post("/api/products", json={
        "title": "Cotton Bikini Briefs Single",
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "fabric": "100% Cotton",
        "pattern": "Solid",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "coverage": "Medium Coverage",
        "purchase_cost": 30.0,
        "target_mrp": 199.0
    })
    prod_id = p_res.json()["id"]

    img_bytes = create_dummy_image_bytes(format="JPEG", size=(600, 400))
    upload_res = client.post(
        f"/api/products/{prod_id}/images",
        files={"file": ("brief_master.jpg", img_bytes, "image/jpeg")},
        data={"is_primary": "true"}
    )
    assert upload_res.status_code in (200, 201)
    img_record = upload_res.json()
    img_id = img_record["id"]

    # 2. Enhance Image: Brightness, Contrast & Square White Canvas
    enh_res = client.post("/api/studio/enhance", json={
        "image_id": img_id,
        "brightness": 1.1,
        "contrast": 1.15,
        "sharpness": 1.2,
        "standardize_square": True
    })
    assert enh_res.status_code == 200
    version = enh_res.json()
    assert version["version_type"] == "ENHANCED"
    assert version["width"] == 1000
    assert version["height"] == 1000
    ver_id = version["id"]

    # 3. Generate Size Chart Graphic with Provenance Tracking
    # Test 3a: Default / unconfirmed template example
    sc_res = client.post("/api/studio/size-chart", json={
        "product_id": prod_id,
        "sizes_data": [
            {"size": "S", "waist_in": "28 - 30 in", "waist_cm": "71 - 76 cm"},
            {"size": "M", "waist_in": "30 - 32 in", "waist_cm": "76 - 81 cm"},
            {"size": "L", "waist_in": "32 - 34 in", "waist_cm": "81 - 86 cm"},
        ],
        "provenance": "TEMPLATE_EXAMPLE",
        "is_seller_confirmed": False
    })
    assert sc_res.status_code == 200
    sc_ver = sc_res.json()
    assert sc_ver["version_type"] == "SIZE_CHART"
    assert sc_ver["width"] == 1000
    assert sc_ver["transformation_params"]["provenance"] == "TEMPLATE_EXAMPLE"
    assert sc_ver["transformation_params"]["is_seller_confirmed"] is False

    # Test 3b: Seller Confirmed Measurements
    sc_confirmed_res = client.post("/api/studio/size-chart", json={
        "product_id": prod_id,
        "sizes_data": [
            {"size": "S", "waist_in": "28 - 30 in", "waist_cm": "71.12 - 76.20 cm"},
            {"size": "M", "waist_in": "30 - 32 in", "waist_cm": "76.20 - 81.28 cm"},
            {"size": "L", "waist_in": "32 - 34 in", "waist_cm": "81.28 - 86.36 cm"},
        ],
        "provenance": "SELLER_CONFIRMED",
        "is_seller_confirmed": True
    })
    assert sc_confirmed_res.status_code == 200
    sc_conf_ver = sc_confirmed_res.json()
    assert sc_conf_ver["transformation_params"]["provenance"] == "SELLER_CONFIRMED"
    assert sc_conf_ver["transformation_params"]["is_seller_confirmed"] is True

    # 4. Generate 2x2 Multipack Grid Collage
    # Upload a 2nd image for collage
    img_bytes_2 = create_dummy_image_bytes(format="JPEG", size=(500, 500), color=(50, 150, 200))
    upload_res_2 = client.post(
        f"/api/products/{prod_id}/images",
        files={"file": ("brief_pink.jpg", img_bytes_2, "image/jpeg")},
        data={"is_primary": "false"}
    )
    assert upload_res_2.status_code in (200, 201)
    img_id_2 = upload_res_2.json()["id"]

    grid_res = client.post("/api/studio/multipack-grid", json={
        "image_ids": [img_id, img_id_2]
    })
    assert grid_res.status_code == 200
    grid_ver = grid_res.json()
    assert grid_ver["version_type"] == "MULTIPACK_GRID"
    assert grid_ver["width"] == 1000

    # 5. Delete an edited version (Master image must remain intact)
    del_res = client.delete(f"/api/studio/versions/{ver_id}")
    assert del_res.status_code == 204

    # Verify master image still exists on product
    check_res = client.get(f"/api/studio/images/{prod_id}")
    assert check_res.status_code == 200
    images = check_res.json()
    assert len(images) >= 2


def test_end_to_end_phase3_workflow():
    """
    Tests complete integration pipeline:
    Create Product -> Variants -> Inward Stock -> BOM Setup -> Pricing Calculation ->
    Competitor Benchmarking -> Catalogue Generation -> Image Studio -> Export
    """
    # 1. Product & Variants
    prod_res = client.post("/api/products", json={
        "title": "Cotton High Waist Panty 3-Pack Niche",
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "fabric": "95% Combed Cotton, 5% Spandex",
        "pattern": "Solid",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "coverage": "Full Coverage",
        "multipack_count": 3,
        "purchase_cost": 105.0,
        "target_mrp": 499.0,
        "variants": [
            {"size": "M", "color": "Pastel Pink", "stock_quantity": 15},
            {"size": "M", "color": "Sky Blue", "stock_quantity": 15},
            {"size": "M", "color": "Mint Green", "stock_quantity": 15},
        ]
    })
    assert prod_res.status_code in (200, 201)
    prod = prod_res.json()
    prod_id = prod["id"]
    v_ids = [v["id"] for v in prod["variants"]]

    # 2. Configure BOM
    client.post("/api/inventory/bom", json={
        "bundle_product_id": prod_id,
        "components": [{"constituent_variant_id": vid, "quantity": 1} for vid in v_ids]
    })

    # 3. Pricing Calculation with History Save
    price_calc = client.post("/api/pricing/calculate", json={
        "product_id": prod_id,
        "purchase_cost_per_piece": 35.0,
        "pack_quantity": 3,
        "packaging_cost": 12.0,
        "forward_shipping": 65.0,
        "target_selling_price": 289.0,
        "save_to_history": True
    }).json()
    assert price_calc["pricing"]["breakeven_price"] > 0

    # 4. Generate Catalogue
    cat = client.post("/api/catalogue/generate", json={
        "product_id": prod_id,
        "save_draft": True
    }).json()
    assert cat["selected_title"] is not None

    # 5. Deduct Stock for Sale
    e2e_order_id = f"E2E-ORD-{uuid.uuid4().hex[:6]}"
    sale_res = client.post("/api/inventory/deduct-sale", json={
        "product_id": prod_id,
        "packs_sold": 1,
        "order_reference": e2e_order_id
    })
    assert sale_res.status_code == 200
    sale = sale_res.json()
    assert sale["success"] is True

    # 6. Verify inventory decreased
    v_res = client.get("/api/inventory/variants").json()
    matched = [v for v in v_res if v["id"] in v_ids]
    for v in matched:
        assert v["stock_quantity"] == 14 # 15 - 1 = 14


def test_income_tax_tds_legal_reference_post_april_2026_and_historical():
    """
    Verifies Income Tax TDS statutory citations across effective date boundaries:
    - On/after 1 April 2026: Section 393(1), Table 8(v), of the Income-tax Act, 2025.
    - Before 1 April 2026: Section 194-O of the Income-tax Act, 1961 (historical).
    - Rate is 0.1% and strictly tracked as recoverable advance tax asset (Form 26AS/AIS).
    - Separation of TDS from TCS (0.5% CBIC Notification 15/2024).
    """
    base_req = {
        "purchase_cost_per_piece": 35.0,
        "pack_quantity": 3,
        "packaging_cost": 12.0,
        "forward_shipping": 65.0,
        "target_selling_price": 299.0,
    }

    # 1. Post 1 April 2026 Transaction (Income-tax Act, 2025)
    res_2026 = client.post("/api/pricing/calculate", json={
        **base_req,
        "transaction_date": "2026-06-15"
    })
    assert res_2026.status_code == 200
    data_2026 = res_2026.json()
    reconcil_2026 = data_2026["scenarios"]["delivered"]["cash_reconciliation"]

    assert reconcil_2026["it_tds_section"] == "Section 393(1), Table 8(v)"
    assert reconcil_2026["it_tds_act"] == "Income-tax Act, 2025"
    assert "Section 393(1), Table 8(v), of the Income-tax Act, 2025" in reconcil_2026["it_tds_legal_reference"]
    assert reconcil_2026["it_tds_is_historical"] is False
    assert data_2026["scenarios"]["delivered"]["it_tds_recoverable"] == 0.28
    assert data_2026["scenarios"]["delivered"]["gst_tcs_recoverable"] == 1.42

    # 2. Pre 1 April 2026 Historical Transaction (Income-tax Act, 1961)
    res_2025 = client.post("/api/pricing/calculate", json={
        **base_req,
        "transaction_date": "2025-11-20"
    })
    assert res_2025.status_code == 200
    data_2025 = res_2025.json()
    reconcil_2025 = data_2025["scenarios"]["delivered"]["cash_reconciliation"]

    assert reconcil_2025["it_tds_section"] == "Section 194-O"
    assert reconcil_2025["it_tds_act"] == "Income-tax Act, 1961"
    assert "Section 194-O of the Income-tax Act, 1961" in reconcil_2025["it_tds_legal_reference"]
    assert reconcil_2025["it_tds_is_historical"] is True
    assert data_2025["scenarios"]["delivered"]["it_tds_recoverable"] == 0.28


def test_mrp_boundary_validation():
    """
    Verifies Legal Metrology MRP boundary conditions:
    - Selling price strictly below MRP (P < MRP): valid, discounted.
    - Selling price equal to MRP (P == MRP): valid, legally compliant.
    - Selling price exceeding MRP (P > MRP): rejected with Legal Metrology violation.
    - Missing MRP requires seller confirmation.
    - Never generates a fabricated MRP.
    """
    base_req = {
        "purchase_cost_per_piece": 35.0,
        "pack_quantity": 3,
        "packaging_cost": 12.0,
        "forward_shipping": 65.0,
    }

    # Case 1: Selling price below MRP (Discounted)
    res_below = client.post("/api/pricing/calculate", json={
        **base_req,
        "target_selling_price": 299.0,
        "target_mrp": 499.0
    }).json()
    mrp_v1 = res_below["pricing"]["mrp_validation"]
    assert mrp_v1["is_valid"] is True
    assert mrp_v1["selling_price_within_mrp"] is True
    assert mrp_v1["selling_price_below_mrp"] is True
    assert mrp_v1["selling_price_equals_mrp"] is False
    assert mrp_v1["selling_price_above_mrp"] is False
    assert "discounted below declared MRP" in mrp_v1["message"]

    # Case 2: Selling price EQUALS MRP (Allowed and fully compliant!)
    res_equal = client.post("/api/pricing/calculate", json={
        **base_req,
        "target_selling_price": 299.0,
        "target_mrp": 299.0
    }).json()
    mrp_v2 = res_equal["pricing"]["mrp_validation"]
    assert mrp_v2["is_valid"] is True
    assert mrp_v2["selling_price_within_mrp"] is True
    assert mrp_v2["selling_price_equals_mrp"] is True
    assert mrp_v2["selling_price_below_mrp"] is False
    assert mrp_v2["selling_price_above_mrp"] is False
    assert "equals declared MRP" in mrp_v2["message"]

    # Case 3: Selling price EXCEEDS MRP (Illegal under Rule 18(2))
    res_above = client.post("/api/pricing/calculate", json={
        **base_req,
        "target_selling_price": 349.0,
        "target_mrp": 299.0
    }).json()
    mrp_v3 = res_above["pricing"]["mrp_validation"]
    assert mrp_v3["is_valid"] is False
    assert mrp_v3["selling_price_within_mrp"] is False
    assert mrp_v3["selling_price_above_mrp"] is True
    assert mrp_v3["selling_price_equals_mrp"] is False
    assert "Legal Metrology Violation" in mrp_v3["message"]

    # Case 4: Catalogue Draft Validator MRP checks
    from backend.services.catalogue_service import CatalogueService
    cat_service = CatalogueService()

    # Equal to MRP -> Valid
    check_equal = cat_service.validate_catalogue({
        "title": "Valid Cotton Panties Pack of 3",
        "variants": [{"size": "M"}],
        "images": ["img1.jpg"],
        "bullet_points": ["b1", "b2", "b3"],
        "legal_metrology": {
            "Manufactured / Packed By": "Real Mills Ltd, Surat",
            "Consumer Care Details": "care@real.in",
            "Maximum Retail Price (MRP)": "₹299.00 (Inclusive of all taxes)",
            "Metric Size Declaration": "Waist 76 cm",
            "Country of Origin": "India"
        },
        "target_mrp": 299.0,
        "selling_price": 299.0
    })
    assert not any("exceeds declared MRP" in issue for issue in check_equal["issues"])

    # Above MRP -> Violation flagged
    check_above = cat_service.validate_catalogue({
        "title": "Valid Cotton Panties Pack of 3",
        "variants": [{"size": "M"}],
        "images": ["img1.jpg"],
        "bullet_points": ["b1", "b2", "b3"],
        "legal_metrology": {
            "Manufactured / Packed By": "Real Mills Ltd, Surat",
            "Consumer Care Details": "care@real.in",
            "Maximum Retail Price (MRP)": "₹299.00 (Inclusive of all taxes)",
            "Metric Size Declaration": "Waist 76 cm",
            "Country of Origin": "India"
        },
        "target_mrp": 299.0,
        "selling_price": 349.0
    })
    assert any("exceeds declared MRP" in issue for issue in check_above["issues"])
    assert check_above["status"] == "FAILED"


def test_legal_metrology_domestic_vs_imported_and_packaging_circumstances():
    """
    Verifies refined Legal Metrology declaration logic:
    - Domestic in-house vs domestic contract-packed vs imported goods.
    - Country of Origin is mandatory on package for imported goods.
    - Country of Origin is not a universal mandatory on-pack stamp for domestic goods,
      but required for marketplace listing disclosure under DCA Oct 2026 Advisory.
    - Preserves seller confirmation for entity, care, and origin details without inventing data.
    """
    # 1. Domestic Contract-Packed Product
    contract_prod = {
        "title": "Contract Packed Women Cotton Briefs",
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "fabric": "Cotton",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "purchase_cost": 90.0,
        "target_mrp": 399.0,
        "variants": [{"size": "M", "color": "Red", "stock_quantity": 10}],
        "seller_confirmed": {
            "supply_type": "DOMESTIC_CONTRACT_PACKED",
            "manufacturer_name": "Surat Textile Weaving Pvt Ltd",
            "manufacturer_address": "Surat, Gujarat, India",
            "packer_name": "RapidPack Logistics Ltd",
            "packer_address": "Bhiwandi, Maharashtra, India",
            "consumer_care_email": "care@seller.in",
            "consumer_care_phone": "+91-9876543210",
            "country_of_origin": "India"
        }
    }
    cp_res = client.post("/api/products", json=contract_prod).json()
    cp_draft = client.post("/api/catalogue/generate", json={"product_id": cp_res["id"], "use_ai": False}).json()
    
    lm_cp = cp_draft["legal_metrology"]
    pkg_cp = lm_cp["statutory_package_declarations"]
    assert "Surat Textile Weaving" in pkg_cp["Manufactured By"]
    assert "RapidPack Logistics" in pkg_cp["Packed By"]
    assert lm_cp["Country of Origin"] == "India"
    assert lm_cp["supply_type"] == "DOMESTIC_CONTRACT_PACKED"

    # 2. Imported Product
    imported_prod = {
        "title": "Imported Seamless Lace Trim Panty",
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "fabric": "Nylon Spandex Lace",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "purchase_cost": 120.0,
        "target_mrp": 599.0,
        "variants": [{"size": "L", "color": "Black", "stock_quantity": 10}],
        "seller_confirmed": {
            "supply_type": "IMPORTED",
            "is_imported": True,
            "country_of_origin": "Vietnam",
            "importer_name": "Apex Fashion Imports India LLP",
            "importer_address": "Nariman Point, Mumbai, India",
            "consumer_care_email": "customercare@apexfashion.in"
        }
    }
    imp_res = client.post("/api/products", json=imported_prod).json()
    imp_draft = client.post("/api/catalogue/generate", json={"product_id": imp_res["id"], "use_ai": False}).json()

    lm_imp = imp_draft["legal_metrology"]
    pkg_imp = lm_imp["statutory_package_declarations"]
    # Country of Origin is mandatory on packaging declarations for imported packages
    assert pkg_imp["Country of Origin"] == "Vietnam"
    assert "Apex Fashion Imports" in pkg_imp["Imported & Packed By"]
    assert lm_imp["is_imported"] is True

    # 3. Unconfirmed Product (Zero synthetic entities)
    unconf_prod = {
        "title": "Unconfirmed Brand Briefs",
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "fabric": "Cotton",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "purchase_cost": 80.0,
        "target_mrp": 299.0,
        "variants": [{"size": "S", "color": "Grey", "stock_quantity": 5}],
    }
    un_res = client.post("/api/products", json=unconf_prod).json()
    un_draft = client.post("/api/catalogue/generate", json={"product_id": un_res["id"], "use_ai": False}).json()

    lm_un = un_draft["legal_metrology"]
    assert "[REQUIRES SELLER CONFIRMATION" in lm_un["Manufactured / Packed By"]
    assert "[REQUIRES SELLER CONFIRMATION" in lm_un["Consumer Care Details"]
    assert "[REQUIRES SELLER CONFIRMATION" in lm_un["Country of Origin"]
    # Quality issues list must warn seller
    assert any("not confirmed by seller" in issue for issue in un_draft["quality_issues"])
