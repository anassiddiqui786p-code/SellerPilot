from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict
from datetime import datetime

class CatalogueGenerateRequest(BaseModel):
    product_id: str
    custom_instructions: Optional[str] = ""
    use_ai: bool = True
    save_draft: bool = True

class CatalogueDraftUpdate(BaseModel):
    selected_title: str
    description: str
    bullet_points: List[str]
    meesho_attributes: Dict[str, Any]
    legal_metrology: Dict[str, Any]
    is_approved: Optional[bool] = False

class CatalogueDraftResponse(BaseModel):
    id: str
    product_id: str
    title_options: List[str]
    selected_title: str
    description: str
    bullet_points: List[str]
    meesho_attributes: Dict[str, Any]
    legal_metrology: Dict[str, Any]
    quality_check_status: str
    quality_issues: List[str]
    is_approved: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
