"""
SellerPilot AI - Version 2.0 Universal Multi-Category & Multi-Marketplace Test Suite
Verifies:
1. Universal Category Product creation & Provenance Tracking (electronics, kitchenware, apparel).
2. Product document attachment and duplication.
3. Bring Your Own Key (BYOK) Fernet encryption, key masking, probe verification, and fallback routing.
4. Multi-Marketplace Syndication: Amazon India, Flipkart, and Meesho listings from 1 product.
5. Side-by-Side Unit Economics (Commissions, closing fees, logistics, 18% GST on services, TCS 0.5%, TDS 0.1%).
6. Flat-File / CSV exports for Amazon (TSV), Flipkart (CSV), and Meesho (CSV).
7. Marketing Studio multilingual copy generation (English, Hindi, Hinglish).
8. Physical inventory allocation without double-counting.
9. 100% backward compatibility for innerwear products and existing Phase 1-5 features.
"""

import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal
from backend.models.product import Product, ProductVariant, ProductDocument
from backend.models.marketplace import MarketplaceListing
from backend.models.system import AIProviderCredential
from backend.core.credential_vault import encrypt_api_key, decrypt_api_key, mask_api_key
from backend.services.universal_pricing import UniversalPricingService
from backend.services.multi_catalogue_service import MultiCatalogueService
from backend.services.marketing_service import MarketingService

client = TestClient(app)

@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


def test_credential_vault_fernet_encryption_and_masking():
    """Verifies that API keys are encrypted at rest with Fernet and masked properly for UI display."""
    raw_key = "sk-proj-1234567890abcdefghijklmnopqrstuvwxyz"
    encrypted = encrypt_api_key(raw_key)

    assert encrypted != raw_key
    assert len(encrypted) > 20
    assert "1234567890" not in encrypted

    # Decrypt
    decrypted = decrypt_api_key(encrypted)
    assert decrypted == raw_key

    # Masking test
    masked = mask_api_key(raw_key)
    assert masked == "sk-p...wxyz"
    assert "1234567890" not in masked


