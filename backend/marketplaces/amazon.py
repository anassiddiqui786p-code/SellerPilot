"""
SellerPilot AI - Amazon India Marketplace Adapter
Handles Amazon listing optimization (5 bullet points, 200-char titles, 249-byte search terms),
Amazon India Fee calculation (Referral, Closing, Easy Ship, GST on fees, TCS, TDS),
and Flat-File TSV export format.
"""

from typing import Dict, Any, List
from backend.marketplaces.base import BaseMarketplaceAdapter, MarketplaceListingDraft, MarketplaceFeeBreakdown

class AmazonIndiaAdapter(BaseMarketplaceAdapter):
    @property
    def marketplace_name(self) -> str:
        return "Amazon"

    def generate_listing(self, product_data: Dict[str, Any]) -> MarketplaceListingDraft:
        brand = product_data.get("brand") or "Generic"
        title_base = product_data.get("title") or "Product"
        sub_cat = product_data.get("sub_category") or ""
        color = product_data.get("color") or ""
        multipack = int(product_data.get("multipack_count") or 1)
        pack_str = f"Pack of {multipack}" if multipack > 1 else ""
        price = float(product_data.get("selling_price") or product_data.get("purchase_cost", 100) * 1.5)
        mrp = float(product_data.get("target_mrp") or product_data.get("mrp") or price * 1.3)
        sku = product_data.get("sku") or f"AMZ-{product_data.get('id', 'ITEM')[:8]}"

        # Amazon Title Formula: [Brand] + [Product Name] + [Key Feature/Material] + [Pack/Color/Size] (Max 200 chars)
        raw_title = f"{brand} {title_base} {pack_str} {color}".strip()
        amazon_title = " ".join(raw_title.split())[:195]

        # 5 Structured Bullet Points
        bullets = [
            f"PREMIUM QUALITY & CRAFTSMANSHIP: Thoughtfully designed {sub_cat or title_base} built with durable, skin-friendly materials for long-lasting everyday comfort.",
            f"PERFECT ERGONOMIC FIT: Engineered to contour smoothly without binding or pinch points, ensuring seamless all-day ease.",
            f"BREATHABLE & LIGHTWEIGHT: Optimized for Indian climate conditions, delivering high moisture-wicking and thermal regulation.",
            f"VERSATILE DAILY UTILITY: Ideal for home, office, workout or travel use with zero restriction of movement.",
            f"EASY CARE & MAINTENANCE: Machine washable and colorfast. {pack_str + ' included.' if pack_str else 'Package contains 1 unit.'}"
        ]

        # Search Terms (Max 249 bytes, no commas, space separated)
        st_words = [brand, sub_cat, "premium", "durable", "daily wear", "comfort fit", "india", pack_str]
        search_terms = " ".join(filter(None, st_words))[:245]

        attributes = {
            "item_name": amazon_title,
            "brand_name": brand,
            "standard_price": price,
            "list_price": mrp,
            "country_of_origin": product_data.get("country_of_origin", "India"),
            "bullet_point1": bullets[0],
            "bullet_point2": bullets[1],
            "bullet_point3": bullets[2],
            "bullet_point4": bullets[3],
            "bullet_point5": bullets[4],
            "generic_keywords": search_terms,
            "condition_type": "New",
            "quantity": product_data.get("stock_quantity", 50)
        }

        errors = self.validate_listing({
            "title": amazon_title,
            "selling_price": price,
            "mrp": mrp,
            "brand": brand,
            "bullet_points": bullets
        })

        return MarketplaceListingDraft(
            marketplace=self.marketplace_name,
            title=amazon_title,
            description=product_data.get("description") or f"{brand} {amazon_title} - Designed for ultimate comfort and durability.",
            bullet_points=bullets,
            backend_search_terms=search_terms,
            category_mapping="Clothing & Accessories / Innerwear" if "Innerwear" in str(product_data.get("category")) else "General",
            attributes=attributes,
            selling_price=price,
            mrp=mrp,
            sku=sku,
            validation_status="VALID" if not errors else "INVALID",
            validation_errors=errors
        )

    def validate_listing(self, listing_data: Dict[str, Any]) -> List[str]:
        errors = []
        title = listing_data.get("title", "")
        if not title:
            errors.append("Amazon requires a non-empty product title.")
        elif len(title) > 200:
            errors.append("Amazon title exceeds 200 characters limit.")

        price = float(listing_data.get("selling_price", 0))
        mrp = float(listing_data.get("mrp", 0))
        if price > mrp:
            errors.append(f"Selling price (₹{price}) cannot exceed declared MRP (₹{mrp}).")
        if price <= 0:
            errors.append("Selling price must be greater than zero.")

        bullets = listing_data.get("bullet_points", [])
        if len(bullets) < 3:
            errors.append("Amazon listings require at least 3 bullet points (5 recommended).")

        return errors

    def calculate_fees(self, selling_price: float, mrp: float, purchase_cost: float, weight_grams: float = 200.0, category: str = "General") -> MarketplaceFeeBreakdown:
        # Amazon Referral Fee (approx 10.5% for general/fashion)
        referral_rate = 0.105
        referral_fee = round(selling_price * referral_rate, 2)

        # Amazon Closing Fee (Slab-based)
        if selling_price <= 250:
            closing_fee = 5.0
        elif selling_price <= 500:
            closing_fee = 10.0
        elif selling_price <= 1000:
            closing_fee = 25.0
        else:
            closing_fee = 50.0

        # Amazon Easy Ship Logistics (Standard national 500g slab)
        logistics_fee = 54.0

        # 18% GST on Amazon Services (Referral + Closing + Shipping)
        services_subtotal = referral_fee + closing_fee + logistics_fee
        gst_on_services = round(services_subtotal * 0.18, 2)
        total_channel_deductions = round(services_subtotal + gst_on_services, 2)

        # Statutory Withholdings
        # GST TCS 0.5% (Electronic Cash Ledger recoverable credit)
        gst_tcs = round(selling_price * 0.005, 2)
        # Income Tax TDS 0.1% under Section 393(1) IT Act 2025 (Recoverable Form 26AS credit)
        it_tds = round(selling_price * 0.001, 2)

        # Payout to Bank Account
        expected_settlement = round(selling_price - total_channel_deductions - gst_tcs - it_tds, 2)

        # Net Profit (taking into account tax credits and goods purchase cost)
        # Net Profit = Settlement + GST TCS credit + IT TDS credit - Purchase Cost - Output GST payable net of courier ITC
        expected_profit = round(expected_settlement + gst_tcs + it_tds - purchase_cost, 2)
        margin_pct = round((expected_profit / selling_price) * 100, 2) if selling_price > 0 else 0.0

        return MarketplaceFeeBreakdown(
            marketplace=self.marketplace_name,
            selling_price=selling_price,
            mrp=mrp,
            referral_or_commission_fee=referral_fee,
            closing_or_fixed_fee=closing_fee,
            collection_fee=0.0,
            logistics_fee=logistics_fee,
            gst_on_services_18pct=gst_on_services,
            total_channel_deductions=total_channel_deductions,
            gst_tcs_0_5pct=gst_tcs,
            it_tds_0_1pct=it_tds,
            expected_bank_settlement=expected_settlement,
            seller_purchase_cost=purchase_cost,
            expected_net_profit=expected_profit,
            net_profit_margin_pct=margin_pct
        )

    def generate_export_content(self, listings: List[Dict[str, Any]]) -> str:
        """Amazon Inventory Loader Tab-Delimited (TSV) format."""
        headers = ["sku", "price", "minimum-seller-allowed-price", "maximum-seller-allowed-price", "quantity", "leadtime-to-ship", "item-name", "item-description"]
        rows = ["\t".join(headers)]
        for item in listings:
            row = [
                str(item.get("sku", "")),
                f"{float(item.get('selling_price', 0)):.2f}",
                f"{float(item.get('selling_price', 0)) * 0.9:.2f}",
                f"{float(item.get('mrp', item.get('selling_price', 0))):.2f}",
                str(item.get("quantity", item.get("allocated_stock", 25))),
                "2",
                str(item.get("title", "")).replace("\t", " "),
                str(item.get("description", "")).replace("\t", " ").replace("\n", " ")
            ]
            rows.append("\t".join(row))
        return "\n".join(rows)
