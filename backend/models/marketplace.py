from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, TimestampMixin, utc_now

class MarketplaceListing(Base, TimestampMixin):
    """
    Channel-specific listings for a product across marketplaces:
    Amazon India, Flipkart, Meesho, and future platforms.
    """
    __tablename__ = "marketplace_listings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    marketplace = Column(String(32), nullable=False) # "Amazon", "Flipkart", "Meesho"
    listing_status = Column(String(32), default="DRAFT", nullable=False) # DRAFT, READY, EXPORTED, PUBLISHED, ARCHIVED
    marketplace_sku = Column(String(64), nullable=False, index=True)
    marketplace_product_id = Column(String(64), nullable=True) # ASIN, FSN, or Meesho Catalog ID
    
    # Marketplace-optimized copy & metadata
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    bullet_points = Column(JSON, default=list) # Amazon 5 key features, Flipkart key features
    backend_search_terms = Column(String(512), nullable=True)
    category_mapping = Column(String(128), nullable=True) # Marketplace browse node / vertical
    attributes = Column(JSON, default=dict) # Marketplace-specific required/optional fields

    # Pricing & Fulfillment
    selling_price = Column(Float, nullable=False)
    mrp = Column(Float, nullable=False)
    currency = Column(String(8), default="INR", nullable=False)
    fulfillment_type = Column(String(32), default="SELLER", nullable=False) # FBA / EasyShip, F-Assured / Seller, Meesho Courier

    # Single physical inventory allocation (prevents double-counting)
    allocated_stock = Column(Integer, default=0, nullable=False)
    reserved_stock = Column(Integer, default=0, nullable=False)

    # Compliance & Validation
    validation_status = Column(String(32), default="PENDING") # PENDING, VALID, INVALID
    validation_errors = Column(JSON, default=list)
    export_history = Column(JSON, default=list)

    # Relationships
    product = relationship("Product", back_populates="marketplace_listings")
