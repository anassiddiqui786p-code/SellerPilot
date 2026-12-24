import hashlib
import json
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.config import settings
from backend.core.logging import logger
from backend.models.system import AIUsageLog
from backend.ai.base import BaseLLMAdapter, AIResponse
from backend.ai.gemini_adapter import GeminiAdapter
from backend.ai.ollama_adapter import OllamaAdapter

class AIOrchestrator:
    def __init__(self, db: Optional[Session] = None):
        self.db = db
        self.gemini = GeminiAdapter()
        self.ollama = OllamaAdapter()

    def _compute_hash(self, agent_name: str, prompt: str, image_bytes: Optional[bytes] = None) -> str:
        hasher = hashlib.sha256()
        hasher.update(agent_name.encode("utf-8"))
        hasher.update(prompt.encode("utf-8"))
        if image_bytes:
            hasher.update(hashlib.md5(image_bytes).digest())
        return hasher.hexdigest()

    def _check_cache(self, prompt_hash: str) -> Optional[AIResponse]:
        if not self.db:
            return None
        # Check logs for identical prompt hash
        entry = self.db.execute(
            select(AIUsageLog)
            .where(AIUsageLog.prompt_hash == prompt_hash)
            .where(AIUsageLog.status == "SUCCESS")
            .order_by(AIUsageLog.created_at.desc())
        ).scalars().first()

        if entry:
            logger.info(f"AI Cache Hit for prompt hash {prompt_hash[:12]}...")
            return AIResponse(
                raw_text="",
                json_data=None, # Caller will reuse stored record
                tokens_input=0,
                tokens_output=0,
                estimated_cost_usd=0.0,
                execution_time_ms=0,
                provider=entry.provider,
                model=entry.model_name,
                cached=True
            )
        return None

    def _log_usage(self, agent_name: str, prompt_hash: str, res: AIResponse):
        if not self.db:
            return
        log_entry = AIUsageLog(
            agent_name=agent_name,
            provider=res.provider,
            model_name=res.model,
            prompt_hash=prompt_hash,
            tokens_input=res.tokens_input,
            tokens_output=res.tokens_output,
            estimated_cost_usd=res.estimated_cost_usd,
            execution_time_ms=res.execution_time_ms,
            status="SUCCESS" if not res.error else "FAILED"
        )
        self.db.add(log_entry)
        self.db.commit()

    async def execute_task(
        self,
        agent_name: str,
        prompt: str,
        system_instruction: Optional[str] = None,
        image_bytes: Optional[bytes] = None,
        fallback_data: Optional[Dict[str, Any]] = None
    ) -> AIResponse:
        prompt_hash = self._compute_hash(agent_name, prompt, image_bytes)

        # Check Cache
        cached_res = self._check_cache(prompt_hash)
        if cached_res and fallback_data:
            cached_res.json_data = fallback_data
            return cached_res

        # Provider Execution Hierarchy: Primary -> Fallback -> Rule Template
        preferred_provider = settings.DEFAULT_AI_PROVIDER.lower()
        errors = []

        # Try Gemini if preferred or available
        if preferred_provider == "gemini" and settings.GEMINI_API_KEY:
            try:
                if image_bytes:
                    res = await self.gemini.analyze_image(image_bytes, prompt, system_instruction)
                else:
                    res = await self.gemini.generate_json(prompt, system_instruction)
                self._log_usage(agent_name, prompt_hash, res)
                return res
            except Exception as e:
                logger.warning(f"Gemini execution failed ({e}), attempting Ollama fallback...")
                errors.append(f"Gemini: {str(e)}")

        # Try Ollama (Local)
        try:
            if image_bytes:
                res = await self.ollama.analyze_image(image_bytes, prompt, system_instruction)
            else:
                res = await self.ollama.generate_json(prompt, system_instruction)
            self._log_usage(agent_name, prompt_hash, res)
            return res
        except Exception as e:
            logger.warning(f"Ollama execution failed ({e}), falling back to deterministic template.")
            errors.append(f"Ollama: {str(e)}")

        # Deterministic Offline Rule Fallback (Guarantees zero downtime)
        logger.info(f"Triggering deterministic rule fallback for {agent_name} (Warnings: {'; '.join(errors)})")
        fallback_res = AIResponse(
            raw_text=json.dumps(fallback_data or {}),
            json_data=fallback_data or {},
            tokens_input=0,
            tokens_output=0,
            estimated_cost_usd=0.0,
            execution_time_ms=5,
            provider="deterministic_fallback",
            model="offline_rules",
            error=None
        )
        self._log_usage(agent_name, prompt_hash, fallback_res)
        return fallback_res
