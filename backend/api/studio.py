from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.database import get_db
from backend.models.product import Product, ProductImage, ImageVersion
from backend.schemas.studio import (
    EnhanceImageRequest,
    SizeChartRequest,
    MultipackGridRequest,
    ImageVersionResponse,
)
from backend.services.image_studio import ImageStudioService

router = APIRouter(prefix="/studio", tags=["AI Image Studio"])

@router.get("/images/{product_id}")
def get_product_images(product_id: str, db: Session = Depends(get_db)):
    """Retrieve original images and all edited versions for a product."""
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    images = db.execute(select(ProductImage).filter_by(product_id=product_id)).scalars().all()
    results = []
    for img in images:
        versions = [ImageVersionResponse.model_validate(v) for v in img.versions]
        results.append({
            "id": img.id,
            "product_id": img.product_id,
            "file_path": img.file_path,
            "thumbnail_path": img.thumbnail_path,
            "is_primary": img.is_primary,
            "display_order": img.display_order,
            "versions": versions
        })
    return results

@router.post("/enhance", response_model=ImageVersionResponse)
def enhance_image(payload: EnhanceImageRequest, db: Session = Depends(get_db)):
    """Applies brightness, contrast, sharpness, and square white canvas framing."""
    service = ImageStudioService(db)
    try:
        version = service.enhance_image(
            image_id=payload.image_id,
            brightness=payload.brightness,
            contrast=payload.contrast,
            sharpness=payload.sharpness,
            standardize_square=payload.standardize_square
        )
        return version
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/size-chart", response_model=ImageVersionResponse)
def generate_size_chart(payload: SizeChartRequest, db: Session = Depends(get_db)):
    """Generates standardized innerwear size chart graphic from confirmed measurements."""
    service = ImageStudioService(db)
    try:
        version = service.generate_size_chart_graphic(
            product_id=payload.product_id,
            sizes_data=payload.sizes_data,
            provenance=payload.provenance or "TEMPLATE_EXAMPLE",
            is_seller_confirmed=payload.is_seller_confirmed
        )
        return version
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/multipack-grid", response_model=ImageVersionResponse)
def generate_multipack_grid(payload: MultipackGridRequest, db: Session = Depends(get_db)):
    """Stitches up to 4 images into a 2x2 multipack combination collage."""
    service = ImageStudioService(db)
    try:
        version = service.generate_multipack_grid(image_ids=payload.image_ids)
        return version
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/versions/{version_id}", status_code=204)
def delete_version(version_id: str, db: Session = Depends(get_db)):
    """Deletes an edited image version. Master original image is always preserved."""
    version = db.get(ImageVersion, version_id)
    if not version:
        raise HTTPException(status_code=404, detail="Image version not found")

    import os
    from pathlib import Path
    from backend.config import settings
    if version.file_path:
        p = Path(version.file_path)
        if not p.exists():
            p = settings.DATA_DIR / "images" / "versions" / p.name
        if p.exists():
            try:
                os.remove(p)
            except Exception:
                pass

    db.delete(version)
    db.commit()
    return None
