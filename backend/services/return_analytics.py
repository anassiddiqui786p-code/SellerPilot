"""
SellerPilot AI - Return, RTO & Product Quality Analytics
Strict metric classification with statistically valid denominators:
- Customer Return Rate = Customer Returns / (Delivered Orders + Customer Returns) * 100
- RTO Rate = RTO Orders / Total Dispatched Orders * 100
- Cancellation Rate = Cancelled Orders / Total Orders Placed * 100
Includes low-sample statistical guards (< 5 orders) and quality alerts.
"""

from typing import List, Dict, Any, Optional
from collections import defaultdict
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from backend.models.sales import Order, ReturnRecord
from backend.models.product import Product, ProductVariant


class ReturnAnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def get_return_analytics(
        self,
        product_id: Optional[str] = None,
        category: Optional[str] = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Calculate comprehensive return, RTO and quality metrics."""
        # Query orders
        query = select(Order)
        if product_id:
            query = query.filter(Order.product_id == product_id)
        
        orders = self.db.execute(query).scalars().all()

        total_orders = len(orders)
        dispatched_orders = 0
        delivered_orders = 0
        customer_returns = 0
        rto_orders = 0
        cancelled_orders = 0

        # SKU-level aggregations
        sku_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "sku": "",
            "product_name": "",
            "size": "",
            "color": "",
            "orders": 0,
            "dispatched": 0,
            "delivered": 0,
            "customer_returns": 0,
            "rto": 0,
            "cancelled": 0,
        })

        # Size-level aggregations
        size_stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {
            "dispatched": 0,
            "delivered": 0,
            "customer_returns": 0,
            "rto": 0,
        })

        for o in orders:
            sku = o.variant_sku or "UNKNOWN"
            stat = sku_stats[sku]
            stat["sku"] = sku
            stat["product_name"] = o.product_name
            stat["size"] = o.size or "Free"
            stat["color"] = o.color or "Solid"
            stat["orders"] += 1

            size_key = o.size or "Free"

            if o.order_status == "CANCELLED":
                cancelled_orders += 1
                stat["cancelled"] += 1
                continue

            # If not cancelled, it was dispatched
            dispatched_orders += 1
            stat["dispatched"] += 1
            size_stats[size_key]["dispatched"] += 1

            if o.order_status == "DELIVERED":
                delivered_orders += 1
                stat["delivered"] += 1
                size_stats[size_key]["delivered"] += 1
            elif o.order_status in ("CUSTOMER_RETURN", "CUSTOMER_RETURNED"):
                customer_returns += 1
                stat["customer_returns"] += 1
                size_stats[size_key]["customer_returns"] += 1
            elif o.order_status in ("COURIER_RTO", "RTO"):
                rto_orders += 1
                stat["rto"] += 1
                size_stats[size_key]["rto"] += 1

        # Calculate standard denominators
        delivered_eligible = delivered_orders + customer_returns
        cust_return_rate = round((customer_returns / delivered_eligible * 100), 2) if delivered_eligible > 0 else 0.0
        rto_rate = round((rto_orders / dispatched_orders * 100), 2) if dispatched_orders > 0 else 0.0
        cancel_rate = round((cancelled_orders / total_orders * 100), 2) if total_orders > 0 else 0.0
        combined_non_deliv_rate = round(((rto_orders + customer_returns) / dispatched_orders * 100), 2) if dispatched_orders > 0 else 0.0

        # Query Return Records for reason breakdown
        ret_records = self.db.execute(select(ReturnRecord)).scalars().all()
        reason_counts: Dict[str, int] = defaultdict(int)
        for rr in ret_records:
            cat = rr.reason_category or "OTHER"
            reason_counts[cat] += 1

        # Format reason breakdown
        reasons_list = []
        total_ret_records = sum(reason_counts.values()) or 1
        for cat, count in sorted(reason_counts.items(), key=lambda x: x[1], reverse=True):
            reasons_list.append({
                "reason_category": cat,
                "count": count,
                "percentage": round(count / total_ret_records * 100, 1),
            })

        # SKU breakdown list
        sku_list = []
        alerts = []
        for sku, s in sku_stats.items():
            s_deliv_eligible = s["delivered"] + s["customer_returns"]
            s_cust_rate = round(s["customer_returns"] / s_deliv_eligible * 100, 2) if s_deliv_eligible > 0 else 0.0
            s_rto_rate = round(s["rto"] / s["dispatched"] * 100, 2) if s["dispatched"] > 0 else 0.0

            sku_list.append({
                "sku": s["sku"],
                "product_name": s["product_name"],
                "size": s["size"],
                "color": s["color"],
                "orders": s["orders"],
                "dispatched": s["dispatched"],
                "delivered": s["delivered"],
                "customer_returns": s["customer_returns"],
                "rto": s["rto"],
                "customer_return_rate": s_cust_rate,
                "rto_rate": s_rto_rate,
                "is_low_sample": s["orders"] < 5,
            })

            # Check quality alerts with low-sample guard
            is_low = s["orders"] < 5
            if s_cust_rate > 12.0 and s_deliv_eligible >= 3:
                alerts.append({
                    "alert_type": "HIGH_RETURN_RATE",
                    "severity": "CRITICAL" if s_cust_rate > 20.0 else "WARNING",
                    "entity_name": f"SKU {s['sku']} ({s['size']})",
                    "metric_value": s_cust_rate,
                    "threshold_value": 12.0,
                    "message": f"Customer return rate is {s_cust_rate}% (threshold: 12%). Check sizing chart and fabric specifications.",
                    "sample_size": s["orders"],
                    "is_low_sample": is_low,
                })

            if s_rto_rate > 18.0 and s["dispatched"] >= 3:
                alerts.append({
                    "alert_type": "HIGH_RTO_RATE",
                    "severity": "WARNING",
                    "entity_name": f"SKU {s['sku']}",
                    "metric_value": s_rto_rate,
                    "threshold_value": 18.0,
                    "message": f"Courier RTO rate is {s_rto_rate}% (threshold: 18%). Review pincode deliverability and COD risk.",
                    "sample_size": s["orders"],
                    "is_low_sample": is_low,
                })

        # Size breakdown list
        size_list = []
        for sz, data in size_stats.items():
            deliv_el = data["delivered"] + data["customer_returns"]
            ret_rt = round(data["customer_returns"] / deliv_el * 100, 2) if deliv_el > 0 else 0.0
            rto_rt = round(data["rto"] / data["dispatched"] * 100, 2) if data["dispatched"] > 0 else 0.0
            size_list.append({
                "size": sz,
                "dispatched": data["dispatched"],
                "delivered": data["delivered"],
                "returns": data["customer_returns"],
                "rto": data["rto"],
                "customer_return_rate": ret_rt,
                "rto_rate": rto_rt,
            })

        low_sample_warning = None
        if total_orders > 0 and total_orders < 10:
            low_sample_warning = "Total orders in this period are under 10. Percentage rates should be interpreted with caution until larger volume is recorded."

        return {
            "customer_return_rate": cust_return_rate,
            "rto_rate": rto_rate,
            "cancellation_rate": cancel_rate,
            "combined_non_delivery_rate": combined_non_deliv_rate,
            "total_delivered_eligible": delivered_eligible,
            "total_dispatched_orders": dispatched_orders,
            "total_customer_returns": customer_returns,
            "total_rto": rto_orders,
            "total_cancellations": cancelled_orders,
            "return_reasons_breakdown": reasons_list,
            "sku_breakdown": sorted(sku_list, key=lambda x: x["customer_return_rate"], reverse=True),
            "size_breakdown": sorted(size_list, key=lambda x: x["customer_return_rate"], reverse=True),
            "quality_alerts": alerts,
            "low_sample_warning": low_sample_warning,
        }
