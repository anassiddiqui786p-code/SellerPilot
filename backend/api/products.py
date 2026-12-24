import uuid
import re
from io import BytesIO
from pathlib import Path
from typing import List, Optional
from PIL import Image
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, or_

from backend.config import settings
from backend.database import get_db
from backend.core.logging import logger
from backend.models.product import Product, ProductVariant, ProductImage, ImageVersion
from backend.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductImageResponse,
)
from backend.ai.vision_agent import ProductVisionAgent

router = APIRouter(prefix="/products", tags=["Products"])

def generate_sku(sub_category: str, fabric: str, pattern: str, count: int) -> str:
    """Generate consistent clean innerwear SKU e.g. BRA-COT-SLD-2PK-A1B2."""
    cat_code = sub_category[:3].upper() if sub_category else "GEN"
    fab_code = fabric[:3].upper() if fabric else "COT"
    pat_code = pattern[:3].upper() if pattern else "SLD"
    unique_suffix = uuid.uuid4().hex[:4].upper()
    return f"{cat_code}-{fab_code}-{pat_code}-{count}PK-{unique_suffix}"

def validate_magic_bytes(data: bytes) -> str:
    """Validate image magic bytes and return extension ('jpg', 'png', 'webp')."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    elif data.startswith(b"RIFF") and len(data) >= 12 and data[8:12] == b"WEBP":
        return "webp"
    raise HTTPException(
        status_code=400,
        detail="Security violation: File header does not match valid JPEG, PNG, or WEBP image bytes."
    )

@router.get("", response_model=List[ProductResponse])
def list_products(
    sub_category: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    stmt = select(Product)
    if sub_category:
        stmt = stmt.where(Product.sub_category == sub_category)
    if status:
        stmt = stmt.where(Product.status == status)
    if search:
        search_fmt = f"%{search}%"
        stmt = stmt.where(
            or_(
                Product.title.ilike(search_fmt),
                Product.sku.ilike(search_fmt),
                Product.fabric.ilike(search_fmt),
            )
        )
    stmt = stmt.order_by(Product.created_at.desc())
    products = db.execute(stmt).scalars().all()
    return products

@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: str, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    return product

@router.post("", response_model=ProductResponse)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    # SKU generation if empty
    sku = payload.sku or generate_sku(
        payload.sub_category, payload.fabric, payload.pattern, payload.multipack_count
    )
    
    # Check duplicate SKU
    existing = db.execute(select(Product).where(Product.sku == sku)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail=f"A product with SKU '{sku}' already exists.")

    product = Product(
        sku=sku,
        title=payload.title,
        category=payload.category,
        sub_category=payload.sub_category,
        fabric=payload.fabric or "N/A",
        pattern=payload.pattern,
        padding_type=payload.padding_type or "N/A",
        wire_type=payload.wire_type or "N/A",
        closure_type=payload.closure_type,
        coverage=payload.coverage,
        multipack_count=payload.multipack_count,
        hsn_code=payload.hsn_code,
        purchase_cost=payload.purchase_cost,
        target_mrp=payload.target_mrp,
        status=payload.status,
        supplier_id=payload.supplier_id,
        brand=payload.brand or "SellerPilot",
        description=payload.description,
        manufacturer_info=payload.manufacturer_info,
        country_of_origin=payload.country_of_origin or "India",
        weight_grams=payload.weight_grams or 150.0,
        dimensions_cm=payload.dimensions_cm or {},
        gtin_ean=payload.gtin_ean,
        asin=payload.asin,
        fsn=payload.fsn,
        target_marketplaces=payload.target_marketplaces or ["Meesho", "Amazon", "Flipkart"],
        provenance_map=payload.provenance_map or {},
        visually_observed=payload.visually_observed,
        seller_confirmed=payload.seller_confirmed,
        ai_inferred=payload.ai_inferred,
    )
    db.add(product)
    db.flush()

    # Create associated variants
    for v in payload.variants:
        color_clean = re.sub(r'[^A-Za-z0-9]', '', v.color).upper()[:4]
        var_sku = v.variant_sku or f"{sku}-{v.size}{v.cup_size or ''}-{color_clean}-{uuid.uuid4().hex[:4].upper()}"
        variant = ProductVariant(
            product_id=product.id,
            variant_sku=var_sku,
            size=v.size,
            cup_size=v.cup_size,
            color=v.color,
            stock_quantity=v.stock_quantity,
            low_stock_threshold=v.low_stock_threshold,
            barcode=v.barcode,
        )
        db.add(variant)

    db.commit()
    db.refresh(product)
    logger.info(f"Product created: {product.sku} with {len(payload.variants)} variants.")
    return product

@router.put("/{product_id}", response_model=ProductResponse)
def update_product(product_id: str, payload: ProductUpdate, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(product, field, val)

    db.commit()
    db.refresh(product)
    logger.info(f"Product updated: {product.sku}")
    return product

@router.delete("/{product_id}")
def delete_product(product_id: str, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    sku = product.sku
    db.delete(product) # Cascade deletes variants, images, drafts, bundles
    db.commit()
    logger.info(f"Product deleted: {sku}")
    return {"success": True, "message": f"Product {sku} deleted successfully."}

@router.post("/{product_id}/images", response_model=ProductImageResponse)
async def upload_product_image(
    product_id: str,
    file: UploadFile = File(...),
    is_primary: bool = Form(False),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    contents = await file.read()
    if len(contents) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image file exceeds maximum 15MB limit.")

    # Security check: validate magic byte headers
    ext = validate_magic_bytes(contents)

    try:
        # Pillow verification & dimensions
        pil_img = Image.open(BytesIO(contents))
        pil_img.verify()
        # Re-open after verify()
        pil_img = Image.open(BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail="Corrupted image file.")

    # Secure local storage with UUID naming
    file_uuid = uuid.uuid4().hex
    master_filename = f"{file_uuid}.{ext}"
    thumb_filename = f"{file_uuid}_thumb.webp"

    master_path = settings.IMAGES_DIR / master_filename
    thumb_path = settings.IMAGES_DIR / thumb_filename

    # Save master image
    with open(master_path, "wb") as f:
        f.write(contents)

    # Generate 300x300 WebP thumbnail
    thumb_img = pil_img.copy()
    thumb_img.thumbnail((300, 300), Image.Resampling.LANCZOS)
    thumb_img.save(thumb_path, "WEBP", quality=85)

    # Save to database
    img_record = ProductImage(
        product_id=product.id,
        file_path=f"/static/images/{master_filename}",
        thumbnail_path=f"/static/images/{thumb_filename}",
        is_primary=is_primary,
        display_order=len(product.images),
    )
    db.add(img_record)
    db.commit()
    db.refresh(img_record)

    logger.info(f"Image uploaded for product {product.sku}: {master_filename} + WebP thumbnail")
    return img_record

@router.post("/{product_id}/analyze-vision")
async def analyze_product_vision(
    product_id: str,
    payload: Optional[dict] = None,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    if not product.images:
        raise HTTPException(
            status_code=400,
            detail="Cannot run vision analysis without at least one uploaded garment image."
        )

    # Pick specified image or primary
    image_id = payload.get("image_id") if payload else None
    target_img = None
    if image_id:
        target_img = next((img for img in product.images if img.id == image_id), None)
    if not target_img:
        target_img = next((img for img in product.images if img.is_primary), product.images[0])

    # Load image bytes from disk
    filename = Path(target_img.file_path).name
    img_path = settings.IMAGES_DIR / filename
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Image file not found on disk.")

    with open(img_path, "rb") as f:
        img_bytes = f.read()

    agent = ProductVisionAgent(db=db)
    result = await agent.analyze_product_image(product=product, image_bytes=img_bytes)
    return result

@router.post("/{product_id}/duplicate", response_model=ProductResponse)
def duplicate_product(product_id: str, db: Session = Depends(get_db)):
    """Clones a product into a new draft with an auto-generated SKU."""
    orig = db.get(Product, product_id)
    if not orig:
        raise HTTPException(status_code=404, detail="Product not found.")

    new_sku = f"{orig.sku}-COPY-{uuid.uuid4().hex[:4].upper()}"
    new_product = Product(
        sku=new_sku,
        title=f"{orig.title} (Copy)",
        category=orig.category,
        sub_category=orig.sub_category,
        fabric=orig.fabric,
        pattern=orig.pattern,
        padding_type=orig.padding_type,
        wire_type=orig.wire_type,
        closure_type=orig.closure_type,
        coverage=orig.coverage,
        multipack_count=orig.multipack_count,
        hsn_code=orig.hsn_code,
        purchase_cost=orig.purchase_cost,
        target_mrp=orig.target_mrp,
        status="DRAFT",
        supplier_id=orig.supplier_id,
        brand=orig.brand,
        description=orig.description,
        country_of_origin=orig.country_of_origin,
        weight_grams=orig.weight_grams,
        dimensions_cm=orig.dimensions_cm,
        gtin_ean=orig.gtin_ean,
        target_marketplaces=orig.target_marketplaces,
        provenance_map=orig.provenance_map,
        visually_observed=orig.visually_observed,
        seller_confirmed=orig.seller_confirmed,
        ai_inferred=orig.ai_inferred,
    )
    db.add(new_product)
    db.flush()

    # Clone variants
    for v in orig.variants:
        new_v = ProductVariant(
            product_id=new_product.id,
            variant_sku=f"{new_sku}-{v.size}{v.cup_size or ''}-{uuid.uuid4().hex[:4].upper()}",
            size=v.size,
            cup_size=v.cup_size,
            color=v.color,
            stock_quantity=v.stock_quantity,
            low_stock_threshold=v.low_stock_threshold,
            barcode=v.barcode
        )
        db.add(new_v)

    db.commit()
    db.refresh(new_product)
    return new_product

@router.post("/{product_id}/documents")
async def upload_product_document(
    product_id: str,
    file: UploadFile = File(...),
    document_type: str = Form("SPEC_SHEET"),
    db: Session = Depends(get_db)
):
    """Uploads specification, lab report, or supplier invoice documents for a product."""
    from backend.models.product import ProductDocument
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    doc_dir = settings.DATA_DIR / "documents"
    doc_dir.mkdir(parents=True, exist_ok=True)

    file_bytes = await file.read()
    filename = f"doc_{product.id[:8]}_{uuid.uuid4().hex[:6]}_{file.filename}"
    file_path = doc_dir / filename
    file_path.write_bytes(file_bytes)

    # Simple text extraction for txt/json/csv
    extracted_text = None
    try:
        extracted_text = file_bytes.decode("utf-8", errors="ignore")[:5000]
    except Exception:
        pass

    doc_record = ProductDocument(
        product_id=product.id,
        document_name=file.filename or filename,
        file_path=str(file_path),
        document_type=document_type,
        extracted_text=extracted_text,
        file_size_kb=round(len(file_bytes) / 1024, 2)
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)
    return {
        "id": doc_record.id,
        "document_name": doc_record.document_name,
        "document_type": doc_record.document_type,
        "file_size_kb": doc_record.file_size_kb,
        "created_at": doc_record.created_at.isoformat()
    }

