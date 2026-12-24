from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, utc_now

class CompetitorBenchmark(Base):
    """
    Category-aware competitor product listing.
    Supports dynamic category-specific attributes, public URL evidence, and time-series price history.
    """
    __tablename__ = "competitor_benchmarks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id = Column(String(36), ForeignKey("product_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(64), default="Women Innerwear", nullable=False, index=True)
    sub_category = Column(String(64), default="Women's Briefs & Panties", nullable=False, index=True)
    product_type = Column(String(64), nullable=True, index=True)
    marketplace = Column(String(32), default="MEESHO", nullable=False)
    competitor_url = Column(String(1024), nullable=True)
    title = Column(String(255), nullable=True)
    brand = Column(String(128), nullable=True)
    competitor_name = Column(String(128), nullable=True) # Seller / Store name
    description = Column(Text, nullable=True)
    observed_price = Column(Float, nullable=False)
    mrp = Column(Float, nullable=True)
    pack_size = Column(Integer, default=1, nullable=False)
    rating = Column(Float, nullable=True)
    rating_count = Column(Integer, default=0, nullable=True)
    review_count = Column(Integer, default=0, nullable=True)
    features_observed = Column(Text, nullable=True)
    category_attributes = Column(JSON, default=dict) # e.g. brief_style, waist_rise, gusset_lining, fabric_claims
    image_urls = Column(JSON, default=list)
    snapshot_date = Column(DateTime, default=utc_now, nullable=False)
    data_source = Column(String(32), default="MANUAL", nullable=False) # MANUAL, URL_PARSE, CSV_IMPORT

    # Relationships
    product = relationship("Product", back_populates="benchmarks")
    evidence = relationship("CompetitorEvidence", back_populates="benchmark", cascade="all, delete-orphan")
    price_history = relationship("CompetitorPriceHistory", back_populates="benchmark", cascade="all, delete-orphan", order_by="desc(CompetitorPriceHistory.recorded_at)")


class CompetitorPriceHistory(Base):
    """
    Historical time-series tracking of competitor price observations.
    Never overwrites historical data.
    """
    __tablename__ = "competitor_price_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    benchmark_id = Column(String(36), ForeignKey("competitor_benchmarks.id", ondelete="CASCADE"), nullable=False, index=True)
    observed_price = Column(Float, nullable=False)
    mrp = Column(Float, nullable=True)
    pack_size = Column(Integer, default=1, nullable=False)
    rating = Column(Float, nullable=True)
    review_count = Column(Integer, default=0, nullable=True)
    recorded_at = Column(DateTime, default=utc_now, nullable=False)

    benchmark = relationship("CompetitorBenchmark", back_populates="price_history")


class CompetitorEvidence(Base):
    """Raw verification proof: screenshots, HTML snapshots, JSON dumps."""
    __tablename__ = "competitor_evidence"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    benchmark_id = Column(String(36), ForeignKey("competitor_benchmarks.id", ondelete="CASCADE"), nullable=False, index=True)
    evidence_type = Column(String(32), nullable=False) # SCREENSHOT, HTML_SNAPSHOT, JSON_DUMP, URL_EXTRACT
    file_path = Column(String(512), nullable=True)
    raw_payload = Column(JSON, nullable=True)
    captured_at = Column(DateTime, default=utc_now, nullable=False)

    benchmark = relationship("CompetitorBenchmark", back_populates="evidence")


class Keyword(Base):
    """
    Multi-lingual, category-aware keyword intelligence repository.
    Strictly separates verified market keywords from AI suggestions.
    """
    __tablename__ = "keywords"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    category_id = Column(String(36), ForeignKey("product_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(64), nullable=False, index=True)
    sub_category = Column(String(64), nullable=True, index=True)
    product_type = Column(String(64), nullable=True, index=True)
    keyword = Column(String(128), unique=True, nullable=False, index=True)
    language = Column(String(16), default="EN", nullable=False) # EN, HI, HINGLISH
    source = Column(String(32), nullable=False)                 # MEESHO_AUTOSUGGEST, SEED_EXPANSION, AI_SUGGESTED, MANUAL
    search_intent = Column(String(32), default="COMMERCIAL", nullable=False) # COMMERCIAL, TRANSACTIONAL, STYLE, FABRIC, SIZE, MULTIPACK, SEASONAL
    search_volume_indicator = Column(String(32), default="UNKNOWN", nullable=False) # HIGH, MEDIUM, LOW, UNKNOWN
    competition_indicator = Column(String(32), default="UNKNOWN", nullable=False)   # HIGH, MEDIUM, LOW, UNKNOWN
    relevance_score = Column(Integer, default=50, nullable=False)
    confidence = Column(Float, default=1.0, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    evidence_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class ProductOpportunity(Base):
    """
    Explainable, multi-factor opportunity radar within product categories.
    Evaluates demand, competition, margin feasibility, and return risk.
    """
    __tablename__ = "product_opportunities"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id = Column(String(36), ForeignKey("product_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    category_name = Column(String(64), nullable=False, index=True)
    sub_category = Column(String(64), nullable=True, index=True)
    product_type = Column(String(64), nullable=True, index=True)
    target_niche = Column(String(128), nullable=False)
    demand_score = Column(Float, nullable=False)
    competition_score = Column(Float, nullable=False)
    margin_score = Column(Float, nullable=False)
    return_risk_score = Column(Float, nullable=False)
    composite_opportunity_score = Column(Float, nullable=False)
    rationale = Column(Text, nullable=False)
    data_completeness_pct = Column(Float, nullable=False)
    differentiation_opportunities = Column(JSON, default=list) # List of clear differentiation hooks
    pricing_position = Column(JSON, default=dict)              # e.g. {"economy": 199, "value": 299, "recommended": 349}
    missing_research = Column(JSON, default=list)              # List of missing data points
    risks_and_limitations = Column(JSON, default=list)         # List of operational/market risks
    calculated_at = Column(DateTime, default=utc_now, nullable=False)

    product = relationship("Product", back_populates="opportunities")
