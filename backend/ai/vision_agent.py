from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.ai.orchestrator import AIOrchestrator
from backend.models.product import Product

class VisionAnalysisOutput(BaseModel):
    visually_observed: Dict[str, Any] = Field(
        ...,
        description="Strictly visible details: strap type, hook closures, cup contour, visible pattern, colors."
    )
    seller_confirmed_required: Dict[str, Any] = Field(
        ...,
        description="Attributes that CANNOT be verified from photo alone (e.g. GSM, underwire material, cup lining)."
    )
    ai_inferred_suggestions: Dict[str, Any] = Field(
        ...,
        description="Recommended styling tags, target customer demographic, occasion."
    )

class ProductVisionAgent:
    def __init__(self, db: Session):
        self.db = db
        self.orchestrator = AIOrchestrator(db=db)

    async def analyze_product_image(
        self,
        product: Product,
        image_bytes: bytes
    ) -> Dict[str, Any]:
        system_instruction = (
            "You are an objective garment inspection vision specialist. Analyze the uploaded garment photograph "
            "and extract ONLY visually verifiable features.\n"
            "STRICT ACCURACY RULES:\n"
            "1. Separate observations into:\n"
            "   - 'visually_observed': visible colors, visible strap width, visible closure hooks, visible patterns, visible cup contour (padded appearance vs non-padded seam).\n"
            "   - 'seller_confirmed_required': attributes that CANNOT be verified from photos alone (e.g. exact fabric GSM, underwire material, inner cup lining, hygienic seal).\n"
            "   - 'ai_inferred_suggestions': recommended styling tags, target customer demographic.\n"
            "2. NEVER invent fabric composition (e.g. 100% Cotton vs Polyester Blend) or exact metric measurements from a photograph alone. Always mark material as UNVERIFIED until seller confirms.\n"
            "3. Emit strictly formatted JSON matching the 3 top-level keys."
        )

        prompt = (
            f"Analyze this women's innerwear garment. Sub-category indicated: {product.sub_category}. "
            f"Multipack count: {product.multipack_count}. Extract visible garment attributes objectively."
        )

        # Deterministic fallback data in case both Gemini and Ollama are offline
        rule_fallback = {
            "visually_observed": {
                "visible_colors": ["Neutral / Monochromatic"],
                "visible_pattern": product.pattern or "Solid",
                "strap_appearance": "Adjustable shoulder straps",
                "closure_appearance": product.closure_type or "Back hook closure",
                "cup_contour": f"Appearance consistent with {product.padding_type}"
            },
            "seller_confirmed_required": {
                "exact_fabric_gsm": "UNVERIFIED (Physical inspection required)",
                "underwire_material": "UNVERIFIED (Confirmation required)",
                "inner_lining_composition": "UNVERIFIED"
            },
            "ai_inferred_suggestions": {
                "recommended_tags": [f"Daily {product.sub_category}", "Comfort Wear", "Assorted Pack"],
                "target_demographic": "Daily College & Office Wear"
            }
        }

        ai_res = await self.orchestrator.execute_task(
            agent_name="product_vision_agent",
            prompt=prompt,
            system_instruction=system_instruction,
            image_bytes=image_bytes,
            fallback_data=rule_fallback
        )

        result_data = ai_res.json_data or rule_fallback

        # Save updates to product (without overwriting confirmed seller attributes)
        product.visually_observed = result_data.get("visually_observed", {})
        product.ai_inferred = result_data.get("ai_inferred_suggestions", {})
        self.db.commit()

        return result_data
