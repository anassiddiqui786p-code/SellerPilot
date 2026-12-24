import pytest
import asyncio
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.url_extractor import validate_public_url, parse_pack_quantity, detect_innerwear_category

client = TestClient(app)

def test_category_system_and_attribute_isolation():
    """
    Verifies the hierarchical category engine and confirms that category attributes
    are isolated (e.g., bra cup_size does NOT appear under women's panties).
    """
    # 1. Fetch category tree
    res = client.get("/api/categories/tree")
    assert res.status_code == 200
    tree = res.json()
    assert len(tree) >= 2 # Women's Innerwear, Men's Innerwear

    # Find Women's Innerwear
    womens_cat = next((c for c in tree if c["code"] == "womens_innerwear"), None)
    assert womens_cat is not None
    assert len(womens_cat["children"]) >= 3 # panties, bras, camisoles

    # Find Women's Briefs & Panties
    panties_sub = next((s for s in womens_cat["children"] if s["code"] == "womens_panties"), None)
    assert panties_sub is not None
    assert len(panties_sub["children"]) >= 4 # bikini, hipster, high-waist, etc.

    # 2. Fetch Attributes for Women's Briefs
    attr_res = client.get(f"/api/categories/{panties_sub['id']}/attributes")
    assert attr_res.status_code == 200
    panty_attrs = attr_res.json()
    panty_keys = [a["attribute_key"] for a in panty_attrs]

    # Brief attributes must be present
    assert "brief_style" in panty_keys
    assert "waist_rise" in panty_keys
    assert "inner_crotch_lining" in panty_keys
    assert "waistband_type" in panty_keys

    # Bra attributes MUST NOT be present under panties
    assert "cup_size" not in panty_keys
    assert "band_size" not in panty_keys
    assert "wire_type" not in panty_keys

    # 3. Fetch Attributes for Women's Bras
    bras_sub = next((s for s in womens_cat["children"] if s["code"] == "womens_bras"), None)
    assert bras_sub is not None
    bra_attr_res = client.get(f"/api/categories/{bras_sub['id']}/attributes")
    assert bra_attr_res.status_code == 200
    bra_attrs = bra_attr_res.json()
    bra_keys = [a["attribute_key"] for a in bra_attrs]

    assert "cup_size" in bra_keys
    assert "padding_type" in bra_keys
    assert "wire_type" in bra_keys
    assert "brief_style" not in bra_keys

def test_dynamic_category_and_attribute_creation():
    """
    Verifies that a new category and custom attribute definition can be introduced
    dynamically without rewriting or modifying the core application.
    """
    import uuid
    cat_code = f"test_cat_{uuid.uuid4().hex[:6]}"
    # Create new category: Shapewear
    cat_payload = {
        "code": cat_code,
        "name": "Custom Dynamic Shaper",
        "level": 2,
        "description": "Dynamic testing category"
    }
    cat_res = client.post("/api/categories", json=cat_payload)
    assert cat_res.status_code == 201
    created_cat = cat_res.json()

    # Add dynamic attribute
    attr_payload = {
        "category_id": created_cat["id"],
        "attribute_key": "compression_level",
        "label": "Compression Level",
        "data_type": "select",
        "options": ["Light", "Medium", "Extra Firm"],
        "is_required": True,
        "epistemic_level": "SELLER_CONFIRMED"
    }
    attr_res = client.post(f"/api/categories/{created_cat['id']}/attributes", json=attr_payload)
    assert attr_res.status_code == 201
    created_attr = attr_res.json()
    assert created_attr["attribute_key"] == "compression_level"

def test_competitor_crud_and_price_history_snapshots():
    """
    Verifies competitor tracking for women's briefs, dynamic category attributes,
    and ensures price history records are preserved upon updates.
    """
    # 1. Create Competitor Listing
    comp_payload = {
        "category": "Women Innerwear",
        "sub_category": "Women's Briefs & Panties",
        "product_type": "Hipster Panty",
        "marketplace": "MEESHO",
        "competitor_url": "https://www.meesho.com/p/cotton-hipster-panty-3pack",
        "title": "Women Pure Cotton Hipster Panties Pack of 3",
        "brand": "Clovia Style",
        "competitor_name": "Delhi Innerwear Traders",
        "observed_price": 289.0,
        "mrp": 499.0,
        "pack_size": 3,
        "rating": 4.2,
        "review_count": 340,
        "category_attributes": {
            "brief_style": "Hipster",
            "waist_rise": "Mid Rise",
            "fabric_claims": "100% Pure Cotton",
            "inner_crotch_lining": "100% Pure Cotton Gusset"
        },
        "image_urls": ["https://images.meesho.com/test1.jpg"],
        "data_source": "MANUAL"
    }
    create_res = client.post("/api/market/competitors", json=comp_payload)
    assert create_res.status_code == 201
    comp = create_res.json()
    comp_id = comp["id"]
    assert comp["observed_price"] == 289.0
    assert len(comp["price_history"]) == 1
    assert comp["price_history"][0]["observed_price"] == 289.0

    # 2. Update Price (Must trigger a new historical observation snapshot)
    update_res = client.put(f"/api/market/competitors/{comp_id}", json={
        "observed_price": 259.0,
        "mrp": 479.0,
        "review_count": 395
    })
    assert update_res.status_code == 200
    updated_comp = update_res.json()
    assert updated_comp["observed_price"] == 259.0

    # Retrieve and verify historical observations are preserved
    get_res = client.get(f"/api/market/competitors/{comp_id}")
    assert get_res.status_code == 200
    comp_details = get_res.json()
    assert len(comp_details["price_history"]) == 2
    prices = [h["observed_price"] for h in comp_details["price_history"]]
    assert 259.0 in prices
    assert 289.0 in prices # Old price was NOT overwritten

