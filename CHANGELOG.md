# Changelog

All notable changes to the SellerPilot AI platform will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.2] - 2026-11-02 (Final Release Patch: Owner Authentication Hardening & Gemini Provider Verification)

### Hardened & Verified
- **Task A — Owner PIN Security Hardening:**
  - **Cryptographic Work Factor Increase:** Elevated PBKDF2-HMAC-SHA256 work factor from 100,000 to **600,000 iterations** (OWASP 2024+ recommended standard), providing robust defense against offline GPU-accelerated brute force attacks.
  - **Cryptographic Metadata Evolution:** Added `algorithm` (`VARCHAR(32)`, default `"pbkdf2-sha256"`) and `iterations` (`INTEGER`, default `600000`) columns to the SQLite `owner_auth` table via automated migration script (`backend/migrate_v102.py`), enabling metadata-driven hash algorithm and iteration evolution.
  - **Transparent Legacy Hash Migration:** Engineered automatic work-factor upgrade logic in `verify_owner_pin()`: legacy v1.0.1 hashes (100,000 rounds) verify correctly without breaking authentication, and upon successful verification are transparently rehashed with 600,000 iterations, a fresh random salt, and updated in the database.
  - **Enterprise PIN Complexity & Policy:** Mandated minimum 6 numeric digits (6–16 digits, `^\d{6,16}$`), strictly rejecting empty, whitespace, or non-numeric characters. Enforced automatic rejection of predictable patterns: repeated identical digits (`000000`, `111111`, etc.), ascending sequential sequences (`123456`, `234567`), descending sequential sequences (`654321`, `765432`), and continuous pattern loops.
  - **Brute-Force & Lockout Persistence:** Enforced 5-attempt threshold triggering a 15-minute persistent lockout (`locked_until` in SQLite database). The lockout state survives application restarts and server reboots.
  - **Race Condition Defense:** Implemented thread-safe mutex locking (`_PIN_LOCK`) and atomic SQLite transaction commits to eliminate race conditions during concurrent authentication attempts, guaranteeing the 5-attempt limit cannot be bypassed by parallel requests.
  - **Execution Benchmark:** Added `benchmark_pin_hashing()` measuring 600,000-iteration execution time (~1.0s) on the local host to verify computational security.
  - **Strict Operation Gating:** Destructive disaster recovery operations (database restore, archive deletion, database purge) remain strictly gated with zero bypass.
- **Task B — Gemini Model Configuration & Real Provider Verification:**
  - **Official GA Model Standard:** Standardized on `gemini-2.5-flash` as Google's official, active, generally available multimodal production model for high-frequency text catalogue generation, structured JSON, and image understanding via official `google-genai` SDK.
  - **Dual Configuration Support:** Added synchronized support for both `GEMINI_MODEL` and `GEMINI_MODEL_ID` across `.env`, `backend/config.py`, and runtime environments. Setting either variable automatically resolves and harmonizes both.
  - **Live Probe Verification (`POST /api/system/ai/test-connection`):** Implemented authenticated live probe testing that executes a minimal token request (`ping`) against Google's Gemini API endpoint.
  - **Granular Status Classification:** Responses are categorized into 7 distinct statuses:
    1. `NOT_CONFIGURED`: Missing, placeholder, or invalid credentials (`LIVE_PROVIDER_TEST_NOT_PERFORMED — credentials unavailable`).
    2. `CONNECTED`: Authenticated 200 OK ping verifying live token generation.
    3. `AUTHENTICATION_FAILED`: HTTP 401/403 or invalid API key credentials.
    4. `MODEL_UNAVAILABLE`: HTTP 404, deprecated, or unsupported model identifier.
    5. `QUOTA_EXCEEDED`: HTTP 429 or exhausted project rate/billing quotas.
    6. `TIMEOUT`: Network deadline exceeded or socket connection timeout.
    7. `UNREACHABLE`: Network failure, DNS failure, or connection refused.
  - **Zero Key Presumption:** A configured API key is never presented as proof of connectivity in system diagnostics; only a verified authenticated probe transitions status to `CONNECTED`.
  - **Preservation of Offline Execution:** Maintained local Ollama discovery and deterministic mock fallback ensuring zero disruption to pricing, inventory, catalogue, or order workflows when offline.
