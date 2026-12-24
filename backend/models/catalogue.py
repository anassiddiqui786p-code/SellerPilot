from sqlalchemy import Column, String, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, TimestampMixin, utc_now

class CatalogueDraft(Base, TimestampMixin):
    __tablename__ = "catalogue_drafts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    title_options = Column(JSON, nullable=False) # List of title strings
    selected_title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    bullet_points = Column(JSON, nullable=False) # List of bullet strings
    meesho_attributes = Column(JSON, nullable=False) # Key-value map of exact Meesho attributes
    legal_metrology = Column(JSON, nullable=False) # Country, Manufacturer, Net Qty, Metric Size cm
    quality_check_status = Column(String(32), default="PENDING", nullable=False) # PENDING, PASSED, FAILED
    quality_issues = Column(JSON, default=list)
    is_approved = Column(Boolean, default=False, nullable=False)

    product = relationship("Product", back_populates="drafts")
    exports = relationship("CatalogueExport", back_populates="draft", cascade="all, delete-orphan")

class CatalogueExport(Base):
    __tablename__ = "catalogue_exports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    draft_id = Column(String(36), ForeignKey("catalogue_drafts.id", ondelete="CASCADE"), nullable=False, index=True)
    export_format = Column(String(16), nullable=False) # CSV, XLSX, PDF
    file_path = Column(String(512), nullable=False)
    exported_at = Column(DateTime, default=utc_now, nullable=False)

    draft = relationship("CatalogueDraft", back_populates="exports")
