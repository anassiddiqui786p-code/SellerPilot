from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class AdvisorAskRequest(BaseModel):
    question: str
    context_period: Optional[str] = "30d"

class AdvisorAskResponse(BaseModel):
    question: str
    answer: str
    supporting_figures: Dict[str, Any]
    data_period: str
    confidence_level: str # HIGH, MEDIUM, LOW
    missing_information: Optional[str] = None
    suggested_next_action: Optional[str] = None
    is_fallback: bool = False

class ActionableRecommendation(BaseModel):
    category: str # Pricing, Inventory, Catalogue, Product Quality, Business Finance
    recommendation: str
    reason: str
    supporting_figures: Dict[str, Any]
    data_period: str
    confidence_level: str # HIGH, MEDIUM, LOW
    missing_information: Optional[str] = None
    suggested_next_action: str

class AdvisorRecommendationsResponse(BaseModel):
    recommendations: List[ActionableRecommendation]
    total_recommendations: int
    evaluated_at: str
    data_completeness_pct: float