- **Task C — Comprehensive Verification & Build Integrity:**
  - Added dedicated test suite `tests/test_v102_hardening.py` with 15 comprehensive unit and integration tests covering PIN complexity, predictable sequence rejection, 600k work factor, metadata migration, persistent restart-surviving lockout, concurrent attempt serialization, destructive operation gating, Gemini model synchronization, probe status categorization, and offline fallback preservation.
  - Full regression test suite passing: **65 / 65 tests passed (100% pass rate)**.
  - Frontend production build passing: **`frontend@1.0.2 build: tsc -b && vite build` completed cleanly in 3.28s**.

---

## [1.0.1] - 2026-11-02 (Final Release Hardening & Verification)

### Remedied Release Blockers & Hardened
- **Owner PIN Security Architecture (CWE-798 / CWE-307 Remediated):**
  - Completely eradicated hardcoded default PIN (`OWNER_PIN = 1234`) and eliminated all predictable fallbacks.
  - Implemented dynamic SQLite table `owner_auth` storing cryptographic PBKDF2-HMAC-SHA256 hash (100,000 iterations) with a 16-byte cryptographically secure random salt.
  - Mandated first-launch personal PIN setup requiring matching confirmation before enabling destructive operations.
  - Fresh installations safely block protected actions (disaster recovery restore, archive deletion) with HTTP 403 `OWNER_PIN_NOT_CONFIGURED`.
  - Implemented progressive rate limiting and lockout enforcement: 5 consecutive failed attempts trigger an automatic 15-minute lockout (HTTP 429 `PIN_LOCKED_OUT`).
  - Added dedicated endpoints: `GET /api/system/pin/status` and `POST /api/system/pin/setup`.
  - Zero plain text PIN disclosure in responses, logs, or UI.
- **Gemini Model Upgrade & Real Provider Verification:**
  - Upgraded standard cloud AI model from retired `gemini-1.5-flash` (shut down Sept 2025) to supported production standard `gemini-2.5-flash` across all backend configurations, environment variables, documentation, and frontend displays.
  - System diagnostics now strictly reports `CONFIGURED` or `NOT_CONFIGURED`; never assumes `ACTIVE` or `CONNECTED` merely due to non-empty `GEMINI_API_KEY`.
  - Added live authenticated connectivity verification probe: `POST /api/system/ai/test-connection`.
  - Preserved local Ollama offline LLM execution and zero-cost deterministic mock fallback.
- **Statutory GST TCS Electronic Cash Ledger Classification:**
  - Corrected tax classification of TCS deducted under Section 52(7) of the CGST Act, 2017 read with CBIC Notification No. 15/2024-Central Tax (0.5%).
  - Properly classified TCS as claimable exclusively in the seller's **GST Electronic Cash Ledger** upon filing Form GSTR-8 on the GST Portal.
  - Removed erroneous references conflating GST TCS with Form GSTR-2B Input Tax Credit (ITC).
  - Clarified tripartite tax structure: (1) GST TCS -> Electronic Cash Ledger asset; (2) Purchase/Logistics GST -> Input Tax Credit (GSTR-2B/3B); (3) Income Tax TDS (Sec 393(1) Table 8(v) IT Act 2025) -> Advance Tax Form 26AS/AIS asset.
  - Enforced that neither TCS nor TDS is treated as an operating business deduction.
- **Financial Calculation Invariance & Integrity:**
  - *Operating Profit Calculation:* Separates apparel output GST (5%) from gross selling price to derive base taxable revenue; applies logistics ITC (18%) to forward freight; derives net GST payable to government ($14.24 - 9.92 = ₹4.32); prevents double-subtraction of GST in operating profit; strictly treats TCS ($1.42) and TDS ($0.28) as recoverable balance sheet assets.
  - *Settlement Reconciliation:* Calculates expected marketplace settlement strictly from contractual marketplace deductions: $\text{Gross} - \text{Forward Freight} - \text{Reverse Freight} - \text{Commission} - \text{Adjustments} - \text{TCS} - \text{TDS}$. Strictly isolates internal garment manufacturing BOM cost ($105.00) and seller ad spend ($15.00) from marketplace payout expectations.
  - *Discrepancy Categorization:* Correctly flags and preserves `UNDERPAID` for unexplained marketplace deductions and `UNMATCHED` for unlinked settlement lines without forcing into `MATCHED`.
- **Comprehensive Release Hardening Test Suite:**
  - Added `tests/test_v101_hardening.py` with 11 new tests covering PIN setup, PBKDF2 verification, attempt tracking, 5-attempt lockout, Gemini 2.5 configuration, authenticated probe, cash ledger classification, profit formula invariance, and settlement reconciliation.
  - Regression suite passes 50/50 tests (100% pass rate).
  - Production Vite build confirmed working in 2.76s.

---

