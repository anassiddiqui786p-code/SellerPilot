# 04. RTO AND CUSTOMER RETURN RISK MODEL (REVISED AUDIT ROUND 1)
**Document:** `SP-DOC-04`  
**Phase:** Phase 0 (Research & Architecture)  
**Revision:** 2.0.0 (Post-Audit Correction)  
**Category Focus:** Women's Innerwear Risk Profiling & Multipack BOM  

---

## 1. THE RETURN DYNAMICS IN WOMEN'S INNERWEAR

In women's innerwear on Meesho, returns represent an acute operational crisis due to:
1. **Hygiene & Sanitation Regulations:** Once an innerwear package seal is broken, restocking without rigorous sanitization presents severe hygiene, customer trust, and marketplace reputation risks.
2. **Transit Distortion (Padded Bras):** Molded foam cups easily get crushed or permanently creased when courier parcels are squeezed under heavy packages in transit. Crushed cups trigger immediate customer returns.
3. **Severe Fit Sensitivity:** Bra sizing is bi-dimensional (band size in inches/cm + cup volume A/B/C/D). A mismatch of even 1.5 cm results in customer dissatisfaction and return requests.

---

## 2. CONDITIONAL RETURN PROBABILITY FORMULATION

To prevent double-counting between courier undelivered parcels and post-delivery returns, SellerPilot AI applies conditional probability:

* Total Dispatches: Normalized to $1.0$.
* Courier RTO Rate: $p_{rto} = P(\text{RTO} \mid \text{dispatch})$
* Delivered Rate: $p_{deliv} = 1 - p_{rto}$
* Conditional Customer Return Rate: $p_{cr|deliv} = P(\text{Customer Return} \mid \text{delivered})$
* Effective Customer Return Rate per Dispatch: $p_{cr} = p_{deliv} \times p_{cr|deliv} = (1 - p_{rto}) \times p_{cr|deliv}$
* Effective Retained Net Sale Rate per Dispatch: $p_{net} = p_{deliv} \times (1 - p_{cr|deliv}) = (1 - p_{rto}) \times (1 - p_{cr|deliv})$

---

## 3. MULTI-FACTOR RETURN RISK SCORING ($RS \in [0, 100]$)

$$RS = w_1 F_{\text{category}} + w_2 F_{\text{sizing}} + w_3 F_{\text{bundle}} + w_4 F_{\text{fabric}} + w_5 F_{\text{packaging}}$$

Where weights sum to $1.0$:
$$w_1 = 0.30, \quad w_2 = 0.25, \quad w_3 = 0.20, \quad w_4 = 0.15, \quad w_5 = 0.10$$

### Risk Factor Weights and Values
* **Category Structure ($F_{\text{category}}$):**
  * Non-Padded / Non-Wired Cotton: $15$ | Camisole: $10$ | Cotton Panty: $20$
  * Sports Bra: $25$ | Lightly Padded / T-Shirt Bra: $65$ | Underwired Push-Up: $85$
* **Sizing Granularity ($F_{\text{sizing}}$):**
  * Standard Letter (S/M/L/XL): $20$ | Band Size Only (32, 34, 36): $40$ | Band + Cup (34B, 36C): $80$
* **Multipack Cushion ($F_{\text{bundle}}$):**
  * Pack of 3 or 6: $15$ | Pack of 2: $30$ | Single Unit (Pack of 1): $70$
* **Fabric Durability ($F_{\text{fabric}}$):**
  * Combed Cotton + Spandex (180+ GSM): $15$ | Synthetic / Poly blend: $75$ | Lace / Mesh: $65$
* **Packaging Integrity ($F_{\text{packaging}}$):**
  * Rigid Corrugated Box + Sealed Polybag: $10$ | Standard Polybag + Bubble: $45$ | Thin Courier Bag: $90$

---

## 4. MULTIPACK BILL-OF-MATERIALS (BOM) INVENTORY ARCHITECTURE

Innerwear is frequently bundled into multipacks (e.g., 3-pack of Black, White, Beige). In our relational schema (`docs/05`), the `product_bundles` table manages the relationship between the commercial bundle listing and physical garment SKUs:

```
[ COMMERCIAL LISTING: BRA-COT-3PK-34B ]
       |
       +---> product_bundles (Qty: 1) ---> Physical Variant: BRA-COT-BLK-34B
       +---> product_bundles (Qty: 1) ---> Physical Variant: BRA-COT-WHT-34B
       +---> product_bundles (Qty: 1) ---> Physical Variant: BRA-COT-BEI-34B
```

### Partial Multipack Damage Handling:
* When a customer return is received with 1 damaged/tried-on garment and 2 intact garments:
  * Restock 2 undamaged units into `stock_movements` as `RETURN_RESTOCK`.
  * Write off 1 damaged unit into `stock_movements` as `DAMAGE_WRITEOFF` ($L_{cr} = 0.333$).
  * The pricing engine dynamically models partial damage ($L_{cr} < 1.0$), avoiding over-penalizing whole bundles.
