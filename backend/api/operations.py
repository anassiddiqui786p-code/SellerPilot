"""
SellerPilot AI - Business Operations & Workflow API Router
Provides daily operational checklist endpoints, purchase order creation and receiving,
packaging parameter settings, and real-time dashboard analytics aggregation.
"""

from typing import Optional, Dict, Any, List
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.services.operations_service import OperationsService


router = APIRouter(prefix="/operations", tags=["Business Operations"])


class ChecklistAckRequest(BaseModel):
    item_id: str
    notes: Optional[str] = None


class PurchaseOrderItemCreate(BaseModel):
    variant_id: str
    ordered_quantity: int
    unit_cost: float


class PurchaseOrderCreateRequest(BaseModel):
    po_number: str
    supplier_id: Optional[str] = None
    items: List[PurchaseOrderItemCreate]
    order_date: Optional[str] = None
    invoice_number: Optional[str] = None
    notes: Optional[str] = None


class ReceivePOItem(BaseModel):
    variant_id: str
    received_quantity: int


class ReceivePORequest(BaseModel):
    received_items: List[ReceivePOItem]
    invoice_number: Optional[str] = None
    notes: Optional[str] = None


class UpdatePackagingConfigRequest(BaseModel):
    components: Dict[str, float]
    default_rates: Optional[Dict[str, float]] = None


@router.get("/checklist")
def get_daily_checklist(db: Session = Depends(get_db)):
    """Generates prioritized daily morning operational checklist across all modules."""
    svc = OperationsService(db)
    return svc.get_daily_checklist()


@router.post("/checklist/ack")
def acknowledge_checklist_item(payload: ChecklistAckRequest, db: Session = Depends(get_db)):
    """Acknowledges and clears a checklist task from active view."""
    svc = OperationsService(db)
    return svc.acknowledge_checklist_item(payload.item_id, payload.notes)


@router.post("/checklist/reset")
def reset_checklist_acknowledgments(db: Session = Depends(get_db)):
    """Resets all acknowledged checklist tasks for a fresh review."""
    svc = OperationsService(db)
    return svc.clear_checklist_acknowledgments()


@router.get("/purchase-orders")
def list_purchase_orders(status: Optional[str] = None, db: Session = Depends(get_db)):
    """Lists registered purchase orders and fulfillment progress."""
    svc = OperationsService(db)
    return svc.list_purchase_orders(status)


@router.post("/purchase-orders", status_code=201)
def create_purchase_order(payload: PurchaseOrderCreateRequest, db: Session = Depends(get_db)):
    """Creates a purchase order in ORDERED status. Stock is not inwarded until receipt."""
    svc = OperationsService(db)
    items_data = [item.model_dump() for item in payload.items]
    order_dt = date.fromisoformat(payload.order_date) if payload.order_date else None
    po = svc.create_purchase_order(
        po_number=payload.po_number,
        supplier_id=payload.supplier_id,
        items=items_data,
        order_date=order_dt,
        invoice_number=payload.invoice_number,
        notes=payload.notes
    )
    return {
        "id": po.id,
        "po_number": po.po_number,
        "total_amount": po.total_amount,
        "status": po.status,
        "items": po.items_data
    }


@router.post("/purchase-orders/{po_id}/receive")
def receive_purchase_order(po_id: str, payload: ReceivePORequest, db: Session = Depends(get_db)):
    """
    Executes single explicit physical inwarding of goods received from supplier.
    Atomically increases inventory and emits auditable StockMovement records.
    """
    svc = OperationsService(db)
    rec_items = [item.model_dump() for item in payload.received_items]
    return svc.receive_purchase_order(
        po_id=po_id,
        received_items=rec_items,
        invoice_number=payload.invoice_number,
        notes=payload.notes
    )


@router.get("/packaging-config")
def get_packaging_configuration(db: Session = Depends(get_db)):
    """Returns configurable packaging materials and logistics parameters."""
    svc = OperationsService(db)
    return svc.get_packaging_config()


@router.put("/packaging-config")
def update_packaging_configuration(payload: UpdatePackagingConfigRequest, db: Session = Depends(get_db)):
    """Updates packaging component costs and logistics parameter defaults."""
    svc = OperationsService(db)
    return svc.update_packaging_config(payload.components, payload.default_rates)


@router.get("/dashboard")
def get_dashboard_summary(db: Session = Depends(get_db)):
    """Returns real-time unified dashboard operational metrics and financial KPIs."""
    svc = OperationsService(db)
    return svc.get_dashboard_overview()
