from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from fastapi import HTTPException

from backend.models.product import Product, ProductVariant, ProductBundle
from backend.models.inventory import StockMovement, Supplier, PurchaseOrder
from backend.core.logging import logger

class InventoryService:
    """
    Transaction-safe inventory management and Bill of Materials (BOM) deduction engine.
    Ensures multipack component deduction consistency and auditability.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_inventory_summary(self) -> Dict[str, Any]:
        """Calculates total units, valuation, low-stock, and out-of-stock statistics."""
        variants = self.db.execute(select(ProductVariant)).scalars().all()
        
        total_units = sum(v.stock_quantity for v in variants)
        low_stock_count = sum(1 for v in variants if 0 < v.stock_quantity <= v.low_stock_threshold)
        out_of_stock_count = sum(1 for v in variants if v.stock_quantity == 0)

        # Total valuation
        total_value = 0.0
        for v in variants:
            cost = v.product.purchase_cost if v.product else 0.0
            total_value += (v.stock_quantity * cost)

        # Recent movements
        recent_movements = self.db.execute(
            select(StockMovement).order_by(StockMovement.created_at.desc()).limit(10)
        ).scalars().all()

        return {
            "total_units": total_units,
            "total_valuation": round(total_value, 2),
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "total_variants": len(variants),
            "recent_movements": [
                {
                    "id": m.id,
                    "variant_sku": m.variant.variant_sku if m.variant else "N/A",
                    "movement_type": m.movement_type,
                    "quantity": m.quantity,
                    "reference_id": m.reference_id,
                    "created_at": m.created_at.isoformat(),
                }
                for m in recent_movements
            ]
        }

    def configure_bom(self, bundle_product_id: str, components: List[Dict[str, Any]]) -> List[ProductBundle]:
        """
        Configures Bill of Materials for a multipack bundle product.
        Each component dict contains: constituent_variant_id, quantity.
        """
        bundle_product = self.db.get(Product, bundle_product_id)
        if not bundle_product:
            raise HTTPException(status_code=404, detail="Bundle product not found")

        # Clear existing BOM mappings
        self.db.query(ProductBundle).filter_by(bundle_product_id=bundle_product_id).delete()

        created_bundles = []
        for comp in components:
            variant_id = comp["constituent_variant_id"]
            qty = comp.get("quantity", 1)

            variant = self.db.get(ProductVariant, variant_id)
            if not variant:
                raise HTTPException(status_code=400, detail=f"Constituent variant {variant_id} does not exist")

            bundle_entry = ProductBundle(
                bundle_product_id=bundle_product_id,
                constituent_variant_id=variant_id,
                quantity=qty
            )
            self.db.add(bundle_entry)
            created_bundles.append(bundle_entry)

        self.db.commit()
        logger.info(f"Configured BOM for bundle {bundle_product.sku}: {len(created_bundles)} components")
        return created_bundles

    def deduct_stock_for_sale(
        self,
        product_id: str,
        packs_sold: int = 1,
        order_reference: str = "",
        variant_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transaction-safe stock deduction for single-piece or multipack bundle sales.
        Validates available stock for ALL components before any deduction is executed.
        Prevents duplicate deductions using order_reference check.
        """
        if not order_reference:
            raise HTTPException(status_code=400, detail="Order reference ID is required for stock deduction")

        # Idempotency check: has this order already been dispatched?
        existing_dispatch = self.db.execute(
            select(StockMovement).filter_by(
                reference_id=order_reference,
                movement_type="DISPATCH"
            )
        ).scalars().first()
        if existing_dispatch:
            raise HTTPException(status_code=409, detail=f"Stock has already been deducted for order '{order_reference}'")

        product = self.db.get(Product, product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Check if product has Bill of Materials (multipack bundle)
        bundles = self.db.execute(
            select(ProductBundle).filter_by(bundle_product_id=product.id)
        ).scalars().all()

        deductions = []

        if bundles:
            # MULTIPACK BUNDLE: check all constituent variants
            for b in bundles:
                required_qty = b.quantity * packs_sold
                variant = b.constituent_variant
                if variant.stock_quantity < required_qty:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Insufficient stock for component variant '{variant.variant_sku}' ({variant.size}/{variant.color}): required {required_qty}, available {variant.stock_quantity}"
                    )
                deductions.append((variant, required_qty))
        else:
            # SINGLE PIECE: deduct from target variant
            if not variant_id:
                # If variant_id omitted, pick primary variant
                variant = product.variants[0] if product.variants else None
            else:
                variant = self.db.get(ProductVariant, variant_id)

            if not variant:
                raise HTTPException(status_code=400, detail="Target variant not found for single-piece product")

            if variant.stock_quantity < packs_sold:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for variant '{variant.variant_sku}': required {packs_sold}, available {variant.stock_quantity}"
                )
            deductions.append((variant, packs_sold))

        # EXECUTE ATOMIC DEDUCTIONS
        deducted_records = []
        for variant, qty in deductions:
            variant.stock_quantity -= qty
            movement = StockMovement(
                variant_id=variant.id,
                movement_type="DISPATCH",
                quantity=-qty,
                reference_id=order_reference,
                notes=f"Sold {packs_sold} pack(s) of {product.title}"
            )
            self.db.add(movement)
            deducted_records.append({
                "variant_id": variant.id,
                "variant_sku": variant.variant_sku,
                "quantity_deducted": qty,
                "remaining_stock": variant.stock_quantity
            })

        self.db.commit()
        logger.info(f"Deducted stock for order {order_reference}: {deductions}")
        return {
            "success": True,
            "order_reference": order_reference,
            "product_title": product.title,
            "packs_sold": packs_sold,
            "deductions": deducted_records
        }

    def process_return_restock(
        self,
        order_reference: str,
        product_id: str,
        items_condition: Dict[str, str], # variant_id -> "SELLABLE" | "DAMAGED" | "UNSELLABLE"
        packs_returned: int = 1
    ) -> Dict[str, Any]:
        """
        Restores stock conditionally upon customer return or RTO.
        Restores ONLY items marked as SELLABLE.
        Damaged items are recorded as DAMAGE_WRITEOFF without inflating sellable inventory.
        Prevents duplicate restocking.
        """
        # Idempotency check: has this order already been restocked?
        existing_restock = self.db.execute(
            select(StockMovement).filter(
                StockMovement.reference_id == order_reference,
                StockMovement.movement_type.in_(["RETURN_RESTOCK", "DAMAGE_WRITEOFF"])
            )
        ).scalars().first()
        if existing_restock:
            raise HTTPException(status_code=409, detail=f"Return for order '{order_reference}' has already been processed")

        product = self.db.get(Product, product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        bundles = self.db.execute(
            select(ProductBundle).filter_by(bundle_product_id=product.id)
        ).scalars().all()

        components_to_process = []
        if bundles:
            for b in bundles:
                components_to_process.append((b.constituent_variant, b.quantity * packs_returned))
        else:
            v = product.variants[0] if product.variants else None
            if v:
                components_to_process.append((v, packs_returned))

        results = []
        for variant, qty in components_to_process:
            cond = items_condition.get(variant.id, "SELLABLE").upper()
            if cond == "SELLABLE":
                variant.stock_quantity += qty
                mov = StockMovement(
                    variant_id=variant.id,
                    movement_type="RETURN_RESTOCK",
                    quantity=qty,
                    reference_id=order_reference,
                    notes=f"Restocked undamaged return for {product.title}"
                )
                self.db.add(mov)
                results.append({"variant_sku": variant.variant_sku, "action": "RESTOCKED", "quantity": qty})
            else:
                # DAMAGED or UNSELLABLE: do NOT restore inventory
                mov = StockMovement(
                    variant_id=variant.id,
                    movement_type="DAMAGE_WRITEOFF",
                    quantity=0, # No sellable inventory added
                    reference_id=order_reference,
                    notes=f"Damaged/stained return written off ({cond}) for {product.title}"
                )
                self.db.add(mov)
                results.append({"variant_sku": variant.variant_sku, "action": "WRITTEN_OFF", "reason": cond})

        self.db.commit()
        return {
            "success": True,
            "order_reference": order_reference,
            "processed_items": results
        }

    def inward_stock(
        self,
        variant_id: str,
        quantity: int,
        unit_cost: float,
        reference_id: str = "",
        notes: str = ""
    ) -> StockMovement:
        """Inwards physical stock from supplier or purchase order."""
        if quantity <= 0:
            raise HTTPException(status_code=400, detail="Inward quantity must be greater than zero")

        variant = self.db.get(ProductVariant, variant_id)
        if not variant:
            raise HTTPException(status_code=404, detail="Product variant not found")

        variant.stock_quantity += quantity
        movement = StockMovement(
            variant_id=variant.id,
            movement_type="INWARD",
            quantity=quantity,
            unit_cost=unit_cost,
            reference_id=reference_id,
            notes=notes or f"Stock received for {variant.variant_sku}"
        )
        self.db.add(movement)
        self.db.commit()
        self.db.refresh(movement)
        logger.info(f"Inwarded {quantity} units for {variant.variant_sku} at ₹{unit_cost}")
        return movement
