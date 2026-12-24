from datetime import date
from sqlalchemy import Column, String, Integer, Float, ForeignKey, Text, Date, DateTime, JSON
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import generate_uuid, utc_now

class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(128), nullable=False)
    contact_person = Column(String(128), nullable=True)
    phone = Column(String(32), nullable=True)
    email = Column(String(128), nullable=True)
    gstin = Column(String(32), nullable=True)
    address = Column(Text, nullable=True)
    payment_terms = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    products = relationship("Product")
    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")

class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    supplier_id = Column(String(36), ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=True)
    po_number = Column(String(64), unique=True, nullable=False, index=True)
    order_date = Column(Date, default=date.today, nullable=False)
    invoice_number = Column(String(64), nullable=True)
    total_amount = Column(Float, nullable=False)
    gst_paid = Column(Float, default=0.0, nullable=False)
    status = Column(String(32), default="RECEIVED", nullable=False)
    items_data = Column(JSON, default=list, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    supplier = relationship("Supplier", back_populates="purchase_orders")

class StockMovement(Base):
    """Auditable Inventory Ledger."""
    __tablename__ = "stock_movements"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    variant_id = Column(String(36), ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False, index=True)
    movement_type = Column(String(32), nullable=False) # INWARD, DISPATCH, RTO_RESTOCK, RETURN_RESTOCK, DAMAGE_WRITEOFF
    quantity = Column(Integer, nullable=False)          # Positive for in, negative for out
    unit_cost = Column(Float, nullable=True)
    reference_id = Column(String(64), nullable=True)   # Order ID, PO ID, or Audit ID
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    variant = relationship("ProductVariant", back_populates="stock_movements")
