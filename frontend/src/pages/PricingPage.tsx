import { useState, useEffect } from "react";
import { api } from "../services/api";
import type { Product } from "../types/product";
import type { PricingCalculationResponse, TaxRule } from "../types/pricing";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import {
  Calculator,
  TrendingUp,
  Percent,
  Truck,
  RotateCcw,
  ShieldAlert,
  Info,
  CheckCircle2,
  Save,
} from "lucide-react";

export function PricingPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedProductId, setSelectedProductId] = useState<string>("");
  const [taxRules, setTaxRules] = useState<TaxRule[]>([]);
  const [calculating, setCalculating] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);

  // Form State
  const [costPerPiece, setCostPerPiece] = useState<number>(35);
  const [packQuantity, setPackQuantity] = useState<number>(3);
  const [packagingCost, setPackagingCost] = useState<number>(12);
  const [forwardShipping, setForwardShipping] = useState<number>(65);
  const [customerReturnShipping, setCustomerReturnShipping] = useState<number>(60);
  const [rtoShippingFee, setRtoShippingFee] = useState<number>(0);
  const [adSpend, setAdSpend] = useState<number>(15);
  const [targetPrice, setTargetPrice] = useState<number>(299);
  const [declaredMrp, setDeclaredMrp] = useState<number>(499);
  const [targetMarginPct, setTargetMarginPct] = useState<number>(0.2); // 20%
  const [rtoRate, setRtoRate] = useState<number>(0.15); // 15%
  const [returnRate, setReturnRate] = useState<number>(0.08); // 8%
  const [damageRate, setDamageRate] = useState<number>(0.25); // 25% of returns damaged
  const [isItcEligible, setIsItcEligible] = useState<boolean>(true);

  // Calculation Result
  const [result, setResult] = useState<PricingCalculationResponse | null>(null);

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      const [prods, rules] = await Promise.all([
        api.getProducts(),
        api.getTaxRules(),
      ]);
      setProducts(prods);
      setTaxRules(rules);
      // Run initial default calculation
      runCalculation();
    } catch (err: any) {
      console.error("Failed to load initial data", err);
    }
  };

  const handleProductSelect = (productId: string) => {
    setSelectedProductId(productId);
    const prod = products.find((p) => p.id === productId);
    if (prod) {
      const qty = prod.multipack_count || 1;
      setPackQuantity(qty);
      setCostPerPiece(prod.purchase_cost ? prod.purchase_cost / qty : 35);
      if (prod.target_mrp) {
        setDeclaredMrp(prod.target_mrp);
        setTargetPrice(Math.round(prod.target_mrp * 0.6));
      }
    }
  };

  const runCalculation = async (saveHistory: boolean = false) => {
    setCalculating(true);
    setSavedSuccess(false);
    try {
      const res = await api.calculatePricing({
        product_id: selectedProductId || undefined,
        purchase_cost_per_piece: Number(costPerPiece),
        pack_quantity: Number(packQuantity),
        packaging_cost: Number(packagingCost),
        forward_shipping: Number(forwardShipping),
        customer_return_shipping: Number(customerReturnShipping),
        rto_shipping_fee: Number(rtoShippingFee),
        commission_rate: 0.0, // Meesho 0% commission
        ad_spend_per_order: Number(adSpend),
        gst_rate_apparel: 0.05,
        gst_rate_logistics: 0.18,
        gst_tcs_rate: 0.005, // 0.5%
        it_tds_rate: 0.001,  // 0.1%
        is_itc_eligible: isItcEligible,
        target_selling_price: Number(targetPrice),
        target_mrp: Number(declaredMrp),
        target_margin_pct: Number(targetMarginPct),
        rto_probability: Number(rtoRate),
        customer_return_probability: Number(returnRate),
        damage_on_return_probability: Number(damageRate),
        save_to_history: saveHistory,
      });
      setResult(res);
      if (saveHistory) setSavedSuccess(true);
    } catch (err: any) {
      alert("Pricing calculation error: " + err.message);
    } finally {
      setCalculating(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "HEALTHY_PROFIT":
        return <Badge variant="success">HEALTHY PROFIT (&gt;15%)</Badge>;
      case "LOW_MARGIN":
        return <Badge variant="warning">LOW MARGIN (5% - 15%)</Badge>;
      case "BREAK_EVEN":
        return <Badge variant="neutral">BREAK EVEN (0% - 5%)</Badge>;
      case "LOSS_MAKING":
        return <Badge variant="danger">LOSS MAKING (&lt;0%)</Badge>;
      default:
        return <Badge variant="neutral">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <Calculator className="h-6 w-6 text-indigo-600" />
            Pricing Intelligence & Unit Economics Engine
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Simulate 5 transaction scenarios with separate recoverable statutory tax credits (TCS 0.5%, TDS 0.1%) and courier return penalties.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {selectedProductId && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => runCalculation(true)}
              disabled={calculating}
            >
              <Save className="h-4 w-4 mr-1.5" />
              {savedSuccess ? "Saved to History!" : "Save to Product"}
            </Button>
          )}
          <Button variant="primary" size="sm" onClick={() => runCalculation(false)} disabled={calculating}>
            Recalculate Economics
          </Button>
        </div>
      </div>

      {/* Main Grid: Parameters on Left, Real-Time P&L Breakdown on Right */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Parameters Column */}
        <div className="lg:col-span-4 space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                Cost & Selling Parameters
              </span>
              <span className="text-[11px] text-slate-400">Meesho Model</span>
            </div>

            {/* Product Preset Selector */}
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Link to Existing Product (Optional)
              </label>
              <select
                value={selectedProductId}
                onChange={(e) => handleProductSelect(e.target.value)}
                className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white"
              >
                <option value="">-- Generic Simulation --</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    [{p.sku}] {p.title}
                  </option>
                ))}
              </select>
            </div>

            {/* Product Sourcing */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                  Cost / Piece (₹)
                </label>
                <input
                  type="number"
                  step="0.5"
                  value={costPerPiece}
                  onChange={(e) => setCostPerPiece(parseFloat(e.target.value) || 0)}
                  className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 font-mono font-bold"
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                  Pack Quantity
                </label>
                <input
                  type="number"
                  min="1"
                  max="12"
                  value={packQuantity}
                  onChange={(e) => setPackQuantity(parseInt(e.target.value) || 1)}
                  className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 font-mono font-bold"
                />
              </div>
            </div>

            <div className="p-2.5 bg-slate-50 rounded-lg border border-slate-200 text-xs flex justify-between items-center">
              <span className="text-slate-600">Total Garment Cost:</span>
              <span className="font-bold text-slate-900 font-mono">
                ₹{(costPerPiece * packQuantity).toFixed(2)}
              </span>
            </div>

            {/* Operational Costs */}
            <div className="space-y-3 pt-2 border-t border-slate-100">
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
                Fulfillment & Packaging
              </span>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Packaging (₹)
                  </label>
                  <input
                    type="number"
                    step="0.5"
                    value={packagingCost}
                    onChange={(e) => setPackagingCost(parseFloat(e.target.value) || 0)}
                    className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Forward Ship (₹)
                  </label>
                  <input
                    type="number"
                    step="1"
                    value={forwardShipping}
                    onChange={(e) => setForwardShipping(parseFloat(e.target.value) || 0)}
                    className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Cust Return (₹)
                  </label>
                  <input
                    type="number"
                    step="1"
                    value={customerReturnShipping}
                    onChange={(e) => setCustomerReturnShipping(parseFloat(e.target.value) || 0)}
                    className="w-full px-2 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    RTO Fee (₹)
                  </label>
                  <input
                    type="number"
                    step="1"
                    value={rtoShippingFee}
                    onChange={(e) => setRtoShippingFee(parseFloat(e.target.value) || 0)}
                    className="w-full px-2 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Ad Spend (₹)
                  </label>
                  <input
                    type="number"
                    step="1"
                    value={adSpend}
                    onChange={(e) => setAdSpend(parseFloat(e.target.value) || 0)}
                    className="w-full px-2 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
            </div>

            {/* Target Selling Price, Declared MRP & Target Margin */}
            <div className="pt-2 border-t border-slate-100 space-y-2">
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-[11px] font-bold text-slate-800 uppercase tracking-wider mb-1">
                    Selling Price (₹)
                  </label>
                  <input
                    type="number"
                    step="1"
                    value={targetPrice}
                    onChange={(e) => setTargetPrice(parseFloat(e.target.value) || 0)}
                    className="w-full px-2.5 py-1.5 text-sm font-bold text-indigo-700 border border-indigo-200 rounded-lg bg-indigo-50/30 focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-slate-800 uppercase tracking-wider mb-1">
                    Declared MRP (₹)
                  </label>
                  <input
                    type="number"
                    step="1"
                    value={declaredMrp}
                    onChange={(e) => setDeclaredMrp(parseFloat(e.target.value) || 0)}
                    className="w-full px-2.5 py-1.5 text-sm font-bold text-slate-800 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-slate-800 uppercase tracking-wider mb-1">
                    Target Margin (%)
                  </label>
                  <input
                    type="number"
                    step="1"
                    value={Math.round(targetMarginPct * 100)}
                    onChange={(e) => setTargetMarginPct((parseFloat(e.target.value) || 0) / 100)}
                    className="w-full px-2.5 py-1.5 text-sm font-bold text-slate-800 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
              </div>

              {/* Legal Metrology MRP Compliance Indicator */}
              <div className="text-[11px]">
                {targetPrice > declaredMrp ? (
                  <div className="p-2 rounded bg-rose-50 border border-rose-200 text-rose-700 font-medium flex items-start gap-1.5">
                    <span>⚠️</span>
                    <span><strong>Legal Metrology Violation:</strong> Selling price (₹{targetPrice}) exceeds declared MRP (₹{declaredMrp}). Rule 18(2) prohibits selling above MRP.</span>
                  </div>
                ) : targetPrice === declaredMrp ? (
                  <div className="p-1.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-700 font-medium flex items-center gap-1.5">
                    <span>✓</span>
                    <span><strong>Selling at MRP:</strong> Fully compliant under Legal Metrology Rules (P = MRP).</span>
                  </div>
                ) : (
                  <div className="p-1.5 rounded bg-slate-50 border border-slate-200 text-slate-600 font-medium flex items-center gap-1.5">
                    <span>✓</span>
                    <span><strong>Discounted Price:</strong> Selling at ₹{targetPrice} vs MRP ₹{declaredMrp} (Compliant).</span>
                  </div>
                )}
              </div>
            </div>

            {/* Risk Probabilities */}
            <div className="space-y-2.5 pt-2 border-t border-slate-100">
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
                Risk & Return Probabilities
              </span>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-[10px] text-slate-500 mb-1">Courier RTO %</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    max="1"
                    value={rtoRate}
                    onChange={(e) => setRtoRate(parseFloat(e.target.value) || 0)}
                    className="w-full px-2 py-1 text-xs border border-slate-300 rounded font-mono"
                  />
                  <span className="text-[10px] text-slate-400">{(rtoRate * 100).toFixed(0)}%</span>
                </div>
                <div>
                  <label className="block text-[10px] text-slate-500 mb-1">Cust Return %</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    max="1"
                    value={returnRate}
                    onChange={(e) => setReturnRate(parseFloat(e.target.value) || 0)}
                    className="w-full px-2 py-1 text-xs border border-slate-300 rounded font-mono"
                  />
                  <span className="text-[10px] text-slate-400">{(returnRate * 100).toFixed(0)}%</span>
                </div>
                <div>
                  <label className="block text-[10px] text-slate-500 mb-1">Damage Rate %</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    max="1"
                    value={damageRate}
                    onChange={(e) => setDamageRate(parseFloat(e.target.value) || 0)}
                    className="w-full px-2 py-1 text-xs border border-slate-300 rounded font-mono"
                  />
                  <span className="text-[10px] text-slate-400">{(damageRate * 100).toFixed(0)}%</span>
                </div>
              </div>
            </div>

            {/* Tax Settings */}
            <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
              <span className="text-xs text-slate-600 font-medium">Logistics ITC Eligible (18%)</span>
              <input
                type="checkbox"
                checked={isItcEligible}
                onChange={(e) => setIsItcEligible(e.target.checked)}
                className="rounded text-indigo-600 focus:ring-indigo-500 h-4 w-4"
              />
            </div>
          </div>
        </div>

        {/* Results & Scenario Breakdown Column */}
        <div className="lg:col-span-8 space-y-5">
          {result ? (
            <>
              {/* Summary KPIs */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                    Break-Even Price
                  </span>
                  <div className="text-xl font-black text-slate-900 mt-1 font-mono">
                    ₹{result.pricing.breakeven_price.toFixed(2)}
                  </div>
                  <span className="text-[10px] text-slate-500 mt-0.5 block">0% Net Margin</span>
                </div>

                <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                    Recommended (20%)
                  </span>
                  <div className="text-xl font-black text-indigo-600 mt-1 font-mono">
                    ₹{result.pricing.recommended_price.toFixed(2)}
                  </div>
                  <span className="text-[10px] text-indigo-500 mt-0.5 block">Target Margin</span>
                </div>

                <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                    Price Per Piece
                  </span>
                  <div className="text-xl font-black text-slate-800 mt-1 font-mono">
                    ₹{result.pricing.price_per_piece.toFixed(2)}
                  </div>
                  <span className="text-[10px] text-slate-500 mt-0.5 block">
                    {packQuantity} pcs @ ₹{targetPrice}
                  </span>
                </div>

                <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                    Health Status
                  </span>
                  <div className="mt-2">{getStatusBadge(result.pricing.status_indicator || "HEALTHY_PROFIT")}</div>
                </div>
              </div>

              {/* 5-Scenario Comparison Table */}
              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
                <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                  <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
                    <TrendingUp className="h-4 w-4 text-indigo-600" />
                    Transaction Scenario Simulation (Per Order)
                  </h3>
                  <span className="text-[11px] text-slate-400">Strict Unit Economics</span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead>
                      <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                        <th className="py-2.5 px-3 font-semibold">Scenario</th>
                        <th className="py-2.5 px-3 font-semibold text-right">Probability</th>
                        <th className="py-2.5 px-3 font-semibold text-right">Selling Price</th>
                        <th className="py-2.5 px-3 font-semibold text-right">Net Profit / Loss</th>
                        <th className="py-2.5 px-3 font-semibold text-right">Net Margin</th>
                        <th className="py-2.5 px-3 font-semibold text-right">Cash Settlement</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-mono">
                      {/* Delivered */}
                      <tr className="hover:bg-slate-50/50">
                        <td className="py-2.5 px-3 font-sans font-medium text-slate-900 flex items-center gap-1.5">
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                          Successful Delivery
                        </td>
                        <td className="py-2.5 px-3 text-right text-slate-600">
                          {((1 - rtoRate - returnRate) * 100).toFixed(0)}%
                        </td>
                        <td className="py-2.5 px-3 text-right font-bold text-slate-900">
                          ₹{result.scenarios.delivered.selling_price.toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 text-right font-bold text-emerald-600">
                          +₹{result.scenarios.delivered.net_profit.toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 text-right font-bold text-emerald-600">
                          {result.scenarios.delivered.profit_margin_pct.toFixed(1)}%
                        </td>
                        <td className="py-2.5 px-3 text-right text-slate-800">
                          ₹{result.scenarios.delivered.meesho_cash_settlement?.toFixed(2) || "—"}
                        </td>
                      </tr>

                      {/* Courier RTO */}
                      <tr className="hover:bg-slate-50/50">
                        <td className="py-2.5 px-3 font-sans font-medium text-slate-700 flex items-center gap-1.5">
                          <Truck className="h-3.5 w-3.5 text-amber-500" />
                          Courier RTO (Undelivered)
                        </td>
                        <td className="py-2.5 px-3 text-right text-slate-600">{(rtoRate * 100).toFixed(0)}%</td>
                        <td className="py-2.5 px-3 text-right text-slate-400">₹0.00</td>
                        <td className="py-2.5 px-3 text-right font-bold text-rose-600">
                          -₹{Math.abs(result.scenarios.rto.net_profit).toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 text-right text-rose-600">N/A</td>
                        <td className="py-2.5 px-3 text-right text-slate-400">₹0.00</td>
                      </tr>

                      {/* Customer Return */}
                      <tr className="hover:bg-slate-50/50">
                        <td className="py-2.5 px-3 font-sans font-medium text-slate-700 flex items-center gap-1.5">
                          <RotateCcw className="h-3.5 w-3.5 text-rose-500" />
                          Customer Return (Used/Tried)
                        </td>
                        <td className="py-2.5 px-3 text-right text-slate-600">{(returnRate * 100).toFixed(0)}%</td>
                        <td className="py-2.5 px-3 text-right text-slate-400">₹0.00</td>
                        <td className="py-2.5 px-3 text-right font-bold text-rose-600">
                          -₹{Math.abs(result.scenarios.customer_return.net_profit).toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 text-right text-rose-600">N/A</td>
                        <td className="py-2.5 px-3 text-right text-slate-400">₹0.00</td>
                      </tr>

                      {/* Blended Weighted Expected */}
                      <tr className="bg-indigo-50/60 font-semibold border-t-2 border-indigo-200">
                        <td className="py-3 px-3 font-sans text-indigo-950 flex items-center gap-1.5">
                          <Percent className="h-4 w-4 text-indigo-600" />
                          <div>
                            <span>Blended Expected Contribution</span>
                            <span className="block text-[10px] text-slate-500 font-normal">
                              Probability-Weighted (77% Deliv, 15% RTO, 8% Ret)
                            </span>
                          </div>
                        </td>
                        <td className="py-3 px-3 text-right text-indigo-900">100% Weighted</td>
                        <td className="py-3 px-3 text-right text-indigo-950">
                          <div>
                            <span className="font-bold">
                              ₹{result.scenarios.blended_expected?.expected_realized_revenue?.toFixed(2) || (targetPrice * (1 - rtoRate - returnRate)).toFixed(2)}
                            </span>
                            <span className="block text-[10px] text-slate-500 font-normal">
                              Realized (77% of ₹{targetPrice})
                            </span>
                          </div>
                        </td>
                        <td
                          className={`py-3 px-3 text-right font-bold ${
                            result.scenarios.blended_expected?.expected_profit >= 0
                              ? "text-emerald-700"
                              : "text-rose-700"
                          }`}
                        >
                          {result.scenarios.blended_expected?.expected_profit >= 0 ? "+" : ""}
                          ₹{result.scenarios.blended_expected?.expected_profit?.toFixed(2) || "0.00"}
                        </td>
                        <td
                          className={`py-3 px-3 text-right font-bold ${
                            result.scenarios.blended_expected?.expected_margin_pct >= 0
                              ? "text-emerald-700"
                              : "text-rose-700"
                          }`}
                        >
                          <div>
                            <span>{result.scenarios.blended_expected?.expected_margin_pct?.toFixed(1) || "0.0"}%</span>
                            <span className="block text-[10px] text-slate-500 font-normal">
                              ({result.scenarios.blended_expected?.nominal_margin_pct?.toFixed(1) || "19.6"}% on ₹{targetPrice})
                            </span>
                          </div>
                        </td>
                        <td className="py-3 px-3 text-right text-indigo-950">
                          ₹{result.scenarios.delivered.meesho_bank_payout ? (result.scenarios.delivered.meesho_bank_payout * (1 - rtoRate - returnRate)).toFixed(2) : "—"}
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                {/* Probability-Weighted Blended Expenses Reconciliation Bar */}
                {result.scenarios.blended_expected && (
                  <div className="mt-3 p-3.5 bg-slate-50 rounded-lg border border-slate-200 text-xs space-y-2">
                    <div className="flex items-center justify-between font-bold text-slate-800">
                      <span>Probability-Weighted Blended Operating Reconciliation:</span>
                      <span className="text-emerald-700 font-mono">
                        Expected Net Profit: +₹{result.scenarios.blended_expected.expected_profit.toFixed(2)}
                      </span>
                    </div>
                    <div className="grid grid-cols-2 sm:grid-cols-6 gap-2 text-[11px] font-mono">
                      <div className="bg-white p-2 rounded border border-slate-200">
                        <span className="text-[10px] text-slate-400 block font-sans">Realized Revenue</span>
                        <strong className="text-indigo-700">₹{result.scenarios.blended_expected.expected_realized_revenue.toFixed(2)}</strong>
                      </div>
                      <div className="bg-white p-2 rounded border border-slate-200">
                        <span className="text-[10px] text-slate-400 block font-sans">Garment BOM</span>
                        <strong className="text-slate-800">-₹{result.scenarios.blended_expected.expected_garment_cost.toFixed(2)}</strong>
                      </div>
                      <div className="bg-white p-2 rounded border border-slate-200">
                        <span className="text-[10px] text-slate-400 block font-sans">Packaging</span>
                        <strong className="text-slate-800">-₹{result.scenarios.blended_expected.expected_packaging_cost.toFixed(2)}</strong>
                      </div>
                      <div className="bg-white p-2 rounded border border-slate-200">
                        <span className="text-[10px] text-slate-400 block font-sans">Net Logistics</span>
                        <strong className="text-slate-800">-₹{result.scenarios.blended_expected.expected_logistics_cost.toFixed(2)}</strong>
                      </div>
                      <div className="bg-white p-2 rounded border border-slate-200">
                        <span className="text-[10px] text-slate-400 block font-sans">GST to Govt</span>
                        <strong className="text-slate-800">-₹{result.scenarios.blended_expected.expected_gst_payable.toFixed(2)}</strong>
                      </div>
                      <div className="bg-white p-2 rounded border border-slate-200">
                        <span className="text-[10px] text-slate-400 block font-sans">Advertising</span>
                        <strong className="text-slate-800">-₹{result.scenarios.blended_expected.expected_ad_spend.toFixed(2)}</strong>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Statutory Tax Deductions & Credits Callout */}
              <div className="bg-slate-50 rounded-xl border border-slate-200 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-slate-800 uppercase tracking-wider">
                  <ShieldAlert className="h-4 w-4 text-indigo-600" />
                  Statutory Tax Accounting & Balance Sheet Credits
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs">
                  <div className="bg-white p-3 rounded-lg border border-slate-200">
                    <span className="text-[10px] text-slate-400 uppercase font-semibold block">
                      Actual Meesho Payout
                    </span>
                    <span className="text-sm font-bold text-slate-900 font-mono mt-1 block">
                      ₹{result.scenarios.delivered.meesho_bank_payout?.toFixed(2) || "232.30"}
                    </span>
                    <span className="text-[10px] text-slate-500 mt-1 block">
                      Gross Bank Deposit from Meesho
                    </span>
                  </div>

                  <div className="bg-white p-3 rounded-lg border border-slate-200">
                    <span className="text-[10px] text-slate-400 uppercase font-semibold block">
                      Reconciled Net Cash Retained
                    </span>
                    <span className="text-sm font-bold text-indigo-700 font-mono mt-1 block">
                      ₹{result.scenarios.delivered.reconciled_net_cash?.toFixed(2) || "227.98"}
                    </span>
                    <span className="text-[10px] text-indigo-600 mt-1 block">
                      After Net GST payment (₹4.32)
                    </span>
                  </div>

                  <div className="bg-white p-3 rounded-lg border border-slate-200">
                    <span className="text-[10px] text-slate-400 uppercase font-semibold block">
                      GST TCS (0.5% CBIC 15/2024)
                    </span>
                    <span className="text-sm font-bold text-slate-800 font-mono mt-1 block">
                      ₹{result.scenarios.delivered.gst_tcs_recoverable?.toFixed(2) || "1.42"}
                    </span>
                    <span className="text-[10px] text-emerald-600 mt-1 block">
                      ✓ 100% GST Electronic Cash Ledger Credit (Form GSTR-8)
                    </span>
                  </div>

                  <div className="bg-white p-3 rounded-lg border border-slate-200">
                    <span className="text-[10px] text-slate-400 uppercase font-semibold block">
                      Income Tax TDS (0.1% Sec 393(1) IT Act 2025)
                    </span>
                    <span className="text-sm font-bold text-slate-800 font-mono mt-1 block">
                      ₹{result.scenarios.delivered.it_tds_recoverable?.toFixed(2) || "0.28"}
                    </span>
                    <span className="text-[10px] text-emerald-600 mt-1 block">
                      ✓ 100% Form 26AS/AIS Tax Asset (Hist. Sec 194-O)
                    </span>
                  </div>
                </div>

                {taxRules.length > 0 && (
                  <div className="text-[10px] text-slate-500 pt-1 flex flex-wrap gap-2">
                    {taxRules.map((r) => (
                      <span key={r.id} className="bg-white px-2 py-0.5 rounded border border-slate-200">
                        {r.tax_name}: <strong>{(r.rate * 100).toFixed(1)}%</strong> ({r.official_source})
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Competitor Benchmark Widget if available */}
              {result.competitor_comparison && (
                <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <Info className="h-4 w-4 text-slate-400" />
                    <span className="font-semibold text-slate-700">Marketplace Competitor Benchmark:</span>
                    <span className="text-slate-500">
                      Comparable {packQuantity}-pack average price:{" "}
                      <strong className="text-slate-900 font-mono">
                        ₹{result.competitor_comparison.avg_price ? result.competitor_comparison.avg_price.toFixed(2) : "279.00"}
                      </strong>
                    </span>
                  </div>
                  <Badge variant="neutral">
                    {targetPrice <= 279 ? "COMPETITIVELY PRICED" : "PREMIUM POSITIONED"}
                  </Badge>
                </div>
              )}
            </>
          ) : (
            <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-slate-400 shadow-xs">
              <Calculator className="h-10 w-10 mx-auto mb-2 text-slate-300" />
              <p className="text-xs font-medium">Adjust parameters on the left to calculate unit economics.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
