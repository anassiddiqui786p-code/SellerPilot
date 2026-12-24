# SELLERPILOT AI — SYSTEM ARCHITECTURE
**Document Reference:** `SP-ARCH-001`  
**Version:** 2.0.0 (Post-Audit Round 1 Baseline)  
**System Type:** Private Local-First Business Intelligence Platform  
**Target Marketplace:** Meesho India  

---

## 1. ARCHITECTURAL TOPOLOGY

```
+-----------------------------------------------------------------------------------------+
|                                    CLIENT TIER                                          |
|                          React 18/19 + TypeScript + Vite + Tailwind                     |
|                   Responsive UI, Data Visualization, Local Image Studio                 |
+-----------------------------------------------------------------------------------------+
                                           |
                                           | HTTP / REST (JSON)
                                           v
+-----------------------------------------------------------------------------------------+
|                                   SERVER TIER                                           |
|                            FastAPI (Python 3.13) + Uvicorn                              |
|                                                                                         |
|  +--------------------+  +----------------------+  +---------------------------------+  |
|  | API Endpoints      |  | Business Engines     |  | AI Orchestrator Layer           |  |
|  | - /api/products    |  | - Pricing & Margin   |  | - Provider Switcher             |  |
|  | - /api/research    |  | - Opportunity Scorer |  | - Gemini Flash (Cloud Primary)  |  |
|  | - /api/catalogue   |  | - Return Risk Model  |  | - Ollama (Local Offline Fallback|  |
|  | - /api/analytics   |  | - Quality Checker    |  | - Model Version Agnostic        |  |
|  | - /api/inventory   |  | - Tax Rules Engine   |  | - Token & Cost Accounting       |  |
|  +--------------------+  +----------------------+  +---------------------------------+  |
+-----------------------------------------------------------------------------------------+
                         |                                          |
                         | SQLAlchemy ORM                           | Local File I/O
                         v                                          v
+-------------------------------------------------+        +------------------------------+
|                PERSISTENCE TIER                 |        |      LOCAL FILE STORAGE      |
|               SQLite 3 (WAL Mode)               |        | - /data/images/ (Raw & WebP) |
|         Foreign Keys ON, Scoped Sessions        |        | - /data/backups/ (DB Snap)   |
|         24-Table Schema (Alembic Managed)       |        | - /data/exports/ (CSV/PDF)   |
+-------------------------------------------------+        +------------------------------+
```

---

## 2. KEY ARCHITECTURAL TENETS

1. **Zero Recurring SaaS Dependency:** No monthly software fees, no mandatory cloud subscriptions.
2. **Local Data Sovereignty:** Business data, wholesale costs, supplier info, and sales numbers never leave the user's computer.
3. **Statutory Tax Separation:** Differentiates recoverable tax withholdings (GST TCS 0.5%, Income Tax TDS 0.1%) from actual operating expenses, preventing skewed margin and cash flow calculations.
4. **Conditional Return Risk Modeling:** Mathematically separates courier RTOs from post-delivery customer returns, preventing double-counting and safeguarding unit economics.
5. **Garment Integrity Preservation:** The Image Studio enhances and cleans backgrounds without hallucinating or modifying the physical garment's stitching, patterns, or colors.
6. **Statutory Legal Metrology Compliance:** Enforces pre-packaged vs. loose garment declaration rules (Country of Origin, Manufacturer, Metric Dimensions in cm, MRP) with an explicit compliance assistance disclaimer.

---

## 3. DOCUMENTATION SITEMAP

* [`docs/01_MEESHO_INNERWEAR_RESEARCH_METHODOLOGY.md`](docs/01_MEESHO_INNERWEAR_RESEARCH_METHODOLOGY.md): Category dynamics and competitor research.
* [`docs/02_MARKET_DATA_ACQUISITION_STRATEGY.md`](docs/02_MARKET_DATA_ACQUISITION_STRATEGY.md): Three-tier data acquisition protocol.
* [`docs/03_PRICING_AND_PROFITABILITY_ENGINE_SPEC.md`](docs/03_PRICING_AND_PROFITABILITY_ENGINE_SPEC.md): Mathematically verified unit economics & cashflow model.
* [`docs/04_RTO_CUSTOMER_RETURN_RISK_MODEL.md`](docs/04_RTO_CUSTOMER_RETURN_RISK_MODEL.md): Innerwear return risk scoring & multipack BOM.
* [`docs/05_DATABASE_SCHEMA_AND_MODELS.md`](docs/05_DATABASE_SCHEMA_AND_MODELS.md): Complete 24-table DDL, schemas, and indexes.
* [`docs/06_AI_ORCHESTRATION_AND_PROVIDER_ARCH.md`](docs/06_AI_ORCHESTRATION_AND_PROVIDER_ARCH.md): Provider-agnostic AI engine & lifecycle audit.
* [`docs/07_UI_UX_WIREFRAMES_AND_NAVIGATION.md`](docs/07_UI_UX_WIREFRAMES_AND_NAVIGATION.md): 12-screen wireframes and theme tokens.
* [`docs/08_SECURITY_PRIVACY_LOCAL_DEPLOYMENT.md`](docs/08_SECURITY_PRIVACY_LOCAL_DEPLOYMENT.md): Localhost binding, uploads, backups.
* [`docs/09_HARDWARE_PERFORMANCE_FEASIBILITY.md`](docs/09_HARDWARE_PERFORMANCE_FEASIBILITY.md): System resources and performance targets.
* [`docs/10_TECHNICAL_RISK_REGISTER.md`](docs/10_TECHNICAL_RISK_REGISTER.md): Risk matrix and contingency plans.
* [`docs/11_PHASE_1_IMPLEMENTATION_BLUEPRINT.md`](docs/11_PHASE_1_IMPLEMENTATION_BLUEPRINT.md): Phase 1 milestone execution plan.
* [`docs/12_LEGAL_METROLOGY_COMPLIANCE_CHECKLIST.md`](docs/12_LEGAL_METROLOGY_COMPLIANCE_CHECKLIST.md): Statutory compliance rules & checklist.
