from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, TimestampMixin, utc_now

class MarketingCampaign(Base, TimestampMixin):
    """
    Marketing Studio Campaign:
    Orchestrates go-to-market positioning, target demographics, and multi-channel marketing campaigns.
    """
    __tablename__ = "marketing_campaigns"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_name = Column(String(128), nullable=False)
    target_audience = Column(Text, nullable=True) # Demographics, pain points, buyer persona
    positioning_strategy = Column(Text, nullable=True) # Value proposition, competitive advantage
    unique_selling_proposition = Column(Text, nullable=True) # Core USP
    key_marketing_angles = Column(JSON, default=list) # ["Daily Comfort", "Festival Special", "Value 3-Pack"]
    channels = Column(JSON, default=list) # ["Instagram", "WhatsApp", "Amazon_PPC", "Flipkart_PLA"]
    budget_inr = Column(Float, default=0.0, nullable=False)
    status = Column(String(32), default="PLANNING", nullable=False) # PLANNING, ACTIVE, PAUSED, COMPLETED
    performance_metrics = Column(JSON, default=dict) # {"impressions": 0, "clicks": 0, "spend": 0, "conversions": 0}

    # Relationships
    product = relationship("Product", back_populates="campaigns")
    assets = relationship("MarketingAsset", back_populates="campaign", cascade="all, delete-orphan")

class MarketingAsset(Base):
    """
    Generated marketing copy, social posts, ad scripts, WhatsApp broadcast templates, or visual concept prompts.
    """
    __tablename__ = "marketing_assets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    campaign_id = Column(String(36), ForeignKey("marketing_campaigns.id", ondelete="CASCADE"), nullable=True, index=True)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    asset_type = Column(String(64), nullable=False) # INSTAGRAM_REEL, AD_COPY, WHATSAPP_BROADCAST, PRODUCT_DESCRIPTION, SEARCH_KEYWORD_STRATEGY
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    language = Column(String(16), default="EN", nullable=False) # EN, HI, HINGLISH
    creative_prompt = Column(Text, nullable=True) # Guidance for image/video creation
    created_at = Column(DateTime, default=utc_now, nullable=False)

    campaign = relationship("MarketingCampaign", back_populates="assets")
    product = relationship("Product")
