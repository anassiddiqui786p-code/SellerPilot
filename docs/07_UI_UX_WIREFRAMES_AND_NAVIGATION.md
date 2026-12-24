# 07. UI/UX WIREFRAMES AND NAVIGATION STRUCTURE
**Document:** `SP-DOC-07`  
**Phase:** Phase 0 (Research & Architecture)  
**Design Aesthetic:** Modern Light Business Studio (Deep Indigo & Electric Blue Accents)  

---

## 1. DESIGN SYSTEM & VISUAL TOKENS

* **Primary Background:** `#F8FAFC` (Slate 50)
* **Surface / Card Background:** `#FFFFFF` (Pure White) with subtle glassmorphic backdrop-blur (`bg-white/80 backdrop-blur-md`)
* **Primary Brand Accent:** `#1E1B4B` (Deep Indigo 950) & `#2563EB` (Electric Blue 600)
* **Secondary Brand Accent:** `#3B82F6` (Blue 500) & `#6366F1` (Indigo 500)
* **Typography:** `Inter` / `system-ui` for UI; `JetBrains Mono` for SKU and financial figures
* **Status Colors:**
  * Success / Healthy: `#10B981` (Emerald 500)
  * Warning / Attention: `#F59E0B` (Amber 500)
  * Danger / Return Loss: `#EF4444` (Rose 500)
  * Neutral / Subdued: `#64748B` (Slate 500)

---

## 2. MAIN NAVIGATION STRUCTURE

The application features a permanent collapsible left sidebar hosting 12 primary modules:

```
+------------------------------------------------------------------------------------+
|  [LOGO] SELLERPILOT AI                      [Active Provider: Gemini Flash / Local]|
+------------------------------------------------------------------------------------+
|  SIDEBAR NAVIGATION      |  PRIMARY WORKSPACE AREA                                 |
|                          |                                                         |
|  1. Dashboard            |  [Breadcrumbs: Dashboard > Overview]                    |
|  2. Products             |  +---------------------------------------------------+  |
|  3. Market Research      |  | METRIC CARDS                                      |  |
|  4. Keyword Intel        |  | Total Products | Active Listings | Inventory Value|  |
|  5. Product Opportunity  |  | 42             | 38              | ₹1,42,800      |  |
|  6. AI Catalogue Builder |  +---------------------------------------------------+  |
|  7. Pricing Calculator   |                                                         |
|  8. Image Studio         |  +-------------------------+ +-----------------------+  |
|  9. Inventory            |  | NET CONTRIBUTION TREND  | | RTO vs RETURN BREAKDOWN| |
|  10. Sales Analytics     |  | [ Area Chart: 30 Days ] | | [ Donut Chart ]       |  |
|  11. AI Business Advisor |  +-------------------------+ +-----------------------+  |
|  12. Settings            |                                                         |
|                          |  +---------------------------------------------------+  |
|  ----------------------- |  | ACTIONABLE ALERTS & RECENT ACTIVITY               |  |
|  [Status: Localhost OK]  |  | - 3 SKUs falling below reorder threshold (Restock)|  |
|  [DB: SQLite WAL 4.2 MB] |  | - SKU BRA-COT-3PK high customer return rate (18%) |  |
|                          |  +---------------------------------------------------+  |
+------------------------------------------------------------------------------------+
```

---

## 3. SCREEN-BY-SCREEN WIREFRAMES

### 3.1 Screen 2: Products (CRUD & Master Catalog)
* **Header:** Search Bar, Filter by Sub-Category (Bra, Panty, Camisole), Filter by Status, "+ New Product" button.
* **Table Columns:** Thumbnail, SKU, Product Title, Sub-Category, Pack Count, Purchase Cost, Target Selling Price, Stock Status, Actions (Edit, Run Vision, Catalogue, Delete).
* **Empty State:** Friendly graphic with "No products added yet. Click '+ New Product' or import a supplier invoice to begin."

### 3.2 Screen 3: Market Research (Competitor Benchmarking)
* **Header:** Input URL bar with "Analyze Listing" button, "Upload Competitor CSV", or "Manual Competitor Entry".
* **Benchmark Comparison Grid:**
  * Left: Your Product Profile (Fabric, Pack Count, Planned Price).
  * Center: Top 3 Observed Competitors (Prices ₹229, ₹249, ₹279; Ratings 4.1, 4.3, 3.9; Reviews 142, 890, 45).
  * Right: Gap Analysis Card (e.g., "Competitors lack 40B-42B plus sizes; opportunity for 15% price premium").

### 3.3 Screen 6: AI Catalogue Builder
* **Layout:** 2-Column Split View.
  * **Left Column (Source Inputs & Confirmed Attributes):**
    * Fabric, Coverage, Wire Type, Padding, Hook Closure, Multipack Count.
    * Mandatory Legal Metrology form (Manufacturer, Net Qty, Size in cm/inches, Country of Origin).
  * **Right Column (AI Generated Listing Output):**
    * Title Selector (Displays 3 variants: SEO Focused, Benefit Focused, Minimalist).
    * Bullet Points (5 editable highlight blocks).
    * Description (Full markdown text box).
    * Attribute Mapping Table (Matched to Meesho's exact dropdown values).
    * Quality Checker Banner: Green badge ("Passed Quality Check") or Yellow alert ("Warning: Contradictory claim detected: 'Padded' in title vs 'Non-Padded' attribute").
    * Action: "Approve & Save Draft", "Export CSV/PDF".

### 3.4 Screen 7: Pricing Calculator
* **Interactive Dynamic Sliders & Inputs:**
  * Purchase Cost (₹), Packaging Cost (₹), Forward Shipping Zone (Dropdown).
  * Expected RTO Rate Slider (0% to 40%, default 18%).
  * Expected Customer Return Rate Slider (0% to 30%, default 10%).
  * Damaged Return Loss Slider (0% to 50%, default 30%).
  * Target Margin Slider (5% to 35%, default 18%).
* **Real-time Live Cards:**
  * **Break-Even Price:** ₹235.00
  * **Recommended Selling Price:** ₹299.00
  * **Projected Cash Profit per 100 Dispatches:** ₹4,331.00 (19.6% net margin)
  * **Cashflow Sensitivity Chart:** Visual graph showing how profit collapses if RTO exceeds 28%.

### 3.5 Screen 8: Image Studio (Garment-Preserving Visuals)
* **Left:** Gallery of Raw Garment Photos.
* **Middle Canvas:** Active Image Editor.
  * Local Background Removal button (`rembg` powered).
  * Pure White / Studio Neutral background switcher.
  * Light & Contrast adjustment sliders.
  * Size Chart Graphic Generator: Overlays standard Indian bust/waist measurement chart onto a clean branded card.
* **Right:** Export Package Preview (Meesho 1:1 square crop 1000x1000px, 72/96 DPI, WebP/JPEG format).

### 3.6 Screen 10: Sales & Settlement Analytics
* **Header:** "Import Meesho Sales Report" & "Import Settlement Report" buttons (drag & drop CSV/XLSX).
* **Summary Cards:** Total Gross Dispatched, Delivered Volume, RTO Count, Customer Returns, Net Bank Settlement, Logistics Deductions.
* **SKU Health Matrix:** Table ranking SKUs from highest net contribution to highest return drain. Highlight negative-margin SKUs in bold red.
