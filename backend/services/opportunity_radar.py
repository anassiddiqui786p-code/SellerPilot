from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from backend.models.market import CompetitorBenchmark, Keyword, ProductOpportunity
from backend.models.category import ProductCategory, CategoryResearchProfile
from backend.core.logging import logger

class ProductOpportunityRadar:
    """
    Explainable, category-aware opportunity scoring engine.
    Computes mathematical demand, competition, margin feasibility, and risk scores.
    Penalizes hypotheses with low evidence completeness.
    """

    def __init__(self, db: Session):
        self.db = db

    def evaluate_opportunity(
        self,
        category_code: str = "womens_panties",
        product_type: str = "Daily Wear Cotton Panty",
        target_niche: str = "Pack of 3 High Waist Cotton Panties",
        hypothesis_attributes: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Calculates an explainable opportunity score for a specific product niche hypothesis.
        """
        hypothesis_attrs = hypothesis_attributes or {}

        # 1. Fetch Category & Research Profile
        category_obj = self.db.execute(select(ProductCategory).filter_by(code=category_code)).scalar_one_or_none()
        category_name = "Women Innerwear"
        sub_category_name = "Women's Briefs & Panties"
        cat_id = None

        if category_obj:
            cat_id = category_obj.id
            if category_obj.level == 2:
                sub_category_name = category_obj.name
                if category_obj.parent:
                    category_name = category_obj.parent.name
            elif category_obj.level == 1:
                category_name = category_obj.name

        # Weights
        w_demand = 0.35
        w_comp = 0.20
        w_margin = 0.25
        w_risk = 0.20
        target_price_min = 149.0
        target_price_max = 499.0

        if category_obj:
            rp = self.db.execute(select(CategoryResearchProfile).filter_by(category_id=category_obj.id)).scalar_one_or_none()
            if not rp and category_obj.parent_id:
                rp = self.db.execute(select(CategoryResearchProfile).filter_by(category_id=category_obj.parent_id)).scalar_one_or_none()
            if rp:
                w_demand = rp.demand_weight
                w_comp = rp.competition_weight
                w_margin = rp.margin_weight
                w_risk = rp.return_risk_weight
                target_price_min = rp.target_price_min
                target_price_max = rp.target_price_max

        # 2. Evidence Gathering: Competitor Benchmarks
        competitors = self.db.execute(
            select(CompetitorBenchmark)
            .filter(CompetitorBenchmark.sub_category.ilike(f"%{sub_category_name}%"))
        ).scalars().all()

        comp_count = len(competitors)
        avg_comp_price = sum(c.observed_price for c in competitors) / comp_count if comp_count > 0 else 299.0
        avg_rating = sum(c.rating for c in competitors if c.rating) / len([c for c in competitors if c.rating]) if competitors else 4.0

        # 3. Evidence Gathering: Keyword Density
        keywords = self.db.execute(
            select(Keyword)
            .filter(Keyword.sub_category.ilike(f"%{sub_category_name}%"))
        ).scalars().all()
        kw_count = len(keywords)

        # 4. Calculate Sub-Scores
        # A. Demand Score (0-100)
        # Based on keyword count and multipack popularity
        demand_score = min(100.0, 40.0 + (kw_count * 2.5) + (10.0 if "pack" in target_niche.lower() else 0.0))

        # B. Competition Score (0-100)
        # Saturated if lots of competitors at exact same price
        if comp_count == 0:
            competition_score = 30.0 # Low competition observed, but evidence is scarce
        elif comp_count < 5:
            competition_score = 45.0 # Moderate competition
        elif comp_count < 15:
            competition_score = 65.0
        else:
            competition_score = 80.0

        # C. Margin Feasibility Score (0-100)
        # Better score if average competitor price sits cleanly within profitable target band
        if target_price_min <= avg_comp_price <= target_price_max:
            margin_score = 85.0
        elif avg_comp_price < target_price_min:
            margin_score = 40.0 # Severe price war, low margins
        else:
            margin_score = 70.0 # Premium pricing band

        # D. Return & Operational Risk Score (0-100)
        # Panties/briefs have lower customer return risk due to hygiene non-returnable policies on Meesho,
        # but RTO risk exists. Multi-packs spread shipping costs across multiple units.
        if "panty" in sub_category_name.lower() or "brief" in sub_category_name.lower():
            base_risk = 25.0
        elif "bra" in sub_category_name.lower():
            base_risk = 45.0 # Underwire/cup fit has higher customer dissatisfaction
        else:
            base_risk = 35.0

        if "pack" in target_niche.lower():
            base_risk -= 5.0 # Better logistics cost absorption
        return_risk_score = max(10.0, min(90.0, base_risk))

        # E. Data Completeness & Evidence Confidence (0-100)
        # Measures how much empirical market data SellerPilot actually holds
        completeness_pts = 0
        missing_research = []

        if comp_count >= 3:
            completeness_pts += 35
        else:
            missing_research.append(f"Only {comp_count} competitor listing(s) recorded for this subcategory. Need at least 3 for statistical confidence.")

        if kw_count >= 10:
            completeness_pts += 35
        else:
            missing_research.append(f"Only {kw_count} keywords mapped. Expand keyword intelligence for deeper demand validation.")

        if hypothesis_attrs.get("fabric_composition") or hypothesis_attrs.get("cotton_percentage"):
            completeness_pts += 15
        else:
            missing_research.append("Missing confirmed fabric composition (cotton % / spandex %).")

        if hypothesis_attrs.get("purchase_cost"):
            completeness_pts += 15
        else:
            missing_research.append("Missing verified supplier purchase cost quote.")

        data_completeness_pct = float(completeness_pts)

        # F. Composite Opportunity Score (Weighted & Evidence-Discounted)
        raw_composite = (
            (w_demand * demand_score) +
            (w_comp * (100.0 - competition_score)) +
            (w_margin * margin_score) +
            (w_risk * (100.0 - return_risk_score))
        )

        # Confidence penalty: if evidence completeness is low, discount the raw score so an unresearched product
        # does not falsely look like a great opportunity
        confidence_factor = 0.5 + (0.5 * (data_completeness_pct / 100.0))
        composite_opportunity_score = round(raw_composite * confidence_factor, 1)

        # 5. Differentiation Opportunities & Recommendations
        differentiation = [
            "Multipack Value Hook: Offer 3-pack or 6-pack combinations to optimize Meesho per-shipment logistics costs.",
            "Fabric Trust Hook: Explicitly state '100% Pure Combed Cotton with Cotton Crotch Gusset' in listing title to stand out from cheap polyester blends.",
            "Comfort Elastic Hook: Use ultra-soft fabric-covered waistband instead of exposed elastic that leaves marks on the skin.",
            "Size Chart Clarity: Provide clear waist measurement chart in both inches (28-34 in) and centimeters (71-86 cm) to reduce size-mismatch RTOs."
        ]

        pricing_position = {
            "economy_entry": round(avg_comp_price * 0.85, 0),
            "median_market": round(avg_comp_price, 0),
            "recommended_launch_mrp": round(avg_comp_price * 1.5, 0),
            "recommended_selling_price": round(avg_comp_price * 0.95, 0)
        }

        risks = [
            "RTO Risk: Undelivered orders due to cash-on-delivery in Tier-2/3 regions.",
            "Price Competition: High density of low-cost synthetic innerwear listings on Meesho.",
            "Packaging Degradation: Outer packaging must be discreet and moisture-resistant to prevent transit damage."
        ]

        rationale = (
            f"Opportunity score {composite_opportunity_score}/100 evaluated with {data_completeness_pct:.0f}% evidence completeness. "
            f"Demand indicator is solid ({demand_score:.0f}/100) supported by {kw_count} category keywords. "
            f"Average competitor price is ₹{avg_comp_price:.0f}. "
            f"Multipack positioning is strongly recommended to absorb Meesho forward shipping fees."
        )

        return {
            "category_id": cat_id,
            "category_name": category_name,
            "sub_category": sub_category_name,
            "product_type": product_type,
            "target_niche": target_niche,
            "demand_score": round(demand_score, 1),
            "competition_score": round(competition_score, 1),
            "margin_score": round(margin_score, 1),
            "return_risk_score": round(return_risk_score, 1),
            "composite_opportunity_score": composite_opportunity_score,
            "data_completeness_pct": data_completeness_pct,
            "rationale": rationale,
            "differentiation_opportunities": differentiation,
            "pricing_position": pricing_position,
            "missing_research": missing_research,
            "risks_and_limitations": risks
        }

    def save_opportunity(self, opp_data: Dict[str, Any]) -> ProductOpportunity:
        """Persists the evaluated opportunity to database."""
        opp = ProductOpportunity(
            category_id=opp_data.get("category_id"),
            category_name=opp_data["category_name"],
            sub_category=opp_data.get("sub_category"),
            product_type=opp_data.get("product_type"),
            target_niche=opp_data["target_niche"],
            demand_score=opp_data["demand_score"],
            competition_score=opp_data["competition_score"],
            margin_score=opp_data["margin_score"],
            return_risk_score=opp_data["return_risk_score"],
            composite_opportunity_score=opp_data["composite_opportunity_score"],
            rationale=opp_data["rationale"],
            data_completeness_pct=opp_data["data_completeness_pct"],
            differentiation_opportunities=opp_data.get("differentiation_opportunities", []),
            pricing_position=opp_data.get("pricing_position", {}),
            missing_research=opp_data.get("missing_research", []),
            risks_and_limitations=opp_data.get("risks_and_limitations", [])
        )
        self.db.add(opp)
        self.db.commit()
        self.db.refresh(opp)
        logger.info(f"Saved Product Opportunity: {opp.target_niche} (Score: {opp.composite_opportunity_score})")
        return opp
