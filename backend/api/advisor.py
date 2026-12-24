"""
SellerPilot AI - AI Business Advisor API Router
Provides grounded conversational Q&A for the 11 core business questions
and structured actionable recommendations across 5 strategic domains.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas.advisor import (
    AdvisorAskRequest,
    AdvisorAskResponse,
    AdvisorRecommendationsResponse,
)
from backend.services.ai_advisor import AIBusinessAdvisor

router = APIRouter(prefix="/advisor", tags=["AI Business Advisor"])


@router.post("/ask", response_model=AdvisorAskResponse)
def ask_advisor(
    req: AdvisorAskRequest,
    db: Session = Depends(get_db),
):
    """
    Ask one of the 11 key business questions or a custom inquiry.
    Returns an answer strictly grounded in live SQLite database figures,
    with supporting figures, confidence level, and suggested next actions.
    """
    advisor = AIBusinessAdvisor(db)
    result = advisor.ask(question=req.question, context_period=req.context_period or "30d")
    return result


@router.get("/recommendations", response_model=AdvisorRecommendationsResponse)
def get_advisor_recommendations(
    db: Session = Depends(get_db),
):
    """
    Retrieve structured actionable recommendations across Pricing, Inventory,
    Catalogue, Product Quality, and Business Finance with the 7 required attributes.
    """
    advisor = AIBusinessAdvisor(db)
    return advisor.get_actionable_recommendations()
