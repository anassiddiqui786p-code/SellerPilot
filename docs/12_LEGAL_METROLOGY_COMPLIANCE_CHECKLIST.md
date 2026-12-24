# 12. LEGAL METROLOGY AND E-COMMERCE COMPLIANCE CHECKLIST
**Document:** `SP-DOC-12`  
**Phase:** Phase 0 (Research & Architecture)  
**Governance:** Statutory Compliance Framework for Indian E-Commerce  
**Primary Statutes:** Legal Metrology Act 2009, Legal Metrology (Packaged Commodities) Rules 2011 (with amendments up to 2026), Consumer Protection (E-Commerce) Rules 2020  

---

## 1. REGULATORY FRAMEWORK OVERVIEW

In Indian e-commerce, digital product listings are legally treated as digital extensions of the product label. Sellers and electronic commerce operators are jointly responsible for ensuring that mandatory consumer declarations are displayed prior to purchase.

### 1.1 The Crucial Distinction: Pre-Packaged vs. Loose / Open Garments
The Ministry of Consumer Affairs, Food & Public Distribution enacted the **Legal Metrology (Packaged Commodities) (Third Amendment) Rules, 2022** (effective **January 1, 2023**), establishing a formal distinction in declaration requirements:

1. **Pre-Packaged Garments (Boxed, Wrapped, or Sealed Multipacks):**
   * *Definition:* Garments packed inside sealed polybags, boxes, or gift sets where the consumer cannot inspect, touch, or measure the product prior to breaking the package seal.
   * *Rule:* **Must display all standard Rule 6 declarations** (MRP, generic name, net quantity, metric dimensions, manufacturing date, manufacturer/packer postal address, customer care details).
2. **Loose / Open Garments:**
   * *Definition:* Readymade garments or hosiery displayed loose/open at the point of sale where the consumer can freely inspect fabric, stitching, and sizing.
   * *Rule:* **Exempted from 6 declarations** (generic name, net qty, unit sale price, month/year of manufacture, best before date, and customer care physical address).
   * *Mandatory Core Retained (4 Declarations):*
     1. Manufacturer / Marketer / Brand Owner / Importer Name & Address + Country of Origin.
     2. Consumer Care Email ID and Phone Number.
     3. Size indicator (International letter size S/M/L + Metric dimensions in cm/m).
     4. Maximum Retail Price (MRP inclusive of all taxes).

---

## 2. CONFIGURABLE STATUTORY COMPLIANCE CHECKLIST

> [!IMPORTANT]
> **DISCLAIMER:** SellerPilot AI provides automated **compliance assistance** to help sellers avoid common listing rejections and penalties. It does **not** constitute legal certification or formal legal advice. Compliance remains the ultimate legal responsibility of the seller and marketplace operator.

| Field Name | Description & Technical Format | Domestic Goods Status | Imported Goods Status | Pre-Packaged (Boxed/Sealed) | Loose / Open Garment | Governing Rule & Effective Date | Verification Status |
|---|---|---|---|---|---|---|---|
| **`country_of_origin`** | Country where garment was manufactured (e.g., "India", "Bangladesh"). | **MANDATORY** | **MANDATORY** | **MANDATORY** | **MANDATORY** | Rule 6(1)(aa) / E-Commerce Rules 2020 | **VERIFIED (Active)** |
| **`manufacturer_details`** | Name and registered address of the manufacturing entity. | **MANDATORY** | Conditional (if manufacturer declared) | **MANDATORY** (Full postal address) | **MANDATORY** (Name & City/State) | Rule 6(1)(a) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`packer_details`** | Name and address of the packaging entity (if different from manufacturer). | Conditional (Mandatory if packed by third party) | Conditional (if re-packed in India) | **MANDATORY** | Conditional | Rule 6(1)(a) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`importer_details`** | Complete name and registered address of the Indian importer. | **EXEMPT (N/A)** | **MANDATORY** | **MANDATORY** | **MANDATORY** | Rule 6(1)(a) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`commodity_name`** | Common or generic name (e.g., "Women Cotton Bra", "Women Panties Pack of 3"). | **MANDATORY** | **MANDATORY** | **MANDATORY** | **EXEMPTED** (via 3rd Amend 2022) | Rule 6(1)(b) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`net_quantity`** | Quantity in standard number or metric units (e.g., "1 N", "2 N", "3 N"). | **MANDATORY** | **MANDATORY** | **MANDATORY** | **EXEMPTED** (via 3rd Amend 2022) | Rule 6(1)(c) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`metric_size_cm`** | Garment dimensions in centimeters (e.g., "Bust: 80–85 cm" or "Waist: 75 cm"). | **MANDATORY** | **MANDATORY** | **MANDATORY** | **MANDATORY** (Must feature metric notation) | Rule 6(1)(e) & 2022 Amendment | **VERIFIED (Active)** |
| **`letter_size`** | Auxiliary size indicator (e.g., "34B", "M", "L", "XL"). | Recommended | Recommended | Permitted supplementary | Permitted supplementary | 2022 Amendment Guidelines | **VERIFIED (Active)** |
| **`mrp_inclusive_taxes`** | Maximum Retail Price formatted as `₹XXX.00 (Inclusive of all taxes)`. | **MANDATORY** | **MANDATORY** | **MANDATORY** | **MANDATORY** | Rule 6(1)(e) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`mfg_month_year`** | Month and Year of manufacture formatted as `MM/YYYY` (e.g., `10/2026`). | **MANDATORY** | **MANDATORY** (Import Month/Year) | **MANDATORY** | **EXEMPTED** (via 3rd Amend 2022) | Rule 6(1)(d) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`consumer_care_phone`** | Active telephone number for grievance redressal. | **MANDATORY** | **MANDATORY** | **MANDATORY** | **MANDATORY** | Rule 6(1)(n) LMPC Rules 2011 | **VERIFIED (Active)** |
| **`consumer_care_email`** | Active email ID for consumer complaints. | **MANDATORY** | **MANDATORY** | **MANDATORY** | **MANDATORY** | Rule 6(1)(n) LMPC Rules 2011 | **VERIFIED (Active)** |

---

## 3. MEESHO-SPECIFIC LISTING ATTRIBUTES VS. STATUTORY REQUIREMENTS

To prevent confusion between Indian statutory laws and Meesho's internal catalogue taxonomy:

| Attribute | Legal Requirement? | Meesho Listing Panel Requirement? | SellerPilot Handling |
|---|---|---|---|
| **Coverage (Full / Demi / Plunge)** | No (Commercial only) | **Mandatory Dropdown** | Pre-populated from Meesho Taxonomy |
| **Wiring (Wired / Non-Wired)** | No (Commercial only) | **Mandatory Dropdown** | Pre-populated from Meesho Taxonomy |
| **Padding (Padded / Non-Padded)** | No (Commercial only) | **Mandatory Dropdown** | Pre-populated from Meesho Taxonomy |
| **Country of Origin** | **Statutory Mandate** | **Mandatory Dropdown** | Enforced with India as default |
| **Net Quantity (Piece Count)** | **Statutory Mandate** | **Mandatory Field** | Enforced integer |
| **Metric Sizing (Bust/Waist in cm)**| **Statutory Mandate** | Optional / Text Highlight | **Enforced in Description & Size Chart** |
| **Manufacturer & Packer Details**| **Statutory Mandate** | Often omitted by casual sellers | **Enforced in Catalogue Draft** |
