from typing import List, Optional, Any
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from backend.database import get_db
from backend.models.pricing import PricingHistory, TaxRule
from backend.models.product import Product
from backend.schemas.pricing import (
    PricingCalculateRequest,
    PricingCalculateResponse,
    PricingHistoryResponse,
)
from backend.services.pricing_engine import PricingEngine, PricingInput
from backend.core.logging import logger

router = APIRouter(prefix="/pricing", tags=["Pricing Intelligence"])

@router.post("/calculate", response_model=PricingCalculateResponse)
def calculate_pricing(payload: PricingCalculateRequest, db: Session = Depends(get_db)):
    """
    Simulates complete unit economics across 5 transaction scenarios.
    Derives break-even and target price, with competitor price benchmarking.
    """
    engine = PricingEngine(db=db)
    pricing_input = PricingInput(
        purchase_cost_per_piece=payload.purchase_cost_per_piece,
        pack_quantity=payload.pack_quantity,
        packaging_cost=payload.packaging_cost,
        forward_shipping=payload.forward_shipping,
        customer_return_shipping=payload.customer_return_shipping,
        rto_shipping_fee=payload.rto_shipping_fee,
        commission_rate=payload.commission_rate,
        ad_spend_per_order=payload.ad_spend_per_order,
        gst_rate_apparel=payload.gst_rate_apparel,
        gst_rate_logistics=payload.gst_rate_logistics,
        gst_tcs_rate=payload.gst_tcs_rate,
        it_tds_rate=payload.it_tds_rate,
        is_itc_eligible=payload.is_itc_eligible,
        target_selling_price=payload.target_selling_price,
        target_mrp=payload.target_mrp,
        target_margin_pct=payload.target_margin_pct,
        rto_probability=payload.rto_probability,
        customer_return_probability=payload.customer_return_probability,
        damage_on_return_probability=payload.damage_on_return_probability,
        transaction_date=date.fromisoformat(payload.transaction_date) if payload.transaction_date else None,
    )
    result = engine.calculate(pricing_input)

    # Optionally persist calculation if product_id provided
    if payload.save_to_history and payload.product_id:
        prod = db.get(Product, payload.product_id)
        if prod:
            history = PricingHistory(
                product_id=prod.id,
                purchase_cost=result["inputs"]["total_product_cost"],
                packaging_cost=result["inputs"]["packaging_cost"],
                forward_shipping=result["inputs"]["forward_shipping"],
                breakeven_price=result["pricing"]["breakeven_price"],
                recommended_price=result["pricing"]["recommended_price"],
                projected_margin=result["scenarios"]["blended_expected"]["expected_margin_pct"],
                assumptions=result,
            )
            db.add(history)
            db.commit()
            logger.info(f"Saved pricing calculation for product {prod.id} (Break-even: ₹{history.breakeven_price})")

    return result

@router.get("/{product_id}/history", response_model=List[PricingHistoryResponse])
def get_pricing_history(product_id: str, db: Session = Depends(get_db)):
    """Retrieve historical pricing calculations for a product."""
    histories = db.execute(
        select(PricingHistory)
        .filter_by(product_id=product_id)
        .order_by(desc(PricingHistory.calculated_at))
    ).scalars().all()
    return histories

@router.get("/tax-rules", response_model=List[Any])
def list_tax_rules(db: Session = Depends(get_db)):
    """List official statutory tax rules (TCS, TDS, GST)."""
    rules = db.execute(select(TaxRule)).scalars().all()
    return [
        {
            "id": r.id,
            "tax_code": r.tax_code,
            "tax_name": r.tax_name,
            "rate": r.rate,
            "effective_date": r.effective_date.isoformat(),
            "official_source": r.official_source,
            "is_recoverable_credit": r.is_recoverable_credit,
        }
        for r in rules
    ]
