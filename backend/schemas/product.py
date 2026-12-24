from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

class ProductVariantCreate(BaseModel):
    variant_sku: Optional[str] = None
    size: str # 32, 34, 36 or S, M, L, XL
    cup_size: Optional[str] = None # B, C, D (or None)
    color: str
    stock_quantity: int = 0
    low_stock_threshold: int = 5
    barcode: Optional[str] = None

class ProductVariantResponse(ProductVariantCreate):
    id: str
    variant_sku: str
    model_config = ConfigDict(from_attributes=True)

class ProductImageResponse(BaseModel):
    id: str
    file_path: str
    thumbnail_path: Optional[str] = None
    is_primary: bool
    display_order: int
    model_config = ConfigDict(from_attributes=True)

class ProductCreate(BaseModel):
    sku: Optional[str] = None
    title: str
    category: str = "Women Innerwear"
    sub_category: str # Everyday Bra, Padded Bra, Panty, T-Shirt, Water Bottle, etc.
    fabric: Optional[str] = "N/A"
    pattern: str = "Solid"
    padding_type: Optional[str] = "N/A" # Non-Padded, Lightly Padded, Padded, N/A
    wire_type: Optional[str] = "N/A"    # Non-Wired, Wired, N/A
    closure_type: str = "Back Hook"
    coverage: str = "Full Coverage"
    multipack_count: int = 1
    hsn_code: str = "6108"
    purchase_cost: float
    target_mrp: float
    status: str = "DRAFT" # DRAFT, ACTIVE, ARCHIVED
    supplier_id: Optional[str] = None

    # Universal Category & Multi-Marketplace v2.0 Fields
    brand: Optional[str] = "SellerPilot"
    description: Optional[str] = None
    manufacturer_info: Optional[str] = None
    country_of_origin: Optional[str] = "India"
    weight_grams: Optional[float] = 150.0
    dimensions_cm: Optional[Dict[str, Any]] = None
    gtin_ean: Optional[str] = None
    asin: Optional[str] = None
    fsn: Optional[str] = None
    target_marketplaces: Optional[List[str]] = ["Meesho", "Amazon", "Flipkart"]
    provenance_map: Optional[Dict[str, Any]] = {}
    
    # Milestone 1.4: Separation of observed vs confirmed vs inferred
    visually_observed: Dict[str, Any] = {}
    seller_confirmed: Dict[str, Any] = {}
    ai_inferred: Dict[str, Any] = {}
    
    variants: List[ProductVariantCreate] = []

class ProductUpdate(BaseModel):
    title: Optional[str] = None
    sub_category: Optional[str] = None
    fabric: Optional[str] = None
    pattern: Optional[str] = None
    padding_type: Optional[str] = None
    wire_type: Optional[str] = None
    closure_type: Optional[str] = None
    coverage: Optional[str] = None
    multipack_count: Optional[int] = None
    purchase_cost: Optional[float] = None
    target_mrp: Optional[float] = None
    status: Optional[str] = None
    brand: Optional[str] = None
    description: Optional[str] = None
    manufacturer_info: Optional[str] = None
    country_of_origin: Optional[str] = None
    weight_grams: Optional[float] = None
    dimensions_cm: Optional[Dict[str, Any]] = None
    gtin_ean: Optional[str] = None
    asin: Optional[str] = None
    fsn: Optional[str] = None
    target_marketplaces: Optional[List[str]] = None
    provenance_map: Optional[Dict[str, Any]] = None
    visually_observed: Optional[Dict[str, Any]] = None
    seller_confirmed: Optional[Dict[str, Any]] = None
    ai_inferred: Optional[Dict[str, Any]] = None

class ProductResponse(BaseModel):
    id: str
    sku: str
    title: str
    category: str
    sub_category: str
    fabric: str
    pattern: str
    padding_type: str
    wire_type: str
    closure_type: str
    coverage: str
    multipack_count: int
    hsn_code: str
    purchase_cost: float
    target_mrp: float
    status: str
    supplier_id: Optional[str] = None
    brand: Optional[str] = None
    description: Optional[str] = None
    manufacturer_info: Optional[str] = None
    country_of_origin: Optional[str] = "India"
    weight_grams: Optional[float] = 150.0
    dimensions_cm: Optional[Dict[str, Any]] = None
    gtin_ean: Optional[str] = None
    asin: Optional[str] = None
    fsn: Optional[str] = None
    target_marketplaces: Optional[List[str]] = None
    provenance_map: Optional[Dict[str, Any]] = None
    visually_observed: Dict[str, Any] = {}
    seller_confirmed: Dict[str, Any] = {}
    ai_inferred: Dict[str, Any] = {}
    variants: List[ProductVariantResponse] = []
    images: List[ProductImageResponse] = []
    model_config = ConfigDict(from_attributes=True)
