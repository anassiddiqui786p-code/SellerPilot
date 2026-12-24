# 11. PHASE 1 IMPLEMENTATION BLUEPRINT (REVISED AUDIT ROUND 1)
**Document:** `SP-DOC-11`  
**Phase:** Phase 0 (Research & Architecture)  
**Revision:** 2.0.0 (Post-Audit Correction)  
**Execution Phase Target:** Phase 1 (Core Platform & Product Intelligence)  

---

## 1. PHASE 1 OBJECTIVE

Construct the fully functional core application foundation, 24-table database persistence layer, product & bundle management subsystem with women's innerwear attributes, configurable tax & pricing engines, provider-agnostic AI orchestrator, and the Product Vision Agent.

---

## 2. MILESTONE BREAKDOWN

```
+-----------------------------------------------------------------------------------------+
|                               PHASE 1 IMPLEMENTATION MILESTONES                         |
+-----------------------------------------------------------------------------------------+
|                                                                                         |
|  [ MILESTONE 1.1: BACKEND FOUNDATION & 24-TABLE PERSISTENCE ]                           |
|    - Initialize Python virtual environment with FastAPI, SQLAlchemy 2.0, Alembic,       |
|      Pydantic v2, Uvicorn, Pillow, python-dotenv.                                       |
|    - Configure `backend/database.py` with SQLite WAL connection pool & pragma hooks.    |
|    - Implement Alembic migration environment and generate 24-table relational schema.   |
|    - Seed default `tax_rules` (GST 5%, Logistics 18%, TCS 0.5%, TDS 0.1%).              |
|                                                                                         |
|  [ MILESTONE 1.2: FRONTEND SHELL & DESIGN SYSTEM ]                                      |
|    - Initialize Vite + React + TypeScript + Tailwind CSS in `frontend/`.                |
|    - Configure theme tokens (Deep Indigo `#1E1B4B`, Electric Blue `#2563EB`).           |
|    - Build reusable shell: Collapsible Sidebar (12 modules), Header with AI status,     |
|      Toast notification system, Modal dialogs, and Data Table components.               |
|                                                                                         |
|  [ MILESTONE 1.3: PRODUCT & BUNDLE MANAGEMENT (CRUD & ASSETS) ]                         |
|    - Backend endpoints: `POST /api/products`, `GET /api/products`, `PUT`, `DELETE`.     |
|    - Multipack Bill-of-Materials support via `product_bundles` endpoints.               |
|    - Image upload endpoint `POST /api/products/{id}/images` with magic-byte validation  |
|      and WebP thumbnail generation.                                                     |
|    - Frontend Product List with search, sub-category filters, and empty state.          |
|    - Product Creation Modal with multi-step tabbed workflow.                           |
|                                                                                         |
|  [ MILESTONE 1.4: INNERWEAR ATTRIBUTE MASTER ENGINE & COMPLIANCE ]                      |
|    - Pre-populate database with Meesho allowed taxonomy and Legal Metrology rules:      |
|      * Sub-Categories: Everyday Bra, Padded Bra, Sports Bra, Panty, Camisole.         |
|      * Cups: A, B, C, D, DD; Band: 28, 30, 32, 34, 36, 38, 40, 42, 44.                 |
|      * Fabrics: Combed Cotton, Cotton Spandex, Polyamide, Modal, Lace.                  |
|      * Wire: Non-Wired, Wired; Padding: Non-Padded, Lightly Padded, Padded.             |
|      * Mandatory Legal Metrology fields: Country of Origin, Manufacturer, Net Qty,     |
|        Metric Dimensions in cm, MRP inclusive of taxes.                                 |
|                                                                                         |
|  [ MILESTONE 1.5: AI ORCHESTRATION LAYER ]                                              |
|    - Implement `BaseLLMAdapter` interface in `backend/ai/base.py`.                      |
|    - Implement `GeminiAdapter` using official Google GenAI SDK (configurable model ID). |
|    - Implement `OllamaAdapter` using local REST endpoints (`localhost:11434`).          |
|    - Implement SHA-256 prompt caching and token cost logging into `ai_usage_logs`.      |
|    - Implement deterministic offline rule template fallback.                            |
|                                                                                         |
|  [ MILESTONE 1.6: PRODUCT VISION AGENT ]                                                |
|    - Endpoint `POST /api/products/{id}/analyze-vision`.                                 |
|    - Pydantic schema enforcing tri-level data separation:                               |
|      1. `observed_features` (Strap type, hook count, color, visible pattern).           |
|      2. `seller_confirmed_required` (Exact GSM, inner lining material).                 |
|      3. `ai_inferred_suggestions` (Target customer profile, styling tags).              |
|    - Interactive frontend review UI allowing seller to confirm or adjust AI analysis.   |
+-----------------------------------------------------------------------------------------+
```

---

## 3. ACCEPTANCE CRITERIA FOR PHASE 1 COMPLETION

1. Application boots cleanly via a single command with zero errors.
2. User can create, edit, view, filter, and delete innerwear products and multipack bundles.
3. User can upload multiple garment images; WebP thumbnails render immediately.
4. AI Orchestrator successfully executes structured queries via Gemini Flash (when API key is present) or Ollama (when local daemon is running).
5. If no AI key or model is configured, the application operates all non-AI workflows without errors.
6. Product Vision Agent correctly separates *Observed* vs *Inferred* data without hallucinating fabric compositions.
7. Database updates persist across application restarts across all 24 relational tables.
8. 100% of Phase 1 unit and API endpoint tests pass.
