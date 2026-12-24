import uuid
import statistics
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from backend.database import get_db
from backend.config import settings
from backend.models.market import (
    CompetitorBenchmark,
    CompetitorPriceHistory,
    CompetitorEvidence,
    Keyword,
    ProductOpportunity,
)
from backend.models.category import ProductCategory
from backend.schemas.market import (
    CompetitorCreate,
    CompetitorUpdate,
    CompetitorResponse,
    CompetitorPriceHistoryResponse,
    CompetitorEvidenceResponse,
    UrlExtractRequest,
    UrlExtractResponse,
    KeywordCreate,
    KeywordResponse,
    KeywordGenerateRequest,
    KeywordGenerateResponse,
    OpportunityEvaluateRequest,
    OpportunityResponse,
    MarketSummaryResponse,
)
from backend.services.url_extractor import extract_product_from_url
from backend.services.keyword_agent import KeywordIntelligenceAgent
from backend.services.opportunity_radar import ProductOpportunityRadar
from backend.core.logging import logger

router = APIRouter(prefix="/market", tags=["Market & Competitor Intelligence"])

# --- Summary & Overview ---

@router.get("/summary", response_model=MarketSummaryResponse)
def get_market_summary(
    category: str = Query("Women Innerwear", description="Main category"),
    sub_category: str = Query("Women's Briefs & Panties", description="Subcategory"),
    db: Session = Depends(get_db)
):
    """Calculates live category-level summary metrics, price distributions, and opportunity counts."""
    comps = db.execute(
        select(CompetitorBenchmark)
        .filter(CompetitorBenchmark.sub_category.ilike(f"%{sub_category}%"))
    ).scalars().all()

    total_comps = len(comps)
    prices = [c.observed_price for c in comps]
    ratings = [c.rating for c in comps if c.rating]

    avg_price = float(statistics.mean(prices)) if prices else 0.0
    median_price = float(statistics.median(prices)) if prices else 0.0
    min_price = float(min(prices)) if prices else 0.0
    max_price = float(max(prices)) if prices else 0.0
    avg_rating = float(statistics.mean(ratings)) if ratings else 0.0

    total_keywords = db.execute(
        select(func.count(Keyword.id))
        .filter(Keyword.sub_category.ilike(f"%{sub_category}%"))
    ).scalar() or 0

    opps = db.execute(
        select(ProductOpportunity)
        .filter(ProductOpportunity.sub_category.ilike(f"%{sub_category}%"))
        .order_by(desc(ProductOpportunity.composite_opportunity_score))
        .limit(3)
    ).scalars().all()

    total_opps = db.execute(
        select(func.count(ProductOpportunity.id))
        .filter(ProductOpportunity.sub_category.ilike(f"%{sub_category}%"))
    ).scalar() or 0

    return MarketSummaryResponse(
        category=category,
        sub_category=sub_category,
        total_competitors=total_comps,
        avg_price=round(avg_price, 2),
        median_price=round(median_price, 2),
        min_price=round(min_price, 2),
        max_price=round(max_price, 2),
        avg_rating=round(avg_rating, 2),
        total_keywords=total_keywords,
        total_opportunities=total_opps,
        top_opportunities=[OpportunityResponse.model_validate(o) for o in opps]
    )

# --- Competitor Endpoints ---

