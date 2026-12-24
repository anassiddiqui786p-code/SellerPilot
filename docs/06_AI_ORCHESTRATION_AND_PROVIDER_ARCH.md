# 06. AI ORCHESTRATION AND PROVIDER ARCHITECTURE (REVISED AUDIT ROUND 1)
**Document:** `SP-DOC-06`  
**Phase:** Phase 0 (Research & Architecture)  
**Revision:** 2.0.0 (Post-Audit Correction)  
**Architecture:** Provider-Independent, Model-Agnostic, Configurable Token Budget  

---

## 1. OFFICIAL AI MODEL PRICING & LIFECYCLE AUDIT

### 1.1 Google Gemini Model Lineup & Current API Status
Google AI Studio provides token-based pay-as-you-go pricing alongside a free tier for developers:

| Model Identifier | Official Role & Architecture | Pricing per 1M Input Tokens | Pricing per 1M Output Tokens | Vision Support | Lifecycle Status |
|---|---|---|---|---|---|
| **`gemini-1.5-flash`** | Historical model (Retired Sept 2025). | Retired | Retired | Native Multimodal | Retired / Deprecated |
| **`gemini-2.5-flash`** | Standard production model; enhanced structured JSON. | ~$0.30 | ~$2.50 | Native Multimodal | Active (Standard Default) |
| **`gemini-3.8-flash`** | Current generation high-efficiency agentic model. | ~$1.50 (Standard) / $0.75 (Promo) | ~$7.50 (Standard) / $3.75 (Promo) | Native Multimodal | Active (Current Standard) |
| **`gemini-1.5-pro`** | Deep reasoning & massive context analysis. | $1.25 (prompts $\le 128k$) | $5.00 (prompts $\le 128k$) | Native Multimodal | Active |

### 1.2 Model Deprecation & Version Independence
* **Lifecycle Note:** Specific minor iterations (such as `gemini-2.0-flash`) have been phased out by Google in favor of newer 2.5 and 3.x iterations.
* **Architectural Safeguard:** SellerPilot AI **never permanently hardcodes a model string** in application code. The active model is specified via `.env` (`GEMINI_MODEL_ID=gemini-2.5-flash`) or dynamically selected via the Settings UI table (`ai_provider_configs`), allowing seamless upgrades without code modifications.

### 1.3 Free-Tier vs. Paid-Tier Operating Limits
* **Google AI Studio Free Tier:**
  * Rate Limits: 15 Requests Per Minute (RPM), 1 Million Tokens Per Minute (TPM), 1,500 Requests Per Day (RPD).
  * Data Logging: Prompts processed in the Free Tier may be logged for model training.
  * Recommendation: Excellent for initial catalogue drafting and development testing.
* **Google AI Studio Paid Tier (Pay-As-You-Go):**
  * Rate Limits: Up to 1,000+ RPM.
  * Privacy: Zero data logging; customer prompts are not used to train Google models.
  * Estimated Cost: For typical catalogue generation (800 input / 400 output tokens), 1,000 listings cost **~$0.18 to $0.25 (₹15–₹22 INR)**.

---

## 2. OLLAMA LOCAL HARDWARE COMPATIBILITY

For sellers operating completely offline or with zero cloud API spend:
* **Recommended Local Text Model:** `llama3.2:3b` (Quantized Q4_K_M).
  * *RAM Footprint:* ~2.2 GB VRAM/RAM. Runs smoothly on standard Intel Core i5/Ryzen 5 laptops with 8GB or 16GB RAM.
  * *Speed:* 15–30 tokens/sec on modern consumer CPU.
* **Recommended Local Vision Model:** `qwen2-vl:7b` (Quantized Q4_K_M).
  * *RAM Footprint:* ~5.2 GB VRAM/RAM. Recommended for systems with 16GB RAM or discrete GPU.
* **Hardware Pre-Flight Check:** The AI Orchestrator checks available system memory via `psutil` before dispatching requests to Ollama. If free RAM is under 3GB, it warns the user and falls back to Gemini Cloud or rule templates to prevent PC freeze.

---

## 3. PROVIDER ABSTRACTION INTERFACE

```python
from abc import ABC, abstractmethod
from typing import Type, TypeVar, Optional, Dict, Any
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

class AIExecutionResult(BaseModel):
    data: Optional[Dict[str, Any]]
    tokens_input: int
    tokens_output: int
    estimated_cost_usd: float
    execution_time_ms: int
    provider: str
    model: str
    cached: bool = False
    error: Optional[str] = None

class BaseLLMAdapter(ABC):
    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        response_schema: Type[T],
        system_instruction: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.2
    ) -> AIExecutionResult:
        """Execute a text prompt and enforce Pydantic structured output."""
        pass

    @abstractmethod
    async def analyze_multimodal(
        self,
        image_bytes: bytes,
        prompt: str,
        response_schema: Type[T],
        max_tokens: int = 1000
    ) -> AIExecutionResult:
        """Analyze garment imagery and return structured observations."""
        pass
```

---

## 4. REQUEST CACHING & BUDGET CONTROLS

1. **SHA-256 Prompt Hashing:**
   $$\text{Key} = \text{SHA256}(\text{provider} + \text{model} + \text{prompt\_text} + \text{image\_hash})$$
2. **Cache Hit Check:** If an identical prompt hash exists in `ai_usage_logs` within the past 7 days, deserialize and return the stored result with `cached=True` and $0$ incremental cost.
3. **Hard Token Limits:** Max output tokens capped at 1,000 for catalogue drafts, preventing runaway generation loops.
4. **Offline Rule Template Fallback:** If neither Gemini nor Ollama responds within 15 seconds, the orchestrator triggers deterministic rule-based catalogue generators with 0% downtime.
