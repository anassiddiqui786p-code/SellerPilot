from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict
from datetime import datetime

# --- Competitor Schemas ---

class CompetitorPriceHistoryResponse(BaseModel):
    id: str
    benchmark_id: str
    observed_price: float
    mrp: Optional[float] = None
    pack_size: int = 1
    rating: Optional[float] = None
    review_count: int = 0
    recorded_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CompetitorEvidenceResponse(BaseModel):
    id: str
    benchmark_id: str
    evidence_type: str
    file_path: Optional[str] = None
    raw_payload: Optional[Dict[str, Any]] = None
    captured_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CompetitorBase(BaseModel):
    category: str = "Women Innerwear"
    sub_category: str = "Women's Briefs & Panties"
    product_type: Optional[str] = None
    marketplace: str = "MEESHO"
    competitor_url: Optional[str] = None
    title: Optional[str] = None
    brand: Optional[str] = None
    competitor_name: Optional[str] = None
    description: Optional[str] = None
    observed_price: float
    mrp: Optional[float] = None
    pack_size: int = 1
    rating: Optional[float] = None
    review_count: int = 0
    features_observed: Optional[str] = None
    category_attributes: Dict[str, Any] = {}
    image_urls: List[str] = []
    data_source: str = "MANUAL"

class CompetitorCreate(CompetitorBase):
    category_id: Optional[str] = None
    product_id: Optional[str] = None

class CompetitorUpdate(BaseModel):
    title: Optional[str] = None
    brand: Optional[str] = None
    competitor_name: Optional[str] = None
    observed_price: Optional[float] = None
    mrp: Optional[float] = None
    pack_size: Optional[int] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    category_attributes: Optional[Dict[str, Any]] = None
    image_urls: Optional[List[str]] = None

class CompetitorResponse(CompetitorBase):
    id: str
    category_id: Optional[str] = None
    product_id: Optional[str] = None
    snapshot_date: datetime
    price_history: List[CompetitorPriceHistoryResponse] = []
    evidence: List[CompetitorEvidenceResponse] = []
    model_config = ConfigDict(from_attributes=True)

# --- URL Extraction Schemas ---

class UrlExtractRequest(BaseModel):
    url: str

class UrlExtractResponse(BaseModel):
    success: bool
    status: str # SUCCESS, MANUAL_ENTRY_REQUIRED, FAILED
    reason: Optional[str] = None
    url: str
    extracted_data: Dict[str, Any] = {}

# --- Keyword Schemas ---

class KeywordBase(BaseModel):
    keyword: str
    category: str = "Women Innerwear"
    sub_category: Optional[str] = "Women's Briefs & Panties"
    product_type: Optional[str] = None
    language: str = "EN"
    source: str = "SEED_EXPANSION"
    search_intent: str = "COMMERCIAL"
    search_volume_indicator: str = "UNKNOWN"
    competition_indicator: str = "UNKNOWN"
    relevance_score: int = 50
    confidence: float = 1.0
    is_verified: bool = False
    evidence_notes: Optional[str] = None

class KeywordCreate(KeywordBase):
    category_id: Optional[str] = None

class KeywordResponse(KeywordBase):
    id: str
    category_id: Optional[str] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class KeywordGenerateRequest(BaseModel):
    category_code: str = "womens_panties"
    product_type: Optional[str] = None
    language: str = "ALL"
    include_ai_expansion: bool = True
    save_to_database: bool = True

class KeywordGenerateResponse(BaseModel):
    total_generated: int
    saved_count: int
    keywords: List[KeywordResponse]

# --- Opportunity Radar Schemas ---

class OpportunityEvaluateRequest(BaseModel):
    category_code: str = "womens_panties"
    product_type: str = "Daily Wear Cotton Panty"
    target_niche: str = "Pack of 3 High Waist Cotton Panties"
    hypothesis_attributes: Optional[Dict[str, Any]] = None
    save_result: bool = True

class OpportunityResponse(BaseModel):
    id: Optional[str] = None
    category_id: Optional[str] = None
    category_name: str
    sub_category: Optional[str] = None
    product_type: Optional[str] = None
    target_niche: str
    demand_score: float
    competition_score: float
    margin_score: float
    return_risk_score: float
    composite_opportunity_score: float
    data_completeness_pct: float
    rationale: str
    differentiation_opportunities: List[str] = []
    pricing_position: Dict[str, Any] = {}
    missing_research: List[str] = []
    risks_and_limitations: List[str] = []
    calculated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

# --- Summary Schema ---

class MarketSummaryResponse(BaseModel):
    category: str
    sub_category: str
    total_competitors: int
    avg_price: float
    median_price: float
    min_price: float
    max_price: float
    avg_rating: float
    total_keywords: int
    total_opportunities: int
    top_opportunities: List[OpportunityResponse] = []
