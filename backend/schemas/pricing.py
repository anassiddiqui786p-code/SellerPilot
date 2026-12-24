from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict
from datetime import datetime

class PricingCalculateRequest(BaseModel):
    product_id: Optional[str] = None
    purchase_cost_per_piece: float
    pack_quantity: int = 1
    packaging_cost: float = 12.0
    forward_shipping: float = 65.0
    customer_return_shipping: float = 60.0
    rto_shipping_fee: float = 0.0
    commission_rate: float = 0.0
    ad_spend_per_order: float = 15.0
    gst_rate_apparel: float = 0.05
    gst_rate_logistics: float = 0.18
    gst_tcs_rate: float = 0.005
    it_tds_rate: float = 0.001
    is_itc_eligible: bool = True
    target_selling_price: Optional[float] = None
    target_mrp: Optional[float] = None
    transaction_date: Optional[str] = None
    target_margin_pct: float = 0.20
    rto_probability: float = 0.15
    customer_return_probability: float = 0.08
    damage_on_return_probability: float = 0.25
    save_to_history: bool = False

class PricingScenarioDetail(BaseModel):
    selling_price: Optional[float] = None
    gst_liability: Optional[float] = None
    net_revenue: Optional[float] = None
    product_cost: Optional[float] = None
    packaging_cost: Optional[float] = None
    net_logistics_cost: Optional[float] = None
    ad_spend: Optional[float] = None
    net_profit: float
    profit_margin_pct: Optional[float] = None
    meesho_cash_settlement: Optional[float] = None
    gst_tcs_recoverable: Optional[float] = None
    it_tds_recoverable: Optional[float] = None
    damage_loss: Optional[float] = None
    packaging_lost: Optional[float] = None
    ad_spend_lost: Optional[float] = None

class PricingCalculateResponse(BaseModel):
    inputs: Dict[str, Any]
    pricing: Dict[str, Any]
    scenarios: Dict[str, Any]
    competitor_comparison: Dict[str, Any]

class PricingHistoryResponse(BaseModel):
    id: str
    product_id: str
    purchase_cost: float
    packaging_cost: float
    forward_shipping: float
    breakeven_price: float
    recommended_price: float
    projected_margin: float
    assumptions: Dict[str, Any]
    calculated_at: datetime
    model_config = ConfigDict(from_attributes=True)
