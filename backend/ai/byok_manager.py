"""
SellerPilot AI - BYOK (Bring Your Own Key) Multi-Provider AI Manager
Securely registers, encrypts at rest, tests live connection probes,
and manages preferred/fallback routing across:
- Google Gemini (Gemini 2.5 Flash / Pro)
- OpenAI (GPT-4o, GPT-4o-mini, o3-mini)
- Anthropic Claude (Claude 3.7 Sonnet, Claude 3.5 Haiku)
- DeepSeek (DeepSeek V3, DeepSeek R1)
- Groq (Llama 3.3 70B, Mixtral 8x7B)
- Ollama (Local Llama 3.2, Qwen2-VL)
- Mock / Deterministic Offline Fallback
"""

import time
import json
import httpx
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.config import settings
from backend.core.logging import logger
from backend.models.system import AIProviderCredential
from backend.core.credential_vault import encrypt_api_key, decrypt_api_key, mask_api_key

PROVIDER_MODELS = {
    "GEMINI": [
        {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash (Recommended)", "vision": True, "speed": "Ultra-Fast"},
        {"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro (Deep Reasoning)", "vision": True, "speed": "Balanced"},
    ],
    "OPENAI": [
        {"id": "gpt-4o", "name": "GPT-4o (Flagship Multimodal)", "vision": True, "speed": "Fast"},
        {"id": "gpt-4o-mini", "name": "GPT-4o Mini (Cost-Optimized)", "vision": True, "speed": "Ultra-Fast"},
        {"id": "o3-mini", "name": "o3-mini (Reasoning Engine)", "vision": False, "speed": "Deliberate"},
    ],
    "CLAUDE": [
        {"id": "claude-3-7-sonnet-20250219", "name": "Claude 3.7 Sonnet (Hybrid Reasoning)", "vision": True, "speed": "Fast"},
        {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku (High Throughput)", "vision": True, "speed": "Ultra-Fast"},
    ],
    "DEEPSEEK": [
        {"id": "deepseek-chat", "name": "DeepSeek-V3 (Versatile 671B MoE)", "vision": False, "speed": "Fast"},
        {"id": "deepseek-reasoner", "name": "DeepSeek-R1 (Open Reasoning)", "vision": False, "speed": "Deliberate"},
    ],
    "GROQ": [
        {"id": "llama-3.3-70b-versatile", "name": "Llama 3.3 70B via Groq LPU", "vision": False, "speed": "Lightning (500+ tok/s)"},
        {"id": "mixtral-8x7b-32768", "name": "Mixtral 8x7B (Long Context)", "vision": False, "speed": "Ultra-Fast"},
    ],
    "OLLAMA": [
        {"id": "llama3.2:3b", "name": "Llama 3.2 3B (Local Offline)", "vision": False, "speed": "Local"},
        {"id": "qwen2-vl:7b", "name": "Qwen2-VL 7B (Local Vision)", "vision": True, "speed": "Local"},
    ],
    "MOCK": [
        {"id": "mock-deterministic", "name": "Deterministic Rule-Based Engine (Zero-Cost)", "vision": True, "speed": "Instant"}
    ]
}


class BYOKManager:
    @staticmethod
    def list_providers(db: Session) -> List[Dict[str, Any]]:
        """Returns all supported providers with their masked credentials, status, and supported models."""
        creds = {c.provider_name.upper(): c for c in db.execute(select(AIProviderCredential)).scalars().all()}
        results = []

        for p_name, models in PROVIDER_MODELS.items():
            stored = creds.get(p_name)
            has_key = bool(stored and stored.encrypted_api_key)
            masked = "Not Configured"
            active_model = models[0]["id"]
            status = "NOT_CONFIGURED"
            is_pref = False
            is_fall = False
            last_tested = None
            last_err = None
            base_url = None

            if stored:
                if stored.encrypted_api_key:
                    plain = decrypt_api_key(stored.encrypted_api_key)
                    masked = mask_api_key(plain)
                elif p_name in ("OLLAMA", "MOCK"):
                    masked = "Local / Built-in"
                active_model = stored.active_model or active_model
                status = stored.connection_status
                is_pref = stored.is_preferred
                is_fall = stored.is_fallback
                last_tested = stored.last_tested_at.isoformat() if stored.last_tested_at else None
                last_err = stored.last_error
                base_url = stored.api_base_url

            results.append({
                "provider": p_name,
                "has_key": has_key or p_name in ("OLLAMA", "MOCK"),
                "masked_api_key": masked,
                "active_model": active_model,
                "available_models": models,
                "connection_status": status,
                "is_preferred": is_pref,
                "is_fallback": is_fall,
                "api_base_url": base_url,
                "last_tested_at": last_tested,
                "last_error": last_err
            })
        return results

    @staticmethod
    def save_credential(
        db: Session,
        provider_name: str,
        api_key: Optional[str] = None,
        active_model: Optional[str] = None,
        api_base_url: Optional[str] = None,
        is_preferred: Optional[bool] = None,
        is_fallback: Optional[bool] = None,
    ) -> AIProviderCredential:
        """Saves or updates encrypted provider credentials with machine-level encryption."""
        p_name = provider_name.upper()
        cred = db.execute(select(AIProviderCredential).where(AIProviderCredential.provider_name == p_name)).scalar_one_or_none()

        if not cred:
            cred = AIProviderCredential(
                provider_name=p_name,
                active_model=active_model or PROVIDER_MODELS.get(p_name, [{"id": "default"}])[0]["id"],
                connection_status="NOT_CONFIGURED"
            )
            db.add(cred)

        if api_key is not None:
            if api_key.strip():
                cred.encrypted_api_key = encrypt_api_key(api_key.strip())
                # If key changed, set status to pending verification probe
                cred.connection_status = "PENDING_VERIFICATION"
            else:
                cred.encrypted_api_key = None
                cred.connection_status = "NOT_CONFIGURED"

        if active_model:
            cred.active_model = active_model
        if api_base_url is not None:
            cred.api_base_url = api_base_url.strip() or None

        if is_preferred is not None:
            if is_preferred:
                # Clear existing preferred
                for c in db.execute(select(AIProviderCredential)).scalars().all():
                    c.is_preferred = False
            cred.is_preferred = is_preferred

        if is_fallback is not None:
            if is_fallback:
                for c in db.execute(select(AIProviderCredential)).scalars().all():
                    c.is_fallback = False
            cred.is_fallback = is_fallback

        cred.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(cred)
        return cred

    @staticmethod
    async def test_connection(
        db: Session,
        provider_name: str,
        api_key: Optional[str] = None,
        model_id: Optional[str] = None,
        base_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes an authentic, live probe against the specified AI provider.
        Adheres strictly to the 10-state honest reporting contract.
        """
        p_name = provider_name.upper()
        cred = db.execute(select(AIProviderCredential).where(AIProviderCredential.provider_name == p_name)).scalar_one_or_none()

        # Resolve plain key: explicit parameter first, then decrypted stored key, then env fallback
        key_to_test = None
        if api_key is not None and api_key.strip():
            key_to_test = api_key.strip()
        elif cred and cred.encrypted_api_key:
            key_to_test = decrypt_api_key(cred.encrypted_api_key)
        elif p_name == "GEMINI" and settings.GEMINI_API_KEY:
            key_to_test = settings.GEMINI_API_KEY

        model = model_id or (cred.active_model if cred else None) or PROVIDER_MODELS.get(p_name, [{"id": "default"}])[0]["id"]
        url = base_url or (cred.api_base_url if cred else None)

        now = datetime.now(timezone.utc)

        # 1. MOCK Provider
        if p_name == "MOCK":
            res = {
                "provider": p_name,
                "connection_status": "CONNECTED_AND_VERIFIED",
                "message": "Deterministic offline mock engine ready. Zero latency and zero cost.",
                "latency_ms": 1,
                "tested_at": now.isoformat()
            }
            if cred:
                cred.connection_status = "CONNECTED_AND_VERIFIED"
                cred.last_tested_at = now
                cred.last_error = None
                db.commit()
            return res

        # 2. OLLAMA Local Provider
        if p_name == "OLLAMA":
            endpoint = (url or settings.OLLAMA_BASE_URL).rstrip("/") + "/api/tags"
            start = time.time()
            try:
                async with httpx.AsyncClient(timeout=4.0) as client:
                    resp = await client.get(endpoint)
                    latency = int((time.time() - start) * 1000)
                    if resp.status_code == 200:
                        status = "CONNECTED_AND_VERIFIED"
                        msg = f"Ollama local instance detected. Response time: {latency}ms."
                        err = None
                    else:
                        status = "ENDPOINT_UNREACHABLE"
                        msg = f"Ollama responded with HTTP {resp.status_code}."
                        err = msg
            except httpx.ConnectError:
                status = "ENDPOINT_UNREACHABLE"
                msg = f"Cannot connect to Ollama at {endpoint}. Ensure 'ollama serve' is running."
                err = msg
            except Exception as e:
                status = "CONNECTION_TIMEOUT"
                msg = f"Ollama probe timeout/error: {str(e)}"
                err = msg

            if cred:
                cred.connection_status = status
                cred.last_tested_at = now
                cred.last_error = err
                db.commit()
            return {"provider": p_name, "connection_status": status, "message": msg, "latency_ms": latency if "latency" in locals() else 0, "tested_at": now.isoformat()}

        # 3. Cloud Providers requiring API Key
        if not key_to_test:
            status = "NOT_CONFIGURED"
            msg = f"{p_name} API Key is not configured. Live test not performed."
            if cred:
                cred.connection_status = status
                cred.last_tested_at = now
                cred.last_error = msg
                db.commit()
            return {"provider": p_name, "connection_status": status, "message": msg, "latency_ms": 0, "tested_at": now.isoformat()}

        # Live probe dispatcher
        status = "UNKNOWN_ERROR"
        msg = ""
        err = None
        latency = 0
        start = time.time()

        try:
            if p_name == "GEMINI":
                from backend.services.system_diagnostics import SystemDiagnosticsService
                diag = await SystemDiagnosticsService.test_gemini_connection(api_key=key_to_test)
                status = diag.status
                msg = diag.details
                err = diag.details if status != "CONNECTED" else None
                if status == "CONNECTED":
                    status = "CONNECTED_AND_VERIFIED"
                latency = diag.latency_ms

            elif p_name in ("OPENAI", "DEEPSEEK", "GROQ"):
                # OpenAI-compatible completions/models endpoint probe
                base_hosts = {
                    "OPENAI": "https://api.openai.com/v1",
                    "DEEPSEEK": "https://api.deepseek.com/v1",
                    "GROQ": "https://api.groq.com/openai/v1"
                }
                api_host = (url or base_hosts.get(p_name)).rstrip("/")
                probe_url = f"{api_host}/models"
                headers = {"Authorization": f"Bearer {key_to_test}"}

                async with httpx.AsyncClient(timeout=8.0) as client:
                    resp = await client.get(probe_url, headers=headers)
                    latency = int((time.time() - start) * 1000)
                    if resp.status_code == 200:
                        status = "CONNECTED_AND_VERIFIED"
                        msg = f"{p_name} authenticated successfully ({model}). Latency: {latency}ms."
                    elif resp.status_code in (401, 403):
                        status = "INVALID_API_KEY"
                        msg = f"Authentication rejected by {p_name} (HTTP {resp.status_code})."
                        err = msg
                    elif resp.status_code == 429:
                        status = "QUOTA_EXCEEDED"
                        msg = f"{p_name} quota exceeded or rate limited (HTTP 429)."
                        err = msg
                    else:
                        status = "ENDPOINT_UNREACHABLE"
                        msg = f"{p_name} returned unexpected HTTP {resp.status_code}."
                        err = msg

            elif p_name == "CLAUDE":
                headers = {
                    "x-api-key": key_to_test,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                }
                async with httpx.AsyncClient(timeout=8.0) as client:
                    # Send minimal token count probe
                    resp = await client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers=headers,
                        json={"model": model, "max_tokens": 1, "messages": [{"role": "user", "content": "ping"}]}
                    )
                    latency = int((time.time() - start) * 1000)
                    if resp.status_code in (200, 400):  # 400 with valid key still confirms key validity
                        data = resp.json() if resp.status_code == 400 else {}
                        if resp.status_code == 400 and "authentication_error" in str(data):
                            status = "INVALID_API_KEY"
                            msg = "Anthropic rejected API key."
                            err = msg
                        else:
                            status = "CONNECTED_AND_VERIFIED"
                            msg = f"Anthropic Claude connection verified ({model}). Latency: {latency}ms."
                    elif resp.status_code in (401, 403):
                        status = "INVALID_API_KEY"
                        msg = "Anthropic rejected API key (HTTP 401/403)."
                        err = msg
                    elif resp.status_code == 429:
                        status = "QUOTA_EXCEEDED"
                        msg = "Anthropic quota exceeded or rate limited."
                        err = msg
                    else:
                        status = "UNKNOWN_ERROR"
                        msg = f"Anthropic returned HTTP {resp.status_code}."
                        err = msg

        except httpx.ConnectTimeout:
            status = "CONNECTION_TIMEOUT"
            msg = f"Connection to {p_name} timed out after 8s."
            err = msg
        except httpx.ConnectError:
            status = "ENDPOINT_UNREACHABLE"
            msg = f"Cannot reach {p_name} servers. Check network connection."
            err = msg
        except Exception as e:
            status = "UNKNOWN_ERROR"
            msg = f"Connection error: {str(e)}"
            err = msg

        if cred:
            cred.connection_status = status
            cred.last_tested_at = now
            cred.last_error = err
            db.commit()

        return {
            "provider": p_name,
            "connection_status": status,
            "message": msg,
            "latency_ms": latency,
            "tested_at": now.isoformat()
        }

    @staticmethod
    def get_active_provider_and_key(db: Session) -> Dict[str, Any]:
        """
        Determines the operational AI provider according to priority:
        1. Preferred provider (if configured)
        2. Gemini default (if GEMINI_API_KEY configured)
        3. Fallback provider (if configured)
        4. Mock offline deterministic fallback
        """
        creds = db.execute(select(AIProviderCredential)).scalars().all()
        pref = next((c for c in creds if c.is_preferred and (c.encrypted_api_key or c.provider_name in ("OLLAMA", "MOCK"))), None)
        if pref:
            key = decrypt_api_key(pref.encrypted_api_key) if pref.encrypted_api_key else ""
            return {"provider": pref.provider_name, "model": pref.active_model, "api_key": key, "base_url": pref.api_base_url}

        if settings.GEMINI_API_KEY:
            return {"provider": "GEMINI", "model": settings.active_gemini_model, "api_key": settings.GEMINI_API_KEY, "base_url": None}

        fallback = next((c for c in creds if c.is_fallback and (c.encrypted_api_key or c.provider_name in ("OLLAMA", "MOCK"))), None)
        if fallback:
            key = decrypt_api_key(fallback.encrypted_api_key) if fallback.encrypted_api_key else ""
            return {"provider": fallback.provider_name, "model": fallback.active_model, "api_key": key, "base_url": fallback.api_base_url}

        # Offline safe default
        return {"provider": "MOCK", "model": "mock-deterministic", "api_key": "", "base_url": None}
