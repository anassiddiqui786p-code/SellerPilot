import time
import json
import base64
import httpx
from typing import Optional, Dict, Any

from backend.config import settings
from backend.core.logging import logger
from backend.ai.base import BaseLLMAdapter, AIResponse

class OllamaAdapter(BaseLLMAdapter):
    def __init__(self, base_url: Optional[str] = None, model_id: Optional[str] = None):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model_id = model_id or settings.OLLAMA_TEXT_MODEL

    def _extract_json(self, text: str) -> Dict[str, Any]:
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
        start_time = time.time()
        payload = {
            "model": self.model_id,
            "prompt": prompt,
            "system": system_instruction or "",
            "format": "json",
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }

        async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
            res = await client.post(f"{self.base_url}/api/generate", json=payload)
            if res.status_code != 200:
                raise ConnectionError(f"Ollama server error HTTP {res.status_code}: {res.text}")
            data = res.json()

        elapsed_ms = int((time.time() - start_time) * 1000)
        raw_text = data.get("response", "")
        json_data = self._extract_json(raw_text)

        tokens_in = data.get("prompt_eval_count", 0)
        tokens_out = data.get("eval_count", 0)

        return AIResponse(
            raw_text=raw_text,
            json_data=json_data,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            estimated_cost_usd=0.0, # Local execution is free
            execution_time_ms=elapsed_ms,
            provider="ollama",
            model=self.model_id
        )

    async def analyze_image(
        self,
        image_bytes: bytes,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_tokens: int = 1200
    ) -> AIResponse:
        start_time = time.time()
        b64_img = base64.b64encode(image_bytes).decode("utf-8")
        payload = {
            "model": settings.OLLAMA_VISION_MODEL,
            "prompt": prompt,
            "system": system_instruction or "",
            "images": [b64_img],
            "format": "json",
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_predict": max_tokens
            }
        }

        async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
            res = await client.post(f"{self.base_url}/api/generate", json=payload)
            if res.status_code != 200:
                raise ConnectionError(f"Ollama vision server error HTTP {res.status_code}: {res.text}")
            data = res.json()

        elapsed_ms = int((time.time() - start_time) * 1000)
        raw_text = data.get("response", "")
        json_data = self._extract_json(raw_text)

        tokens_in = data.get("prompt_eval_count", 0)
        tokens_out = data.get("eval_count", 0)

        return AIResponse(
            raw_text=raw_text,
            json_data=json_data,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            estimated_cost_usd=0.0,
            execution_time_ms=elapsed_ms,
            provider="ollama",
            model=settings.OLLAMA_VISION_MODEL
        )
