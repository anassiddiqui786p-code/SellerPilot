from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from backend.database import get_db
from backend.models.inventory import Supplier, StockMovement, PurchaseOrder
from backend.models.product import ProductVariant
from backend.schemas.inventory import (
    ConfigureBOMRequest,
    StockDeductRequest,
    ReturnRestockRequest,
    StockInwardRequest,
    SupplierCreate,
    SupplierResponse,
    StockMovementResponse,
)
from backend.services.inventory_service import InventoryService
from backend.core.logging import logger

router = APIRouter(prefix="/inventory", tags=["Inventory & BOM"])

@router.get("/summary")
def get_inventory_summary(db: Session = Depends(get_db)):
    """Summary metrics: total units, inventory valuation, low stock, and out of stock counts."""
    service = InventoryService(db)
    return service.get_inventory_summary()

@router.get("/variants")
def list_inventory_variants(db: Session = Depends(get_db)):
    """List all product variants with current stock levels, thresholds, and bundle linkages."""
    variants = db.execute(select(ProductVariant)).scalars().all()
    return [
        {
            "id": v.id,
            "product_id": v.product_id,
            "product_title": v.product.title if v.product else "N/A",
            "variant_sku": v.variant_sku,
            "size": v.size,
            "color": v.color,
            "stock_quantity": v.stock_quantity,
            "low_stock_threshold": v.low_stock_threshold,
            "purchase_cost": v.product.purchase_cost if v.product else 0.0,
            "is_low_stock": 0 < v.stock_quantity <= v.low_stock_threshold,
            "is_out_of_stock": v.stock_quantity == 0,
        }
        for v in variants
    ]

@router.post("/bom", status_code=201)
def configure_bom(payload: ConfigureBOMRequest, db: Session = Depends(get_db)):
    """Configures Bill of Materials mapping constituent variants to a multipack bundle."""
    service = InventoryService(db)
    components_data = [{"constituent_variant_id": c.constituent_variant_id, "quantity": c.quantity} for c in payload.components]
    bundles = service.configure_bom(payload.bundle_product_id, components_data)
    return {"success": True, "bundle_product_id": payload.bundle_product_id, "components_count": len(bundles)}

@router.post("/deduct-sale")
def deduct_sale(payload: StockDeductRequest, db: Session = Depends(get_db)):
    """Transaction-safe stock deduction for single or multipack sales."""
    service = InventoryService(db)
    return service.deduct_stock_for_sale(
        product_id=payload.product_id,
        packs_sold=payload.packs_sold,
        order_reference=payload.order_reference,
        variant_id=payload.variant_id
    )

@router.post("/process-return")
def process_return(payload: ReturnRestockRequest, db: Session = Depends(get_db)):
    """Conditionally restores stock for customer return or RTO."""
    service = InventoryService(db)
    return service.process_return_restock(
        order_reference=payload.order_reference,
        product_id=payload.product_id,
        items_condition=payload.items_condition,
        packs_returned=payload.packs_returned
    )

@router.post("/inward", response_model=StockMovementResponse, status_code=201)
def inward_stock(payload: StockInwardRequest, db: Session = Depends(get_db)):
    """Inward stock received from supplier."""
    service = InventoryService(db)
    mov = service.inward_stock(
        variant_id=payload.variant_id,
        quantity=payload.quantity,
        unit_cost=payload.unit_cost,
        reference_id=payload.reference_id or "",
        notes=payload.notes or ""
    )
    return mov

@router.get("/movements", response_model=List[StockMovementResponse])
def list_stock_movements(
    variant_id: Optional[str] = None,
    movement_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Retrieve audit ledger of stock movements."""
    query = select(StockMovement)
    if variant_id:
        query = query.filter_by(variant_id=variant_id)
    if movement_type:
        query = query.filter_by(movement_type=movement_type.upper())

    query = query.order_by(desc(StockMovement.created_at)).offset(offset).limit(limit)
    return db.execute(query).scalars().all()

@router.get("/suppliers", response_model=List[SupplierResponse])
def list_suppliers(db: Session = Depends(get_db)):
    """List registered suppliers."""
    return db.execute(select(Supplier)).scalars().all()

@router.post("/suppliers", response_model=SupplierResponse, status_code=201)
def create_supplier(payload: SupplierCreate, db: Session = Depends(get_db)):
    """Register a new supplier."""
    supplier = Supplier(
        name=payload.name,
        contact_person=payload.contact_person,
        phone=payload.phone,
        email=payload.email,
        gstin=payload.gstin,
        address=payload.address,
        payment_terms=payload.payment_terms
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier
