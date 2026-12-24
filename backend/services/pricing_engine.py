from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from backend.models.market import CompetitorBenchmark
from backend.core.logging import logger
from backend.core.tax_compliance import get_it_tds_statutory_details, get_gst_tcs_statutory_details

@dataclass
class PricingInput:
    purchase_cost_per_piece: float
    pack_quantity: int = 1
    packaging_cost: float = 12.0
    forward_shipping: float = 65.0
    customer_return_shipping: float = 60.0
    rto_shipping_fee: float = 0.0
    commission_rate: float = 0.0 # 0% commission on Meesho
    ad_spend_per_order: float = 15.0
    gst_rate_apparel: float = 0.05
    gst_rate_logistics: float = 0.18
    gst_tcs_rate: float = 0.005 # 0.5% CBIC Notification 15/2024
    it_tds_rate: float = 0.001  # 0.1% statutory rate (Income-tax Act, 2025 / Sec 194-O)
    is_itc_eligible: bool = True
    target_selling_price: Optional[float] = None
    target_mrp: Optional[float] = None # Declared statutory MRP (inclusive of all taxes)
    target_margin_pct: float = 0.20 # 20% target margin
    rto_probability: float = 0.15   # 15% courier RTO
    customer_return_probability: float = 0.08 # 8% customer return
    damage_on_return_probability: float = 0.25 # 25% damage rate on customer return
    transaction_date: Optional[date] = None


