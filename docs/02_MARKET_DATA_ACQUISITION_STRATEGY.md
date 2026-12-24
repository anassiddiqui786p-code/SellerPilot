# 02. VERIFIED MARKET DATA ACQUISITION STRATEGY
**Document:** `SP-DOC-02`  
**Phase:** Phase 0 (Research & Architecture)  
**Strategy:** Free-First, Resilient, Anti-Block, Multi-Tier Ingestion  

---

## 1. THE ANTI-SCRAPING REALITY ON MEESHO

Meesho utilizes Cloudflare and Akamai bot protections, dynamic DOM structures, and client-side single-page rendering via Next.js. Automated high-frequency HTTP scraping from residential IP addresses results in:
* HTTP 403 Forbidden / Cloudflare Turnstile CAPTCHA challenges.
* Temporary or permanent IP rate-limiting.
* Incomplete DOM content due to JavaScript hydration requirements.

### Guiding Architectural Principle
**SellerPilot AI does not use unauthorized private APIs, bypass CAPTCHAs, or run aggressive scraping bots.** Instead, it utilizes an infallible **Three-Tier Ingestion Architecture** that delivers 100% reliable research data with zero cost and zero operational risk.

---

## 2. THREE-TIER INGESTION ARCHITECTURE

```
+-----------------------------------------------------------------------------------------+
|                          THREE-TIER DATA ACQUISITION WORKFLOW                           |
+-----------------------------------------------------------------------------------------+
|                                                                                         |
|  [ TIER 1: AUTHORIZED SELLER DATA INGESTION ] (100% Reliable, Highest Priority)         |
|    - Meesho Supplier Panel Excel/CSV Exports:                                           |
|      * Orders & Returns Reports (Sub-order ID, SKU, Status, Return Reason, Logistics)   |
|      * Settlement Reports (Payout per order, deductions, TDS/TCS, forward/reverse fee)  |
|      * Price Recommendation Reports (Meesho's suggested pricing based on category data) |
|    - Supplier Catalogs & Purchase Bills (Surat/Tirupur wholesale invoices)              |
|                                                                                         |
|  [ TIER 2: SEMI-AUTOMATED & ASSISTED PUBLIC DATA ] (Zero-Cost, Permitted Public Scope)   |
|    - Mode A: Single Public URL Fetch:                                                   |
|      * User inputs Meesho product URL -> Backend performs standard GET with             |
|        browser User-Agent.                                                              |
|      * Extracts public `<script id="__NEXT_DATA__">` JSON payload containing:          |
|        Title, MRP, Selling Price, Rating, Review Count, Sizes, Attributes, Image URLs.  |
|    - Mode B: Assisted Clipboard / Page Source Helper:                                   |
|      * If Cloudflare challenges the direct fetch, user simply right-clicks "Copy Page   |
|        Source" or pastes listing text into a designated input window.                   |
|      * Parser instantly extracts all product parameters without network risk.           |
|    - Mode C: Screenshot / Visual Ingestion:                                             |
|      * User uploads a mobile screenshot of a competitor listing.                        |
|      * Vision AI parses visible Price, Rating, Multipack count, and Brand.             |
|                                                                                         |
|  [ TIER 3: MACRO MARKET INTEL & TREND INGESTION ] (Public Free Datasets)                |
|    - Google Trends CSV Ingestion:                                                       |
|      * User downloads free CSV from Google Trends for target keywords (e.g., "cotton    |
|        bra 34b", "seamless panty") to assess 12-month seasonality.                     |
|    - Autosuggest Harvesting:                                                            |
|      * Harvester retrieves public search suggestion strings for keyword expansion.      |
+-----------------------------------------------------------------------------------------+
```

---

## 3. TECHNICAL IMPLEMENTATION OF THE PUBLIC METADATA PARSER

When a user pastes a Meesho URL (e.g., `https://www.meesho.com/s/p/abc12`), the backend executes the following extraction pipeline:

```
                          +------------------------+
                          | User Inputs Meesho URL |
                          +------------------------+
                                      |
                                      v
                        +----------------------------+
                        |  Standard HTTP GET Request |
                        |  (Custom Clean User-Agent) |
                        +----------------------------+
                                      |
                       +--------------+--------------+
                       |                             |
               [ HTTP 200 OK ]               [ HTTP 403 / Block ]
                       |                             |
                       v                             v
           +-----------------------+     +------------------------+
           | Extract `__NEXT_DATA__`|     | Graceful Fallback:     |
           | JSON payload          |     | 1. Prompt HTML paste   |
           +-----------------------+     | 2. Prompt Manual entry |
                       |                 +------------------------+
                       v
           +-----------------------+
           | Populate Competitor   |
           | Record in SQLite      |
           +-----------------------+
```

### 3.1 Schema of Extracted Public Data
The parser normalizes public data into the following typed fields:
* `url`: Direct source link.
* `title`: Full listing title.
* `observed_price`: Displayed selling price (INR).
* `mrp`: Displayed maximum retail price.
* `rating`: Average customer rating (0.0 to 5.0).
* `rating_count`: Total number of ratings.
* `review_count`: Total written reviews.
* `pack_size`: Extracted pack count (1, 2, 3, 6).
* `sizes_available`: List of sizes (e.g., ["32B", "34B", "36B"]).
* `fabric`: Mentioned fabric (e.g., "Cotton", "Cotton Blend").
* `seller_name`: Marketplace merchant name.
* `capture_timestamp`: ISO 8601 observation timestamp.

---

## 4. INGESTION VERIFICATION PROTOCOL

To uphold the global accuracy standards:
1. Every imported competitor record must have an **immutable capture timestamp**.
2. If any field could not be extracted (e.g., fabric not specified on competitor listing), it must be marked `UNKNOWN`—never inferred or hallucinated.
3. Competitor prices are recorded as historical snapshots; multiple snapshots over time allow tracking competitor price changes.
