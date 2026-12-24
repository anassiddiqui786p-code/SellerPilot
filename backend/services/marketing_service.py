"""
SellerPilot AI - Marketing Studio & Growth Intelligence Service
Generates targeted marketing copy, social scripts, ad hooks, and WhatsApp templates
in English, Hindi, and Hinglish across channels (Instagram, WhatsApp, Amazon Ads, Flipkart PLA).
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.models.product import Product
from backend.models.marketing import MarketingCampaign, MarketingAsset
from backend.ai.byok_manager import BYOKManager
from backend.core.logging import logger

ASSET_TEMPLATES = {
    "INSTAGRAM_REEL": {
        "EN": {
            "title": "Viral 3-Second Problem-Solution Reel Hook",
            "content": "🎥 [SCENE 1 - 0 to 3s]: Close-up showing uncomfortable daily wear vs instant comfort of {title}.\n"
                       "🗣️ [VOICEOVER]: Tired of uncomfortable, ill-fitting daily essentials? Here's the fix.\n"
                       "✨ [SCENE 2 - 3 to 10s]: Highlight soft, breathable fabric and sturdy stitching. Show {pack_str}.\n"
                       "🛍️ [SCENE 3 - 10 to 15s]: Call to Action! Tap link in bio to grab your pack starting at just ₹{price}.\n\n"
                       "📝 CAPTION: Upgrade your everyday comfort today! Premium quality without the luxury price tag. Link in bio! 🚀\n"
                       "#DailyComfort #{category_tag} #SmartShopping #MadeInIndia #AffordableLuxury"
        },
        "HINGLISH": {
            "title": "High-Converting Hinglish Reel Script",
            "content": "🎥 [SCENE 1]: 'Agar aap bhi roz ke uncomfortable kapdo se pareshan hain... to stop scrolling right now!'\n"
                       "✨ [SCENE 2]: 'Yeh hai {brand} ka {title}. Pure breathable material aur solid durability.'\n"
                       "💰 [SCENE 3]: 'Sirf ₹{price} mein {pack_str}! Offer limited time ke liye hai.'\n"
                       "👉 [CALL TO ACTION]: Bio mein diye link par click karein ya comment karein 'LINK'!\n\n"
                       "📝 CAPTION: Comfort se no compromise! Order yours now. Link in bio! 🛍️\n"
                       "#HinglishDeals #DailyEssentials #ShoppingHacks #BestPrice"
        },
        "HI": {
            "title": "शुद्ध हिंदी रील्स स्क्रिप्ट",
            "content": "🎥 [दृश्य 1]: 'क्या आप रोजमर्रा के असुविधाजनक कपड़ों से परेशान हैं?'\n"
                       "✨ [दृश्य 2]: 'पेश है {brand} का {title}। बेहतरीन कपड़ा और पूरे दिन का आराम।'\n"
                       "💰 [दृश्य 3]: 'सिर्फ ₹{price} में {pack_str} उपलब्ध।'\n\n"
                       "📝 विवरण: आज ही अपना ऑर्डर बुक करें और आराम का अनुभव करें। लिंक प्रोफाइल में उपलब्ध है!"
        }
    },
    "WHATSAPP_BROADCAST": {
        "EN": {
            "title": "Direct VIP Customer WhatsApp Broadcast",
            "content": "🌟 *EXCLUSIVE SELLER DIRECT DEAL* 🌟\n\n"
                       "Hi there! Check out our bestselling *{title}* 📦\n\n"
                       "✅ *Key Highlights:*\n"
                       "• Premium breathable comfort\n"
                       "• {pack_str}\n"
                       "• Verified quality checks\n\n"
                       "🔥 *Special Direct Price:* ₹{price} (MRP: ~₹{mrp}~)\n"
                       "🚚 Cash on Delivery & Free Shipping Available!\n\n"
                       "👉 *Reply YES to place your order now or get details!*"
        },
        "HINGLISH": {
            "title": "Friendly Hinglish WhatsApp Template",
            "content": "Namaste! 🙏\n\n"
                       "Aapke liye laye hain hamara sabse popular *{title}*! ✨\n\n"
                       "Roz ke comfort ke liye best option, ab direct factory price par.\n\n"
                       "🏷️ *Offer Price:* Sirf ₹{price} (MRP: ~₹{mrp}~)\n"
                       "📦 *Quantity:* {pack_str}\n"
                       "⚡ *Cash on Delivery available hai!*\n\n"
                       "Order karne ke liye bas is message ka reply *ORDER* likh kar karein. Dhanyawaad! 💐"
        },
        "HI": {
            "title": "व्हाट्सएप ब्रॉडकास्ट संदेश (हिंदी)",
            "content": "नमस्ते! 🙏\n\n"
                       "हमारे लोकप्रिय उत्पाद *{title}* पर विशेष छूट!\n"
                       "उच्चतम गुणवत्ता और पूरे दिन का सुकून।\n\n"
                       "🏷️ *विशेष मूल्य:* मात्र ₹{price} (एमआरपी: ~₹{mrp}~)\n"
                       "📦 *पैक:* {pack_str}\n\n"
                       "ऑर्डर करने के लिए अभी रिप्लाई करें।"
        }
    },
    "AD_COPY": {
        "EN": {
            "title": "Amazon / Meta Sponsored Ad Copy",
            "content": "Headline: Premium Comfort at Everyday Prices | {brand}\n"
                       "Primary Text: Experience superior durability and soft hand-feel with our bestselling {title}. Over 5,000+ satisfied customers. Rated 4.5/5 stars.\n"
                       "CTA: Shop Now\n"
                       "Target Interests: Online shopping, Value deals, Everyday essentials, Quality home goods."
        },
        "HINGLISH": {
            "title": "Meta Ad Copy (Hinglish)",
            "content": "Headline: Rozana Comfort Ka Naya Standard | ₹{price} Only\n"
                       "Primary Text: Quality aisi jo roz kaam aaye. {title} - soft, durable aur long-lasting. Direct factory price par order karein.\n"
                       "CTA: Order Now"
        },
        "HI": {
            "title": "विज्ञापन प्रतिलिपि (हिंदी)",
            "content": "शीर्षक: हर दिन के लिए बेहतरीन आराम | ₹{price}\n"
                       "विवरण: उत्कृष्ट फैब्रिक और मजबूत सिलाई के साथ {title}। आज ही ऑर्डर करें।"
        }
    }
}

class MarketingService:
    @staticmethod
    def create_campaign(
        db: Session,
        product_id: str,
        campaign_name: str,
        target_audience: Optional[str] = None,
        positioning_strategy: Optional[str] = None,
        channels: Optional[List[str]] = None,
        budget_inr: float = 0.0
    ) -> MarketingCampaign:
        product = db.get(Product, product_id)
        if not product:
            raise ValueError(f"Product '{product_id}' not found.")

        channels = channels or ["Instagram", "WhatsApp", "Amazon_PPC"]
        campaign = MarketingCampaign(
            product_id=product_id,
            campaign_name=campaign_name,
            target_audience=target_audience or "Cost-conscious Indian consumers seeking high comfort and everyday durability.",
            positioning_strategy=positioning_strategy or f"Direct manufacturer value proposition with zero middleman markup for {product.title}.",
            unique_selling_proposition=f"Premium grade {product.sub_category} built for long-lasting daily ease at factory-direct pricing.",
            key_marketing_angles=["Everyday Durability", "Value Multipack", "Comfort Guaranteed"],
            channels=channels,
            budget_inr=budget_inr,
            status="PLANNING",
            performance_metrics={"impressions": 0, "clicks": 0, "spend": 0.0, "conversions": 0}
        )
        db.add(campaign)
        db.commit()
        db.refresh(campaign)
        return campaign

    @staticmethod
    def generate_marketing_assets(
        db: Session,
        product_id: str,
        campaign_id: Optional[str] = None,
        asset_types: Optional[List[str]] = None,
        languages: Optional[List[str]] = None
    ) -> List[MarketingAsset]:
        product = db.get(Product, product_id)
        if not product:
            raise ValueError(f"Product '{product_id}' not found.")

        asset_types = asset_types or ["INSTAGRAM_REEL", "WHATSAPP_BROADCAST", "AD_COPY"]
        languages = languages or ["EN", "HINGLISH"]

        multipack = product.multipack_count or 1
        pack_str = f"Pack of {multipack}" if multipack > 1 else "1 Unit"
        cat_tag = str(product.sub_category or product.category).replace(" ", "")

        created_assets = []
        now = datetime.now(timezone.utc)

        for a_type in asset_types:
            templates_for_type = ASSET_TEMPLATES.get(a_type, {})
            for lang in languages:
                lang_code = lang.upper()
                template = templates_for_type.get(lang_code) or templates_for_type.get("EN")
                if not template:
                    continue

                content = template["content"].format(
                    title=product.title,
                    brand=product.brand or "SellerPilot",
                    price=int(product.purchase_cost * 1.5),
                    mrp=int(product.target_mrp),
                    pack_str=pack_str,
                    category_tag=cat_tag
                )

                asset = MarketingAsset(
                    campaign_id=campaign_id,
                    product_id=product_id,
                    asset_type=a_type,
                    title=f"{template['title']} ({lang_code})",
                    content=content,
                    language=lang_code,
                    creative_prompt=f"Clean studio shot of {product.title} on pure white seamless background with natural soft shadows, 4k e-commerce lighting.",
                    created_at=now
                )
                db.add(asset)
                created_assets.append(asset)

        db.commit()
        for a in created_assets:
            db.refresh(a)
        return created_assets