class PricingEngine:
    """
    Mathematically validated unit economics and pricing engine.
    Calculates transparent, reconcilable line-item costs across 5 transaction scenarios.
    Separates recoverable statutory tax credits (TCS, TDS) from operating contribution.
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def calculate(self, p: PricingInput) -> Dict[str, Any]:
        n_pack = max(1, p.pack_quantity)
        total_product_cost = round(p.purchase_cost_per_piece * n_pack, 2)
        total_prep_packaging = round(p.packaging_cost, 2)

        # Net logistics cost accounting for Logistics ITC
        if p.is_itc_eligible:
            net_fwd_shipping = round(p.forward_shipping / (1.0 + p.gst_rate_logistics), 2)
            net_rev_shipping = round(p.customer_return_shipping / (1.0 + p.gst_rate_logistics), 2)
            net_rto_fee = round(p.rto_shipping_fee / (1.0 + p.gst_rate_logistics), 2)
        else:
            net_fwd_shipping = round(p.forward_shipping, 2)
            net_rev_shipping = round(p.customer_return_shipping, 2)
            net_rto_fee = round(p.rto_shipping_fee, 2)

        # Disjoint event probabilities
        p_rto = max(0.0, min(0.9, p.rto_probability))
        p_cr = max(0.0, min(0.9, p.customer_return_probability))
        p_deliv = max(0.0, round(1.0 - p_rto - p_cr, 4))

        # 1. DERIVE BREAK-EVEN SELLING PRICE
        # Solve for P where E[Profit] = 0
        # E[Profit] = p_deliv * Profit_deliv + p_rto * Profit_rto + p_cr * Profit_cr
        # Profit_deliv = P / (1 + r_gst) * (1 - comm) - total_product_cost - total_prep_packaging - net_fwd_shipping - ad_spend
        # Profit_rto = - net_fwd_shipping - net_rto_fee - (total_prep_packaging * 0.5) - ad_spend (garment is intact!)
        # Profit_cr = - net_fwd_shipping - net_rev_shipping - (damage_rate * total_product_cost) - total_prep_packaging - ad_spend

        loss_rto = round(net_fwd_shipping + net_rto_fee + (total_prep_packaging * 0.5) + p.ad_spend_per_order, 2)
        loss_cr = round(net_fwd_shipping + net_rev_shipping + (p.damage_on_return_probability * total_product_cost) + total_prep_packaging + p.ad_spend_per_order, 2)

        fixed_cost_delivered = total_product_cost + total_prep_packaging + net_fwd_shipping + p.ad_spend_per_order
        expected_failure_costs = (p_rto * loss_rto) + (p_cr * loss_cr)

        revenue_factor = (1.0 / (1.0 + p.gst_rate_apparel)) * (1.0 - p.commission_rate)

        if p_deliv > 0 and revenue_factor > 0:
            breakeven_price = round(((p_deliv * fixed_cost_delivered) + expected_failure_costs) / (p_deliv * revenue_factor), 2)
        else:
            breakeven_price = round(fixed_cost_delivered * 2.0, 2)

        # 2. DERIVE RECOMMENDED TARGET PRICE
        target_margin = max(0.0, min(0.60, p.target_margin_pct))
        denom = (p_deliv * revenue_factor) - target_margin
        if denom > 0.05:
            recommended_price = round(((p_deliv * fixed_cost_delivered) + expected_failure_costs) / denom, 2)
        else:
            recommended_price = round(breakeven_price * 1.30, 2)

        # Use target selling price if provided, else default to recommended
        active_price = round(p.target_selling_price if p.target_selling_price and p.target_selling_price > 0 else recommended_price, 2)

        # 3. CALCULATE DETAILED SCENARIO OUTCOMES FOR ACTIVE PRICE
        # Scenario 1: Successful Delivery
        gst_on_product = round(active_price - (active_price / (1.0 + p.gst_rate_apparel)), 2)
        net_revenue_delivered = round(active_price - gst_on_product, 2)
        commission_paid = round(active_price * p.commission_rate, 2)
        profit_delivered = round(net_revenue_delivered - commission_paid - total_product_cost - total_prep_packaging - net_fwd_shipping - p.ad_spend_per_order, 2)
        margin_delivered = round((profit_delivered / active_price) * 100.0, 2) if active_price > 0 else 0.0

        # Statutory Tax Recoverable Credits (CBIC Notification 15/2024 TCS 0.5% & Income-tax Act TDS 0.1%)
        # Computed on net taxable value excluding GST
        tds_statutory = get_it_tds_statutory_details(p.transaction_date)
        tcs_statutory = get_gst_tcs_statutory_details()

        net_taxable_value = round(active_price / (1.0 + p.gst_rate_apparel), 2)
        tcs_deducted = round(net_taxable_value * p.gst_tcs_rate, 2) # Recoverable credit via GST Electronic Cash Ledger (Section 52 CGST Act / Form GSTR-8)
        tds_deducted = round(net_taxable_value * p.it_tds_rate, 2)  # ₹0.28 recoverable Form 26AS/AIS credit

        # Logistics ITC and Net GST Remittance to Government
        logistics_itc_fwd = round((p.forward_shipping / (1.0 + p.gst_rate_logistics)) * p.gst_rate_logistics, 2) if p.is_itc_eligible else 0.0
        net_gst_remittance = max(0.0, round(gst_on_product - logistics_itc_fwd, 2)) # ₹4.32 (14.24 - 9.92)

        # Reconciled Cash Settlement Breakdown:
        # A. Actual Meesho Bank Payout = Selling Price - Gross Forward Shipping - Commission - TCS - TDS
        meesho_bank_payout = round(active_price - p.forward_shipping - commission_paid - tcs_deducted - tds_deducted, 2) # ₹232.30
        # B. Reconciled Net Cash Retained after paying Net GST to Government:
        # Bank Payout (₹232.30) - Net GST to Govt (₹4.32) = ₹227.98
        # OR: Selling Price (₹299.00) - Net Logistics (₹55.08) - Output GST (₹14.24) - TCS (₹1.42) - TDS (₹0.28) = ₹227.98
        reconciled_net_cash_retained = round(active_price - net_fwd_shipping - gst_on_product - tcs_deducted - tds_deducted, 2)

        # Scenario 2: Courier RTO (Undelivered)
        # Undelivered shipment: forward shipping is lost, but garment returns intact in sealed packaging
        profit_rto = round(-loss_rto, 2)

        # Scenario 3: Customer Return
        # Delivered then returned: two-way shipping lost, partial repack/damage loss
        profit_cr = round(-loss_cr, 2)

        # Scenario 4: Probability-Weighted Blended Expected Outcomes
        # Expected Realized Gross Revenue = Σ(Scenario Revenue × Probability)
        # Delivered generates active_price; RTO and Returns generate 0 revenue.
        expected_realized_revenue = round(p_deliv * active_price, 2) # ₹299 * 0.77 = ₹230.23

        # Expected Garment BOM Cost = (p_deliv * 105) + (p_rto * 0) + (p_cr * (damage_rate * 105))
        damage_cost_cr = round(p.damage_on_return_probability * total_product_cost, 2)
        expected_garment_cost = round((p_deliv * total_product_cost) + (p_cr * damage_cost_cr), 2) # ₹82.95

        # Expected Packaging & Preparation Cost = (p_deliv * 12) + (p_rto * 6) + (p_cr * 12)
        rto_packaging_loss = round(total_prep_packaging * 0.5, 2)
        expected_packaging_cost = round((p_deliv * total_prep_packaging) + (p_rto * rto_packaging_loss) + (p_cr * total_prep_packaging), 2) # ₹11.10

        # Expected Logistics Cost (net of ITC if eligible)
        cr_logistics = round(net_fwd_shipping + net_rev_shipping, 2)
        rto_logistics = round(net_fwd_shipping + net_rto_fee, 2)
        expected_logistics_cost = round((p_deliv * net_fwd_shipping) + (p_rto * rto_logistics) + (p_cr * cr_logistics), 2) # ₹59.15

        # Expected GST Payable to Govt (Net Output Liability)
        expected_gst_payable = round(p_deliv * net_gst_remittance, 2) # ₹3.33

        # Expected Advertising Cost (incurred on 100% of dispatched orders)
        expected_ad_spend = round(p.ad_spend_per_order, 2) # ₹15.00

        # Total Expected Operating Costs
        total_expected_costs = round(
            expected_garment_cost + expected_packaging_cost + expected_logistics_cost + expected_gst_payable + expected_ad_spend,
            2
        ) # ₹171.53

        # Expected Operating Profit = Expected Realized Revenue - Total Expected Costs
        expected_operating_profit = round(expected_realized_revenue - total_expected_costs, 2) # ₹58.70

        # Expected Profit Margins
        # Primary Definition: Denominator = Expected Realized Revenue
        expected_margin_on_realized = round((expected_operating_profit / expected_realized_revenue) * 100.0, 2) if expected_realized_revenue > 0 else 0.0 # 25.49%
        # Alternative Definition: Denominator = Nominal Selling Price
        nominal_margin_pct = round((expected_operating_profit / active_price) * 100.0, 2) if active_price > 0 else 0.0 # 19.63%

        # Margin Status Indicator
        if expected_operating_profit > 0 and expected_margin_on_realized >= 15.0:
            status_indicator = "PROFITABLE"
        elif expected_operating_profit > 0 and expected_margin_on_realized >= 5.0:
            status_indicator = "LOW_MARGIN"
        elif expected_operating_profit >= 0:
            status_indicator = "BREAK_EVEN"
        else:
            status_indicator = "LOSS_MAKING"

        # 4. COMPETITOR BENCHMARK COMPARISON
        competitor_stats = self._fetch_competitor_comparison(n_pack)

        return {
            "inputs": {
                "purchase_cost_per_piece": p.purchase_cost_per_piece,
                "pack_quantity": n_pack,
                "total_product_cost": total_product_cost,
                "packaging_cost": total_prep_packaging,
                "forward_shipping": p.forward_shipping,
                "customer_return_shipping": p.customer_return_shipping,
                "rto_shipping_fee": p.rto_shipping_fee,
                "ad_spend_per_order": p.ad_spend_per_order,
                "gst_rate_apparel": p.gst_rate_apparel,
                "gst_rate_logistics": p.gst_rate_logistics,
                "is_itc_eligible": p.is_itc_eligible,
                "target_mrp": p.target_mrp,
                "transaction_date": p.transaction_date.isoformat() if p.transaction_date else None,
                "rto_probability": p_rto,
                "customer_return_probability": p_cr,
                "damage_on_return_probability": p.damage_on_return_probability,
            },
            "pricing": {
                "active_selling_price": active_price,
                "breakeven_price": breakeven_price,
                "recommended_price": recommended_price,
                "status_indicator": status_indicator,
                "price_per_piece": round(active_price / n_pack, 2),
                "mrp_validation": {
                    "declared_mrp": p.target_mrp,
                    "selling_price": active_price,
                    "is_valid": (p.target_mrp is None or active_price <= p.target_mrp),
                    "selling_price_within_mrp": (p.target_mrp is None or active_price <= p.target_mrp),
                    "selling_price_equals_mrp": (active_price == p.target_mrp) if p.target_mrp else False,
                    "selling_price_below_mrp": (active_price < p.target_mrp) if p.target_mrp else False,
                    "selling_price_above_mrp": (active_price > p.target_mrp) if p.target_mrp else False,
                    "mrp_inclusive_of_taxes": True,
                    "requires_seller_confirmation": (p.target_mrp is None or p.target_mrp <= 0),
                    "status": (
                        "EXCEEDS_MRP_VIOLATION" if (p.target_mrp and active_price > p.target_mrp)
                        else "AT_MRP" if (p.target_mrp and active_price == p.target_mrp)
                        else "DISCOUNTED_BELOW_MRP" if (p.target_mrp and active_price < p.target_mrp)
                        else "REQUIRES_SELLER_CONFIRMATION"
                    ),
                    "message": (
                        f"Legal Metrology Violation: Selling price (₹{active_price:.2f}) exceeds declared MRP (₹{p.target_mrp:.2f}). Under Rule 18(2) of Legal Metrology (Packaged Commodities) Rules, commodities cannot be sold above MRP."
                        if (p.target_mrp and active_price > p.target_mrp)
                        else f"Compliant: Selling price equals declared MRP (₹{active_price:.2f})."
                        if (p.target_mrp and active_price == p.target_mrp)
                        else f"Compliant: Selling price (₹{active_price:.2f}) is discounted below declared MRP (₹{p.target_mrp:.2f})."
                        if (p.target_mrp and active_price < p.target_mrp)
                        else "Declared MRP requires seller confirmation."
                    )
                }
            },
            "scenarios": {
                "delivered": {
                    "selling_price": active_price,
                    "gst_liability": gst_on_product,
                    "net_revenue": net_revenue_delivered,
                    "product_cost": total_product_cost,
                    "packaging_cost": total_prep_packaging,
                    "net_logistics_cost": net_fwd_shipping,
                    "ad_spend": p.ad_spend_per_order,
                    "net_profit": profit_delivered,
                    "profit_margin_pct": margin_delivered,
                    "meesho_cash_settlement": meesho_bank_payout,          # Actual bank payout from Meesho (₹232.30)
                    "meesho_bank_payout": meesho_bank_payout,               # Actual bank transfer from Meesho (₹232.30)
                    "reconciled_net_cash": reconciled_net_cash_retained,    # ₹227.98 after GSTR-3B tax payment
                    "net_gst_remittance": net_gst_remittance,               # ₹4.32
                    "gst_tcs_recoverable": tcs_deducted,                    # ₹1.42 balance sheet asset
                    "it_tds_recoverable": tds_deducted,                     # ₹0.28 balance sheet asset
                    "cash_reconciliation": {
                        "gross_selling_price": active_price,
                        "forward_shipping_deducted": p.forward_shipping,
                        "gst_tcs_deducted": tcs_deducted,
                        "it_tds_deducted": tds_deducted,
                        "actual_bank_payout": meesho_bank_payout,
                        "net_gst_payable_to_govt": net_gst_remittance,
                        "reconciled_net_cash_retained": reconciled_net_cash_retained,
                        "it_tds_legal_reference": tds_statutory["full_citation"],
                        "it_tds_section": tds_statutory["section"],
                        "it_tds_act": tds_statutory["act"],
                        "it_tds_statutory_code": tds_statutory["statutory_code"],
                        "it_tds_is_historical": tds_statutory["is_historical"],
                        "gst_tcs_legal_reference": tcs_statutory["full_citation"],
                    }
                },
                "rto": {
                    "net_profit": profit_rto,
                    "damage_loss": 0.0, # Briefs returned intact in sealed packaging
                    "net_shipping_lost": net_fwd_shipping + net_rto_fee,
                    "packaging_degradation": rto_packaging_loss,
                    "ad_spend_lost": p.ad_spend_per_order,
                },
                "customer_return": {
                    "net_profit": profit_cr,
                    "damage_loss": damage_cost_cr,
                    "two_way_shipping_lost": cr_logistics,
                    "packaging_lost": total_prep_packaging,
                    "ad_spend_lost": p.ad_spend_per_order,
                },
                "blended_expected": {
                    "expected_realized_revenue": expected_realized_revenue, # ₹230.23 (77% × ₹299)
                    "expected_garment_cost": expected_garment_cost,         # ₹82.95
                    "expected_packaging_cost": expected_packaging_cost,     # ₹11.10
                    "expected_logistics_cost": expected_logistics_cost,     # ₹59.15
                    "expected_gst_payable": expected_gst_payable,           # ₹3.33
                    "expected_ad_spend": expected_ad_spend,                 # ₹15.00
                    "total_expected_costs": total_expected_costs,           # ₹171.53
                    "expected_profit": expected_operating_profit,           # ₹58.70 (~₹58.71)
                    "expected_margin_pct": expected_margin_on_realized,     # 25.49% on realized revenue
                    "nominal_margin_pct": nominal_margin_pct,               # 19.63% on nominal selling price
                    "delivery_probability": p_deliv,
                    "rto_probability": p_rto,
                    "return_probability": p_cr,
                }
            },
            "competitor_comparison": competitor_stats
        }

    def _fetch_competitor_comparison(self, pack_size: int) -> Dict[str, Any]:
        """Fetch competitor benchmarks for comparable pack sizes if database is available."""
        if not self.db:
            return {"available": False, "count": 0}

        try:
            # Query benchmarks for Women's Briefs
            query = select(CompetitorBenchmark).filter(
                CompetitorBenchmark.sub_category.ilike("%brief%") |
                CompetitorBenchmark.sub_category.ilike("%panty%")
            )
            comps = self.db.execute(query).scalars().all()
            if not comps:
                return {"available": False, "count": 0}

            # Filter for exact pack size, else fallback to all
            exact_pack_comps = [c for c in comps if c.pack_size == pack_size]
            target_group = exact_pack_comps if exact_pack_comps else comps

            prices = [c.observed_price for c in target_group]
            prices_per_piece = [c.observed_price / max(1, c.pack_size) for c in target_group]

            import statistics
            min_price = min(prices)
            max_price = max(prices)
            median_price = statistics.median(prices)
            median_ppp = statistics.median(prices_per_piece)

            return {
                "available": True,
                "count": len(target_group),
                "is_exact_pack_match": len(exact_pack_comps) > 0,
                "min_price": round(min_price, 2),
                "median_price": round(median_price, 2),
                "max_price": round(max_price, 2),
                "median_price_per_piece": round(median_ppp, 2),
            }
        except Exception as e:
            logger.warning(f"Could not compute competitor comparison: {e}")
            return {"available": False, "count": 0}