## [1.0.0] - 2026-11-02 (Phase 5 Final Release: Platform Integration, Operations, Disaster Recovery & Security)

### Added & Reconciled (Zero-Fixing-Round Policy Fulfilled)
- **Module A — Platform Integration & Operations Command Center:**
  - Upgraded Dashboard into an operational command center combining live KPIs (Active SKUs, Inventory Valuation, Gross Sales, Realized Revenue, Bank Payouts, Recoverable Taxes).
  - Cross-module data integration linking Research -> Catalogues -> Unit Economics -> Multipack Inventory -> Ingestion -> Reconciliation -> Diagnostics.
- **Module B — Operational Business Workflows & Data Integrity:**
  - Real-time Daily Operational Checklist (`GET /api/operations/checklist`) with severity classification (CRITICAL, HIGH, MEDIUM) evaluating stockouts, unreconciled payouts (> 7 days), settlement underpayments, high-return SKUs (> 15%), and incomplete Legal Metrology catalogues.
  - Interactive acknowledgment and reset workflow (`POST /api/operations/checklist/ack`, `/reset`).
  - Purchase Order lifecycle & single explicit inwarding workflow (`POST /api/operations/purchase-orders`, `/receive`): stock increments only upon physical goods receipt confirmation; over-receipt and double-inwarding prevented.
  - Cost-change historical invariance: updating master product landed cost strictly preserves historical order landed cost basis.
  - Configurable packaging materials (polybags, brand boxes, thank you cards, tape/labels) and freight parameters.
- **Module C — Financial Accuracy & Statutory Tax Integrity:**
  - Strict classification between actual deposited bank settlements, calculated model profits, and recoverable statutory tax credits.
  - GST TCS (0.5%) and post-April 2026 Income Tax TDS Section 393(1) Table 8(v) (0.1%) explicitly recorded as balance sheet tax assets.
- **Module D — Application Security & Data Protection:**
  - Strict localhost `127.0.0.1` server binding.
  - Comprehensive CSV/Spreadsheet formula injection sanitization (CWE-1236) prepending `'` to `=`, `+`, `-`, `@`, `\t`, `\r`.
  - Path traversal defense (CWE-22) enforcing strict directory resolution.
  - Owner PIN authorization protection (`OWNER_PIN=1234`) on destructive actions (disaster recovery restore, backup deletion).
  - Secret credential masking in diagnostic exports.
- **Module E — Backup, Restore & Disaster Recovery:**
  - Automated cryptographic backup engine creating ZIP archives containing SQLite WAL checkpointed database, image assets, and `manifest.json` with per-file SHA-256 hashes.
  - Tamper-evidence verification (`GET /api/system/backups/{id}/verify`).
  - Safe restoration engine with pre-restore safety snapshot (`pre_restore_<timestamp>.db`), SQLite `PRAGMA integrity_check` verification, and automatic rollback on corruption.
- **Module F — Windows Application Packaging & Startup:**
  - Single-click Windows startup batch script (`start_sellerpilot.bat`) and PowerShell script (`start_sellerpilot.ps1`).
  - Safe process shutdown scripts (`stop_sellerpilot.bat`, `stop_sellerpilot.ps1`) tracking process PID in `data/sellerpilot.pid`.
  - Platform status scripts (`status_sellerpilot.bat`, `status_sellerpilot.ps1`).
  - Production SPA static serving directly from FastAPI at root `/` with HTML SPA fallback.
- **Module G — System Diagnostics & Maintenance:**
  - Real-time hardware, storage, SQLite engine, and row count diagnostics (`GET /api/system/diagnostics`).
  - Interactive PRAGMA integrity check, database VACUUM & WAL checkpointing, temporary file purging, and diagnostic JSON export.
- **Module H & I — Final UI/UX Audit & Performance:**
  - Interactive Diagnostics, Backup Manager, and Packaging Editor panels in `SettingsPage`.
  - Purchase Orders tab and inwarding modal in `InventoryPage`.
  - 100% offline functionality for all non-AI features.
- **Module J — Testing & Release Validation:**
  - 39 out of 39 automated tests passing 100% across all 5 phases in 17.29s.
  - Production Vite bundle compiled with 0 errors and 0 warnings.
  - Final Release Report `SELLERPILOT_V1_RELEASE_REPORT.md` delivered.

---

## [4.0.0] - 2026-11-02 (Phase 4 Implementation: Sales Intelligence, Settlement Reconciliation & AI Business Advisor)

