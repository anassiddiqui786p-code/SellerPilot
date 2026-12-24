"""
SellerPilot AI - Universal Multi-Marketplace Comparative Pricing Engine
Computes and compares side-by-side unit economics across Amazon, Flipkart, and Meesho:
- Commissions, closing fees, collection fees
- Forward logistics & return exposure
- GST on marketplace services (18%)
- Recoverable statutory tax credits (GST TCS 0.5% in ECL, IT TDS 0.1% Sec 393(1))
- Net bank cash flow, net profit, and profit margin %
"""

from typing import Dict, Any, List
from pydantic import BaseModel
from backend.marketplaces import get_marketplace_adapter, list_supported_marketplaces
from backend.marketplaces.base import MarketplaceFeeBreakdown

class MarketplaceComparisonReport(BaseModel):
    product_id: str
    product_title: str
    purchase_cost: float
    mrp: float
    channels: Dict[str, MarketplaceFeeBreakdown]
    best_margin_channel: str
    highest_payout_channel: str
    strategic_recommendations: List[str]

class UniversalPricingService:
    @staticmethod
    def compare_marketplaces(
        selling_price: float,
        purchase_cost: float,
        mrp: float,
        product_id: str = "GENERIC",
        product_title: str = "Product",
        weight_grams: float = 200.0,
        category: str = "General",
        channel_prices: Dict[str, float] = None
    ) -> MarketplaceComparisonReport:
        channel_prices = channel_prices or {}
        channels: Dict[str, MarketplaceFeeBreakdown] = {}

        for m_name in list_supported_marketplaces():
            adapter = get_marketplace_adapter(m_name)
            p_price = float(channel_prices.get(m_name, selling_price))
            breakdown = adapter.calculate_fees(
                selling_price=p_price,
                mrp=mrp,
                purchase_cost=purchase_cost,
                weight_grams=weight_grams,
                category=category
            )
            channels[m_name] = breakdown

        best_margin = max(channels.keys(), key=lambda k: channels[k].net_profit_margin_pct)
        highest_payout = max(channels.keys(), key=lambda k: channels[k].expected_bank_settlement)

        recommendations = [
            f"Highest Net Profit Margin is on {best_margin} ({channels[best_margin].net_profit_margin_pct}%).",
            f"Highest Per-Unit Cash Payout is on {highest_payout} (₹{channels[highest_payout].expected_bank_settlement:.2f}).",
            "Meesho offers 0% commission, making it optimal for budget and high-volume value items.",
            "Amazon India charges referral and closing fees, but offers higher average basket sizes.",
            "Flipkart requires strict collection fee accounting (2% payment gateway deduction)."
        ]

        return MarketplaceComparisonReport(
            product_id=product_id,
            product_title=product_title,
            purchase_cost=purchase_cost,
            mrp=mrp,
            channels=channels,
            best_margin_channel=best_margin,
            highest_payout_channel=highest_payout,
            strategic_recommendations=recommendations
        )
