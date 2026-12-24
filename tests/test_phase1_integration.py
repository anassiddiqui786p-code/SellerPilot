import time
import pytest
from io import BytesIO
from PIL import Image

def generate_image_bytes(color=(100, 150, 200)) -> bytes:
    img = Image.new("RGB", (200, 200), color=color)
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()

def test_complete_phase1_integration_workflow(client):
    start_time = time.time()
    
    # Step 1: Health check & system status
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    health = health_res.json()
    assert health["status"] in ["healthy", "degraded"]
    assert health["database"]["wal_active"] is True
    
    # Step 2: Create multiple diverse innerwear products
    # Product A: 2-Pack Everyday Cotton Bra
    prod_a_payload = {
        "title": "Comfort Cotton Non-Wired Bra Pack of 2",
        "sub_category": "Everyday Bra",
        "fabric": "100% Combed Cotton",
        "pattern": "Solid",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "closure_type": "Back Hook",
        "coverage": "Full Coverage",
        "multipack_count": 2,
        "purchase_cost": 110.0,
        "target_mrp": 299.0,
        "status": "ACTIVE",
        "seller_confirmed": {"gsm": 180, "seals": "Tamper-evident"},
        "variants": [
            {"size": "32", "cup_size": "B", "color": "Beige", "stock_quantity": 25},
            {"size": "34", "cup_size": "B", "color": "Black", "stock_quantity": 35},
            {"size": "36", "cup_size": "C", "color": "Beige", "stock_quantity": 20}
        ]
    }
    res_a = client.post("/api/products", json=prod_a_payload)
    assert res_a.status_code == 200
    prod_a = res_a.json()
    assert len(prod_a["variants"]) == 3
    
    # Product B: Seamless Laser-Cut Panty 3-Pack
    prod_b_payload = {
        "title": "Invisible Seamless Panties Pack of 3",
        "sub_category": "Seamless Underwear",
        "fabric": "Polyamide Spandex Blend",
        "pattern": "Solid",
        "padding_type": "Non-Padded",
        "wire_type": "Non-Wired",
        "multipack_count": 3,
        "purchase_cost": 95.0,
        "target_mrp": 249.0,
        "status": "ACTIVE",
        "variants": [
            {"size": "M", "color": "Assorted", "stock_quantity": 50},
            {"size": "L", "color": "Assorted", "stock_quantity": 40}
        ]
    }
    res_b = client.post("/api/products", json=prod_b_payload)
    assert res_b.status_code == 200
    prod_b = res_b.json()
    assert len(prod_b["variants"]) == 2

    # Step 3: Test Product List Filtering and Search
    # Search by keyword
    search_res = client.get("/api/products?search=Seamless")
    assert search_res.status_code == 200
    searched = search_res.json()
    assert any(p["id"] == prod_b["id"] for p in searched)
    assert not any(p["id"] == prod_a["id"] for p in searched)

    # Filter by category
    filter_res = client.get("/api/products?sub_category=Everyday Bra")
    assert filter_res.status_code == 200
    filtered = filter_res.json()
    assert any(p["id"] == prod_a["id"] for p in filtered)

    # Step 4: Upload Image to Product A
    img_bytes = generate_image_bytes((210, 180, 140))
    upload_res = client.post(
        f"/api/products/{prod_a['id']}/images",
        files={"file": ("cotton_bra_beige.jpg", img_bytes, "image/jpeg")},
        data={"is_primary": "true"}
    )
    assert upload_res.status_code == 200
    img_data = upload_res.json()
    assert img_data["thumbnail_path"].endswith("_thumb.webp")

    # Step 5: Run Product Vision Agent
    vision_res = client.post(f"/api/products/{prod_a['id']}/analyze-vision", json={})
    assert vision_res.status_code == 200
    vision = vision_res.json()
    assert "visually_observed" in vision
    assert "seller_confirmed_required" in vision
    assert "ai_inferred_suggestions" in vision
    assert "UNVERIFIED" in str(vision["seller_confirmed_required"]["exact_fabric_gsm"])

    # Step 6: Verify Product A updated in DB with vision attributes
    refreshed_a = client.get(f"/api/products/{prod_a['id']}").json()
    assert refreshed_a["visually_observed"] is not None
    assert refreshed_a["ai_inferred"] is not None
    assert len(refreshed_a["images"]) >= 1

    # Step 7: Update Product B MRP
    update_res = client.put(f"/api/products/{prod_b['id']}", json={"target_mrp": 279.0})
    assert update_res.status_code == 200
    assert update_res.json()["target_mrp"] == 279.0

    # Step 8: Delete Product B and verify cascade
    del_res = client.delete(f"/api/products/{prod_b['id']}")
    assert del_res.status_code == 200
    assert client.get(f"/api/products/{prod_b['id']}").status_code == 404

    elapsed = time.time() - start_time
    print(f"\n[INTEGRATION TEST] Complete Phase 1 lifecycle workflow finished in {elapsed:.2f} seconds.")
    assert elapsed < 5.0, "Integration test took too long!"
