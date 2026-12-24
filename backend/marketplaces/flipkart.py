"""
SellerPilot AI - Flipkart Marketplace Adapter
Handles Flipkart catalog specifications, tiered commission & collection fee economics,
and standard Flipkart Catalog Bulk CSV exports.
"""

import csv
import io
from typing import Dict, Any, List
from backend.marketplaces.base import BaseMarketplaceAdapter, MarketplaceListingDraft, MarketplaceFeeBreakdown

class FlipkartAdapter(BaseMarketplaceAdapter):
    @property
    def marketplace_name(self) -> str:
        return "Flipkart"

    def generate_listing(self, product_data: Dict[str, Any]) -> MarketplaceListingDraft:
        brand = product_data.get("brand") or "Generic"
        sub_cat = product_data.get("sub_category") or "Item"
        color = product_data.get("color") or ""
        multipack = int(product_data.get("multipack_count") or 1)
        pack_str = f"(Pack of {multipack})" if multipack > 1 else ""
        price = float(product_data.get("selling_price") or product_data.get("purchase_cost", 100) * 1.5)
        mrp = float(product_data.get("target_mrp") or product_data.get("mrp") or price * 1.3)
        sku = product_data.get("sku") or f"FK-{product_data.get('id', 'ITEM')[:8]}"

        # Flipkart Title: Brand + SubCategory + Pattern/Color + Pack
        pattern = product_data.get("pattern", "Solid")
        flipkart_title = f"{brand} {pattern} {sub_cat} {color} {pack_str}".strip()
        flipkart_title = " ".join(flipkart_title.split())[:120]

        bullets = [
            f"Genuine {brand} quality with durable stitching and fabric.",
            f"Comfortable design tailored for everyday Indian lifestyle.",
            f"Package Contents: {multipack} piece(s).",
            "Skin friendly and breathable."
        ]

        attributes = {
            "brand": brand,
            "style_code": sku,
            "type": sub_cat,
            "color": color or "Multi",
            "pack_of": multipack,
            "fabric": product_data.get("fabric", "Cotton Blend"),
            "pattern": pattern,
            "country_of_origin": product_data.get("country_of_origin", "India"),
            "mrp": mrp,
            "selling_price": price
        }

        errors = self.validate_listing({
            "title": flipkart_title,
            "selling_price": price,
            "mrp": mrp,
            "brand": brand
        })

        return MarketplaceListingDraft(
            marketplace=self.marketplace_name,
            title=flipkart_title,
            description=product_data.get("description") or f"{brand} presents {flipkart_title}, designed for comfort and quality.",
            bullet_points=bullets,
            backend_search_terms=f"{brand} {sub_cat} online shopping discount",
            category_mapping="Clothing and Accessories / Innerwear",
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
            errors.append("Flipkart requires a product title.")
        if len(title) > 150:
            errors.append("Flipkart title exceeds 150 characters limit.")

        price = float(listing_data.get("selling_price", 0))
        mrp = float(listing_data.get("mrp", 0))
        if price > mrp:
            errors.append(f"Selling price (₹{price}) cannot exceed declared MRP (₹{mrp}).")
        if price <= 0:
            errors.append("Selling price must be greater than zero.")

        return errors

    def calculate_fees(self, selling_price: float, mrp: float, purchase_cost: float, weight_grams: float = 200.0, category: str = "General") -> MarketplaceFeeBreakdown:
        # Flipkart Commission (approx 8.5%)
        commission = round(selling_price * 0.085, 2)

        # Flipkart Fixed Fee (Tiered by price)
        if selling_price <= 300:
            fixed_fee = 13.0
        elif selling_price <= 500:
            fixed_fee = 17.0
        elif selling_price <= 1000:
            fixed_fee = 24.0
        else:
            fixed_fee = 35.0

        # Collection fee (2% for PG / COD handling)
        collection_fee = round(selling_price * 0.02, 2)

        # Flipkart Standard Shipping Fee
        logistics_fee = 51.0

        services_subtotal = commission + fixed_fee + collection_fee + logistics_fee
        gst_on_services = round(services_subtotal * 0.18, 2)
        total_channel_deductions = round(services_subtotal + gst_on_services, 2)

        gst_tcs = round(selling_price * 0.005, 2)
        it_tds = round(selling_price * 0.001, 2)

        expected_settlement = round(selling_price - total_channel_deductions - gst_tcs - it_tds, 2)
        expected_profit = round(expected_settlement + gst_tcs + it_tds - purchase_cost, 2)
        margin_pct = round((expected_profit / selling_price) * 100, 2) if selling_price > 0 else 0.0

        return MarketplaceFeeBreakdown(
            marketplace=self.marketplace_name,
            selling_price=selling_price,
            mrp=mrp,
            referral_or_commission_fee=commission,
            closing_or_fixed_fee=fixed_fee,
            collection_fee=collection_fee,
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
        """Flipkart Catalog CSV format."""
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["Seller SKU ID", "Brand", "Product Title", "Listing Status", "MRP", "Your Selling Price", "Stock", "HSN Code", "Country of Origin"])
        for item in listings:
            writer.writerow([
                item.get("sku", ""),
                item.get("brand", "Generic"),
                item.get("title", ""),
                "Active",
                f"{float(item.get('mrp', item.get('selling_price', 0))):.2f}",
                f"{float(item.get('selling_price', 0)):.2f}",
                item.get("allocated_stock", item.get("quantity", 30)),
                item.get("hsn_code", "6108"),
                item.get("country_of_origin", "India")
            ])
        return out.getvalue()