@router.get("/competitors", response_model=List[CompetitorResponse])
def list_competitors(
    category_id: Optional[str] = None,
    sub_category: Optional[str] = None,
    product_type: Optional[str] = None,
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Lists competitor listings with category-aware filters."""
    query = select(CompetitorBenchmark)

    if category_id:
        query = query.filter_by(category_id=category_id)
    if sub_category:
        query = query.filter(CompetitorBenchmark.sub_category.ilike(f"%{sub_category}%"))
    if product_type:
        query = query.filter(CompetitorBenchmark.product_type.ilike(f"%{product_type}%"))
    if min_price is not None:
        query = query.filter(CompetitorBenchmark.observed_price >= min_price)
    if max_price is not None:
        query = query.filter(CompetitorBenchmark.observed_price <= max_price)
    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            (CompetitorBenchmark.title.ilike(search_fmt)) |
            (CompetitorBenchmark.brand.ilike(search_fmt)) |
            (CompetitorBenchmark.competitor_name.ilike(search_fmt))
        )

    query = query.order_by(desc(CompetitorBenchmark.snapshot_date)).offset(offset).limit(limit)
    return db.execute(query).scalars().all()

@router.post("/competitors", response_model=CompetitorResponse, status_code=201)
def create_competitor(payload: CompetitorCreate, db: Session = Depends(get_db)):
    """Creates a competitor benchmark record and snapshots the initial price observation."""
    new_comp = CompetitorBenchmark(
        product_id=payload.product_id,
        category_id=payload.category_id,
        category=payload.category,
        sub_category=payload.sub_category,
        product_type=payload.product_type,
        marketplace=payload.marketplace,
        competitor_url=payload.competitor_url,
        title=payload.title,
        brand=payload.brand,
        competitor_name=payload.competitor_name,
        description=payload.description,
        observed_price=payload.observed_price,
        mrp=payload.mrp,
        pack_size=payload.pack_size,
        rating=payload.rating,
        review_count=payload.review_count,
        features_observed=payload.features_observed,
        category_attributes=payload.category_attributes,
        image_urls=payload.image_urls,
        data_source=payload.data_source
    )
    db.add(new_comp)
    db.flush()

    # Initial price history snapshot
    initial_snapshot = CompetitorPriceHistory(
        benchmark_id=new_comp.id,
        observed_price=new_comp.observed_price,
        mrp=new_comp.mrp,
        pack_size=new_comp.pack_size,
        rating=new_comp.rating,
        review_count=new_comp.review_count,
    )
    db.add(initial_snapshot)
    db.commit()
    db.refresh(new_comp)
    logger.info(f"Created competitor listing: {new_comp.title or new_comp.id} (Price: ₹{new_comp.observed_price})")
    return new_comp

@router.get("/competitors/{competitor_id}", response_model=CompetitorResponse)
def get_competitor(competitor_id: str, db: Session = Depends(get_db)):
    comp = db.get(CompetitorBenchmark, competitor_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor benchmark not found")
    return comp

@router.put("/competitors/{competitor_id}", response_model=CompetitorResponse)
def update_competitor(competitor_id: str, payload: CompetitorUpdate, db: Session = Depends(get_db)):
    """Updates competitor details. Snapshots historical price if price or MRP changed."""
    comp = db.get(CompetitorBenchmark, competitor_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor benchmark not found")

    price_changed = False
    if payload.observed_price is not None and payload.observed_price != comp.observed_price:
        comp.observed_price = payload.observed_price
        price_changed = True
    if payload.mrp is not None and payload.mrp != comp.mrp:
        comp.mrp = payload.mrp
        price_changed = True
    if payload.rating is not None:
        comp.rating = payload.rating
    if payload.review_count is not None:
        comp.review_count = payload.review_count
    if payload.pack_size is not None:
        comp.pack_size = payload.pack_size
    if payload.title is not None:
        comp.title = payload.title
    if payload.brand is not None:
        comp.brand = payload.brand
    if payload.competitor_name is not None:
        comp.competitor_name = payload.competitor_name
    if payload.category_attributes is not None:
        comp.category_attributes = payload.category_attributes
    if payload.image_urls is not None:
        comp.image_urls = payload.image_urls

    comp.snapshot_date = datetime.now(timezone.utc)

    # Append price history if observed price updated
    if price_changed:
        history_entry = CompetitorPriceHistory(
            benchmark_id=comp.id,
            observed_price=comp.observed_price,
            mrp=comp.mrp,
            pack_size=comp.pack_size,
            rating=comp.rating,
            review_count=comp.review_count,
        )
        db.add(history_entry)

    db.commit()
    db.refresh(comp)
    return comp

@router.delete("/competitors/{competitor_id}", status_code=204)
def delete_competitor(competitor_id: str, db: Session = Depends(get_db)):
    comp = db.get(CompetitorBenchmark, competitor_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor benchmark not found")
    db.delete(comp)
    db.commit()
    return None

@router.post("/competitors/{competitor_id}/evidence", response_model=CompetitorEvidenceResponse, status_code=201)
async def upload_competitor_evidence(
    competitor_id: str,
    evidence_type: str = Form("SCREENSHOT"),
    file: Optional[UploadFile] = File(None),
    raw_payload: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """Uploads verification evidence (screenshot, HTML dump, or JSON payload) for a competitor listing."""
    comp = db.get(CompetitorBenchmark, competitor_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor benchmark not found")

    saved_file_path = None
    if file:
        file_ext = file.filename.split(".")[-1].lower() if "." in file.filename else "png"
        evidence_filename = f"evidence_{competitor_id}_{uuid.uuid4().hex[:8]}.{file_ext}"
        target_path = settings.DATA_DIR / "evidence" / evidence_filename
        target_path.parent.mkdir(parents=True, exist_ok=True)

        content = await file.read()
        with open(target_path, "wb") as f:
            f.write(content)
        saved_file_path = str(target_path)

    parsed_payload = None
    if raw_payload:
        try:
            import json
            parsed_payload = json.loads(raw_payload)
        except Exception:
            parsed_payload = {"raw_text": raw_payload}

    evidence = CompetitorEvidence(
        benchmark_id=comp.id,
        evidence_type=evidence_type,
        file_path=saved_file_path,
        raw_payload=parsed_payload
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence

# --- Public URL Extraction Endpoint ---

@router.post("/extract-url", response_model=UrlExtractResponse)
async def extract_url(payload: UrlExtractRequest):
    """
    Safely extracts public product information from a marketplace URL.
    Enforces SSRF protections and handles anti-bot/CAPTCHAs with graceful fallback.
    """
    try:
        result = await extract_product_from_url(payload.url)
        return UrlExtractResponse(
            success=result["success"],
            status=result["status"],
            reason=result.get("reason"),
            url=result["url"],
            extracted_data=result.get("extracted_data", {})
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error extracting product from URL {payload.url}: {e}")
        return UrlExtractResponse(
            success=False,
            status="FAILED",
            reason=f"Extraction failure: {str(e)}",
            url=payload.url,
            extracted_data={"competitor_url": payload.url}
        )

# --- Keyword Intelligence Endpoints ---

@router.get("/keywords", response_model=List[KeywordResponse])
def list_keywords(
    category_id: Optional[str] = None,
    sub_category: Optional[str] = None,
    product_type: Optional[str] = None,
    language: Optional[str] = None,
    search_intent: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Retrieves stored keyword intelligence."""
    query = select(Keyword)

    if category_id:
        query = query.filter_by(category_id=category_id)
    if sub_category:
        query = query.filter(Keyword.sub_category.ilike(f"%{sub_category}%"))
    if product_type:
        query = query.filter(Keyword.product_type.ilike(f"%{product_type}%"))
    if language:
        query = query.filter_by(language=language.upper())
    if search_intent:
        query = query.filter_by(search_intent=search_intent.upper())
    if search:
        query = query.filter(Keyword.keyword.ilike(f"%{search}%"))

    query = query.order_by(desc(Keyword.relevance_score)).offset(offset).limit(limit)
    return db.execute(query).scalars().all()

@router.post("/keywords", response_model=KeywordResponse, status_code=201)
def add_keyword(payload: KeywordCreate, db: Session = Depends(get_db)):
    """Manually add a keyword observation."""
    existing = db.execute(select(Keyword).filter_by(keyword=payload.keyword)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Keyword already exists in database")

    kw = Keyword(
        category_id=payload.category_id,
        category=payload.category,
        sub_category=payload.sub_category,
        product_type=payload.product_type,
        keyword=payload.keyword,
        language=payload.language,
        source=payload.source,
        search_intent=payload.search_intent,
        search_volume_indicator=payload.search_volume_indicator,
        competition_indicator=payload.competition_indicator,
        relevance_score=payload.relevance_score,
        confidence=payload.confidence,
        is_verified=payload.is_verified,
        evidence_notes=payload.evidence_notes
    )
    db.add(kw)
    db.commit()
    db.refresh(kw)
    return kw

@router.post("/keywords/generate", response_model=KeywordGenerateResponse)
async def generate_keywords(payload: KeywordGenerateRequest, db: Session = Depends(get_db)):
    """Generates structured keyword intelligence across English, Hindi, and Hinglish."""
    agent = KeywordIntelligenceAgent(db=db)
    generated = await agent.generate_keywords(
        category_code=payload.category_code,
        product_type=payload.product_type,
        language=payload.language,
        include_ai_expansion=payload.include_ai_expansion
    )

    saved_count = 0
    if payload.save_to_database and generated:
        saved_count = agent.save_keywords(generated)

    # Convert to response objects
    response_items = []
    for item in generated:
        response_items.append(KeywordResponse(
            id=uuid.uuid4().hex,
            category_id=item.get("category_id"),
            category=item["category"],
            sub_category=item.get("sub_category"),
            product_type=item.get("product_type"),
            keyword=item["keyword"],
            language=item.get("language", "EN"),
            source=item.get("source", "SEED_EXPANSION"),
            search_intent=item.get("search_intent", "COMMERCIAL"),
            search_volume_indicator=item.get("search_volume_indicator", "UNKNOWN"),
            competition_indicator=item.get("competition_indicator", "UNKNOWN"),
            relevance_score=item.get("relevance_score", 50),
            confidence=item.get("confidence", 1.0),
            is_verified=item.get("is_verified", False),
            evidence_notes=item.get("evidence_notes"),
            created_at=datetime.now(timezone.utc)
        ))

    return KeywordGenerateResponse(
        total_generated=len(generated),
        saved_count=saved_count,
        keywords=response_items
    )

@router.delete("/keywords/{keyword_id}", status_code=204)
def delete_keyword(keyword_id: str, db: Session = Depends(get_db)):
    kw = db.get(Keyword, keyword_id)
    if not kw:
        raise HTTPException(status_code=404, detail="Keyword not found")
    db.delete(kw)
    db.commit()
    return None

# --- Product Opportunity Radar Endpoints ---

@router.get("/opportunities", response_model=List[OpportunityResponse])
def list_opportunities(
    category_id: Optional[str] = None,
    sub_category: Optional[str] = None,
    product_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Lists calculated product opportunities sorted by composite score."""
    query = select(ProductOpportunity)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if sub_category:
        query = query.filter(ProductOpportunity.sub_category.ilike(f"%{sub_category}%"))
    if product_type:
        query = query.filter(ProductOpportunity.product_type.ilike(f"%{product_type}%"))

    query = query.order_by(desc(ProductOpportunity.composite_opportunity_score)).offset(offset).limit(limit)
    return db.execute(query).scalars().all()

@router.post("/opportunities/evaluate", response_model=OpportunityResponse)
def evaluate_opportunity(payload: OpportunityEvaluateRequest, db: Session = Depends(get_db)):
    """
    Executes the explainable opportunity scoring algorithm on a specific product hypothesis.
    """
    radar = ProductOpportunityRadar(db=db)
    evaluated = radar.evaluate_opportunity(
        category_code=payload.category_code,
        product_type=payload.product_type,
        target_niche=payload.target_niche,
        hypothesis_attributes=payload.hypothesis_attributes
    )

    if payload.save_result:
        saved_opp = radar.save_opportunity(evaluated)
        return OpportunityResponse.model_validate(saved_opp)

    return OpportunityResponse(
        id=uuid.uuid4().hex,
        category_id=evaluated.get("category_id"),
        category_name=evaluated["category_name"],
        sub_category=evaluated.get("sub_category"),
        product_type=evaluated.get("product_type"),
        target_niche=evaluated["target_niche"],
        demand_score=evaluated["demand_score"],
        competition_score=evaluated["competition_score"],
        margin_score=evaluated["margin_score"],
        return_risk_score=evaluated["return_risk_score"],
        composite_opportunity_score=evaluated["composite_opportunity_score"],
        data_completeness_pct=evaluated["data_completeness_pct"],
        rationale=evaluated["rationale"],
        differentiation_opportunities=evaluated.get("differentiation_opportunities", []),
        pricing_position=evaluated.get("pricing_position", {}),
        missing_research=evaluated.get("missing_research", []),
        risks_and_limitations=evaluated.get("risks_and_limitations", []),
        calculated_at=datetime.now(timezone.utc)
    )

@router.delete("/opportunities/{opportunity_id}", status_code=204)
def delete_opportunity(opportunity_id: str, db: Session = Depends(get_db)):
    opp = db.get(ProductOpportunity, opportunity_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    db.delete(opp)
    db.commit()
    return None
