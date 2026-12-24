from datetime import datetime
from typing import Dict, Any, Optional
from pydantic import BaseModel

class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str
    timestamp: datetime
    uptime_seconds: float
    database: Dict[str, Any]
    system_resources: Dict[str, Any]
    ai_status: Dict[str, Any]
