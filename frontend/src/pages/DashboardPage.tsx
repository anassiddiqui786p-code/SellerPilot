import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Product } from "../types/product";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import {
  Package,
  IndianRupee,
  TrendingUp,
  PlusCircle,
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  RotateCcw,
  ShieldCheck,
  Activity,
  AlertTriangle
} from "lucide-react";

interface DashboardProps {
  onNavigate: (tab: any) => void;
}

export const DashboardPage: React.FC<DashboardProps> = ({ onNavigate }) => {
  const [products, setProducts] = useState<Product[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [checklist, setChecklist] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [ackingId, setAckingId] = useState<string | null>(null);

  const loadData = async () => {
    try {
      const [prods, summ, chk] = await Promise.all([
        api.getProducts().catch(() => []),
        api.getDashboardSummary().catch(() => null),
        api.getDailyChecklist().catch(() => null)
      ]);
      setProducts(prods);
      setSummary(summ);
      setChecklist(chk);
    } catch (err) {
      console.error("Dashboard failed to load live data", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleAcknowledge = async (itemId: string) => {
    setAckingId(itemId);
    try {
      await api.acknowledgeChecklistItem(itemId);
      await loadData();
    } catch (err) {
      console.error("Failed to acknowledge item", err);
    } finally {
      setAckingId(null);
    }
  };

  const handleResetChecklist = async () => {
    try {
      await api.resetChecklist();
      await loadData();
    } catch (err) {
      console.error("Failed to reset checklist", err);
    }
  };

  const totalProducts = summary?.products?.total ?? products.length;
  const activeProducts = summary?.products?.active ?? products.filter((p) => p.status === "ACTIVE").length;
  const draftProducts = summary?.products?.draft ?? products.filter((p) => p.status === "DRAFT").length;
  const totalVariants = summary?.products?.total_variants ?? products.reduce((acc, p) => acc + (p.variants?.length || 0), 0);
  const totalInventoryValue = summary?.inventory?.total_valuation ?? products.reduce((acc, p) => {
    const stockSum = p.variants ? p.variants.reduce((vAcc, v) => vAcc + (v.stock_quantity || 0), 0) : 0;
    return acc + (p.purchase_cost * stockSum);
  }, 0);

  const pendingTasks = checklist?.tasks?.filter((t: any) => !t.is_acknowledged) || [];

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-blue-950 rounded-2xl p-6 text-white shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-semibold text-blue-400 uppercase tracking-wider">
              Private Seller Intelligence • Version 1.0
            </span>
            <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
              ● Localhost Active
            </span>
          </div>
          <h2 className="text-xl font-bold tracking-tight">
            SellerPilot AI Operations Command Center
          </h2>
          <p className="text-sm text-slate-300 mt-1 max-w-xl">
            Real-time business operations for Meesho India women's innerwear. Manage catalogues, unit economics, daily checklists, and settlement reconciliation.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Button
            variant="primary"
            onClick={() => onNavigate("products")}
            className="bg-blue-600 hover:bg-blue-500 shadow-md text-xs"
          >
            <PlusCircle className="h-4 w-4 mr-1.5" />
            Add Product
          </Button>
          <Button
            variant="secondary"
            onClick={() => onNavigate("pricing")}
            className="bg-white/10 text-white border-white/20 hover:bg-white/20 text-xs"
          >
            Unit Economics
          </Button>
          <Button
            variant="secondary"
            onClick={() => onNavigate("settings")}
            className="bg-white/10 text-white border-white/20 hover:bg-white/20 text-xs"
          >
            System Health
          </Button>
        </div>
      </div>

      {/* Real Metric Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Active Products & Variants */}
        <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-xs flex items-center justify-between">
          <div>
            <p className="text-xs font-medium text-slate-500">Active Catalogue SKUs</p>
            <h3 className="text-2xl font-bold text-slate-900 mt-1">{totalVariants}</h3>
            <span className="text-[11px] text-slate-500 mt-0.5 block">
              {totalProducts} products ({activeProducts} active, {draftProducts} drafts)
            </span>
          </div>
          <div className="p-3 bg-blue-50 rounded-xl text-blue-600">
            <Package className="h-6 w-6" />
          </div>
        </div>

        {/* Live Inventory Value */}
        <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-xs flex items-center justify-between">
          <div>
            <p className="text-xs font-medium text-slate-500">Live Inventory Valuation</p>
            <h3 className="text-2xl font-bold text-slate-900 mt-1">
              ₹{totalInventoryValue.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
            </h3>
            <span className="text-[11px] text-slate-500 mt-0.5 block">
              {summary?.inventory?.total_units ?? 0} units @ landed cost
            </span>
          </div>
          <div className="p-3 bg-emerald-50 rounded-xl text-emerald-600">
            <IndianRupee className="h-6 w-6" />
          </div>
        </div>

        {/* Sales & Realized Revenue */}
        <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-xs flex items-center justify-between">
          <div>
            <p className="text-xs font-medium text-slate-500">Realized Sales Revenue</p>
            <h3 className="text-2xl font-bold text-slate-900 mt-1">
              ₹{(summary?.sales?.realized_revenue ?? 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })}
            </h3>
            <span className="text-[11px] text-slate-500 mt-0.5 block">
              {summary?.sales?.delivered_orders ?? 0} delivered / {summary?.sales?.total_orders ?? 0} orders
            </span>
          </div>
          <div className="p-3 bg-indigo-50 rounded-xl text-indigo-600">
            <TrendingUp className="h-6 w-6" />
          </div>
        </div>

        {/* Bank Settlements & Recoverable Taxes */}
        <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-xs flex items-center justify-between">
          <div>
            <p className="text-xs font-medium text-slate-500">Bank Payouts Reconciled</p>
            <h3 className="text-2xl font-bold text-slate-900 mt-1">
              ₹{(summary?.financials?.settlements_deposited ?? 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })}
            </h3>
            <span className="text-[11px] text-emerald-600 font-medium mt-0.5 block">
              +₹{(summary?.financials?.recoverable_tcs_asset ?? 0) + (summary?.financials?.recoverable_tds_asset ?? 0)} tax credits
            </span>
          </div>
          <div className="p-3 bg-amber-50 rounded-xl text-amber-600">
            <ShieldCheck className="h-6 w-6" />
          </div>
        </div>
      </div>

      {/* Daily Operational Checklist Widget */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4 border-b border-slate-100 pb-3">
          <div>
            <div className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-indigo-600" />
              <h3 className="text-base font-bold text-slate-900">Daily Operational Checklist</h3>
              <Badge variant={pendingTasks.length > 0 ? "warning" : "success"}>
                {pendingTasks.length} Actionable Items
              </Badge>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Automated daily operational audit for stockouts, unreconciled settlements, return spikes, and compliance gaps.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button size="sm" variant="secondary" onClick={handleResetChecklist} className="text-xs">
              <RotateCcw className="h-3.5 w-3.5 mr-1" />
              Reset Acknowledged
            </Button>
          </div>
        </div>

        {loading ? (
          <div className="py-8 text-center text-slate-400 text-sm">Evaluating operational state...</div>
        ) : pendingTasks.length === 0 ? (
          <div className="py-8 text-center bg-slate-50 rounded-xl border border-dashed border-slate-200">
            <CheckCircle2 className="h-8 w-8 text-emerald-500 mx-auto mb-2" />
            <h4 className="text-sm font-bold text-slate-800">All Operational Tasks Cleared!</h4>
            <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
              Inventory levels are healthy, all delivered orders are reconciled, and catalogue disclosures are complete.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {pendingTasks.map((t: any) => (
              <div
                key={t.id}
                className={`p-3.5 rounded-xl border flex flex-col md:flex-row md:items-center justify-between gap-3 transition-colors ${
                  t.severity === "CRITICAL"
                    ? "bg-rose-50/60 border-rose-200"
                    : t.severity === "HIGH"
                    ? "bg-amber-50/60 border-amber-200"
                    : "bg-blue-50/60 border-blue-200"
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className="mt-0.5">
                    {t.severity === "CRITICAL" ? (
                      <AlertTriangle className="h-5 w-5 text-rose-600" />
                    ) : t.severity === "HIGH" ? (
                      <AlertCircle className="h-5 w-5 text-amber-600" />
                    ) : (
                      <Clock className="h-5 w-5 text-blue-600" />
                    )}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-900">{t.title}</span>
                      <Badge
                        variant={
                          t.severity === "CRITICAL"
                            ? "danger"
                            : t.severity === "HIGH"
                            ? "warning"
                            : "info"
                        }
                      >
                        {t.severity}
                      </Badge>
                      <span className="text-[10px] text-slate-400 uppercase font-semibold">
                        {t.category}
                      </span>
                    </div>
                    <p className="text-xs text-slate-600 mt-0.5">{t.description}</p>
                  </div>
                </div>

                <div className="flex items-center gap-2 self-end md:self-center shrink-0">
                  {t.action_tab && (
                    <Button
                      size="sm"
                      variant="secondary"
                      className="text-xs bg-white border-slate-300"
                      onClick={() => onNavigate(t.action_tab)}
                    >
                      {t.action_label || "Open"}
                      <ArrowRight className="h-3 w-3 ml-1" />
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="primary"
                    className="text-xs bg-emerald-600 hover:bg-emerald-500"
                    disabled={ackingId === t.id}
                    onClick={() => handleAcknowledge(t.id)}
                  >
                    <CheckCircle2 className="h-3 w-3 mr-1" />
                    {ackingId === t.id ? "Clearing..." : "Acknowledge"}
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Secondary Grid: Recent Products & Compliance Advisory */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Recent Products */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-bold text-slate-900">Catalogue Listings & Variant Stock</h3>
              <button
                onClick={() => onNavigate("products")}
                className="text-xs text-blue-600 hover:text-blue-700 font-medium inline-flex items-center"
              >
                View all <ArrowRight className="h-3.5 w-3.5 ml-1" />
              </button>
            </div>

            {loading ? (
              <div className="py-12 text-center text-slate-400 text-sm">Loading database...</div>
            ) : products.length === 0 ? (
              <div className="py-12 px-4 text-center rounded-lg border-2 border-dashed border-slate-200 bg-slate-50/50">
                <Package className="h-10 w-10 text-slate-300 mx-auto mb-3" />
                <h4 className="text-sm font-semibold text-slate-700">No products added yet</h4>
                <p className="text-xs text-slate-500 max-w-sm mx-auto mt-1 mb-4">
                  Add your first women's innerwear product or bundle to begin cataloguing, pricing calculation, and AI vision analysis.
                </p>
                <Button size="sm" onClick={() => onNavigate("products")}>
                  <PlusCircle className="h-4 w-4 mr-1.5" />
                  Add First Product
                </Button>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {products.slice(0, 5).map((p) => (
                  <div key={p.id} className="py-3 flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <div className="h-10 w-10 rounded-lg bg-slate-100 border border-slate-200 flex items-center justify-center font-bold text-slate-500 text-xs">
                        {p.sub_category ? p.sub_category.slice(0, 2).toUpperCase() : "IN"}
                      </div>
                      <div>
                        <span className="text-xs font-semibold text-slate-900 block truncate max-w-xs md:max-w-md">
                          {p.title}
                        </span>
                        <span className="text-[11px] text-slate-500">
                          SKU: {p.sku} • {p.fabric} • {p.multipack_count} Pack • Cost: ₹{p.purchase_cost}
                        </span>
                      </div>
                    </div>
                    <div className="text-right">
                      <span className="text-xs font-bold text-slate-900 block">
                        ₹{p.target_mrp}
                      </span>
                      <Badge variant={p.status === "ACTIVE" ? "success" : "neutral"}>
                        {p.status}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Col: Statutory & Logistics Advisory */}
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs p-6 space-y-3">
            <h3 className="text-sm font-bold text-slate-900 flex items-center">
              <ShieldCheck className="h-4 w-4 mr-2 text-indigo-600" />
              Statutory Compliance Rules
            </h3>
            <div className="space-y-2.5 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
                <span className="font-semibold block text-slate-900">Tax Separation Principle</span>
                <p className="mt-0.5 text-slate-600 text-[11px]">
                  GST TCS (0.5%) and Section 393(1) Table 8(v) TDS (0.1%) are recoverable balance sheet tax assets, never operating expenses.
                </p>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
                <span className="font-semibold block text-slate-900">Legal Metrology Declarations</span>
                <p className="mt-0.5 text-slate-600 text-[11px]">
                  Pre-packaged apparel requires Rule 6 declarations: metric size in centimeters, MRP inclusive of all taxes, net quantity, and manufacturer contact.
                </p>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
                <span className="font-semibold block text-slate-900">RTO Logistics Protection</span>
                <p className="mt-0.5 text-slate-600 text-[11px]">
                  Meesho charges ₹0 reverse freight on courier RTOs, but sunk forward shipping (₹65) and packaging (₹15) must be absorbed in pricing.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