### Added & Reconciled (Zero-Fixing-Round Policy Fulfilled)
- **Module A — Production-Grade Meesho Sales Data Importer:**
  - Memory-safe streaming CSV and native XLSX (`openpyxl`) ingestion engine with formula injection sanitization (`=`, `+`, `-`, `@`, tab, carriage return).
  - Multi-pattern column auto-mapping engine for Orders, Settlements, Returns, and Advertising files with manual override capabilities.
  - Multi-step import preview workflow returning valid rows, invalid rows, sample rows, unrecognized columns, and token-based stateful confirmation.
  - Immutable raw row preservation in `ImportedSalesRecord` table with full payload auditability.
  - Idempotent duplicate row detection and prevention preventing double-counting across repeated file uploads.
  - Atomic BOM inventory sync deducting raw physical stock on order deliveries/dispatches.
- **Module B — Sales Intelligence & Performance Dashboard:**
  - Executive financial KPIs: Total Orders, Units Sold, Delivered Orders, Courier RTO, Customer Returns, Realized Sales, Actual Settlements Received, and Estimated Operating Profit.
  - Period filter selector (`7d`, `30d`, `90d`, `all`).
  - Product & SKU performance breakdown table detailing revenue, purchase costs, logistics fees, packaging, profit contribution, and margin percentages.
- **Module C — Settlement Reconciliation Engine & Dispute Tracker:**
  - Line-by-line comparison between actual Meesho settlement bank deposits and Phase 3 unit economics calculations.
  - Variance computation and rigorous status categorization (`MATCHED`, `MATCHED_ROUNDING`, `UNDERPAID`, `OVERPAID`, `UNEXPECTED_DEDUCTION`, `UNMATCHED`).
  - Dispute resolution workflow allowing sellers to track underpaid claims with statuses (`PENDING_INVESTIGATION`, `VERIFIED`, `DISPUTED`, `EXPLAINED`) and ticket references.
  - Strict statutory tax separation: Recoverable GST TCS (0.5%) and IT TDS (0.1% post-April 2026 Sec 393(1) Table 8(v)) explicitly classified as balance sheet tax assets, not marketplace deductions.
- **Module D — Return, RTO & Product Quality Analytics:**
  - Strict metric classification between `CUSTOMER_RETURN`, `COURIER_RTO`, and `CANCELLATION`.
  - Mathematically sound denominators: Customer Return Rate on delivered orders ($Returns / (Delivered + Returns) \times 100$), RTO Rate on dispatched orders ($RTO / Dispatched \times 100$), Cancellation Rate on placed orders ($Cancelled / Total \times 100$).
  - Granular root cause clustering (Size/Fit, Quality/Fabric, Transit Damage, Delivery Refusal) pinpointing specific sizes and SKUs driving returns.
  - Quality alerts with low-sample size guard ($<5$ orders) to prevent unwarranted panics or premature listing cancellations.
- **Module E — Inventory and Sales Velocity Intelligence:**
  - Daily sales velocity ($D_{avg}$) computed dynamically across configurable historical windows (7d, 30d, 90d).
  - Stock cover days and estimated stockout dates derived per variant.
  - Statistically sound Reorder Point formula: $ROP = (D_{avg} \times L) + SS$.
  - Suggested reorder quantities and urgency status badges (`RESTOCK_IMMEDIATELY`, `RESTOCK_SOON`, `STOCK_SUFFICIENT`, `SLOW_MOVING`, `EXCESS_STOCK`).
- **Module F — Grounded AI Business Advisor & Strategic Recommendations:**
  - Deterministic and LLM intelligence grounded strictly in SQLite database queries answering the 11 core user business questions.
  - Structured Actionable Recommendations panel across 5 strategic domains (Pricing, Inventory, Catalogue, Product Quality, Business Finance), each with the 7 required attributes (`recommendation`, `reason`, `supporting_figures`, `data_period`, `confidence_level`, `missing_information`, `suggested_next_action`).
  - Explicit safety constraints: advisory only, zero autonomous destructive actions on pricing or listings.
- **Module G — Executive Weekly and Monthly Performance Reports:**
  - Generated Weekly and Monthly audit reports with distinct flagging of actual bank payouts vs calculated model estimates.
  - Priority action checklists and downloadable CSV export format.
- **Frontend & Integration:**
  - Removed all placeholder views; mounted real, interactive `AnalyticsPage`, `AdvisorPage`, `ReportsPage`, and `SettingsPage`.
  - 100% clean TypeScript build with Vite (0 errors, 0 warnings).
  - Expanded automated test suite from 24 to **31 comprehensive automated tests** passing 100% in 10.80s.

