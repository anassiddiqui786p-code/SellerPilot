# SellerPilot AI

> Private, local-first marketplace intelligence and catalogue management platform engineered for independent sellers on Meesho India.

---

## Overview

SellerPilot AI is an offline-first decision-support platform designed to solve the critical operational bottlenecks of selling **Women's Innerwear and Apparel** on Meesho:
* **Unit Economics Protection:** Mathematically accounts for courier RTOs, customer reverse logistics, and damaged returns without double-counting.
* **Accurate Tax Realization:** Distinguishes recoverable statutory withholdings (GST TCS 0.5% via Notification 15/2024, Income Tax TDS 0.1% via Finance Act 2024) from operating costs.
* **Rapid Catalogue Generation:** Produces Meesho-compliant titles, descriptions, and attribute maps adhering to Indian Legal Metrology regulations (differentiating pre-packaged vs. loose garments).
* **Garment-Preserving Image Studio:** Local background removal and clean product visualization without altering the garment's true color, texture, or pattern.
* **Settlement Reconciliation:** Ingests native Meesho supplier reports to uncover true net-settled SKU profitability.
* **100% Private & Local:** Zero cloud database, zero recurring SaaS subscriptions, localhost execution.

---

## System Requirements

* **Operating System:** Windows 10/11 (macOS / Linux compatible)
* **Python Runtime:** Python 3.11+ (Python 3.13.14 verified)
* **Node.js Runtime:** Node.js v18+ (Node v22.14 verified)
* **AI Providers (Configurable):**
  * **Google Gemini Flash** (Primary Cloud — standard supported model `gemini-2.5-flash`, replacing retired 1.5-flash)
  * **Ollama** (Local Offline — 100% free with `llama3.2:3b` or `qwen2.5:7b`)

---

## Directory Structure

```
sellerpilot/
├── backend/                  # FastAPI Application (Phase 1)
│   ├── ai/                   # AI Orchestrator & Provider Adapters
│   ├── api/                  # REST API Routers
│   ├── core/                 # Configuration & Security
│   ├── models/               # SQLAlchemy 2.0 Models (24-table architecture)
│   ├── schemas/              # Pydantic v2 Schemas
│   └── services/             # Business Engines (Pricing, Quality, Risk)
├── frontend/                 # React + Vite + Tailwind Application (Phase 1)
│   ├── src/
│   │   ├── components/       # Reusable UI Components
│   │   ├── pages/            # 12 Navigation Views
│   │   └── services/         # API Client Layer
├── docs/                     # Comprehensive Phase 0 Architecture Specifications
├── data/                     # Local Storage (Excluded from Git)
│   ├── images/               # Uploaded & Processed Product Images
│   ├── backups/              # Automated SQLite DB Snapshots
│   └── exports/              # Generated Catalogues & Reports
├── TEST_REPORTS/             # Validation & Test Suites
├── ARCHITECTURE.md           # System Architecture Master Document
├── CHANGELOG.md              # Project Changelog
└── SELLERPILOT_PROJECT_STATE.md # Live State Tracking Document
```

---

## Development Roadmap Status

* [x] **Phase 0:** Business Research, Technical Discovery & Architecture Blueprint (Completed & Audited)
* [ ] **Phase 1:** Core Platform & Product Intelligence (Pending Approval)
* [ ] **Phase 2:** Market Intelligence & Product Research
* [ ] **Phase 3:** Catalogue Creation, Pricing, Image Studio & Inventory
* [ ] **Phase 4:** Sales Intelligence, Business Advisor & Final Release