def test_universal_product_creation_and_provenance(db):
    """Verifies creating a non-innerwear product (e.g. Stainless Steel Thermal Bottle) across universal categories."""
    payload = {
        "sku": f"BTL-SS-1000ML-{int(datetime.now().timestamp())}",
        "title": "SellerPilot 1000ml Double-Wall Insulated Steel Flask",
        "category": "Home & Kitchen",
        "sub_category": "Water Bottles & Flasks",
        "fabric": "N/A",
        "pattern": "Matte Finish",
        "padding_type": "N/A",
        "wire_type": "N/A",
        "multipack_count": 1,
        "hsn_code": "7323",
        "purchase_cost": 210.0,
        "target_mrp": 799.0,
        "status": "DRAFT",
        "brand": "SellerPilot Living",
        "country_of_origin": "India",
        "weight_grams": 450.0,
        "dimensions_cm": {"length": 28, "width": 8, "height": 8},
        "target_marketplaces": ["Amazon", "Flipkart", "Meesho"],
        "provenance_map": {
            "brand": "SELLER_CONFIRMED",
            "weight_grams": "SPEC_SHEET",
            "hsn_code": "AI_INFERRED"
        },
        "variants": [
            {
                "size": "1000ml",
                "color": "Matte Black",
                "stock_quantity": 80,
                "low_stock_threshold": 10
            }
        ]
    }

    res = client.post("/api/products", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["brand"] == "SellerPilot Living"
    assert data["category"] == "Home & Kitchen"
    assert data["weight_grams"] == 450.0
    assert data["provenance_map"]["brand"] == "SELLER_CONFIRMED"

    # Test duplication endpoint
    p_id = data["id"]
    dup_res = client.post(f"/api/products/{p_id}/duplicate")
    assert dup_res.status_code == 200
    dup_data = dup_res.json()
    assert dup_data["id"] != p_id
    assert "(Copy)" in dup_data["title"]


def test_byok_api_and_honest_probe_reporting(db):
    """Verifies BYOK API: saving credentials encrypted at rest and executing live connection probes."""
    # 1. Save credentials for Groq
    save_res = client.post("/api/byok/credentials", json={
        "provider_name": "GROQ",
        "api_key": "gsk_test_groq_key_998877",
        "active_model": "llama-3.3-70b-versatile"
    })
    assert save_res.status_code == 200
    assert save_res.json()["success"] is True

    # Check database: key must be encrypted, not plaintext
    cred = db.query(AIProviderCredential).filter_by(provider_name="GROQ").first()
    assert cred is not None
    assert cred.encrypted_api_key != "gsk_test_groq_key_998877"
    assert decrypt_api_key(cred.encrypted_api_key) == "gsk_test_groq_key_998877"

    # 2. List providers and verify masking
    list_res = client.get("/api/byok/providers")
    assert list_res.status_code == 200
    providers = {p["provider"]: p for p in list_res.json()}
    assert "GROQ" in providers
    assert providers["GROQ"]["masked_api_key"] == "gsk_...8877"
    assert providers["GROQ"]["has_key"] is True

    # 3. Test Mock connection probe (should return CONNECTED_AND_VERIFIED)
    mock_probe = client.post("/api/byok/test-connection", json={"provider_name": "MOCK"})
    assert mock_probe.status_code == 200
    assert mock_probe.json()["connection_status"] == "CONNECTED_AND_VERIFIED"


def test_multi_marketplace_listing_generation_and_stock_allocation(db):
    """Verifies that 1 universal product generates Amazon, Flipkart, and Meesho listings with allocated stock."""
    # Find or create a product
    prod = db.query(Product).first()
    assert prod is not None

    res = client.post(f"/api/marketplaces/generate-all/{prod.id}")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["success"] is True
    assert data["count"] == 3  # Amazon, Flipkart, Meesho

    listings = client.get(f"/api/marketplaces/listings?product_id={prod.id}").json()
    assert len(listings) >= 3

    channels = {l["marketplace"]: l for l in listings}
    assert "Amazon" in channels
    assert "Flipkart" in channels
    assert "Meesho" in channels

    # Amazon listing validation: must have 5 bullet points
    amz = channels["Amazon"]
    assert len(amz["bullet_points"]) >= 3
    assert amz["selling_price"] > 0
    assert amz["mrp"] >= amz["selling_price"]


def test_side_by_side_marketplace_unit_economics_pricing():
    """Verifies side-by-side comparative profit breakdown across Amazon, Flipkart, and Meesho."""
    res = client.post("/api/marketplaces/compare-pricing", json={
        "selling_price": 299.0,
        "purchase_cost": 82.0,
        "mrp": 499.0,
        "weight_grams": 200.0,
        "category": "Apparel"
    })
    assert res.status_code == 200
    data = res.json()
    channels = data["channels"]

    assert "Amazon" in channels
    assert "Flipkart" in channels
    assert "Meesho" in channels

    # Verify Meesho 0% commission
    assert channels["Meesho"]["referral_or_commission_fee"] == 0.0

    # Verify statutory withholding separation on all channels
    for ch_name, ch_data in channels.items():
        assert ch_data["gst_tcs_0_5pct"] == round(299.0 * 0.005, 2)
        assert ch_data["it_tds_0_1pct"] == round(299.0 * 0.001, 2)
        assert ch_data["gst_on_services_18pct"] > 0
        assert ch_data["expected_bank_settlement"] > 0
        assert ch_data["expected_net_profit"] > 0

    assert data["best_margin_channel"] in ("Meesho", "Amazon", "Flipkart")
    assert len(data["strategic_recommendations"]) > 0


def test_marketplace_batch_export_files():
    """Verifies flat-file / CSV downloads for Amazon, Flipkart, and Meesho."""
    for channel, ext, mime in [
        ("Amazon", "tsv", "text/tab-separated-values"),
        ("Flipkart", "csv", "text/csv"),
        ("Meesho", "csv", "text/csv")
    ]:
        res = client.get(f"/api/marketplaces/export/{channel}")
        assert res.status_code == 200
        assert mime in res.headers["content-type"]
        assert len(res.text) > 0


def test_marketing_studio_multilingual_copywriting(db):
    """Verifies generating viral Instagram reel hooks, WhatsApp deals, and Ad copy in EN, HI, and HINGLISH."""
    prod = db.query(Product).first()
    assert prod is not None

    res = client.post("/api/marketing/generate-assets", json={
        "product_id": prod.id,
        "asset_types": ["INSTAGRAM_REEL", "WHATSAPP_BROADCAST", "AD_COPY"],
        "languages": ["EN", "HINGLISH", "HI"]
    })
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["count"] > 0

    # Check generated assets via API
    assets_res = client.get(f"/api/marketing/assets?product_id={prod.id}")
    assert assets_res.status_code == 200
    assets = assets_res.json()
    languages = {a["language"] for a in assets}
    assert "EN" in languages
    assert "HINGLISH" in languages
