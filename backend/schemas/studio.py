from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict
from datetime import datetime

class EnhanceImageRequest(BaseModel):
    image_id: str
    brightness: float = 1.0
    contrast: float = 1.0
    sharpness: float = 1.0
    standardize_square: bool = True

class SizeChartRequest(BaseModel):
    product_id: str
    sizes_data: Optional[List[Dict[str, Any]]] = None
    provenance: Optional[str] = "TEMPLATE_EXAMPLE" # SELLER_CONFIRMED, TEMPLATE_EXAMPLE, AI_SUGGESTED
    is_seller_confirmed: bool = False

class MultipackGridRequest(BaseModel):
    image_ids: List[str]

class ImageVersionResponse(BaseModel):
    id: str
    image_id: str
    version_type: str
    file_path: str
    width: Optional[int] = None
    height: Optional[int] = None
    transformation_params: Optional[Dict[str, Any]] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
