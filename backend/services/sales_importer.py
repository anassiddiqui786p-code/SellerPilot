import os
import csv
import json
import uuid
from datetime import datetime, date, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.config import settings
from backend.core.logging import logger
from backend.models.base import utc_now
from backend.models.sales import (
    SalesImportBatch,
    ImportedSalesRecord,
    Order,
    OrderEvent,
    SettlementRecord,
    SettlementLineItem,
    ReturnRecord,
    AdReportRecord,
)
from backend.models.product import Product, ProductVariant, ProductBundle
from backend.models.inventory import StockMovement
from backend.services.inventory_service import InventoryService

# Directory for temporary import preview caching
IMPORT_TEMP_DIR = settings.DATA_DIR / "temp_imports"
IMPORT_TEMP_DIR.mkdir(parents=True, exist_ok=True)

# Common column name dictionaries for Meesho and Indian marketplace reports
COLUMN_ALIASES: Dict[str, List[str]] = {
    "sub_order_id": ["sub_order_id", "sub order id", "sub_order_no", "sub order no", "suborderno", "suborder id", "order_id", "order id", "order no", "order number"],
    "order_id": ["master_order_id", "parent_order_id", "order_id", "order id"],
    "order_date": ["order_date", "order date", "order creation date", "created date", "date", "order_placed_date"],
    "variant_sku": ["sku", "product sku", "variant sku", "supplier sku", "sku code", "merchant sku", "item sku"],
    "product_name": ["product_name", "product name", "item name", "title", "product title", "product description"],
    "quantity": ["quantity", "qty", "units", "pieces", "order quantity"],
    "selling_price": ["selling_price", "selling price", "product price", "order amount", "total price", "amount", "item price", "price"],
    "order_status": ["order_status", "order status", "status", "current status", "sub_order_status"],
    "customer_state": ["customer_state", "customer state", "state", "shipping state", "delivery state", "buyer state"],
    "payment_mode": ["payment_mode", "payment mode", "payment type", "payment method", "payment"],
    "size": ["size", "product size", "variation size"],
    "color": ["color", "colour", "product color"],
    "dispatch_date": ["dispatch_date", "dispatch date", "shipped date", "shipping date"],
    "delivery_date": ["delivery_date", "delivery date", "delivered date"],
    "settlement_id": ["settlement_id", "settlement id", "payout id", "reference id", "settlement ref", "settlement reference"],
    "bank_reference": ["bank_reference", "bank ref", "bank reference", "utr", "utr no", "neft reference", "transaction id"],
    "gross_amount": ["gross_amount", "gross amount", "order total", "gross sale", "customer paid"],
    "forward_shipping_deducted": ["forward_shipping_deducted", "forward shipping fee", "shipping fee", "shipping charge", "courier fee", "forward shipping", "shipping deduction"],
    "reverse_shipping_deducted": ["reverse_shipping_deducted", "reverse shipping fee", "return shipping", "rto fee", "reverse shipping"],
    "marketplace_adjustments": ["marketplace_adjustments", "adjustments", "waivers", "compensation", "marketplace fee", "other charges"],
    "refund_amount": ["refund_amount", "refund", "refunds", "customer refund"],
    "tcs_deducted": ["tcs_deducted", "tcs", "gst tcs", "tcs amount", "tcs_amount"],
    "tds_deducted": ["tds_deducted", "tds", "it tds", "tds amount", "tds_amount", "section 194o", "section 393"],
    "net_amount": ["net_amount", "net payout", "payout amount", "net payable", "final payout", "settlement amount", "bank payout"],
    "return_type": ["return_type", "return type", "type of return", "return / rto", "rto / return", "return or rto"],
    "return_reason_raw": ["return_reason", "return reason", "reason", "customer comment", "return sub reason", "comments"],
    "item_condition": ["condition", "item condition", "product condition", "qc status", "condition received"],
    "campaign_id": ["campaign_id", "campaign id", "ad campaign id"],
    "campaign_name": ["campaign_name", "campaign name", "ad name"],
    "spend": ["spend", "ad spend", "cost", "advertising spend", "total spend"],
    "attributed_sales": ["attributed_sales", "sales", "revenue", "attributed revenue", "ad revenue"],
    "clicks": ["clicks", "ad clicks"],
    "impressions": ["impressions", "views"],
    "conversions": ["conversions", "orders", "ad orders"],
}