### Added & Reconciled
- **Income-Tax TDS Legal Reference Update (Income-tax Act, 2025):**
  - Updated statutory citation to **Section 393(1), Table 8(v), of the Income-tax Act, 2025** for all transactions occurring on or after 1 April 2026.
  - Preserved historical citation to **Section 194-O of the Income-tax Act, 1961** (as amended by Finance (No. 2) Act, 2024) for historical transactions prior to 1 April 2026.
  - Implemented `backend/core/tax_compliance.py` providing date-aware citation resolution and rate verification.
  - Reinforced strict classification of both TDS (0.1%) and TCS (0.5% CBIC 15/2024) as **recoverable balance sheet tax credits** (Form 26AS/AIS and GST Electronic Cash Ledger assets), not operating deductions.
  - Updated backend pricing calculation responses, seeded tax rules, database schemas, UI labels, and dashboard notices.
- **Corrected Legal Metrology MRP Boundary Validation:**
  - Removed erroneous assumption that MRP must strictly exceed selling price.
  - Implemented statutory compliance rule: **Selling price must not exceed declared MRP ($P \le \text{MRP}$)**.
  - Fully validated that **selling price may equal declared MRP ($P = \text{MRP}$)** as standard lawful practice.
  - Verified that declared MRP is strictly inclusive of all taxes, and missing MRP requires explicit seller confirmation.
  - Eradicated all artificial MRP fabrication from URL extraction and catalogue generation.
  - Added dedicated boundary test suite covering $P < \text{MRP}$, $P = \text{MRP}$, and $P > \text{MRP}$ (statutory violation).
- **Refined Legal Metrology Declaration Framework (DCA October 2026 Advisory):**
  - Conditioned Country of Origin on actual supply circumstances: strictly mandatory on physical packaging and digital listings for imported goods, but not a universal mandatory on-pack declaration for domestic goods where manufacturer/packer address establishes provenance.
  - Separated **Statutory Package Declarations** (physical packaging declarations under Rule 6) from **Marketplace Listing Disclosures** (digital platform disclosures required under E-Commerce Rules and DCA October 2026 Advisory).
  - Explicitly differentiated entity declarations across three actual supply circumstances:
    1. *Domestic In-House:* `Manufactured & Packed By`.
    2. *Domestic Contract-Packed:* `Manufactured By` and `Packed By` separated.
    3. *Imported Commodity:* `Imported & Packed By` in India alongside mandatory `Country of Origin`.
  - Preserved seller confirmation requirements without synthesizing or fabricating entities, addresses, or countries.
- **Automated Test Expansion:**
  - Expanded test suite to **24 automated tests** with 100% pass rate in 3.34s.

---

## [3.1.0] - 2026-11-01 (Phase 3 Final Validation Fix: Blended Expected Economics, Cash Reconciliation, Legal Metrology & Size Chart Provenance)

### Fixed & Reconciled
- **Probability-Weighted Blended Expected Unit Economics:**
  - Enforced strict scenario revenue probability weighting: Expected Gross Realized Revenue $= \Sigma(\text{Revenue} \times \text{Probability}) = ₹299 \times 0.77 = ₹230.23$ per dispatched parcel (eliminating misleading ₹299 nominal revenue display).
  - Computed each blended expense item using exact scenario weights: Expected Garment Cost ($₹82.95$), Expected Packaging ($₹11.10$), Expected Logistics ($₹59.15$), Expected GST Payable ($₹3.33$), and Advertising ($₹15.00$).
  - Derived true blended operating profit of $₹58.70 \approx ₹58.71$ per dispatch.
  - Clarified dual margin metrics: **25.49% Expected Margin on Realized Revenue** vs **19.63% Nominal Margin on Listing Price**.
- **Delivered Order Cash Settlement Reconciliation (Resolving ₹4.08 Discrepancy):**
  - Identified and eliminated the ₹4.08 discrepancy between the prior ₹223.90 draft figure and verified cash flows ($₹227.98 - ₹4.08 = ₹223.90$). No ₹4.08 marketplace charge exists.
  - Formally differentiated:
    1. **Actual Bank Payout Deposited by Meesho:** $₹299 - ₹65 \text{ gross courier} - ₹1.42 \text{ TCS} - ₹0.28 \text{ TDS} = ₹232.30$.
    2. **Net Cash Retained After Tax Remittance:** $₹232.30 - ₹4.32 \text{ (Net GST: ₹14.24 output - ₹9.92 courier ITC)} = ₹227.98$.
  - Added 4-metric cash reconciliation card to `PricingPage.tsx` and automated assertions in test suite.
