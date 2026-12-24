from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, TimestampMixin, utc_now

class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    sku = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    category_id = Column(String(36), ForeignKey("product_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(64), default="Women Innerwear", nullable=False)
    sub_category = Column(String(64), nullable=False, index=True) # Everyday Bra, Padded Bra, Panty, etc.
    product_type = Column(String(64), nullable=True) # Bikini Panty, Hipster, etc.
    fabric = Column(String(64), default="N/A", nullable=False)
    pattern = Column(String(64), default="Solid")
    padding_type = Column(String(64), default="N/A", nullable=False) # Non-Padded, Lightly Padded, Padded, N/A
    wire_type = Column(String(64), default="N/A", nullable=False)    # Non-Wired, Wired, N/A
    closure_type = Column(String(64), default="Back Hook")
    coverage = Column(String(64), default="Full Coverage")
    multipack_count = Column(Integer, default=1, nullable=False)
    hsn_code = Column(String(16), default="6108")
    purchase_cost = Column(Float, nullable=False)
    target_mrp = Column(Float, nullable=False)
    status = Column(String(32), default="DRAFT", nullable=False, index=True) # DRAFT, ACTIVE, ARCHIVED
    supplier_id = Column(String(36), ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True)
    
    # Universal Multi-Category & Multi-Marketplace v2.0 fields
    brand = Column(String(128), default="SellerPilot", nullable=True)
    description = Column(Text, nullable=True)
    manufacturer_info = Column(Text, nullable=True)
    country_of_origin = Column(String(64), default="India", nullable=True)
    weight_grams = Column(Float, default=150.0, nullable=True)
    dimensions_cm = Column(JSON, default=dict, nullable=True) # {"length": 15, "width": 10, "height": 3}
    gtin_ean = Column(String(64), nullable=True)
    asin = Column(String(32), nullable=True)
    fsn = Column(String(32), nullable=True)
    target_marketplaces = Column(JSON, default=lambda: ["Meesho", "Amazon", "Flipkart"])
    provenance_map = Column(JSON, default=dict) # e.g. {"brand": "SELLER_CONFIRMED", "fabric": "SPEC_DOC", "hsn": "AI_INFERRED"}

    # Separation of Attributes (Milestone 1.4 & 1.6)
    visually_observed = Column(JSON, default=dict)
    seller_confirmed = Column(JSON, default=dict)
    ai_inferred = Column(JSON, default=dict)

    # Relationships
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")
    images = relationship("ProductImage", back_populates="product", cascade="all, delete-orphan")
    bundles = relationship("ProductBundle", back_populates="bundle_product", cascade="all, delete-orphan")
    drafts = relationship("CatalogueDraft", back_populates="product", cascade="all, delete-orphan")
    benchmarks = relationship("CompetitorBenchmark", back_populates="product")
    opportunities = relationship("ProductOpportunity", back_populates="product", cascade="all, delete-orphan")
    pricing_history = relationship("PricingHistory", back_populates="product", cascade="all, delete-orphan")
    attribute_values = relationship("ProductAttributeValue", cascade="all, delete-orphan")
    documents = relationship("ProductDocument", back_populates="product", cascade="all, delete-orphan")
    marketplace_listings = relationship("MarketplaceListing", back_populates="product", cascade="all, delete-orphan")
    campaigns = relationship("MarketingCampaign", back_populates="product", cascade="all, delete-orphan")

class ProductVariant(Base, TimestampMixin):
    __tablename__ = "product_variants"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    variant_sku = Column(String(64), unique=True, nullable=False, index=True)
    size = Column(String(32), nullable=False)       # 32, 34, 36, S, M, L, XL
    cup_size = Column(String(8), nullable=True)     # B, C, D (NULL for panties)
    color = Column(String(64), nullable=False)
    stock_quantity = Column(Integer, default=0, nullable=False)
    low_stock_threshold = Column(Integer, default=5, nullable=False)
    barcode = Column(String(64), nullable=True)

    product = relationship("Product", back_populates="variants")
    stock_movements = relationship("StockMovement", back_populates="variant", cascade="all, delete-orphan")

class ProductBundle(Base):
    """Bill of Materials mapping for Multipack Bundles."""
    __tablename__ = "product_bundles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    bundle_product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    constituent_variant_id = Column(String(36), ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    bundle_product = relationship("Product", back_populates="bundles")
    constituent_variant = relationship("ProductVariant")

class ProductImage(Base):
    __tablename__ = "product_images"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(String(512), nullable=False)
    thumbnail_path = Column(String(512), nullable=True)
    is_primary = Column(Boolean, default=False, nullable=False)
    display_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    product = relationship("Product", back_populates="images")
    versions = relationship("ImageVersion", back_populates="image", cascade="all, delete-orphan")

class ImageVersion(Base):
    __tablename__ = "image_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    image_id = Column(String(36), ForeignKey("product_images.id", ondelete="CASCADE"), nullable=False, index=True)
    version_type = Column(String(32), nullable=False) # RAW, BG_REMOVED, ENHANCED, SIZE_CHART, THUMBNAIL
    file_path = Column(String(512), nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    transformation_params = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    image = relationship("ProductImage", back_populates="versions")

class ProductDocument(Base):
    __tablename__ = "product_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    document_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    document_type = Column(String(64), default="SPEC_SHEET")  # SPEC_SHEET, INVOICE, LAB_REPORT, CERTIFICATE, MANUAL
    extracted_text = Column(Text, nullable=True)
    file_size_kb = Column(Float, default=0.0)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    product = relationship("Product", back_populates="documents")

