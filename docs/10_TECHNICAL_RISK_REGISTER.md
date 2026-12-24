# 10. TECHNICAL RISK REGISTER AND MITIGATION STRATEGIES (REVISED)
**Document:** `SP-DOC-10`  
**Phase:** Phase 0 (Research & Architecture)  
**Revision:** 2.0.0 (Post-Audit Correction)  
**Governance:** Comprehensive Risk Management  

---

## 1. COMPREHENSIVE RISK MATRIX

| Risk ID | Risk Description | Category | Prob. | Impact | Severity | Mitigation Strategy |
|---|---|---|---|---|---|---|
| **R-01** | **Cloudflare / Akamai Scraping Block on Meesho** | External | High | High | **CRITICAL** | Enforce Three-Tier Data Acquisition. Never rely on automated high-frequency scraping. Rely on Seller CSV reports, URL metadata parsing with manual fallback. |
| **R-02** | **AI Model Hallucination of Sizing/Fabric Attributes** | AI / Data | High | Critical | **CRITICAL** | Strict separation into *Confirmed*, *Visually Observed*, and *Inferred*. Pydantic schema validation. Catalogue Quality Checker flags unsupported claims. |
| **R-03** | **Statutory Tax Rate Changes (TCS / TDS / GST Slabs)** | Regulatory | Medium | High | **HIGH** | Dedicated `tax_rules` table with effective dates. Never hardcode tax rates in code. TCS updated to 0.5% (Notification 15/2024), TDS to 0.1% (Finance Act 2024). |
| **R-04** | **Legal Metrology Regulatory Sanctions** | Compliance | Medium | High | **HIGH** | Configurable compliance checklist (`SP-DOC-12`). Mandatory display of Country of Origin, Manufacturer, Metric Sizing (cm), and MRP. Explicit legal disclaimer. |
| **R-05** | **AI Model Version Deprecation Cycles** | External AI | High | Medium | **HIGH** | Model-agnostic AI Orchestration. Environment variable model selection (`GEMINI_MODEL_ID`). Support Gemini Flash series and local Ollama without code changes. |
| **R-06** | **Local PC Out-of-Memory (OOM) via Local Ollama** | Performance | Medium | High | **HIGH** | Set Gemini Flash API as primary. In Ollama mode, verify available system RAM before model load. Fall back gracefully to deterministic rule templates. |
| **R-07** | **Garment Visual Distortion in Image Studio** | Quality | Medium | High | **HIGH** | Never alter garment design, pattern, color, or shape. Retain master raw images. Background removal only strips background pixels, preserving garment edges. |
| **R-08** | **SQLite DB Concurrency Lock During Report Ingestion** | Database | Medium | Medium | **MEDIUM** | Enable WAL mode (`PRAGMA journal_mode=WAL;`), set busy timeout to 5000ms, use scoped database sessions per request. |
| **R-09** | **Severe Customer Return Bleed on High-Return SKUs** | Business | High | High | **HIGH** | Automated SKU health alerts if return rate exceeds 18%. Suggest bundle size increases (Pack of 3) or size-chart overlays to mitigate customer sizing errors. |

---

## 2. MONITORING AND CONTINGENCY PROTOCOLS

1. **Automated Error Boundary:** If an AI adapter fails three consecutive calls with timeouts or 5xx errors, the orchestrator automatically flips the provider state to `OFFLINE_MODE` and notifies the seller via UI toast.
2. **Data Integrity Check:** On startup, a database integrity check (`PRAGMA integrity_check;`) runs in the background. If errors are detected, the system prompts the owner to restore from the latest snapshot.