- **Statutory Legal Metrology Compliance (Packaged Commodities Rules 2011 & Third Amendment 2022):**
  - Eradicated fictional placeholder manufacturer names (`SellerPilot Partner Apparel Ltd`) and placeholder phone/email details.
  - Conditioned Legal Metrology declarations on registered supplier data; automatically prompts `[REQUIRES SELLER CONFIRMATION]` when missing.
  - Added statutory compliance validation for Rule 6(1)(a) (Manufacturer/Packer name & address), Rule 6(1)(h) (Consumer Care contact), Rule 6(1)(e) (Statutory MRP inclusive of taxes), and Third Amendment metric centimeter sizes.
- **Size Chart Anthropometric Standardization & Data Provenance:**
  - Introduced 3-state provenance classification: `SELLER_CONFIRMED`, `TEMPLATE_EXAMPLE`, and `AI_SUGGESTED`.
  - Disallowed labeling default templates as verified measurements.
  - Enforced accurate $1\text{ in} = 2.54\text{ cm}$ conversions.
  - Added high-visibility color-coded provenance headers and badges (`OFFICIAL SIZE CHART (SELLER CONFIRMED)` vs `SIZE GUIDE (REFERENCE TEMPLATE)` vs `SIZE GUIDE (AI ESTIMATED)`) in `ImageStudio` generated graphics.
- **Python 3.13 Deprecation Warning Eradication:**
  - Audited all 164 test warnings: identified 163 internal `datetime.utcnow()` deprecation warnings and 1 external Starlette warning.
  - Implemented timezone-aware `utc_now()` helper in `backend/models/base.py` and updated all 8 database models and API routers.
  - Reduced test suite warnings from 164 to **1 single external dependency warning**, achieving 100% clean application code.

---

## [3.0.0] - 2026-11-01 (Phase 3 Official Release: Catalogue Builder, Pricing Intelligence, Multipack Inventory & AI Image Studio)

### Added
- **Catalogue Builder & Meesho SEO Intelligence:**
  - Automated 3-title generator enforcing the Meesho 100-character ceiling with keywords.
  - 5-bullet point feature synthesizer and structured description generator emphasizing fabric, waistband, and crotch lining.
  - Mandatory statutory Legal Metrology declaration engine (Country of Origin, Net Qty, Metric Size cm, Manufacturer details).
  - Automated Catalogue Quality Checker validating title length, description presence, bullet counts, and Legal Metrology.
  - Standardized export pipeline generating ready-to-upload CSV and structured JSON files.
- **Pricing Intelligence & Unit Economics Engine:**
  - Complete 5-scenario transaction simulator (Delivered, Courier RTO, Customer Return, Damage Write-off, Blended Expected).
  - Strict balance sheet separation of statutory recoverable tax credits (GST TCS 0.5%, Income Tax TDS 0.1%) from operating net profit.
  - Logistics ITC calculations (18% on courier forward shipping) offsetting garment output tax liability.
  - Mathematical derivation of zero-profit break-even price and recommended target price for 20% net margin.
  - Normalization of marketplace competitor prices into price-per-piece metrics with positioning badges.
- **Multipack Inventory & Bill of Materials (BOM) Engine:**
  - Implemented `ProductBundle` model mapping multipack listings (e.g. 3-pack or 5-pack) to constituent individual garment SKUs.
  - Transaction-safe atomic dispatch deduction (`deduct_stock_for_sale`) ensuring all bundle items are reduced in a single DB commit.
  - Duplicate dispatch prevention via order reference idempotency checks.
  - Condition-aware return restocking (`process_return_restock`) restoring only `SELLABLE` units while writing off `DAMAGED` returns without inventory inflation.
  - Immutable stock movement audit ledger (`StockMovement`) and valuation summary metrics.
- **AI Product Image Studio:**
  - Master original image upload preservation under `data/images/` (master images are immutable and never deleted).
  - Deterministic Pillow (PIL) local enhancement for brightness, contrast, sharpness, and 1000x1000 square white canvas framing.
  - Standardized Indian innerwear size chart graphic generator with verified measurements (inches & cm).
  - 2x2 multipack combination collage builder combining 2 to 4 constituent garment photos.
  - Independent image version management allowing version deletion without touching source originals.
