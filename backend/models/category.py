from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, TimestampMixin, utc_now

class ProductCategory(Base, TimestampMixin):
    """
    Hierarchical multi-category system supporting:
    Level 1: Main Category (e.g. Women's Innerwear, Men's Innerwear)
    Level 2: Subcategory (e.g. Women's Briefs & Panties, Bras, Camisoles)
    Level 3: Product Type (e.g. Bikini Panty, Hipster Panty, High Waist Panty)
    """
    __tablename__ = "product_categories"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(128), nullable=False)
    parent_id = Column(String(36), ForeignKey("product_categories.id", ondelete="CASCADE"), nullable=True, index=True)
    level = Column(Integer, default=1, nullable=False) # 1=Main, 2=Subcategory, 3=Product Type
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    display_order = Column(Integer, default=0, nullable=False)

    # Relationships
    parent = relationship("ProductCategory", remote_side=[id], backref="children")
    attribute_definitions = relationship("ProductAttributeDefinition", back_populates="category", cascade="all, delete-orphan")
    keyword_profiles = relationship("CategoryKeywordProfile", back_populates="category", cascade="all, delete-orphan")
    research_profiles = relationship("CategoryResearchProfile", back_populates="category", cascade="all, delete-orphan")


class ProductAttributeDefinition(Base):
    """
    Configurable category-specific attribute definitions.
    Prevents hardcoding category-specific fields into a single monolithic model.
    """
    __tablename__ = "product_attribute_definitions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    category_id = Column(String(36), ForeignKey("product_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    attribute_key = Column(String(64), nullable=False, index=True) # e.g. brief_style, waist_rise, gusset_lining
    label = Column(String(128), nullable=False)                     # e.g. "Brief Style", "Waist Rise"
    data_type = Column(String(32), default="text", nullable=False)  # select, multiselect, text, number, boolean
    options = Column(JSON, nullable=True)                           # List of strings for select/multiselect
    unit = Column(String(16), nullable=True)                        # e.g. "cm", "in", "%", "GSM"
    is_required = Column(Boolean, default=False, nullable=False)
    epistemic_level = Column(String(32), default="SELLER_CONFIRMED", nullable=False) # SELLER_CONFIRMED, VISUALLY_OBSERVED, AI_SUGGESTION
    help_text = Column(Text, nullable=True)
    display_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    category = relationship("ProductCategory", back_populates="attribute_definitions")
    values = relationship("ProductAttributeValue", back_populates="attribute_definition", cascade="all, delete-orphan")


class ProductAttributeValue(Base, TimestampMixin):
    """
    Instantiated attribute values for a specific product, linked to its definition.
    Enforces epistemic separation (SELLER_CONFIRMED, VISUALLY_OBSERVED, AI_SUGGESTION).
    """
    __tablename__ = "product_attribute_values"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    attribute_def_id = Column(String(36), ForeignKey("product_attribute_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    value_text = Column(Text, nullable=True)
    value_number = Column(Float, nullable=True)
    value_boolean = Column(Boolean, nullable=True)
    value_json = Column(JSON, nullable=True)
    confidence = Column(Float, default=1.0, nullable=False)
    source = Column(String(32), default="SELLER_CONFIRMED", nullable=False) # SELLER_CONFIRMED, VISUALLY_OBSERVED, AI_SUGGESTED, CALCULATED

    attribute_definition = relationship("ProductAttributeDefinition", back_populates="values")


class CategoryKeywordProfile(Base):
    """
    Category-specific keyword intelligence configurations and seeds.
    """
    __tablename__ = "category_keyword_profiles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    category_id = Column(String(36), ForeignKey("product_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    language = Column(String(16), default="EN", nullable=False) # EN, HI, HINGLISH
    seed_terms = Column(JSON, default=list, nullable=False)
    intent_modifiers = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    category = relationship("ProductCategory", back_populates="keyword_profiles")


class CategoryResearchProfile(Base, TimestampMixin):
    """
    Category-specific benchmark thresholds and opportunity radar weights.
    """
    __tablename__ = "category_research_profiles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    category_id = Column(String(36), ForeignKey("product_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    target_price_min = Column(Float, default=149.0, nullable=False)
    target_price_max = Column(Float, default=599.0, nullable=False)
    preferred_pack_sizes = Column(JSON, default=list, nullable=False) # e.g. [2, 3, 4, 6]
    demand_weight = Column(Float, default=0.30, nullable=False)
    competition_weight = Column(Float, default=0.25, nullable=False)
    margin_weight = Column(Float, default=0.25, nullable=False)
    return_risk_weight = Column(Float, default=0.20, nullable=False)
    differentiation_keys = Column(JSON, default=list, nullable=False) # e.g. ["brief_style", "fabric_composition"]

    category = relationship("ProductCategory", back_populates="research_profiles")
