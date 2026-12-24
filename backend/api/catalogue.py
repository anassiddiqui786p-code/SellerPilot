import csv
import io
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from backend.database import get_db
from backend.models.catalogue import CatalogueDraft, CatalogueExport
from backend.models.product import Product
from backend.schemas.catalogue import (
    CatalogueGenerateRequest,
    CatalogueDraftUpdate,
    CatalogueDraftResponse,
)
from backend.services.catalogue_service import CatalogueService
from backend.core.logging import logger
from backend.core.security import sanitize_csv_row

router = APIRouter(prefix="/catalogue", tags=["Catalogue Builder & SEO"])

@router.get("", response_model=List[CatalogueDraftResponse])
def list_catalogues(db: Session = Depends(get_db)):
    """List all saved catalogue drafts."""
    drafts = db.execute(select(CatalogueDraft).order_by(desc(CatalogueDraft.updated_at))).scalars().all()
    return drafts

@router.post("/generate", response_model=CatalogueDraftResponse)
async def generate_catalogue(payload: CatalogueGenerateRequest, db: Session = Depends(get_db)):
    """
    Generates catalogue content using product attributes, variants, and Phase 2 keywords.
    Optionally saves the draft.
    """
    service = CatalogueService(db=db)
    try:
        content = await service.generate_catalogue_content(
            product_id=payload.product_id,
            custom_instructions=payload.custom_instructions or "",
            use_ai=payload.use_ai
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    if payload.save_draft:
        draft = service.save_draft(content)
        return draft

    # Return unsaved draft representation
    from datetime import datetime, timezone
    return CatalogueDraftResponse(
        id="preview",
        product_id=content["product_id"],
        title_options=content["title_options"],
        selected_title=content["selected_title"],
        description=content["description"],
        bullet_points=content["bullet_points"],
        meesho_attributes=content["meesho_attributes"],
        legal_metrology=content["legal_metrology"],
        quality_check_status=content["quality_check_status"],
        quality_issues=content["quality_issues"],
        is_approved=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )

@router.get("/{draft_id}", response_model=CatalogueDraftResponse)
def get_catalogue(draft_id: str, db: Session = Depends(get_db)):
    """Retrieve catalogue draft by ID."""
    draft = db.get(CatalogueDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Catalogue draft not found")
    return draft

@router.put("/{draft_id}", response_model=CatalogueDraftResponse)
def update_catalogue(draft_id: str, payload: CatalogueDraftUpdate, db: Session = Depends(get_db)):
    """Update catalogue content."""
    draft = db.get(CatalogueDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Catalogue draft not found")

    draft.selected_title = payload.selected_title
    draft.description = payload.description
    draft.bullet_points = payload.bullet_points
    draft.meesho_attributes = payload.meesho_attributes
    draft.legal_metrology = payload.legal_metrology
    if payload.is_approved is not None:
        draft.is_approved = payload.is_approved

    # Re-validate
    service = CatalogueService(db=db)
    validation = service.validate_catalogue({
        "title": draft.selected_title,
        "description": draft.description,
        "bullet_points": draft.bullet_points,
        "variants": draft.product.variants if draft.product else [],
        "images": draft.product.images if draft.product else [],
    })
    draft.quality_check_status = validation["status"]
    draft.quality_issues = validation["issues"]

    db.commit()
    db.refresh(draft)
    return draft

@router.delete("/{draft_id}", status_code=204)
def delete_catalogue(draft_id: str, db: Session = Depends(get_db)):
    """Delete catalogue draft."""
    draft = db.get(CatalogueDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Catalogue draft not found")
    db.delete(draft)
    db.commit()
    return None

@router.get("/{draft_id}/export")
def export_catalogue(
    draft_id: str,
    format: str = "csv", # csv or json
    db: Session = Depends(get_db)
):
    """Exports structured catalogue data for manual Meesho seller upload."""
    draft = db.get(CatalogueDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Catalogue draft not found")

    prod = draft.product
    if format.lower() == "json":
        export_data = {
            "sku": prod.sku if prod else "N/A",
            "title": draft.selected_title,
            "description": draft.description,
            "bullet_points": draft.bullet_points,
            "meesho_attributes": draft.meesho_attributes,
            "legal_metrology": draft.legal_metrology,
            "variants": [
                {"sku": v.variant_sku, "size": v.size, "color": v.color, "stock": v.stock_quantity}
                for v in (prod.variants if prod else [])
            ]
        }
        return Response(
            content=json.dumps(export_data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=catalogue_{draft.id[:8]}.json"}
        )

    # Standard CSV Export with Formula Injection Protection
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(sanitize_csv_row([
        "Product SKU", "Listing Title", "Category", "Subcategory",
        "Fabric", "Style", "Pack Quantity", "Sizes", "Colors",
        "MRP", "Selling Price", "Bullet 1", "Bullet 2", "Bullet 3",
        "Country of Origin", "Net Quantity", "Legal Metrology"
    ]))

    variants_str = ", ".join(set(v.size for v in prod.variants)) if prod and prod.variants else "N/A"
    colors_str = ", ".join(set(v.color for v in prod.variants)) if prod and prod.variants else "N/A"
    b1 = draft.bullet_points[0] if len(draft.bullet_points) > 0 else ""
    b2 = draft.bullet_points[1] if len(draft.bullet_points) > 1 else ""
    b3 = draft.bullet_points[2] if len(draft.bullet_points) > 2 else ""

    writer.writerow(sanitize_csv_row([
        prod.sku if prod else "N/A",
        draft.selected_title,
        prod.category if prod else "Women Innerwear",
        prod.sub_category if prod else "Women's Briefs & Panties",
        prod.fabric if prod else "Cotton",
        draft.meesho_attributes.get("Style", "Hipster"),
        draft.meesho_attributes.get("Pack of", "1"),
        variants_str,
        colors_str,
        f"{prod.target_mrp:.2f}" if (prod and prod.target_mrp and prod.target_mrp > 0) else "[REQUIRES SELLER CONFIRMATION: MRP]",
        f"{prod.purchase_cost * 2:.2f}" if prod else "N/A",
        b1,
        b2,
        b3,
        draft.legal_metrology.get("Country of Origin") or (prod.seller_confirmed.get("country_of_origin") if prod and prod.seller_confirmed else None) or "[REQUIRES SELLER CONFIRMATION: Country of Origin]",
        draft.legal_metrology.get("Net Quantity", "1 N"),
        draft.legal_metrology.get("Metric Size Declaration", "")
    ]))

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=meesho_catalogue_{draft.id[:8]}.csv"}
    )
