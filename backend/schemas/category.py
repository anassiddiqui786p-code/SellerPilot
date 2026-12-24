from typing import List, Optional, Any, Dict
from pydantic import BaseModel, ConfigDict
from datetime import datetime

class AttributeDefinitionBase(BaseModel):
    attribute_key: str
    label: str
    data_type: str = "text" # select, multiselect, text, number, boolean
    options: Optional[List[str]] = None
    unit: Optional[str] = None
    is_required: bool = False
    epistemic_level: str = "SELLER_CONFIRMED"
    help_text: Optional[str] = None
    display_order: int = 0

class AttributeDefinitionCreate(AttributeDefinitionBase):
    category_id: str

class AttributeDefinitionResponse(AttributeDefinitionBase):
    id: str
    category_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CategoryBase(BaseModel):
    code: str
    name: str
    parent_id: Optional[str] = None
    level: int = 1
    description: Optional[str] = None
    is_active: bool = True
    display_order: int = 0

class CategoryCreate(CategoryBase):
    pass

class CategoryResponse(CategoryBase):
    id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CategoryTreeResponse(CategoryResponse):
    children: List["CategoryTreeResponse"] = []
    attributes: List[AttributeDefinitionResponse] = []
    model_config = ConfigDict(from_attributes=True)

class CategoryResearchProfileResponse(BaseModel):
    id: str
    category_id: str
    target_price_min: float
    target_price_max: float
    preferred_pack_sizes: List[int]
    demand_weight: float
    competition_weight: float
    margin_weight: float
    return_risk_weight: float
    differentiation_keys: List[str]
    model_config = ConfigDict(from_attributes=True)

class CategoryKeywordProfileResponse(BaseModel):
    id: str
    category_id: str
    language: str
    seed_terms: List[str]
    intent_modifiers: Dict[str, Any]
    model_config = ConfigDict(from_attributes=True)
