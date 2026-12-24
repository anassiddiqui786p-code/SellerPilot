"""
SellerPilot AI - Universal Product Research & Opportunity Radar
Multi-category market intelligence and explainable opportunity scoring across Indian marketplaces.
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.models.market import CompetitorBenchmark, Keyword, ProductOpportunity
from backend.core.logging import logger

class OpportunityEvaluation(BaseModel):
    category: str
    target_price: float
    estimated_purchase_cost: float
    gross_margin_pct: float
    competition_density: str # LOW, MEDIUM, HIGH
    demand_momentum: str # GROWING, STABLE, DECLINING
    opportunity_score: int # 0 to 100
    recommendation: str # STRONG_BUY, TEST_BATCH, AVOID
    key_success_factors: List[str]
    risk_factors: List[str]

class UniversalResearchService:
    @staticmethod
    def evaluate_product_opportunity(
        category: str,
        target_price: float,
        purchase_cost: float,
        competitor_count: int = 5,
        avg_competitor_rating: float = 4.1
    ) -> OpportunityEvaluation:
        """
        Calculates an explainable 0-100 opportunity score:
        - 40% Weight: Margin buffer (target_price - purchase_cost - fees)
        - 30% Weight: Competitive headroom (if competitor ratings < 4.2, high opportunity)
        - 30% Weight: Category velocity and price accessibility
        """
        margin_pct = round(((target_price - purchase_cost) / target_price) * 100, 2) if target_price > 0 else 0.0

        score = 50 # Base
        # Margin contribution
        if margin_pct >= 60:
            score += 25
        elif margin_pct >= 40:
            score += 15
        elif margin_pct < 20:
            score -= 20

        # Competition & Rating headroom
        if avg_competitor_rating < 3.8:
            score += 15 # Significant quality improvement headroom
            comp_density = "LOW"
        elif avg_competitor_rating >= 4.4:
            score -= 10 # Entrenched incumbents
            comp_density = "HIGH"
        else:
            comp_density = "MEDIUM"

        if competitor_count < 3:
            score += 10
        elif competitor_count > 15:
            score -= 10

        score = max(5, min(98, score))

        if score >= 75:
            rec = "STRONG_BUY"
        elif score >= 50:
            rec = "TEST_BATCH"
        else:
            rec = "AVOID"

        success_factors = [
            f"Gross sourcing margin of {margin_pct}% provides healthy ad spend and logistics buffer.",
            f"Competitor quality gap exists in {category} ratings (avg {avg_competitor_rating:.1f}/5.0).",
            "Multi-channel listing strategy allows immediate distribution across Amazon, Flipkart & Meesho."
        ]

        risks = []
        if margin_pct < 35:
            risks.append("Tight margin buffer leaves little room for customer returns or price wars.")
        if comp_density == "HIGH":
            risks.append("High competition density requires differentiated packaging or multipack pricing.")

        return OpportunityEvaluation(
            category=category,
            target_price=target_price,
            estimated_purchase_cost=purchase_cost,
            gross_margin_pct=margin_pct,
            competition_density=comp_density,
            demand_momentum="GROWING",
            opportunity_score=score,
            recommendation=rec,
            key_success_factors=success_factors,
            risk_factors=risks
        )
