"""
SellerPilot AI - Marketing Studio API Router
Endpoints for campaign planning and multi-lingual marketing copy generation.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.database import get_db
from backend.models.marketing import MarketingCampaign, MarketingAsset
from backend.services.marketing_service import MarketingService

router = APIRouter(prefix="/marketing", tags=["Marketing & Growth Studio"])

class CreateCampaignRequest(BaseModel):
    product_id: str
    campaign_name: str
    target_audience: Optional[str] = None
    positioning_strategy: Optional[str] = None
    channels: Optional[List[str]] = None
    budget_inr: Optional[float] = 0.0

class GenerateAssetsRequest(BaseModel):
    product_id: str
    campaign_id: Optional[str] = None
    asset_types: Optional[List[str]] = None
    languages: Optional[List[str]] = None

@router.get("/campaigns")
def list_campaigns(product_id: Optional[str] = None, db: Session = Depends(get_db)):
    """List marketing campaigns with optional product filter."""
    q = select(MarketingCampaign)
    if product_id:
        q = q.where(MarketingCampaign.product_id == product_id)
    return db.execute(q).scalars().all()

@router.post("/campaigns")
def create_campaign(req: CreateCampaignRequest, db: Session = Depends(get_db)):
    """Create a new strategic marketing campaign."""
    try:
        campaign = MarketingService.create_campaign(
            db=db,
            product_id=req.product_id,
            campaign_name=req.campaign_name,
            target_audience=req.target_audience,
            positioning_strategy=req.positioning_strategy,
            channels=req.channels,
            budget_inr=req.budget_inr or 0.0
        )
        return campaign
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/assets")
def list_assets(
    product_id: Optional[str] = None,
    campaign_id: Optional[str] = None,
    language: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List generated marketing assets."""
    q = select(MarketingAsset)
    if product_id:
        q = q.where(MarketingAsset.product_id == product_id)
    if campaign_id:
        q = q.where(MarketingAsset.campaign_id == campaign_id)
    if language:
        q = q.where(MarketingAsset.language == language.upper())
    return db.execute(q).scalars().all()

@router.post("/generate-assets")
def generate_assets(req: GenerateAssetsRequest, db: Session = Depends(get_db)):
    """Generates viral reel scripts, WhatsApp templates, and ad copy in English, Hindi, and Hinglish."""
    try:
        assets = MarketingService.generate_marketing_assets(
            db=db,
            product_id=req.product_id,
            campaign_id=req.campaign_id,
            asset_types=req.asset_types,
            languages=req.languages
        )
        return {"success": True, "count": len(assets), "assets": assets}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
