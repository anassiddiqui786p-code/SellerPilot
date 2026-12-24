import pytest
from io import BytesIO
from PIL import Image

def create_sample_image_bytes(format="JPEG") -> bytes:
    img = Image.new("RGB", (100, 100), color=(200, 50, 50))
    buffer = BytesIO()
    img.save(buffer, format=format)
    return buffer.getvalue()

def test_product_crud_lifecycle(client):
    # 1. Create product
    payload = {
        "title": "Pure Combed Cotton Everyday Bra",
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
        "visually_observed": {"strap_width": "Wide", "hooks": "3 Hooks"},
        "seller_confirmed": {"gsm": 180, "fabric": "100% Cotton"},
        "ai_inferred": {"intended_use": "Daily Comfort"},
        "variants": [
            {"size": "34", "cup_size": "B", "color": "Beige", "stock_quantity": 40},
            {"size": "36", "cup_size": "B", "color": "Black", "stock_quantity": 30}
        ]
    }
    create_res = client.post("/api/products", json=payload)
    assert create_res.status_code == 200
    prod = create_res.json()
    product_id = prod["id"]
    assert prod["sku"].startswith("EVE-100-SOL-2PK-")
    assert prod["multipack_count"] == 2
    assert len(prod["variants"]) == 2
    assert prod["seller_confirmed"]["gsm"] == 180

    # 2. Duplicate SKU rejection
    duplicate_payload = payload.copy()
    duplicate_payload["sku"] = prod["sku"]
    dup_res = client.post("/api/products", json=duplicate_payload)
    assert dup_res.status_code == 400
    assert "already exists" in dup_res.json()["detail"]

    # 3. List and filter by sub_category
    list_res = client.get("/api/products?sub_category=Everyday Bra")
    assert list_res.status_code == 200
    items = list_res.json()
    assert any(p["id"] == product_id for p in items)

    # 4. Update product
    update_res = client.put(f"/api/products/{product_id}", json={"target_mrp": 349.0})
    assert update_res.status_code == 200
    assert update_res.json()["target_mrp"] == 349.0

    # 5. Image upload with valid JPEG magic bytes
    img_bytes = create_sample_image_bytes("JPEG")
    upload_res = client.post(
        f"/api/products/{product_id}/images",
        files={"file": ("bra.jpg", img_bytes, "image/jpeg")},
        data={"is_primary": "true"}
    )
    assert upload_res.status_code == 200
    img_data = upload_res.json()
    assert img_data["file_path"].endswith(".jpg")
    assert img_data["thumbnail_path"].endswith("_thumb.webp")
    assert img_data["is_primary"] is True

    # 6. Security rejection: Disguised text file
    fake_img = b"This is a disguised shell script, not an image!"
    fake_res = client.post(
        f"/api/products/{product_id}/images",
        files={"file": ("malicious.jpg", fake_img, "image/jpeg")}
    )
    assert fake_res.status_code == 400
    assert "Security violation" in fake_res.json()["detail"]

    # 7. Delete product (cascade verification)
    del_res = client.delete(f"/api/products/{product_id}")
    assert del_res.status_code == 200
    
    # Verify product no longer exists
    get_res = client.get(f"/api/products/{product_id}")
    assert get_res.status_code == 404
