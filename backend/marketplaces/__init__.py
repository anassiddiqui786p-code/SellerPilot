"""
SellerPilot AI - Marketplaces Registry
"""

from typing import Dict, List
from backend.marketplaces.base import BaseMarketplaceAdapter
from backend.marketplaces.amazon import AmazonIndiaAdapter
from backend.marketplaces.flipkart import FlipkartAdapter
from backend.marketplaces.meesho import MeeshoAdapter

_REGISTRY: Dict[str, BaseMarketplaceAdapter] = {
    "AMAZON": AmazonIndiaAdapter(),
    "FLIPKART": FlipkartAdapter(),
    "MEESHO": MeeshoAdapter(),
}

def get_marketplace_adapter(marketplace_name: str) -> BaseMarketplaceAdapter:
    normalized = marketplace_name.strip().upper()
    if normalized not in _REGISTRY:
        raise ValueError(f"Unsupported marketplace '{marketplace_name}'. Supported: {list(_REGISTRY.keys())}")
    return _REGISTRY[normalized]

def list_supported_marketplaces() -> List[str]:
    return ["Amazon", "Flipkart", "Meesho"]
