"""
SellerPilot AI - Multi-Marketplace Catalogue Generation & Inventory Allocation Service
Orchestrates unified listing creation for Amazon, Flipkart, and Meesho from a single master product.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.models.product import Product
from backend.models.marketplace import MarketplaceListing
from backend.marketplaces import get_marketplace_adapter, list_supported_marketplaces

class MultiCatalogueService:
    @staticmethod
    def generate_all_channel_listings(
        db: Session,
        product_id: str,
        custom_prices: Optional[Dict[str, float]] = None
    ) -> List[MarketplaceListing]:
        product = db.get(Product, product_id)
        if not product:
            raise ValueError(f"Product '{product_id}' not found.")

        custom_prices = custom_prices or {}
        listings = []
        now = datetime.now(timezone.utc)

        # Prepare base product dictionary
        product_data = {
            "id": product.id,
            "sku": product.sku,
            "title": product.title,
            "brand": product.brand or "SellerPilot",
            "category": product.category,
            "sub_category": product.sub_category,
            "color": "Standard",
            "fabric": product.fabric,
            "pattern": product.pattern,
            "multipack_count": product.multipack_count,
            "purchase_cost": product.purchase_cost,
            "target_mrp": product.target_mrp,
            "country_of_origin": product.country_of_origin or "India",
            "hsn_code": product.hsn_code,
            "description": product.description,
            "stock_quantity": sum(v.stock_quantity for v in product.variants) if product.variants else 50
        }

        # Available physical stock to allocate equally across channels
        total_physical_stock = product_data["stock_quantity"]
        channels = list_supported_marketplaces()
        stock_per_channel = max(0, total_physical_stock // len(channels))

        for channel in channels:
            adapter = get_marketplace_adapter(channel)
            override_price = custom_prices.get(channel)
            if override_price:
                product_data["selling_price"] = override_price

            draft = adapter.generate_listing(product_data)

            # Check if listing already exists for this channel
            existing = db.execute(
                select(MarketplaceListing).where(
                    MarketplaceListing.product_id == product_id,
                    MarketplaceListing.marketplace == channel
                )
            ).scalar_one_or_none()

            if existing:
                existing.title = draft.title
                existing.description = draft.description
                existing.bullet_points = draft.bullet_points
                existing.backend_search_terms = draft.backend_search_terms
                existing.attributes = draft.attributes
                existing.selling_price = draft.selling_price
                existing.mrp = draft.mrp
                existing.validation_status = draft.validation_status
                existing.validation_errors = draft.validation_errors
                existing.updated_at = now
                listings.append(existing)
            else:
                new_listing = MarketplaceListing(
                    product_id=product_id,
                    marketplace=channel,
                    listing_status="DRAFT",
                    marketplace_sku=f"{channel[:3].upper()}-{product.sku}",
                    title=draft.title,
                    description=draft.description,
                    bullet_points=draft.bullet_points,
                    backend_search_terms=draft.backend_search_terms,
                    category_mapping=draft.category_mapping,
                    attributes=draft.attributes,
                    selling_price=draft.selling_price,
                    mrp=draft.mrp,
                    allocated_stock=stock_per_channel,
                    reserved_stock=0,
                    validation_status=draft.validation_status,
                    validation_errors=draft.validation_errors,
                    created_at=now,
                    updated_at=now
                )
                db.add(new_listing)
                listings.append(new_listing)

        db.commit()
        for l in listings:
            db.refresh(l)
        return listings

    @staticmethod
    def export_channel_file(db: Session, marketplace: str) -> str:
        """Exports all active listings for a channel into its native format (Amazon TSV, Flipkart CSV, Meesho CSV)."""
        adapter = get_marketplace_adapter(marketplace)
        listings = db.execute(
            select(MarketplaceListing).where(MarketplaceListing.marketplace == marketplace)
        ).scalars().all()

        data_rows = []
        for l in listings:
            data_rows.append({
                "sku": l.marketplace_sku,
                "title": l.title,
                "description": l.description,
                "selling_price": l.selling_price,
                "mrp": l.mrp,
                "allocated_stock": l.allocated_stock,
                "hsn_code": l.attributes.get("hsn", "6108"),
                "country_of_origin": l.attributes.get("country_of_origin", "India"),
                "brand": l.attributes.get("brand", "SellerPilot")
            })

        return adapter.generate_export_content(data_rows)
