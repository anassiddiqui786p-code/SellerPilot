from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

class AIResponse(BaseModel):
    raw_text: str
    json_data: Optional[Dict[str, Any]] = None
    tokens_input: int = 0
    tokens_output: int = 0
    estimated_cost_usd: float = 0.0
    execution_time_ms: int = 0
    provider: str
    model: str
    cached: bool = False
    error: Optional[str] = None

class BaseLLMAdapter(ABC):
    @abstractmethod
    async def generate_json(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_tokens: int = 1200,
        temperature: float = 0.2
    ) -> AIResponse:
        """Generate structured JSON response."""
        pass

    @abstractmethod
    async def analyze_image(
        self,
        image_bytes: bytes,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_tokens: int = 1200
    ) -> AIResponse:
        """Analyze an image and return structured JSON."""
        pass
