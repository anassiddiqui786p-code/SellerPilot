"""
SellerPilot AI - Marketplaces API Router
Endpoints for multi-channel listing generation, validation, fee comparison, and flat-file exports.
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.database import get_db
from backend.models.marketplace import MarketplaceListing
from backend.models.product import Product
from backend.marketplaces import list_supported_marketplaces
from backend.services.multi_catalogue_service import MultiCatalogueService
from backend.services.universal_pricing import UniversalPricingService

router = APIRouter(prefix="/marketplaces", tags=["Multi-Marketplace Intelligence"])

class ComparePricingRequest(BaseModel):
    selling_price: float
    purchase_cost: float
    mrp: float
    product_id: Optional[str] = "PRODUCT"
    product_title: Optional[str] = "Item"
    weight_grams: Optional[float] = 200.0
    category: Optional[str] = "General"
    channel_prices: Optional[Dict[str, float]] = None

class GenerateChannelListingsRequest(BaseModel):
    product_id: str
    custom_prices: Optional[Dict[str, float]] = None

class UpdateListingRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    selling_price: Optional[float] = None
    mrp: Optional[float] = None
    allocated_stock: Optional[int] = None
    listing_status: Optional[str] = None

@router.get("/supported")
def get_supported_marketplaces():
    """Lists supported marketplaces."""
    return {"marketplaces": list_supported_marketplaces()}

@router.get("/listings")
def list_listings(
    product_id: Optional[str] = None,
    marketplace: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Retrieve marketplace listings with optional filtering."""
    query = select(MarketplaceListing)
    if product_id:
        query = query.where(MarketplaceListing.product_id == product_id)
    if marketplace:
        query = query.where(MarketplaceListing.marketplace == marketplace)
    
    listings = db.execute(query).scalars().all()
    return listings

@router.post("/generate-all/{product_id}")
def generate_channel_listings(
    product_id: str,
    req: Optional[GenerateChannelListingsRequest] = None,
    db: Session = Depends(get_db)
):
    """Generates Amazon, Flipkart, and Meesho listings from universal master product data."""
    custom_prices = req.custom_prices if req else None
    try:
        listings = MultiCatalogueService.generate_all_channel_listings(db, product_id, custom_prices)
        return {"success": True, "count": len(listings), "listings": listings}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/listings/{listing_id}")
def update_listing(
    listing_id: str,
    req: UpdateListingRequest,
    db: Session = Depends(get_db)
):
    """Updates a channel listing's prices, title, or stock allocation."""
    listing = db.get(MarketplaceListing, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")

    if req.title is not None:
        listing.title = req.title
    if req.description is not None:
        listing.description = req.description
    if req.selling_price is not None:
        listing.selling_price = req.selling_price
    if req.mrp is not None:
        listing.mrp = req.mrp
    if req.allocated_stock is not None:
        listing.allocated_stock = req.allocated_stock
    if req.listing_status is not None:
        listing.listing_status = req.listing_status

    db.commit()
    db.refresh(listing)
    return listing

@router.post("/compare-pricing")
def compare_pricing(req: ComparePricingRequest):
    """Calculates side-by-side unit economics across Amazon, Flipkart, and Meesho."""
    return UniversalPricingService.compare_marketplaces(
        selling_price=req.selling_price,
        purchase_cost=req.purchase_cost,
        mrp=req.mrp,
        product_id=req.product_id,
        product_title=req.product_title,
        weight_grams=req.weight_grams or 200.0,
        category=req.category or "General",
        channel_prices=req.channel_prices
    )

@router.get("/export/{marketplace}")
def export_channel_file(marketplace: str, db: Session = Depends(get_db)):
    """Exports batch flat-file/CSV for seller central upload."""
    m_name = marketplace.capitalize()
    try:
        content = MultiCatalogueService.export_channel_file(db, m_name)
        mime = "text/tab-separated-values" if m_name == "Amazon" else "text/csv"
        ext = "tsv" if m_name == "Amazon" else "csv"
        return Response(
            content=content,
            media_type=mime,
            headers={"Content-Disposition": f"attachment; filename=sellerpilot_{m_name.lower()}_catalog.{ext}"}
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Export failed: {str(e)}")
