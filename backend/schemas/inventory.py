from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict
from datetime import datetime

class BOMComponentInput(BaseModel):
    constituent_variant_id: str
    quantity: int = 1

class ConfigureBOMRequest(BaseModel):
    bundle_product_id: str
    components: List[BOMComponentInput]

class StockDeductRequest(BaseModel):
    product_id: str
    packs_sold: int = 1
    order_reference: str
    variant_id: Optional[str] = None

class ReturnRestockRequest(BaseModel):
    order_reference: str
    product_id: str
    items_condition: Dict[str, str] # variant_id -> "SELLABLE" | "DAMAGED" | "UNSELLABLE"
    packs_returned: int = 1

class StockInwardRequest(BaseModel):
    variant_id: str
    quantity: int
    unit_cost: float
    reference_id: Optional[str] = None
    notes: Optional[str] = None

class SupplierBase(BaseModel):
    name: str
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    gstin: Optional[str] = None
    address: Optional[str] = None
    payment_terms: Optional[str] = None

class SupplierCreate(SupplierBase):
    pass

class SupplierResponse(SupplierBase):
    id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class StockMovementResponse(BaseModel):
    id: str
    variant_id: str
    movement_type: str
    quantity: int
    unit_cost: Optional[float] = None
    reference_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
