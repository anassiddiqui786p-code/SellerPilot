"""
Statutory Direct & Indirect Tax Compliance Module for Indian E-Commerce.
Enforces statutory citations, effective dates, and recoverable balance sheet credit distinctions.
"""
from datetime import date
from typing import Dict, Any, Optional

INCOME_TAX_ACT_2025_EFFECTIVE_DATE = date(2026, 4, 1)

def get_it_tds_statutory_details(tx_date: Optional[date] = None) -> Dict[str, Any]:
    """
    Returns statutory citation and parameters for Income Tax TDS on e-commerce participants:
    - Transactions on or after 1 April 2026: Section 393(1), Table 8(v), of the Income-tax Act, 2025.
    - Historical transactions before 1 April 2026: Section 194-O of the Income-tax Act, 1961.
    TDS is an advance tax credit (balance sheet asset), not an operating expense.
    """
    target_date = tx_date or date.today()
    if target_date >= INCOME_TAX_ACT_2025_EFFECTIVE_DATE:
        return {
            "section": "Section 393(1), Table 8(v)",
            "act": "Income-tax Act, 2025",
            "statutory_code": "IT_TDS_SEC_393_1_TAB_8V",
            "statutory_name": "Income Tax TDS Sec 393(1) Table 8(v) (Income-tax Act, 2025)",
            "full_citation": "Section 393(1), Table 8(v), of the Income-tax Act, 2025",
            "default_rate": 0.0010,  # 0.1% configurable
            "effective_date": date(2026, 4, 1),
            "is_historical": False,
            "is_recoverable_credit": True,
            "credit_type": "Advance Income Tax Credit (Form 26AS / AIS)",
            "description": "TDS deducted by marketplace at 0.1% on gross amount of sales to e-commerce participants under Section 393(1), Table 8(v), Income-tax Act, 2025."
        }
    else:
        return {
            "section": "Section 194-O",
            "act": "Income-tax Act, 1961",
            "statutory_code": "IT_TDS_194O",
            "statutory_name": "Income Tax TDS Sec 194-O (Income-tax Act, 1961)",
            "full_citation": "Section 194-O of the Income-tax Act, 1961 (as amended by Finance (No. 2) Act, 2024)",
            "default_rate": 0.0010,  # 0.1% effective 1 Oct 2024
            "effective_date": date(2024, 10, 1),
            "is_historical": True,
            "is_recoverable_credit": True,
            "credit_type": "Advance Income Tax Credit (Form 26AS)",
            "description": "Historical TDS deducted by marketplace under Section 194-O prior to 1 April 2026."
        }

def get_gst_tcs_statutory_details() -> Dict[str, Any]:
    """
    Returns statutory citation and parameters for GST TCS under Section 52 of CGST Act:
    - Rate: 0.5% (CBIC Notification No. 15/2024-Central Tax effective 10 July 2024)
    TCS is an electronic cash ledger tax credit (balance sheet asset), not an operating expense.
    """
    return {
        "section": "Section 52",
        "act": "Central Goods and Services Tax Act, 2017",
        "statutory_code": "GST_TCS",
        "statutory_name": "GST Tax Collected at Source",
        "full_citation": "Section 52 CGST Act read with CBIC Notification No. 15/2024-Central Tax",
        "default_rate": 0.0050,  # 0.5%
        "effective_date": date(2024, 7, 10),
        "is_recoverable_credit": True,
        "credit_type": "GST Electronic Cash Ledger Credit (Section 52(7) CGST Act / Form GSTR-8)",
        "description": "TCS deducted by e-commerce operator at 0.5% under Section 52 CGST Act, credited to the supplier's GST Electronic Cash Ledger upon filing Form GSTR-8. Balance sheet recoverable asset, NOT GSTR-2B Input Tax Credit."
    }