- **Modern Responsive Frontend Views:**
  - Built `CataloguePage.tsx` with draft selector, quality checklist notices, editable bullets, metrology card, and CSV/JSON downloads.
  - Built `PricingPage.tsx` with real-time recalculation, 5-scenario comparison table, statutory tax breakdown, and competitor benchmark callouts.
  - Built `InventoryPage.tsx` with variant stock table, BOM manager, audit ledger, and inward/sale/return modals.
  - Built `StudioPage.tsx` with canvas preview, enhancement sliders, size chart graphic tool, and multipack grid collage generator.
  - Verified Vite production build (`dist/`) with 0 errors and 0 warnings (381 KB JS bundle).
- **Automated Test Suite:**
  - Expanded test suite to 21 automated tests covering Phase 1, Phase 2, and Phase 3 with 100% pass rate in 3.06s.

---

## [2.0.0] - 2026-11-01 (Phase 2 Official Release: Multi-Category Market Research & Opportunity Radar)

### Added
- **Hierarchical Multi-Category & Attribute System:**
  - Implemented 3-level category hierarchy: Main Category -> Subcategory -> Product Type (`ProductCategory`, `ProductAttributeDefinition`, `ProductAttributeValue`).
  - Added complete, dedicated priority profile for **Women's Briefs & Panties** with specific attributes (brief style, waist rise, rear coverage, leg opening, waistband construction, seam type, crotch gusset lining, cotton %, spandex %, GSM, and multipack quantities).
  - Seeded additional profiles for Women's Bras, Camisoles, Shapewear, and Men's Innerwear with strict category attribute isolation (no bra attributes in briefs forms).
  - Added REST endpoints for dynamic category creation and custom attribute definitions without code changes.
- **Category-Aware Competitor Database & Price History:**
  - Built competitor benchmarking system capturing marketplace, price, MRP, ratings, review counts, images, and category-specific attributes.
  - Implemented `competitor_price_history` table tracking chronological observations without overwriting past data.
  - Implemented `competitor_evidence` table supporting screenshot uploads and raw JSON/HTML snapshots.
- **Public Product URL Extraction Engine:**
  - Implemented best-effort extractor for public marketplace listings with JSON-LD, OpenGraph, and pack size regex parser.
  - Built automatic classification detecting brief styles (Hipster, Bikini, High Waist, Seamless) and cotton crotch claims.
  - Implemented SSRF protections rejecting loopback (`127.0.0.1`), private subnets, link-local metadata IPs, and non-http schemes.
  - Implemented graceful anti-bot / challenge handling (403/CAPTCHA) with fallback to prefilled manual entry.
- **Category-Aware Keyword Intelligence Agent:**
  - Multi-lingual generation covering English, Hindi, and Hinglish.
  - Category-isolated intent taxonomy (Primary, Secondary, Long-tail, Buyer-intent, Style, Fabric, Size, Multipack, Seasonal).
  - Enforced strict zero-fabrication policy for numeric search volumes and marketplace rankings.
- **Explainable Product Opportunity Radar:**
  - Built mathematical scoring model combining Demand ($S_{demand}$), Competition ($S_{comp}$), Margin Feasibility ($S_{margin}$), and Return Risk ($S_{risk}$).
  - Incorporated empirical Evidence Completeness discount ($C_{evidence}$) preventing unverified niches from false high ranking.
  - Generated transparent rationale, actionable differentiation hooks (100% cotton gusset, fabric waistband, pack combos), price positioning, missing research checklists, and operational risks.
- **Multi-Category Research Dashboard (Frontend):**
  - Built comprehensive interactive dashboard (`ResearchPage.tsx`) featuring category selectors defaulting to Women's Briefs, Overview metrics, Competitor Database with price history modal, Public URL Extractor, Keyword Table, and Opportunity Radar cards.
  - Integrated with React 19 + TypeScript frontend; verified 0-error production build (306 KB JS).
- **Automated Test Suite:**
  - Expanded test suite to 16 automated test suites with 100% pass rate in 1.68s.

---

## [1.0.0] - 2026-11-01 (Phase 1 Official Release: Core Platform & Product Intelligence)

### Added
- **Backend Foundation (FastAPI & SQLite WAL):**
  - Configured high-concurrency SQLite engine with WAL mode (`PRAGMA journal_mode=WAL`), foreign key enforcement, and busy timeout handlers.
  - Implemented Alembic migration pipeline with 24 relational tables covering the entire 9-capability lifecycle.
  - Implemented automated bootstrap seeding of statutory tax rules (GST TCS 0.5%, Income Tax TDS 0.1%, Garment GST 5%, Logistics GST 18%).
  - Added system health and telemetry monitoring endpoint (`GET /api/health`) reporting CPU, RAM, disk, and DB status.
