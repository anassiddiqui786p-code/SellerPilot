"""
SellerPilot AI - Unified Business Operations & Data Integrity Service
Coordinates daily operational checklists, purchase order receiving workflows,
packaging & logistics parameter configuration, and dashboard command center aggregation.
"""

from typing import List, Dict, Any, Optional
import copy
from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy import select, func, text, desc
from fastapi import HTTPException

from backend.models.product import Product, ProductVariant
from backend.models.inventory import Supplier, PurchaseOrder, StockMovement
from backend.models.pricing import PricingConfig
from backend.models.sales import Order, SettlementLineItem, ReturnRecord, SettlementRecord
from backend.models.catalogue import CatalogueDraft
from backend.services.inventory_service import InventoryService
from backend.core.logging import logger
from backend.models.base import generate_uuid, utc_now


class OperationsService:
    """Manages day-to-day seller workflows, operational checklists, and purchase orders."""

    def __init__(self, db: Session):
        self.db = db
        self.inventory_service = InventoryService(db)

    # ==================== DAILY BUSINESS CHECKLIST ====================

    def get_daily_checklist(self) -> Dict[str, Any]:
        """
        Evaluates current operational state across inventory, settlements, returns,
        and catalogues to produce an actionable, categorized priority checklist.
        """
        today = date.today()
        
        # Load acknowledged item IDs
        acks = set()
        try:
            rows = self.db.execute(text("SELECT item_id FROM operational_checklist_acks;")).fetchall()
            acks = {r[0] for r in rows}
        except Exception:
            pass

        tasks: List[Dict[str, Any]] = []

        # 1. OUT OF STOCK & LOW STOCK VARIANTS
        variants = self.db.execute(
            select(ProductVariant).join(Product).filter(Product.status != "ARCHIVED")
        ).scalars().all()

        for v in variants:
            p_title = v.product.title if v.product else "Product"
            sku = v.variant_sku
            if v.stock_quantity == 0:
                item_id = f"stock_zero_{v.id}"
                tasks.append({
                    "id": item_id,
                    "category": "INVENTORY",
                    "severity": "CRITICAL",
                    "title": f"Stockout Alert: {sku}",
                    "description": f"Variant '{v.size}/{v.color}' of '{p_title}' has 0 stock. Production or reorder required immediately.",
                    "action_label": "View Inventory",
                    "action_tab": "inventory",
                    "is_acknowledged": item_id in acks
                })
            elif 0 < v.stock_quantity <= v.low_stock_threshold:
                item_id = f"stock_low_{v.id}"
                tasks.append({
                    "id": item_id,
                    "category": "INVENTORY",
                    "severity": "HIGH",
                    "title": f"Low Stock: {sku} ({v.stock_quantity} left)",
                    "description": f"Stock is at or below threshold ({v.low_stock_threshold} units). Prepare purchase order.",
                    "action_label": "Reorder Stock",
                    "action_tab": "inventory",
                    "is_acknowledged": item_id in acks
                })

        # 2. UNRECONCILED DELIVERED ORDERS (> 7 DAYS)
        seven_days_ago = today - timedelta(days=7)
        unreconciled_orders = self.db.execute(
            select(Order).filter(
                Order.order_status == "DELIVERED",
                Order.delivery_date != None,
                Order.delivery_date <= seven_days_ago,
                Order.actual_settlement_amount == None
            )
        ).scalars().all()

        if unreconciled_orders:
            item_id = "unreconciled_delivered_orders"
            total_unsettled_val = sum(o.selling_price for o in unreconciled_orders)
            tasks.append({
                "id": item_id,
                "category": "SETTLEMENTS",
                "severity": "HIGH",
                "title": f"{len(unreconciled_orders)} Delivered Orders Unsettled (> 7 days)",
                "description": f"₹{total_unsettled_val:.2f} in delivered sales has not been reconciled in any marketplace settlement.",
                "action_label": "Check Reconciliation",
                "action_tab": "analytics",
                "is_acknowledged": item_id in acks
            })

        # 3. SETTLEMENT UNDERPAYMENT DISCREPANCIES
        underpaid_items = self.db.execute(
            select(SettlementLineItem).filter(
                SettlementLineItem.reconciliation_status.in_(["UNDERPAID", "UNEXPECTED_DEDUCTION"]),
                SettlementLineItem.dispute_status == "PENDING_INVESTIGATION"
            )
        ).scalars().all()

        if underpaid_items:
            item_id = "settlement_underpayment_discrepancies"
            total_variance = abs(sum(it.variance for it in underpaid_items))
            tasks.append({
                "id": item_id,
                "category": "SETTLEMENTS",
                "severity": "CRITICAL",
                "title": f"{len(underpaid_items)} Settlement Underpayments Detected",
                "description": f"Marketplace withheld ₹{total_variance:.2f} in unexpected deductions. Audit and file dispute.",
                "action_label": "Audit Settlements",
                "action_tab": "analytics",
                "is_acknowledged": item_id in acks
            })

        # 4. HIGH RETURN RATE SKUS (> 15%)
        # Check returns by variant
        return_counts = self.db.execute(
            select(ReturnRecord.variant_sku, func.count(ReturnRecord.id))
            .group_by(ReturnRecord.variant_sku)
        ).all()

        for sku, ret_count in return_counts:
            if not sku:
                continue
            total_orders = self.db.execute(
                select(func.count(Order.id)).filter_by(variant_sku=sku)
            ).scalar() or 0
            if total_orders >= 5:
                rate = (ret_count / total_orders) * 100
                if rate > 15.0:
                    item_id = f"high_return_{sku}"
                    tasks.append({
                        "id": item_id,
                        "category": "RETURNS",
                        "severity": "HIGH",
                        "title": f"High Return Rate: {sku} ({rate:.1f}%)",
                        "description": f"{ret_count} returns out of {total_orders} orders. Inspect buyer return reasons for fit or elastic quality.",
                        "action_label": "Inspect Returns",
                        "action_tab": "analytics",
                        "is_acknowledged": item_id in acks
                    })

        # 5. INCOMPLETE CATALOGUES
        drafts = self.db.execute(select(CatalogueDraft)).scalars().all()
        for d in drafts:
            lm = d.legal_metrology or {}
            missing = []
            if not lm.get("Metric Size Declaration"):
                missing.append("Metric Size (cm)")
            if not lm.get("Country of Origin"):
                missing.append("Country of Origin")
            if not d.selected_title:
                missing.append("Title")
            if missing:
                item_id = f"incomplete_catalogue_{d.id}"
                p_sku = d.product.sku if d.product else "Draft"
                tasks.append({
                    "id": item_id,
                    "category": "CATALOGUE",
                    "severity": "MEDIUM",
                    "title": f"Incomplete Catalogue: {p_sku}",
                    "description": f"Missing mandatory disclosures: {', '.join(missing)}. Complete before exporting.",
                    "action_label": "Edit Catalogue",
                    "action_tab": "catalogue",
                    "is_acknowledged": item_id in acks
                })

        # 6. PENDING PURCHASE ORDERS
        pos = self.db.execute(
            select(PurchaseOrder).filter(PurchaseOrder.status.in_(["ORDERED", "DRAFT"]))
        ).scalars().all()
        for po in pos:
            item_id = f"pending_po_{po.id}"
            supp_name = po.supplier.name if po.supplier else "Supplier"
            tasks.append({
                "id": item_id,
                "category": "OPERATIONS",
                "severity": "MEDIUM",
                "title": f"Awaiting PO Delivery: {po.po_number}",
                "description": f"₹{po.total_amount:.2f} order from {supp_name} placed on {po.order_date}. Receive physical stock when arrived.",
                "action_label": "Receive Goods",
                "action_tab": "inventory",
                "is_acknowledged": item_id in acks
            })

        # Summary
        pending_tasks = [t for t in tasks if not t["is_acknowledged"]]
        critical_count = sum(1 for t in pending_tasks if t["severity"] == "CRITICAL")
        high_count = sum(1 for t in pending_tasks if t["severity"] == "HIGH")

        return {
            "date": today.isoformat(),
            "total_tasks": len(tasks),
            "pending_count": len(pending_tasks),
            "acknowledged_count": len(tasks) - len(pending_tasks),
            "critical_count": critical_count,
            "high_count": high_count,
            "tasks": tasks
        }

    def acknowledge_checklist_item(self, item_id: str, notes: Optional[str] = None) -> Dict[str, Any]:
        """Marks a checklist item as acknowledged so it clears from the active dashboard."""
        now = datetime.now(timezone.utc)
        try:
            self.db.execute(
                text("""
                    INSERT INTO operational_checklist_acks (id, item_id, acknowledged_at, notes)
                    VALUES (:id, :item_id, :ack_at, :notes)
                    ON CONFLICT(item_id) DO UPDATE SET acknowledged_at = :ack_at, notes = :notes;
                """),
                {"id": generate_uuid(), "item_id": item_id, "ack_at": now, "notes": notes or ""}
            )
            self.db.commit()
            return {"success": True, "item_id": item_id, "acknowledged_at": now.isoformat()}
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Failed to acknowledge checklist item: {e}")

    def clear_checklist_acknowledgments(self) -> Dict[str, Any]:
        """Clears old checklist acknowledgments to reset morning audit."""
        try:
            self.db.execute(text("DELETE FROM operational_checklist_acks;"))
            self.db.commit()
            return {"success": True, "message": "All checklist acknowledgments reset."}
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=str(e))

    # ==================== PURCHASE ORDERS & INWARDING ====================

    def create_purchase_order(
        self,
        po_number: str,
        supplier_id: Optional[str],
        items: List[Dict[str, Any]],
        order_date: Optional[date] = None,
        invoice_number: Optional[str] = None,
        notes: Optional[str] = None
    ) -> PurchaseOrder:
        """
        Creates a new Purchase Order in ORDERED status with itemized variants.
        Stock is NOT increased until receive_purchase_order is confirmed.
        """
        existing = self.db.execute(select(PurchaseOrder).filter_by(po_number=po_number)).scalar_one_or_none()
        if existing:
            raise HTTPException(status_code=400, detail=f"Purchase order number '{po_number}' already exists.")

        total_amount = 0.0
        validated_items = []
        for it in items:
            v_id = it.get("variant_id")
            variant = self.db.get(ProductVariant, v_id)
            if not variant:
                raise HTTPException(status_code=400, detail=f"Variant '{v_id}' not found.")
            
            qty = int(it.get("ordered_quantity", 0))
            if qty <= 0:
                raise HTTPException(status_code=400, detail="Ordered quantity must be greater than zero.")
            
            unit_cost = float(it.get("unit_cost", variant.product.purchase_cost if variant.product else 0.0))
            line_tot = qty * unit_cost
            total_amount += line_tot

            validated_items.append({
                "variant_id": variant.id,
                "variant_sku": variant.variant_sku,
                "product_title": variant.product.title if variant.product else "N/A",
                "size": variant.size,
                "color": variant.color,
                "ordered_quantity": qty,
                "received_quantity": 0,
                "unit_cost": round(unit_cost, 2),
                "total_cost": round(line_tot, 2)
            })

        gst_paid = round(total_amount * 0.05, 2) # 5% GST on apparel purchase

        po = PurchaseOrder(
            supplier_id=supplier_id,
            po_number=po_number,
            order_date=order_date or date.today(),
            invoice_number=invoice_number,
            total_amount=round(total_amount, 2),
            gst_paid=gst_paid,
            status="ORDERED",
            items_data=validated_items
        )
        self.db.add(po)
        self.db.commit()
        self.db.refresh(po)
        logger.info(f"Created Purchase Order {po_number} with {len(validated_items)} lines (Total: ₹{total_amount:.2f})")
        return po

    def list_purchase_orders(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lists purchase orders with supplier information and fulfillment progress."""
        query = select(PurchaseOrder)
        if status:
            query = query.filter_by(status=status.upper())
        query = query.order_by(desc(PurchaseOrder.created_at))

        pos = self.db.execute(query).scalars().all()
        return [
            {
                "id": po.id,
                "po_number": po.po_number,
                "supplier_id": po.supplier_id,
                "supplier_name": po.supplier.name if po.supplier else "N/A",
                "order_date": po.order_date.isoformat(),
                "invoice_number": po.invoice_number,
                "total_amount": po.total_amount,
                "gst_paid": po.gst_paid,
                "status": po.status,
                "items_count": len(po.items_data or []),
                "items": po.items_data or [],
                "created_at": po.created_at.isoformat()
            }
            for po in pos
        ]

    def receive_purchase_order(
        self,
        po_id: str,
        received_items: List[Dict[str, Any]],
        invoice_number: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes single explicit auditable inventory inwarding upon physical goods arrival.
        - Validates received quantities against remaining ordered balances.
        - Atomically increases ProductVariant.stock_quantity.
        - Emits auditable StockMovement records (type INWARD, reference_id = po_number).
        - Updates PurchaseOrder status to RECEIVED or PARTIALLY_RECEIVED.
        - Strictly prevents double-inwarding.
        """
        po = self.db.get(PurchaseOrder, po_id)
        if not po:
            raise HTTPException(status_code=404, detail="Purchase order not found.")

        if po.status == "RECEIVED":
            raise HTTPException(status_code=409, detail=f"Purchase order '{po.po_number}' has already been fully received.")

        current_items = list(po.items_data or [])
        item_map = {item["variant_id"]: item for item in current_items}

        inwarded_movements = []

        for rec in received_items:
            v_id = rec.get("variant_id")
            rec_qty = int(rec.get("received_quantity", 0))
            if rec_qty <= 0:
                continue

            if v_id not in item_map:
                raise HTTPException(status_code=400, detail=f"Variant '{v_id}' is not in this purchase order.")

            po_item = item_map[v_id]
            remaining = po_item["ordered_quantity"] - po_item["received_quantity"]
            if rec_qty > remaining:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot receive {rec_qty} units for SKU '{po_item['variant_sku']}'. Only {remaining} units remaining to receive."
                )

            # Inward stock
            variant = self.db.get(ProductVariant, v_id)
            if not variant:
                raise HTTPException(status_code=404, detail=f"Variant '{v_id}' not found.")

            variant.stock_quantity += rec_qty
            po_item["received_quantity"] += rec_qty

            movement = StockMovement(
                variant_id=variant.id,
                movement_type="INWARD",
                quantity=rec_qty,
                unit_cost=po_item.get("unit_cost", 0.0),
                reference_id=po.po_number,
                notes=f"PO Goods Receipt: {po.po_number}. {notes or ''}".strip()
            )
            self.db.add(movement)
            inwarded_movements.append({
                "variant_sku": variant.variant_sku,
                "quantity_inwarded": rec_qty,
                "new_stock_level": variant.stock_quantity
            })

        # Determine overall fulfillment status
        all_fulfilled = all(item["received_quantity"] >= item["ordered_quantity"] for item in current_items)
        any_fulfilled = any(item["received_quantity"] > 0 for item in current_items)

        if all_fulfilled:
            po.status = "RECEIVED"
        elif any_fulfilled:
            po.status = "PARTIALLY_RECEIVED"

        if invoice_number:
            po.invoice_number = invoice_number

        po.items_data = copy.deepcopy(current_items)
        flag_modified(po, "items_data")
        self.db.commit()

        logger.info(f"Received goods for PO {po.po_number}: {inwarded_movements}")

        return {
            "success": True,
            "po_number": po.po_number,
            "status": po.status,
            "inwarded_items": inwarded_movements,
            "updated_items": po.items_data
        }

    # ==================== PACKAGING & LOGISTICS CONFIGURATION ====================

    def get_packaging_config(self) -> Dict[str, Any]:
        """Returns standard packaging and logistics parameter configurations."""
        cfg = self.db.execute(select(PricingConfig).filter_by(is_active=True)).scalars().first()
        if not cfg or not cfg.packaging_components:
            # Default realistic packaging parameters for women's innerwear
            return {
                "components": {
                    "polybag": 3.50,
                    "brand_box": 8.50,
                    "thank_you_card": 1.50,
                    "tape_and_label": 1.50,
                },
                "total_packaging_cost": 15.00,
                "logistics": {
                    "forward_shipping": 65.00,
                    "customer_return_shipping": 60.00,
                    "rto_shipping": 0.00,
                },
                "default_rates": {
                    "rto_rate": 0.15,
                    "customer_return_rate": 0.08,
                    "damage_on_return_rate": 0.25,
                }
            }

        comps = cfg.packaging_components or {}
        tot = sum(comps.values()) if comps else 15.00
        return {
            "components": comps,
            "total_packaging_cost": round(tot, 2),
            "logistics": {
                "forward_shipping": cfg.forward_shipping_slabs.get("standard", 65.00) if isinstance(cfg.forward_shipping_slabs, dict) else 65.00,
                "customer_return_shipping": cfg.reverse_shipping_slabs.get("standard", 60.00) if isinstance(cfg.reverse_shipping_slabs, dict) else 60.00,
                "rto_shipping": 0.00,
            },
            "default_rates": {
                "rto_rate": cfg.default_rto_rate,
                "customer_return_rate": cfg.default_cr_rate,
                "damage_on_return_rate": cfg.default_damage_rate,
            }
        }

    def update_packaging_config(self, components: Dict[str, float], default_rates: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Updates active packaging component costs and logistics defaults."""
        cfg = self.db.execute(select(PricingConfig).filter_by(is_active=True)).scalars().first()
        if not cfg:
            cfg = PricingConfig(
                config_name="Standard Meesho Innerwear Config",
                forward_shipping_slabs={"standard": 65.00},
                reverse_shipping_slabs={"standard": 60.00},
                default_rto_rate=0.15,
                default_cr_rate=0.08,
                default_damage_rate=0.25,
                packaging_components=components,
                is_active=True
            )
            self.db.add(cfg)
        else:
            cfg.packaging_components = components
            if default_rates:
                if "rto_rate" in default_rates:
                    cfg.default_rto_rate = float(default_rates["rto_rate"])
                if "customer_return_rate" in default_rates:
                    cfg.default_cr_rate = float(default_rates["customer_return_rate"])
                if "damage_on_return_rate" in default_rates:
                    cfg.default_damage_rate = float(default_rates["damage_on_return_rate"])
            cfg.updated_at = utc_now()

        self.db.commit()
        return self.get_packaging_config()

    # ==================== UNIFIED DASHBOARD OVERVIEW ====================

    def get_dashboard_overview(self) -> Dict[str, Any]:
        """Aggregates multi-module operational and financial metrics into a single real-time snapshot."""
        # Products & Variants
        products = self.db.execute(select(Product)).scalars().all()
        variants = self.db.execute(select(ProductVariant)).scalars().all()

        total_products = len(products)
        active_products = sum(1 for p in products if p.status == "ACTIVE")
        draft_products = sum(1 for p in products if p.status == "DRAFT")
        total_variants = len(variants)

        # Inventory Valuation
        total_stock_units = sum(v.stock_quantity for v in variants)
        total_inventory_value = sum((v.stock_quantity * (v.product.purchase_cost if v.product else 0.0)) for v in variants)
        low_stock_count = sum(1 for v in variants if 0 < v.stock_quantity <= v.low_stock_threshold)
        out_of_stock_count = sum(1 for v in variants if v.stock_quantity == 0)

        # Orders & Performance
        orders = self.db.execute(select(Order)).scalars().all()
        total_orders = len(orders)
        delivered_orders = sum(1 for o in orders if o.order_status == "DELIVERED")
        rto_orders = sum(1 for o in orders if o.order_status in ("COURIER_RTO", "RTO"))
        customer_returns = sum(1 for o in orders if o.order_status in ("CUSTOMER_RETURN", "CUSTOMER_RETURNED"))
        cancelled_orders = sum(1 for o in orders if o.order_status == "CANCELLED")

        gross_sales = sum(o.selling_price for o in orders)
        realized_revenue = sum(o.realized_revenue for o in orders)
        estimated_profit = sum(o.estimated_profit for o in orders)

        # Denominators
        dispatched_count = total_orders - cancelled_orders
        rto_rate = round(rto_orders / dispatched_count * 100, 2) if dispatched_count > 0 else 0.0
        delivered_base = delivered_orders + customer_returns
        return_rate = round(customer_returns / delivered_base * 100, 2) if delivered_base > 0 else 0.0

        # Settlements & Recoverable Tax Credits
        settlements = self.db.execute(select(SettlementRecord)).scalars().all()
        total_settlements_deposited = sum(s.total_deposited for s in settlements)
        total_tcs_recoverable = sum(s.total_tcs for s in settlements)
        total_tds_recoverable = sum(s.total_tds for s in settlements)

        # Unreconciled Delivered Orders
        unreconciled_orders = [o for o in orders if o.order_status == "DELIVERED" and o.actual_settlement_amount is None]
        unreconciled_amount = sum(o.selling_price for o in unreconciled_orders)

        # Checklist summary
        checklist = self.get_daily_checklist()

        return {
            "products": {
                "total": total_products,
                "active": active_products,
                "draft": draft_products,
                "total_variants": total_variants
            },
            "inventory": {
                "total_units": total_stock_units,
                "total_valuation": round(total_inventory_value, 2),
                "low_stock_count": low_stock_count,
                "out_of_stock_count": out_of_stock_count
            },
            "sales": {
                "total_orders": total_orders,
                "delivered_orders": delivered_orders,
                "rto_orders": rto_orders,
                "customer_returns": customer_returns,
                "cancelled_orders": cancelled_orders,
                "gross_sales": round(gross_sales, 2),
                "realized_revenue": round(realized_revenue, 2),
                "estimated_profit": round(estimated_profit, 2),
                "rto_rate_pct": rto_rate,
                "customer_return_rate_pct": return_rate
            },
            "financials": {
                "settlements_deposited": round(total_settlements_deposited, 2),
                "unreconciled_orders_count": len(unreconciled_orders),
                "unreconciled_amount": round(unreconciled_amount, 2),
                "recoverable_tcs_asset": round(total_tcs_recoverable, 2),
                "recoverable_tds_asset": round(total_tds_recoverable, 2),
                "net_cash_realized": round(total_settlements_deposited, 2)
            },
            "checklist_summary": {
                "pending_tasks": checklist["pending_count"],
                "critical_tasks": checklist["critical_count"],
                "high_tasks": checklist["high_count"],
                "total_tasks": checklist["total_tasks"]
            }
        }