def sanitize_cell_value(val: Any) -> Any:
    """Protects against spreadsheet formula injection (=, +, -, @, \t, \r)."""
    if isinstance(val, str):
        val_strip = val.strip()
        if val_strip and val_strip[0] in ("=", "+", "-", "@", "\t", "\r"):
            return "'" + val_strip
        return val_strip
    return val

def normalize_header(h: str) -> str:
    """Normalizes header string for comparison."""
    if not h:
        return ""
    clean = str(h).strip().lower().replace("_", " ").replace("-", " ")
    return " ".join(clean.split())

def detect_column_mappings(file_headers: List[str]) -> Tuple[Dict[str, str], str]:
    """
    Auto-detects column mappings and best-fit report type based on header similarity.
    Returns (mapping_dict: standard_key -> file_header, detected_report_type).
    """
    mapping: Dict[str, str] = {}
    normalized_headers = {normalize_header(h): h for h in file_headers if h}

    order_score = 0
    settlement_score = 0
    return_score = 0
    ad_score = 0

    for standard_col, aliases in COLUMN_ALIASES.items():
        matched_header = None
        for alias in aliases:
            norm_alias = normalize_header(alias)
            if norm_alias in normalized_headers:
                matched_header = normalized_headers[norm_alias]
                break
            # Partial substring matching
            for norm_h, orig_h in normalized_headers.items():
                if norm_alias == norm_h or (len(norm_alias) >= 5 and norm_alias in norm_h):
                    matched_header = orig_h
                    break
            if matched_header:
                break

        if matched_header:
            mapping[standard_col] = matched_header
            # Weight scores for report type detection
            if standard_col in ("sub_order_id", "selling_price", "order_status", "variant_sku"):
                order_score += 2
            if standard_col in ("settlement_id", "net_amount", "tcs_deducted", "tds_deducted", "bank_reference"):
                settlement_score += 3
            if standard_col in ("return_type", "return_reason_raw", "item_condition"):
                return_score += 3
            if standard_col in ("campaign_id", "spend", "clicks", "impressions"):
                ad_score += 3

    # Determine report type
    scores = {
        "ORDERS": order_score,
        "SETTLEMENTS": settlement_score,
        "RETURNS": return_score,
        "ADVERTISING": ad_score,
    }
    detected_type = max(scores, key=scores.get)
    if scores[detected_type] == 0:
        detected_type = "ORDERS" # default fallback

    return mapping, detected_type

def parse_date_safe(val: Any) -> Optional[date]:
    """Safely parses multiple date formats commonly found in Meesho reports."""
    if not val:
        return None
    if isinstance(val, (date, datetime)):
        return val.date() if isinstance(val, datetime) else val
    
    val_str = str(val).strip()
    if not val_str or val_str.lower() in ("nan", "null", "none", "n/a"):
        return None

    formats = [
        "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y",
        "%Y/%m/%d", "%d-%b-%Y", "%d %b %Y", "%Y-%m-%d %H:%M:%S",
        "%d-%m-%Y %H:%M:%S", "%d/%m/%Y %H:%M:%S"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(val_str.split(".")[0], fmt).date()
        except ValueError:
            continue
    return None

def parse_float_safe(val: Any, default: float = 0.0) -> float:
    """Safely parses numeric currency strings with commas, currency symbols, and spaces."""
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val)
    val_str = str(val).strip().replace("₹", "").replace("Rs.", "").replace("Rs", "").replace(",", "").strip()
    try:
        return float(val_str)
    except ValueError:
        return default

