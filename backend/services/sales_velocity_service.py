"""
SellerPilot AI - Inventory & Sales Velocity Intelligence
Calculates velocity metrics, stock cover days, reorder point (ROP),
and suggested reorder quantities integrated with Phase 3 BOM multipacks.
"""

from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from backend.models.sales import Order, InventoryForecast
from backend.models.product import Product, ProductVariant


class SalesVelocityService:
    def __init__(self, db: Session):
        self.db = db

    def calculate_velocity_and_forecasts(
        self,
        analysis_days: int = 30,
        default_lead_time_days: int = 7,
        default_safety_stock: int = 10,
        target_coverage_days: int = 30,
    ) -> List[Dict[str, Any]]:
        """
        Calculate sales velocity, stock cover days, ROP, and restock urgency
        for all active product variants.
        """
        cutoff_date = date.today() - timedelta(days=analysis_days)

        # Get all active products and variants
        products = self.db.execute(select(Product)).scalars().all()
        forecasts = []

        for prod in products:
            lead_time = default_lead_time_days
            if hasattr(prod, "supplier") and prod.supplier and getattr(prod.supplier, "lead_time_days", None):
                lead_time = prod.supplier.lead_time_days
            elif getattr(prod, "lead_time_days", None):
                lead_time = prod.lead_time_days
            safety_stock = default_safety_stock

            # If product has no variants, check single item
            variants = prod.variants if prod.variants else []
            if not variants:
                continue

            for v in variants:
                # Count orders for this variant in the analysis window
                orders = self.db.execute(
                    select(Order)
                    .filter(
                        Order.variant_sku == v.variant_sku,
                        Order.order_date >= cutoff_date,
                        Order.order_status.in_(["DELIVERED", "SHIPPED", "PENDING"]),
                    )
                ).scalars().all()

                total_units_sold = sum(o.quantity for o in orders)
                avg_daily = round(total_units_sold / analysis_days, 2)

                # Current physical stock
                curr_stock = v.stock_quantity if v.stock_quantity is not None else 0

                # Reorder Point = (D_avg * L) + SS
                rop = int(round((avg_daily * lead_time) + safety_stock))

                # Stock Cover Days
                if avg_daily > 0:
                    stock_cover = round(curr_stock / avg_daily, 1)
                    days_until_empty = int(curr_stock / avg_daily)
                    stockout_date = (date.today() + timedelta(days=days_until_empty)).isoformat()
                else:
                    stock_cover = 999.0
                    stockout_date = None

                # Suggested Reorder Quantity to achieve target coverage days
                target_stock = int(round(avg_daily * target_coverage_days + safety_stock))
                suggested_reorder = max(0, target_stock - curr_stock)

                # Restock Urgency Status
                if curr_stock <= rop and stock_cover <= lead_time:
                    rec_status = "RESTOCK_IMMEDIATELY"
                elif curr_stock <= rop * 1.25:
                    rec_status = "RESTOCK_SOON"
                elif avg_daily < 0.2 and stock_cover > 60:
                    rec_status = "SLOW_MOVING"
                elif stock_cover > 90:
                    rec_status = "EXCESS_STOCK"
                else:
                    rec_status = "STOCK_SUFFICIENT"

                forecast_dict = {
                    "product_id": prod.id,
                    "product_name": prod.title,
                    "variant_id": v.id,
                    "variant_sku": v.variant_sku,
                    "size": v.size,
                    "color": v.color,
                    "current_stock": curr_stock,
                    "avg_daily_sales": avg_daily,
                    "stock_cover_days": stock_cover,
                    "reorder_point": rop,
                    "suggested_reorder_qty": suggested_reorder,
                    "estimated_stockout_date": stockout_date,
                    "recommendation_status": rec_status,
                    "lead_time_days": lead_time,
                    "safety_stock_units": safety_stock,
                }
                forecasts.append(forecast_dict)

                # Persist or update in inventory_forecasts table
                existing = self.db.execute(
                    select(InventoryForecast).filter_by(variant_id=v.id)
                ).scalar_one_or_none()

                if not existing:
                    existing = InventoryForecast(
                        product_id=prod.id,
                        variant_id=v.id,
                        forecast_date=date.today(),
                        current_stock=curr_stock,
                        avg_daily_sales=avg_daily,
                        stock_cover_days=stock_cover,
                        reorder_point=rop,
                        suggested_reorder_qty=suggested_reorder,
                        estimated_stockout_date=date.fromisoformat(stockout_date) if stockout_date else None,
                        recommendation_status=rec_status,
                    )
                    self.db.add(existing)
                else:
                    existing.current_stock = curr_stock
                    existing.avg_daily_sales = avg_daily
                    existing.stock_cover_days = stock_cover
                    existing.reorder_point = rop
                    existing.suggested_reorder_qty = suggested_reorder
                    existing.estimated_stockout_date = date.fromisoformat(stockout_date) if stockout_date else None
                    existing.recommendation_status = rec_status
                    existing.forecast_date = date.today()

        self.db.commit()
        return forecasts
