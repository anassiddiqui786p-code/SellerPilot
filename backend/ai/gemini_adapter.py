import time
import json
import re
from typing import Optional, Dict, Any
from google import genai
from google.genai import types

from backend.config import settings
from backend.core.logging import logger
from backend.ai.base import BaseLLMAdapter, AIResponse

class GeminiAdapter(BaseLLMAdapter):
    def __init__(self, api_key: Optional[str] = None, model_id: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model_id = model_id or settings.active_gemini_model
        self.client = None
        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini Client: {e}")

    def _extract_json(self, text: str) -> Dict[str, Any]:
        """Strip markdown code fences and parse JSON safely."""
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return json.loads(text)

    async def generate_json(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_tokens: int = 1200,
        temperature: float = 0.2
    ) -> AIResponse:
        if not self.client:
            raise ValueError("Gemini API key is not configured.")

        start_time = time.time()
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            response_mime_type="application/json",
            system_instruction=system_instruction
        )
        
        response = self.client.models.generate_content(
            model=self.model_id,
            contents=prompt,
            config=config
        )
        elapsed_ms = int((time.time() - start_time) * 1000)

        raw_text = response.text or ""
        json_data = self._extract_json(raw_text)

        # Token and cost calculations
        tokens_in = response.usage_metadata.prompt_token_count if response.usage_metadata else 800
        tokens_out = response.usage_metadata.candidates_token_count if response.usage_metadata else 400
        cost = (tokens_in * 0.075 / 1_000_000) + (tokens_out * 0.30 / 1_000_000)

        return AIResponse(
            raw_text=raw_text,
            json_data=json_data,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            estimated_cost_usd=round(cost, 6),
            execution_time_ms=elapsed_ms,
            provider="gemini",
            model=self.model_id
        )

    async def analyze_image(
        self,
        image_bytes: bytes,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_tokens: int = 1200
    ) -> AIResponse:
        if not self.client:
            raise ValueError("Gemini API key is not configured.")

        start_time = time.time()
        image_part = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
        
        config = types.GenerateContentConfig(
            temperature=0.1,
            max_output_tokens=max_tokens,
            response_mime_type="application/json",
            system_instruction=system_instruction
        )
        
        response = self.client.models.generate_content(
            model=self.model_id,
            contents=[prompt, image_part],
            config=config
        )
        elapsed_ms = int((time.time() - start_time) * 1000)

        raw_text = response.text or ""
        json_data = self._extract_json(raw_text)

        tokens_in = response.usage_metadata.prompt_token_count if response.usage_metadata else 1200
        tokens_out = response.usage_metadata.candidates_token_count if response.usage_metadata else 400
        cost = (tokens_in * 0.075 / 1_000_000) + (tokens_out * 0.30 / 1_000_000)

        return AIResponse(
            raw_text=raw_text,
            json_data=json_data,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            estimated_cost_usd=round(cost, 6),
            execution_time_ms=elapsed_ms,
            provider="gemini",
            model=self.model_id
        )