class SalesDataImporter:
    """
    Production-grade, memory-conscious sales data ingestion service.
    Supports CSV and XLSX formats, previews with column mapping, duplicate detection,
    raw immutable preservation, and automatic inventory synchronization.
    """

    def __init__(self, db: Session):
        self.db = db

    def read_file_rows(self, file_path: Path, max_rows: Optional[int] = None) -> Tuple[List[str], List[Dict[str, Any]]]:
        """Reads headers and rows safely from CSV or XLSX."""
        file_path = Path(file_path)
        suffix = file_path.suffix.lower()
        headers: List[str] = []
        rows: List[Dict[str, Any]] = []

        if suffix in (".csv", ".txt"):
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                # Sniff dialect or default to comma
                sample = f.read(4096)
                f.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample)
                except Exception:
                    dialect = csv.excel
                
                reader = csv.DictReader(f, dialect=dialect)
                headers = reader.fieldnames or []
                for i, r in enumerate(reader):
                    rows.append({k: sanitize_cell_value(v) for k, v in r.items() if k})
                    if max_rows and len(rows) >= max_rows:
                        break

        elif suffix in (".xlsx", ".xlsm"):
            import openpyxl
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            sheet = wb.active
            first = True
            for r in sheet.iter_rows(values_only=True):
                if first:
                    headers = [str(c).strip() for c in r if c is not None]
                    first = False
                    continue
                if not any(r):
                    continue
                row_dict = {}
                for idx, col_name in enumerate(headers):
                    if idx < len(r):
                        row_dict[col_name] = sanitize_cell_value(r[idx])
                rows.append(row_dict)
                if max_rows and len(rows) >= max_rows:
                    break
            wb.close()
        else:
            raise ValueError(f"Unsupported file format '{suffix}'. Please upload CSV or XLSX.")

        return headers, rows

    def generate_preview(
        self,
        file_path: Path,
        filename: Optional[str] = None,
        file_name: Optional[str] = None,
        requested_type: Optional[str] = None,
        user_mapping: Optional[Dict[str, str]] = None,
        forced_report_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Parses uploaded file, analyzes columns, checks for duplicates, and creates preview token.
        """
        fname = filename or file_name or (file_path.name if isinstance(file_path, Path) else os.path.basename(str(file_path)))
        headers, sample_rows = self.read_file_rows(file_path, max_rows=100)
        auto_mappings, detected_type = detect_column_mappings(headers)
        if user_mapping:
            auto_mappings.update(user_mapping)
        active_type = forced_report_type or requested_type or detected_type

        # Count total rows memory-safely
        total_rows = len(sample_rows)
        if len(sample_rows) == 100:
            # Estimate or count full
            _, all_rows = self.read_file_rows(file_path)
            total_rows = len(all_rows)

        # Invert mapping to find mapped standard fields
        mapped_standard_cols = set(auto_mappings.keys())
        missing_required = []
        if active_type == "ORDERS":
            for req in ["sub_order_id", "selling_price"]:
                if req not in mapped_standard_cols:
                    missing_required.append(req)
        elif active_type == "SETTLEMENTS":
            for req in ["net_amount"]:
                if req not in mapped_standard_cols:
                    missing_required.append(req)
        elif active_type == "RETURNS":
            for req in ["sub_order_id"]:
                if req not in mapped_standard_cols:
                    missing_required.append(req)

        # Check existing duplicates in sample
        sub_order_col = auto_mappings.get("sub_order_id")
        duplicate_count = 0
        unmatched_skus = set()
        error_preview = []

        existing_sub_order_ids = set()
        if sub_order_col:
            sample_ids = [str(r.get(sub_order_col)).strip() for r in sample_rows if r.get(sub_order_col)]
            if sample_ids:
                matches = self.db.execute(select(Order.sub_order_id).where(Order.sub_order_id.in_(sample_ids))).scalars().all()
                existing_sub_order_ids = set(matches)

        sku_col = auto_mappings.get("variant_sku")
        known_skus = set()
        if sku_col:
            known_skus = set(self.db.execute(select(ProductVariant.variant_sku)).scalars().all())

        valid_rows = 0
        invalid_rows = 0

        for idx, r in enumerate(sample_rows[:50]):
            row_errors = []
            if sub_order_col:
                val = str(r.get(sub_order_col, "")).strip()
                if not val:
                    row_errors.append("Missing Sub-Order ID")
                elif val in existing_sub_order_ids:
                    duplicate_count += 1
            if sku_col:
                val_sku = str(r.get(sku_col, "")).strip()
                if val_sku and val_sku not in known_skus:
                    unmatched_skus.add(val_sku)

            if row_errors:
                invalid_rows += 1
                error_preview.append({"row": idx + 1, "errors": row_errors, "sample": r})
            else:
                valid_rows += 1

        unrecognized = [h for h in headers if h not in auto_mappings.values()]

        # Generate preview token and cache temp file
        preview_token = uuid.uuid4().hex
        token_meta = {
            "file_path": str(file_path),
            "file_name": fname,
            "detected_type": active_type,
            "headers": headers,
            "suggested_mappings": auto_mappings,
        }
        with open(IMPORT_TEMP_DIR / f"{preview_token}.json", "w") as f:
            json.dump(token_meta, f)

        return {
            "file_name": fname,
            "report_type": active_type,
            "total_rows": total_rows,
            "valid_rows": valid_rows,
            "invalid_rows": invalid_rows,
            "duplicate_rows": duplicate_count,
            "unmatched_skus": list(unmatched_skus)[:10],
            "missing_required_fields": missing_required,
            "unrecognized_columns": unrecognized[:10],
            "detected_columns": headers,
            "suggested_mappings": auto_mappings,
            "sample_rows": sample_rows[:5],
            "error_preview": error_preview[:5],
            "preview_token": preview_token,
        }

    def execute_import(self, preview_token: str, report_type: str, column_mapping: Dict[str, str]) -> SalesImportBatch:
        """
        Executes normalized import from cached preview file with transaction safety,
        raw record preservation, idempotency, and inventory sync.
        """
        token_file = IMPORT_TEMP_DIR / f"{preview_token}.json"
        if not token_file.exists():
            raise ValueError("Import session expired or invalid. Please re-upload the file.")

        with open(token_file, "r") as f:
            meta = json.load(f)

        file_path = Path(meta["file_path"])
        file_name = meta["file_name"]
        file_type = file_path.suffix.upper().replace(".", "")

        _, all_rows = self.read_file_rows(file_path)

        batch_number = f"IMP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        batch = SalesImportBatch(
            batch_number=batch_number,
            file_name=file_name,
            file_type=file_type,
            report_type=report_type,
            total_rows=len(all_rows),
            column_mapping=column_mapping,
            raw_file_path=str(file_path),
        )
        self.db.add(batch)
        self.db.flush()

        # Cache known SKUs and Products for fast lookup
        variants = self.db.execute(select(ProductVariant)).scalars().all()
        sku_to_variant: Dict[str, ProductVariant] = {v.variant_sku: v for v in variants}

        imported_count = 0
        duplicate_count = 0
        error_count = 0
        row_errors: List[Dict[str, Any]] = []

        # Helper to extract value by standard key
        def get_val(r: Dict[str, Any], std_key: str, default: Any = None) -> Any:
            mapped_header = column_mapping.get(std_key)
            if mapped_header and mapped_header in r:
                return r[mapped_header]
            return default

        # Execute processing by report type
        if report_type == "ORDERS":
            for idx, r in enumerate(all_rows):
                raw_record = ImportedSalesRecord(
                    batch_id=batch.id,
                    row_index=idx + 1,
                    raw_data=r,
                )
                self.db.add(raw_record)

                sub_order_id = str(get_val(r, "sub_order_id", "")).strip()
                if not sub_order_id:
                    error_count += 1
                    raw_record.status = "ERROR"
                    raw_record.error_message = "Missing sub_order_id"
                    row_errors.append({"row": idx + 1, "error": "Missing sub_order_id"})
                    continue

                # Idempotency / Duplicate Check
                existing_order = self.db.execute(select(Order).filter_by(sub_order_id=sub_order_id)).scalar_one_or_none()
                if existing_order:
                    duplicate_count += 1
                    raw_record.status = "DUPLICATE"
                    continue

                price = parse_float_safe(get_val(r, "selling_price"), 0.0)
                qty = int(parse_float_safe(get_val(r, "quantity"), 1))
                ord_date = parse_date_safe(get_val(r, "order_date")) or date.today()
                status_raw = str(get_val(r, "order_status", "DELIVERED")).strip().upper()

                # Normalize order status
                if "DELIVER" in status_raw and "OUT" not in status_raw:
                    norm_status = "DELIVERED"
                elif "RTO" in status_raw:
                    norm_status = "COURIER_RTO"
                elif "RETURN" in status_raw:
                    norm_status = "CUSTOMER_RETURNED"
                elif "CANCEL" in status_raw:
                    norm_status = "CANCELLED"
                elif "SHIP" in status_raw:
                    norm_status = "SHIPPED"
                else:
                    norm_status = "PENDING"

                sku = str(get_val(r, "variant_sku", "")).strip()
                variant = sku_to_variant.get(sku)
                prod = variant.product if variant else None

                purchase_cost = (prod.purchase_cost if prod else 35.0) * qty
                fwd_ship = 65.0
                # Tax-aware profit calculation: separate output GST (5%) from base revenue and logistics ITC (18%)
                gst_apparel = round(price - (price / 1.05), 2) if (norm_status == "DELIVERED" and price > 0) else 0.0
                base_revenue = round(price - gst_apparel, 2) if norm_status == "DELIVERED" else 0.0
                net_fwd_ship = round(fwd_ship / 1.18, 2)
                packaging_ad_est = 15.0

                realized_rev = price if norm_status == "DELIVERED" else 0.0
                est_profit = round(base_revenue - purchase_cost - net_fwd_ship - packaging_ad_est, 2) if norm_status == "DELIVERED" else round(-net_fwd_ship - packaging_ad_est, 2)

                order_entry = Order(
                    batch_id=batch.id,
                    sub_order_id=sub_order_id,
                    order_id=str(get_val(r, "order_id", sub_order_id)).strip(),
                    product_id=prod.id if prod else None,
                    variant_sku=sku or None,
                    product_name=str(get_val(r, "product_name", prod.title if prod else "Marketplace Garment")),
                    quantity=qty,
                    order_date=ord_date,
                    dispatch_date=parse_date_safe(get_val(r, "dispatch_date")),
                    delivery_date=parse_date_safe(get_val(r, "delivery_date")),
                    customer_state=str(get_val(r, "customer_state", "Other")),
                    payment_mode=str(get_val(r, "payment_mode", "COD")).upper(),
                    order_status=norm_status,
                    selling_price=price,
                    size=str(get_val(r, "size", variant.size if variant else "Free Size")),
                    color=str(get_val(r, "color", variant.color if variant else "Solid")),
                    purchase_cost=purchase_cost,
                    forward_shipping_fee=fwd_ship,
                    realized_revenue=realized_rev,
                    estimated_profit=est_profit,
                )
                self.db.add(order_entry)
                imported_count += 1
                raw_record.status = "PROCESSED"

                # Atomic Inventory Deduction Integration (Phase 3 BOM compatibility)
                if prod and norm_status in ("DELIVERED", "SHIPPED"):
                    self._sync_order_inventory_deduction(prod, variant, qty, sub_order_id)

        elif report_type == "SETTLEMENTS":
            # Group rows by settlement_id / bank_reference
            for idx, r in enumerate(all_rows):
                raw_record = ImportedSalesRecord(
                    batch_id=batch.id,
                    row_index=idx + 1,
                    raw_data=r,
                )
                self.db.add(raw_record)

                sub_order_id = str(get_val(r, "sub_order_id", "")).strip()
                settlement_ref = str(get_val(r, "settlement_id", "")).strip() or str(get_val(r, "bank_reference", "")).strip()
                net_amt = parse_float_safe(get_val(r, "net_amount"), 0.0)

                if not settlement_ref:
                    settlement_ref = f"SETTLE-{datetime.now(timezone.utc).strftime('%Y%m%d')}"

                # Ensure settlement record parent exists
                settle_rec = self.db.execute(select(SettlementRecord).filter_by(bank_reference=settlement_ref)).scalar_one_or_none()
                if not settle_rec:
                    settle_rec = SettlementRecord(
                        batch_id=batch.id,
                        settlement_id=settlement_ref,
                        settlement_date=parse_date_safe(get_val(r, "order_date")) or date.today(),
                        bank_reference=settlement_ref,
                        total_deposited=0.0,
                    )
                    self.db.add(settle_rec)
                    self.db.flush()

                # Check duplicate line item
                if sub_order_id:
                    dup_item = self.db.execute(
                        select(SettlementLineItem).filter_by(settlement_id=settle_rec.id, sub_order_id=sub_order_id)
                    ).scalar_one_or_none()
                    if dup_item:
                        duplicate_count += 1
                        raw_record.status = "DUPLICATE"
                        continue

                gross = parse_float_safe(get_val(r, "gross_amount"), net_amt)
                fwd_ship = parse_float_safe(get_val(r, "forward_shipping_deducted"), 65.0)
                rev_ship = parse_float_safe(get_val(r, "reverse_shipping_deducted"), 0.0)
                adjustments = parse_float_safe(get_val(r, "marketplace_adjustments"), 0.0)
                refund = parse_float_safe(get_val(r, "refund_amount"), 0.0)
                other = parse_float_safe(get_val(r, "other_deductions"), 0.0)
                tcs = parse_float_safe(get_val(r, "tcs_deducted"), round(gross * 0.005, 2))
                tds = parse_float_safe(get_val(r, "tds_deducted"), round(gross * 0.001, 2))

                # Expected calculation comparison from Phase 3:
                # Expected payout = Gross - Forward Shipping - TCS - TDS
                expected_payout = round(gross - fwd_ship - tcs - tds, 2)
                variance = round(net_amt - expected_payout, 2)

                if variance == 0.0:
                    recon_status = "MATCHED"
                elif abs(variance) <= 1.0:
                    recon_status = "MATCHED_ROUNDING"
                elif variance < -1.0:
                    recon_status = "UNDERPAID"
                else:
                    recon_status = "OVERPAID"

                line_item = SettlementLineItem(
                    settlement_id=settle_rec.id,
                    sub_order_id=sub_order_id or None,
                    transaction_date=parse_date_safe(get_val(r, "order_date")),
                    gross_amount=gross,
                    forward_shipping_deducted=fwd_ship,
                    reverse_shipping_deducted=rev_ship,
                    marketplace_adjustments=adjustments,
                    refund_amount=refund,
                    other_deductions=other,
                    tcs_deducted=tcs,
                    tds_deducted=tds,
                    net_amount=net_amt,
                    expected_net_amount=expected_payout,
                    variance=variance,
                    reconciliation_status=recon_status,
                    dispute_status="VERIFIED" if recon_status in ("MATCHED", "MATCHED_ROUNDING") else "PENDING_INVESTIGATION",
                )
                self.db.add(line_item)
                settle_rec.total_deposited = round(settle_rec.total_deposited + net_amt, 2)
                settle_rec.total_shipping_deductions = round(settle_rec.total_shipping_deductions + fwd_ship + rev_ship, 2)
                settle_rec.total_adjustments = round(settle_rec.total_adjustments + adjustments + other, 2)
                settle_rec.total_tcs = round(settle_rec.total_tcs + tcs, 2)
                settle_rec.total_tds = round(settle_rec.total_tds + tds, 2)

                # Link back to Order actual payout if exists
                if sub_order_id:
                    matched_order = self.db.execute(select(Order).filter_by(sub_order_id=sub_order_id)).scalar_one_or_none()
                    if matched_order:
                        matched_order.actual_settlement_amount = net_amt

                imported_count += 1
                raw_record.status = "PROCESSED"

        elif report_type == "RETURNS":
            for idx, r in enumerate(all_rows):
                raw_record = ImportedSalesRecord(
                    batch_id=batch.id,
                    row_index=idx + 1,
                    raw_data=r,
                )
                self.db.add(raw_record)

                sub_order_id = str(get_val(r, "sub_order_id", "")).strip()
                ret_type_raw = str(get_val(r, "return_type", "CUSTOMER_RETURN")).strip().upper()
                norm_ret_type = "COURIER_RTO" if "RTO" in ret_type_raw else "CANCELLATION" if "CANCEL" in ret_type_raw else "CUSTOMER_RETURN"

                if not sub_order_id:
                    error_count += 1
                    raw_record.status = "ERROR"
                    raw_record.error_message = "Missing sub_order_id in return record"
                    continue

                # Duplicate check
                dup_ret = self.db.execute(select(ReturnRecord).filter_by(sub_order_id=sub_order_id, return_type=norm_ret_type)).scalar_one_or_none()
                if dup_ret:
                    duplicate_count += 1
                    raw_record.status = "DUPLICATE"
                    continue

                reason_raw = str(get_val(r, "return_reason_raw", "Unspecified")).strip()
                reason_cat = self._categorize_return_reason(reason_raw)
                cond_raw = str(get_val(r, "item_condition", "SELLABLE" if norm_ret_type == "COURIER_RTO" else "UNKNOWN")).upper()
                norm_cond = "SELLABLE" if "SELL" in cond_raw or norm_ret_type == "COURIER_RTO" else "DAMAGED" if "DAM" in cond_raw or "DEF" in cond_raw else "UNKNOWN"

                sku = str(get_val(r, "variant_sku", "")).strip()
                variant = sku_to_variant.get(sku)
                prod = variant.product if variant else None

                ret_rec = ReturnRecord(
                    batch_id=batch.id,
                    sub_order_id=sub_order_id,
                    variant_sku=sku or None,
                    product_id=prod.id if prod else None,
                    return_type=norm_ret_type,
                    return_date=parse_date_safe(get_val(r, "order_date")) or date.today(),
                    return_reason_raw=reason_raw,
                    return_reason_category=reason_cat,
                    refund_amount=parse_float_safe(get_val(r, "refund_amount"), 0.0),
                    reverse_shipping_fee=parse_float_safe(get_val(r, "reverse_shipping_deducted"), 0.0 if norm_ret_type == "COURIER_RTO" else 60.0),
                    item_condition=norm_cond,
                )
                self.db.add(ret_rec)

                # Update Order status if found
                matched_order = self.db.execute(select(Order).filter_by(sub_order_id=sub_order_id)).scalar_one_or_none()
                if matched_order:
                    matched_order.order_status = norm_ret_type
                    matched_order.realized_revenue = 0.0

                imported_count += 1
                raw_record.status = "PROCESSED"

        elif report_type == "ADVERTISING":
            for idx, r in enumerate(all_rows):
                raw_record = ImportedSalesRecord(
                    batch_id=batch.id,
                    row_index=idx + 1,
                    raw_data=r,
                )
                self.db.add(raw_record)

                camp_id = str(get_val(r, "campaign_id", f"CAMP-{idx+1}")).strip()
                rep_date = parse_date_safe(get_val(r, "order_date")) or date.today()

                ad_entry = AdReportRecord(
                    batch_id=batch.id,
                    campaign_id=camp_id,
                    campaign_name=str(get_val(r, "campaign_name", "General Innerwear Ads")).strip(),
                    report_date=rep_date,
                    spend=parse_float_safe(get_val(r, "spend"), 0.0),
                    attributed_sales=parse_float_safe(get_val(r, "attributed_sales"), 0.0),
                    clicks=int(parse_float_safe(get_val(r, "clicks"), 0)),
                    impressions=int(parse_float_safe(get_val(r, "impressions"), 0)),
                    conversions=int(parse_float_safe(get_val(r, "conversions"), 0)),
                )
                self.db.add(ad_entry)
                imported_count += 1
                raw_record.status = "PROCESSED"

        batch.imported_rows = imported_count
        batch.duplicate_rows = duplicate_count
        batch.error_rows = error_count
        batch.valid_rows = imported_count
        batch.status = "COMPLETED" if error_count == 0 else "PARTIAL" if imported_count > 0 else "FAILED"
        batch.error_summary = row_errors[:50]

        self.db.commit()
        logger.info(f"Successfully processed import batch {batch_number}: {imported_count} imported, {duplicate_count} duplicates, {error_count} errors.")

        # Cleanup preview temp file
        if token_file.exists():
            os.remove(token_file)

        return batch

    def _categorize_return_reason(self, raw: str) -> str:
        """Classifies freeform customer return text into actionable categories."""
        text = raw.lower()
        if "small" in text or "tight" in text or "little" in text:
            return "SIZE_TOO_SMALL"
        if "large" in text or "loose" in text or "big" in text:
            return "SIZE_TOO_LARGE"
        if "fit" in text or "cut" in text or "uncomfortable" in text or "coverage" in text:
            return "FIT_ISSUE"
        if "fabric" in text or "cloth" in text or "material" in text or "quality" in text or "thin" in text or "rough" in text:
            return "FABRIC_QUALITY"
        if "elastic" in text or "stitching" in text or "seam" in text or "tear" in text or "torn" in text:
            return "STITCHING_ELASTIC"
        if "color" in text or "colour" in text or "shade" in text:
            return "COLOR_MISMATCH"
        if "wrong" in text or "different" in text or "incorrect" in text:
            return "WRONG_ITEM"
        if "pack" in text or "piece" in text or "missing item" in text or "missing piece" in text:
            return "MULTIPACK_MISMATCH"
        if "damage" in text or "box" in text or "package" in text or "packet" in text:
            return "TRANSIT_DAMAGE"
        return "OTHER"

    def _sync_order_inventory_deduction(self, product: Product, variant: Optional[ProductVariant], qty: int, order_id: str):
        """Deducts physical inventory safely for imported orders, respecting Phase 3 BOM."""
        ref_id = f"ORDER-{order_id}"
        # Check idempotency: did we already record stock movement for this order?
        existing_mov = self.db.execute(select(StockMovement).filter_by(reference_id=ref_id)).first()
        if existing_mov:
            return

        inv_service = InventoryService(self.db)
        try:
            # Check if multipack bundle exists
            bundles = self.db.execute(select(ProductBundle).filter_by(bundle_product_id=product.id)).scalars().all()
            if bundles:
                inv_service.deduct_stock_for_sale(product.id, packs_sold=qty, order_reference=ref_id)
            elif variant:
                # Deduct direct variant
                variant.stock_quantity = max(0, variant.stock_quantity - qty)
                movement = StockMovement(
                    variant_id=variant.id,
                    movement_type="DISPATCH",
                    quantity=-qty,
                    reference_id=ref_id,
                    notes=f"Dispatched via Meesho Order {order_id}"
                )
                self.db.add(movement)
        except Exception as e:
            logger.warning(f"Inventory sync notice for order {order_id}: {e}")
