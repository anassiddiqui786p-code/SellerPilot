"""
SellerPilot AI - Meesho Marketplace Adapter
Preserves full fidelity of Meesho 0% commission model, forward shipping,
reverse courier risk reconciliation, and CSV batch catalog format.
"""

import csv
import io
from typing import Dict, Any, List
from backend.marketplaces.base import BaseMarketplaceAdapter, MarketplaceListingDraft, MarketplaceFeeBreakdown

class MeeshoAdapter(BaseMarketplaceAdapter):
    @property
    def marketplace_name(self) -> str:
        return "Meesho"

    def generate_listing(self, product_data: Dict[str, Any]) -> MarketplaceListingDraft:
        brand = product_data.get("brand") or "Generic"
        sub_cat = product_data.get("sub_category") or "Item"
        color = product_data.get("color") or ""
        multipack = int(product_data.get("multipack_count") or 1)
        price = float(product_data.get("selling_price") or product_data.get("purchase_cost", 100) * 1.4)
        mrp = float(product_data.get("target_mrp") or product_data.get("mrp") or price * 1.3)
        sku = product_data.get("sku") or f"MSH-{product_data.get('id', 'ITEM')[:8]}"

        meesho_title = f"Classy Trendy {sub_cat} Pack of {multipack} - {color}".strip()[:100]

        attributes = {
            "fabric": product_data.get("fabric", "Cotton"),
            "pattern": product_data.get("pattern", "Solid"),
            "net_quantity": multipack,
            "hsn": product_data.get("hsn_code", "6108"),
            "country_of_origin": product_data.get("country_of_origin", "India")
        }

        errors = self.validate_listing({
            "title": meesho_title,
            "selling_price": price,
            "mrp": mrp
        })

        return MarketplaceListingDraft(
            marketplace=self.marketplace_name,
            title=meesho_title,
            description=product_data.get("description") or f"High quality {sub_cat} pack of {multipack}. Direct manufacturer pricing.",
            bullet_points=[f"Pack of {multipack}", f"Fabric: {attributes['fabric']}", "Daily comfortable wear"],
            backend_search_terms=f"meesho discount {sub_cat} combo pack",
            category_mapping="Women Innerwear",
            attributes=attributes,
            selling_price=price,
            mrp=mrp,
            sku=sku,
            validation_status="VALID" if not errors else "INVALID",
            validation_errors=errors
        )

    def validate_listing(self, listing_data: Dict[str, Any]) -> List[str]:
        errors = []
        price = float(listing_data.get("selling_price", 0))
        mrp = float(listing_data.get("mrp", 0))
        if price > mrp:
            errors.append(f"Selling price (₹{price}) cannot exceed declared MRP (₹{mrp}).")
        if price <= 0:
            errors.append("Selling price must be greater than zero.")
        return errors

    def calculate_fees(self, selling_price: float, mrp: float, purchase_cost: float, weight_grams: float = 200.0, category: str = "General") -> MarketplaceFeeBreakdown:
        # Meesho 0% Commission
        commission = 0.0
        closing_fee = 0.0
        collection_fee = 0.0

        # Meesho Forward Courier Shipping (Standard 500g slab)
        logistics_fee = 49.0

        gst_on_services = round(logistics_fee * 0.18, 2)
        total_channel_deductions = round(logistics_fee + gst_on_services, 2)

        # Statutory Withholdings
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
            closing_or_fixed_fee=closing_fee,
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
        """Meesho Catalog CSV Batch format."""
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["SKU ID", "Product Name", "Meesho Price", "Wrong/Defective Return Price", "MRP", "GST %", "HSN Code", "Weight (g)", "Inventory"])
        for item in listings:
            price = float(item.get("selling_price", 0))
            writer.writerow([
                item.get("sku", ""),
                item.get("title", ""),
                f"{price:.2f}",
                f"{max(0, price - 15):.2f}",
                f"{float(item.get('mrp', price)):.2f}",
                "5",
                item.get("hsn_code", "6108"),
                "200",
                item.get("allocated_stock", item.get("quantity", 50))
            ])
        return out.getvalue()