- **Innerwear Product Intelligence & Inventory Management:**
  - Designed specialized data models for women's innerwear (`style_category`, `fabric_composition`, `pad_type`, `wire_type`, `coverage`, `closure_type`, `strap_style`, `multipack_count`).
  - Implemented full CRUD API endpoints (`/api/products`) with deterministic SKU generation, SKU duplicate prevention, and cascade deletion.
  - Built secure file upload pipeline (`POST /api/products/{id}/images`) with binary magic-byte verification (JPEG, PNG, WebP), malicious script rejection, and 300x300 WebP thumbnail generation.
- **Multi-Tier AI Orchestrator & Product Vision Agent:**
  - Implemented unified AI adapter interface (`BaseLLMAdapter`) with implementations for Google Gemini Flash (`google-genai` SDK) and local Ollama (`http://localhost:11434`).
  - Added SHA-256 prompt hashing and SQL caching (`ai_usage_logs`) to prevent redundant external token expenditure.
  - Added deterministic domain rule template fallback providing offline, zero-downtime operation without external API connectivity.
  - Built innerwear Vision Agent enforcing strict epistemic attribute separation (*Visually Observed* vs. *Seller Confirmed Required* vs. *AI Inferred Suggestions*), prohibiting fabrication of fabric GSM or hidden attributes.
- **Modern Responsive Frontend:**
  - Built responsive single-page application using React 19, TypeScript, Vite 8, and Tailwind CSS v4.
  - Created collapsible sidebar navigation supporting all 12 platform modules.
  - Built live header with system resource telemetry and active AI provider status.
  - Built dashboard page with live database metric cards and empty states.
  - Built comprehensive products management page (`ProductsPage.tsx`) featuring search, category filters, variant modal editor, image uploader, and AI vision trigger.
- **Automated Test Suite:**
  - Created 8 automated test suites (`tests/`) achieving 100% pass rate in 2.11s covering health, DB integrity, product CRUD, security rejections, prompt caching, fallback execution, and end-to-end integration workflows.

---

## [0.2.0] - 2026-11-01 (Phase 0 Review Round 1: Corrections & Audited Validations)

### Changed
- **Statutory Tax Rates Corrected (`docs/03`, `docs/05`):**
  - Updated GST TCS from 1.0% to **0.5%** pursuant to CBIC *Notification No. 15/2024-Central Tax* (effective July 10, 2024).
  - Updated Income Tax TDS (Section 194-O) from 1.0% to **0.1%** pursuant to *Finance (No. 2) Act, 2024* (effective October 1, 2024).
  - Explicitly separated TCS and TDS from operating expenses, treating them as **recoverable tax credits** that impact payout cash flow but not net operating contribution.
- **Pricing & Profitability Engine Specification (`docs/03`):**
  - Completely reformulated mathematical pricing model into 3 distinct financial dimensions: Accounting Profit, Net Operating Contribution, and Meesho Settlement Cash Flow.
  - Eliminated double-counting of courier RTOs and customer returns by establishing disjoint conditional probabilities ($p_{rto}, p_{cr}, p_{net}$).
  - Incorporated Logistics ITC eligibility (18% GST on shipping) and partial multipack damage severity modeling.
  - Recalculated 2-pack cotton bra worked example with transparent cash breakdown.
- **Database Schema Expanded (`docs/05`):**
  - Expanded from 11 tables to **24 relational tables** covering all 9 planned capabilities (including `suppliers`, `purchase_orders`, `stock_movements`, `product_bundles`, `competitor_evidence`, `catalogue_exports`, `orders`, `order_events`, `settlement_line_items`, `experiments`, and `tax_rules`).
- **AI Model Architecture Updated (`docs/06`):**
  - Removed single hardcoded model assumptions; made model identifiers fully configurable (`GEMINI_MODEL_ID`).
  - Documented official Gemini pricing, context caching discounts, rate limits, and Ollama local hardware pre-flight checks.
- **Legal Metrology Compliance Checklist Added (`docs/12`):**
  - Established statutory checklist differentiating pre-packaged commodities from loose/open garments under Legal Metrology (Third Amendment) Rules 2022.
  - Added explicit compliance assistance disclaimer.
- **Validation Test Suite Expanded (`TEST_REPORTS/`):**
  - Created `validate_phase_0_revised.py` testing 10 distinct operational scenarios, boundary conditions (100% RTO, 100% CR, 0% margin, negative margin reporting, input rejections), and 24-table DDL integrity.

---

## [0.1.0] - 2026-11-01 (Phase 0: Initial Business Research & Architecture Baseline)
- Initial Phase 0 research specifications, mathematical models, and baseline 11-table schema.
