"""
SellerPilot AI - Settlement Reconciliation Engine
Line-by-line financial reconciliation between marketplace settlements and expected unit economics.
Strictly separates recoverable tax assets (TCS 0.5%, TDS 0.1%) from operating deductions.
"""

from typing import List, Dict, Any, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc, or_

from backend.models.sales import SettlementRecord, SettlementLineItem, Order
from backend.models.product import Product, ProductVariant
from backend.services.pricing_engine import PricingEngine


class SettlementReconciler:
    def __init__(self, db: Session):
        self.db = db
        self.pricing_engine = PricingEngine()

    def get_reconciliation_summary(self) -> Dict[str, Any]:
        """Aggregate summary of all settled transactions and variance classifications."""
        items = self.db.execute(select(SettlementLineItem)).scalars().all()

        total_expected = 0.0
        total_actual = 0.0
        total_matched_amt = 0.0
        total_unmatched_amt = 0.0
        total_unexplained_deductions = 0.0
        total_tcs = 0.0
        total_tds = 0.0
        total_refunds = 0.0
        total_adjustments = 0.0

        matched_count = 0
        disputed_count = 0
        underpaid_count = 0

        for it in items:
            total_expected += it.expected_net_amount or 0.0
            total_actual += it.net_amount or 0.0
            total_tcs += it.tcs_deducted or 0.0
            total_tds += it.tds_deducted or 0.0
            total_refunds += it.refund_amount or 0.0
            total_adjustments += (it.marketplace_adjustments or 0.0) + (it.other_deductions or 0.0)

            if it.reconciliation_status in ("MATCHED", "MATCHED_ROUNDING"):
                matched_count += 1
                total_matched_amt += it.net_amount or 0.0
            elif it.reconciliation_status == "UNDERPAID":
                underpaid_count += 1
                total_unexplained_deductions += abs(it.variance or 0.0)
            elif it.reconciliation_status == "UNMATCHED":
                total_unmatched_amt += it.net_amount or 0.0

            if it.dispute_status == "DISPUTED":
                disputed_count += 1

        return {
            "total_expected_payout": round(total_expected, 2),
            "total_actual_payout": round(total_actual, 2),
            "total_matched_amount": round(total_matched_amt, 2),
            "total_unmatched_amount": round(total_unmatched_amt, 2),
            "total_unexplained_deductions": round(total_unexplained_deductions, 2),
            "total_tcs": round(total_tcs, 2),
            "total_tds": round(total_tds, 2),
            "total_refunds": round(total_refunds, 2),
            "total_adjustments": round(total_adjustments, 2),
            "matched_count": matched_count,
            "disputed_count": disputed_count,
            "underpaid_count": underpaid_count,
        }

    def get_reconciliation_items(
        self,
        status: Optional[str] = None,
        dispute_status: Optional[str] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Fetch list of settlement line items with order metadata and reconciliation indicators."""
        query = select(SettlementLineItem).order_by(desc(SettlementLineItem.transaction_date))

        if status and status != "ALL":
            query = query.filter(SettlementLineItem.reconciliation_status == status)

        if dispute_status and dispute_status != "ALL":
            query = query.filter(SettlementLineItem.dispute_status == dispute_status)

        query = query.offset(offset).limit(limit)
        items = self.db.execute(query).scalars().all()

        results = []
        for it in items:
            order = None
            if it.sub_order_id:
                order = self.db.execute(select(Order).filter_by(sub_order_id=it.sub_order_id)).scalar_one_or_none()

            results.append({
                "id": it.id,
                "settlement_id": it.settlement_id,
                "sub_order_id": it.sub_order_id or "N/A",
                "order_date": order.order_date.isoformat() if order and order.order_date else None,
                "transaction_date": it.transaction_date.isoformat() if it.transaction_date else None,
                "gross_amount": it.gross_amount,
                "forward_shipping": it.forward_shipping_deducted,
                "reverse_shipping": it.reverse_shipping_deducted,
                "marketplace_adjustments": it.marketplace_adjustments,
                "refund_amount": it.refund_amount,
                "tcs": it.tcs_deducted,
                "tds": it.tds_deducted,
                "net_payout": it.net_amount,
                "expected_net_payout": it.expected_net_amount,
                "variance": it.variance,
                "reconciliation_status": it.reconciliation_status,
                "dispute_status": it.dispute_status,
                "dispute_notes": it.dispute_notes,
                "is_tcs_recoverable": True,
                "is_tds_recoverable": True,
            })

        return results

    def update_dispute(self, line_item_id: str, dispute_status: str, notes: Optional[str] = None) -> Optional[SettlementLineItem]:
        """Update dispute status and investigation notes for a settlement line item."""
        valid_statuses = {"PENDING_INVESTIGATION", "VERIFIED", "DISPUTED", "EXPLAINED"}
        if dispute_status not in valid_statuses:
            raise ValueError(f"Invalid dispute status: {dispute_status}. Must be one of {valid_statuses}")

        item = self.db.execute(select(SettlementLineItem).filter_by(id=line_item_id)).scalar_one_or_none()
        if not item:
            return None

        item.dispute_status = dispute_status
        if notes is not None:
            item.dispute_notes = notes

        self.db.commit()
        self.db.refresh(item)
        return item

    def run_reconciliation_audit(self) -> Dict[str, Any]:
        """
        Audit all settlement line items against matching orders and Phase 3 pricing calculations.
        Recalculates expected payouts and updates variance classifications.
        """
        line_items = self.db.execute(select(SettlementLineItem)).scalars().all()
        updated_count = 0
        newly_flagged_count = 0

        for it in line_items:
            expected_payout = it.expected_net_amount or 0.0
            is_unmatched = False

            # If linked to an order, calculate expected settlement strictly from marketplace components:
            # Expected Payout = Gross - Forward Freight - Reverse Freight - Commission - Adjustments - TCS (0.5%) - TDS (0.1%)
            # NOTE: Garment manufacturing BOM cost and seller ad spend are INTERNAL expenses and must NEVER be subtracted here.
            if it.sub_order_id:
                order = self.db.execute(select(Order).filter_by(sub_order_id=it.sub_order_id)).scalar_one_or_none()
                if order:
                    gross = order.selling_price
                    # Statutory calculation: TCS (0.5%) and TDS (0.1%) are computed on net taxable turnover excluding 5% GST
                    net_taxable = round(gross / 1.05, 2)
                    tcs = it.tcs_deducted if (it.tcs_deducted and it.tcs_deducted > 0) else round(net_taxable * 0.005, 2)
                    tds = it.tds_deducted if (it.tds_deducted and it.tds_deducted > 0) else round(net_taxable * 0.001, 2)
                    fwd_shipping = order.forward_shipping_fee or 65.0
                    rev_shipping = it.reverse_shipping_deducted or 0.0
                    adjustments = it.marketplace_adjustments or 0.0
                    expected_payout = round(gross - fwd_shipping - rev_shipping - adjustments - tcs - tds, 2)
                    it.expected_net_amount = expected_payout
                    it.gross_amount = gross
                    it.tcs_deducted = tcs
                    it.tds_deducted = tds
                else:
                    # If matching order not found in database, calculate expected from settlement line item if gross > 0
                    if it.gross_amount > 0:
                        net_taxable = round(it.gross_amount / 1.05, 2)
                        tcs = it.tcs_deducted if (it.tcs_deducted and it.tcs_deducted > 0) else round(net_taxable * 0.005, 2)
                        tds = it.tds_deducted if (it.tds_deducted and it.tds_deducted > 0) else round(net_taxable * 0.001, 2)
                        fwd = it.forward_shipping_deducted or 65.0
                        rev = it.reverse_shipping_deducted or 0.0
                        adj = it.marketplace_adjustments or 0.0
                        expected_payout = round(it.gross_amount - fwd - rev - adj - tcs - tds, 2)
                        it.expected_net_amount = expected_payout
                    else:
                        is_unmatched = True
            else:
                # If no sub_order_id, calculate expected based on gross in settlement
                if it.gross_amount > 0:
                    net_taxable = round(it.gross_amount / 1.05, 2)
                    tcs = it.tcs_deducted if (it.tcs_deducted and it.tcs_deducted > 0) else round(net_taxable * 0.005, 2)
                    tds = it.tds_deducted if (it.tds_deducted and it.tds_deducted > 0) else round(net_taxable * 0.001, 2)
                    fwd = it.forward_shipping_deducted or 65.0
                    rev = it.reverse_shipping_deducted or 0.0
                    adj = it.marketplace_adjustments or 0.0
                    expected_payout = round(it.gross_amount - fwd - rev - adj - tcs - tds, 2)
                    it.expected_net_amount = expected_payout
                else:
                    is_unmatched = True

            # Recalculate variance
            variance = round(it.net_amount - expected_payout, 2)
            it.variance = variance

            old_status = it.reconciliation_status
            if is_unmatched:
                it.reconciliation_status = "UNMATCHED"
            elif variance == 0.0:
                it.reconciliation_status = "MATCHED"
            elif abs(variance) <= 1.0:
                it.reconciliation_status = "MATCHED_ROUNDING"
            elif variance < -1.0:
                it.reconciliation_status = "UNDERPAID"
                if old_status != "UNDERPAID":
                    newly_flagged_count += 1
            else:
                it.reconciliation_status = "OVERPAID"

            updated_count += 1

        self.db.commit()
        return {
            "audited_items_count": updated_count,
            "newly_flagged_underpaid": newly_flagged_count,
            "status": "COMPLETED",
        }
