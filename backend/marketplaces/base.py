"""
SellerPilot AI - Marketplace Adapter Base Interface
Defines the contract for multi-channel listing generation, validation, fee calculation, and file exports.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from pydantic import BaseModel

class MarketplaceFeeBreakdown(BaseModel):
    marketplace: str
    selling_price: float
    mrp: float
    referral_or_commission_fee: float
    closing_or_fixed_fee: float
    collection_fee: float
    logistics_fee: float
    gst_on_services_18pct: float
    total_channel_deductions: float
    gst_tcs_0_5pct: float
    it_tds_0_1pct: float
    expected_bank_settlement: float
    seller_purchase_cost: float
    expected_net_profit: float
    net_profit_margin_pct: float

class MarketplaceListingDraft(BaseModel):
    marketplace: str
    title: str
    description: str
    bullet_points: List[str]
    backend_search_terms: str
    category_mapping: str
    attributes: Dict[str, Any]
    selling_price: float
    mrp: float
    sku: str
    validation_status: str
    validation_errors: List[str]

class BaseMarketplaceAdapter(ABC):
    @property
    @abstractmethod
    def marketplace_name(self) -> str:
        """Name of the marketplace: Amazon, Flipkart, Meesho, etc."""
        pass

    @abstractmethod
    def generate_listing(self, product_data: Dict[str, Any]) -> MarketplaceListingDraft:
        """Transforms universal product data into marketplace-optimized title, bullets, specs, and search terms."""
        pass

    @abstractmethod
    def validate_listing(self, listing_data: Dict[str, Any]) -> List[str]:
        """Validates channel-specific constraints (character lengths, mandatory attributes, MRP boundary)."""
        pass

    @abstractmethod
    def calculate_fees(self, selling_price: float, mrp: float, purchase_cost: float, weight_grams: float = 200.0, category: str = "General") -> MarketplaceFeeBreakdown:
        """Calculates exact channel commission, logistics, GST on fees, TCS, TDS, and expected settlement."""
        pass

    @abstractmethod
    def generate_export_content(self, listings: List[Dict[str, Any]]) -> str:
        """Generates flat-file CSV/tab-delimited payload for seller portal bulk upload."""
        pass
