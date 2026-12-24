import asyncio
from io import BytesIO
from PIL import Image
from backend.ai.orchestrator import AIOrchestrator
from backend.database import SessionLocal
from backend.models.product import Product

def create_sample_image_bytes() -> bytes:
    img = Image.new("RGB", (120, 120), color=(180, 70, 70))
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()

def test_ai_orchestrator_deterministic_fallback():
    async def run_test():
        db = SessionLocal()
        try:
            orchestrator = AIOrchestrator(db=db)
            fallback = {"test_key": "verified_fallback"}
            
            # Test task execution with offline fallback
            res = await orchestrator.execute_task(
                agent_name="test_agent",
                prompt="Generate listing title for 3-pack cotton panties",
                fallback_data=fallback
            )
            assert res.json_data == fallback
            assert res.provider in ["deterministic_fallback", "gemini", "ollama"]
            assert res.execution_time_ms >= 0

            # Test prompt cache hit
            cached_res = await orchestrator.execute_task(
                agent_name="test_agent",
                prompt="Generate listing title for 3-pack cotton panties",
                fallback_data=fallback
            )
            assert cached_res.cached is True
        finally:
            db.close()

    asyncio.run(run_test())

def test_product_vision_agent_endpoint(client):
    # 1. Create a product
    prod_payload = {
        "title": "Seamless Cotton Sports Bra",
        "sub_category": "Sports Bra",
        "fabric": "Cotton Elastane Blend",
        "pattern": "Solid",
        "padding_type": "Lightly Padded",
        "wire_type": "Non-Wired",
        "purchase_cost": 85.0,
        "target_mrp": 249.0,
    }
    create_res = client.post("/api/products", json=prod_payload)
    assert create_res.status_code == 200
    prod_id = create_res.json()["id"]

    # 2. Upload sample image
    img_bytes = create_sample_image_bytes()
    upload_res = client.post(
        f"/api/products/{prod_id}/images",
        files={"file": ("sports_bra.jpg", img_bytes, "image/jpeg")},
        data={"is_primary": "true"}
    )
    assert upload_res.status_code == 200

    # 3. Trigger vision analysis
    vision_res = client.post(f"/api/products/{prod_id}/analyze-vision", json={})
    assert vision_res.status_code == 200
    data = vision_res.json()

    # Verify tri-level separation
    assert "visually_observed" in data
    assert "seller_confirmed_required" in data
    assert "ai_inferred_suggestions" in data

    # Verify uninvented fabric composition rule
    confirmed_req = data["seller_confirmed_required"]
    assert "exact_fabric_gsm" in confirmed_req
    assert "UNVERIFIED" in str(confirmed_req["exact_fabric_gsm"])

    # 4. Verify product record updated in DB
    refreshed_res = client.get(f"/api/products/{prod_id}")
    refreshed = refreshed_res.json()
    assert refreshed["visually_observed"] is not None
    assert refreshed["ai_inferred"] is not None
