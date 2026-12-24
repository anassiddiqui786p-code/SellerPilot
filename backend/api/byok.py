"""
SellerPilot AI - BYOK API Router
Endpoints for local-first Bring Your Own Key credential management and live connection testing.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.ai.byok_manager import BYOKManager

router = APIRouter(prefix="/byok", tags=["BYOK AI Management"])

class SaveCredentialRequest(BaseModel):
    provider_name: str
    api_key: Optional[str] = None
    active_model: Optional[str] = None
    api_base_url: Optional[str] = None
    is_preferred: Optional[bool] = None
    is_fallback: Optional[bool] = None

class TestConnectionRequest(BaseModel):
    provider_name: str
    api_key: Optional[str] = None
    model_id: Optional[str] = None
    base_url: Optional[str] = None

class SetPriorityRequest(BaseModel):
    preferred_provider: Optional[str] = None
    fallback_provider: Optional[str] = None

@router.get("/providers")
def list_providers(db: Session = Depends(get_db)):
    """List all AI providers with masked API keys and connection verification statuses."""
    return BYOKManager.list_providers(db)

@router.post("/credentials")
def save_credential(req: SaveCredentialRequest, db: Session = Depends(get_db)):
    """Saves or updates encrypted provider credentials at rest."""
    cred = BYOKManager.save_credential(
        db=db,
        provider_name=req.provider_name,
        api_key=req.api_key,
        active_model=req.active_model,
        api_base_url=req.api_base_url,
        is_preferred=req.is_preferred,
        is_fallback=req.is_fallback
    )
    return {
        "success": True,
        "provider": cred.provider_name,
        "active_model": cred.active_model,
        "is_preferred": cred.is_preferred,
        "is_fallback": cred.is_fallback,
        "connection_status": cred.connection_status
    }

@router.post("/test-connection")
async def test_connection(req: TestConnectionRequest, db: Session = Depends(get_db)):
    """Performs an authentic live probe against the provider and returns 1 of 10 honest states."""
    result = await BYOKManager.test_connection(
        db=db,
        provider_name=req.provider_name,
        api_key=req.api_key,
        model_id=req.model_id,
        base_url=req.base_url
    )
    return result

@router.post("/set-priority")
def set_priority(req: SetPriorityRequest, db: Session = Depends(get_db)):
    """Sets preferred and fallback providers for operational AI routing."""
    if req.preferred_provider:
        BYOKManager.save_credential(db, req.preferred_provider, is_preferred=True)
    if req.fallback_provider:
        BYOKManager.save_credential(db, req.fallback_provider, is_fallback=True)
    return {"success": True, "preferred": req.preferred_provider, "fallback": req.fallback_provider}