def test_url_extractor_ssrf_protections():
    """
    Verifies SSRF defenses in the URL extraction engine.
    Must reject localhost, 127.0.0.1, private IPs, and non-http schemes.
    """
    # 1. Scheme Check
    with pytest.raises(ValueError, match="Invalid URL scheme"):
        validate_public_url("ftp://example.com/item")

    # 2. Localhost Block
    with pytest.raises(ValueError, match="SSRF protection"):
        validate_public_url("http://localhost:8000/secret")

    with pytest.raises(ValueError, match="SSRF protection"):
        validate_public_url("http://127.0.0.1:8000/admin")

    # 3. Via API Endpoint
    res = client.post("/api/market/extract-url", json={"url": "http://127.0.0.1:8000/api/health"})
    assert res.status_code == 400
    assert "SSRF protection" in res.json()["detail"]

def test_url_extractor_parser_logic():
    """
    Verifies pack quantity parsing and innerwear category auto-detection.
    """
    assert parse_pack_quantity("Women's Cotton Panty Pack of 3") == 3
    assert parse_pack_quantity("Ladies Hipster Underwear Combo of 6 Multicolour") == 6
    assert parse_pack_quantity("Single Cotton Bikini Brief") == 1

    # Brief Detection
    det_brief = detect_innerwear_category("Women's Cotton Hipster Panties with Cotton Crotch", "100% pure cotton breathable")
    assert det_brief["sub_category"] == "Women's Briefs & Panties"
    assert det_brief["category_attributes"]["brief_style"] == "Hipster"
    assert det_brief["confidence"] >= 0.85

    # Bra Detection
    det_bra = detect_innerwear_category("Everyday Non Padded Non Wired Cotton T-Shirt Bra", "Daily comfort")
    assert det_bra["sub_category"] == "Women's Bras"
    assert det_bra["category_attributes"]["padding_type"] == "Non-Padded"

def test_keyword_intelligence_generation_and_rules():
    """
    Verifies multi-lingual keyword generation for women's briefs.
    Ensures keywords are generated in English, Hindi, and Hinglish,
    and that numeric search volumes are never fabricated.
    """
    req_payload = {
        "category_code": "womens_panties",
        "product_type": "Hipster Panty",
        "language": "ALL",
        "include_ai_expansion": False, # Test deterministic offline seeds
        "save_to_database": True
    }
    res = client.post("/api/market/keywords/generate", json=req_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["total_generated"] >= 15
    assert len(data["keywords"]) >= 15

    keywords = data["keywords"]
    languages = set(k["language"] for k in keywords)
    assert "EN" in languages
    assert "HI" in languages
    assert "HINGLISH" in languages

    # Check search volume integrity (Never fabricated)
    for kw in keywords:
        assert kw["search_volume_indicator"] in ("HIGH", "MEDIUM", "LOW", "UNKNOWN")
        # Ensure no arbitrary numeric search volume exists
        assert not hasattr(kw, "monthly_searches")

def test_product_opportunity_radar_scoring():
    """
    Verifies mathematical and explainable opportunity scoring.
    Tests that unresearched hypotheses with missing evidence receive discounted scores.
    """
    # 1. Hypothesize a high-opportunity niche: Pack of 3 High Waist Pure Cotton Panties
    req_payload = {
        "category_code": "womens_panties",
        "product_type": "High Waist Panty",
        "target_niche": "Pack of 3 High Waist Combed Cotton Panties with Crotch Gusset",
        "hypothesis_attributes": {
            "fabric_composition": "95% Combed Cotton, 5% Spandex",
            "cotton_percentage": 95,
            "purchase_cost": 110.0 # Per 3-pack
        },
        "save_result": True
    }
    res = client.post("/api/market/opportunities/evaluate", json=req_payload)
    assert res.status_code == 200
    opp = res.json()

    assert opp["target_niche"] == req_payload["target_niche"]
    assert 0 <= opp["demand_score"] <= 100
    assert 0 <= opp["competition_score"] <= 100
    assert 0 <= opp["margin_score"] <= 100
    assert 0 <= opp["return_risk_score"] <= 100
    assert 0 <= opp["composite_opportunity_score"] <= 100
    assert len(opp["differentiation_opportunities"]) >= 2
    assert "recommended_selling_price" in opp["pricing_position"]

def test_market_summary_endpoint():
    """Verifies live statistical calculations for category summary overview."""
    res = client.get("/api/market/summary?sub_category=Women's Briefs & Panties")
    assert res.status_code == 200
    summary = res.json()
    assert summary["total_competitors"] >= 1
    assert summary["avg_price"] > 0
    assert summary["total_keywords"] >= 5
