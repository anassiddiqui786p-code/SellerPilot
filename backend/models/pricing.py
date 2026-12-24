from datetime import date
from sqlalchemy import Column, String, Float, Boolean, ForeignKey, JSON, Date, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, utc_now

class PricingConfig(Base):
    __tablename__ = "pricing_configs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    config_name = Column(String(64), unique=True, nullable=False)
    forward_shipping_slabs = Column(JSON, nullable=False)
    reverse_shipping_slabs = Column(JSON, nullable=False)
    default_rto_rate = Column(Float, default=0.18, nullable=False)
    default_cr_rate = Column(Float, default=0.10, nullable=False)
    default_damage_rate = Column(Float, default=0.30, nullable=False)
    packaging_components = Column(JSON, default=dict, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime, default=utc_now, nullable=False)

class PricingHistory(Base):
    __tablename__ = "pricing_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    purchase_cost = Column(Float, nullable=False)
    packaging_cost = Column(Float, nullable=False)
    forward_shipping = Column(Float, nullable=False)
    breakeven_price = Column(Float, nullable=False)
    recommended_price = Column(Float, nullable=False)
    projected_margin = Column(Float, nullable=False)
    assumptions = Column(JSON, nullable=False)
    calculated_at = Column(DateTime, default=utc_now, nullable=False)

    product = relationship("Product", back_populates="pricing_history")

class TaxRule(Base):
    __tablename__ = "tax_rules"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tax_code = Column(String(32), unique=True, nullable=False, index=True)
    tax_name = Column(String(128), nullable=False)
    rate = Column(Float, nullable=False)
    effective_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=True)
    official_source = Column(String(255), nullable=False)
    is_recoverable_credit = Column(Boolean, default=False, nullable=False)
    last_verified_date = Column(Date, nullable=False)
