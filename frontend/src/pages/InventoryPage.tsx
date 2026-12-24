import React, { useState, useEffect } from "react";
import { api } from "../services/api";
import type {
  InventorySummary,
  VariantInventoryItem,
  StockMovement,
} from "../types/inventory";
import type { Product } from "../types/product";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { Modal } from "../components/ui/Modal";
import {
  Boxes,
  PlusCircle,
  ArrowUpRight,
  RotateCcw,
  RefreshCw,
  Search,
  Layers,
  Trash2,
} from "lucide-react";

export function InventoryPage() {
  const [activeTab, setActiveTab] = useState<"variants" | "bom" | "movements" | "pos">("variants");
  const [summary, setSummary] = useState<InventorySummary | null>(null);
  const [variants, setVariants] = useState<VariantInventoryItem[]>([]);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");

  // PO Modals
  const [showCreatePoModal, setShowCreatePoModal] = useState(false);
  const [newPoNumber, setNewPoNumber] = useState("");
  const [newPoSupplier, setNewPoSupplier] = useState("Surat Textile Mill");
  const [newPoItems, setNewPoItems] = useState<Array<{ variant_id: string; ordered_quantity: number; unit_cost: number }>>([
    { variant_id: "", ordered_quantity: 100, unit_cost: 35 },
  ]);
  const [receivingPo, setReceivingPo] = useState<any | null>(null);
  const [receiveQuantities, setReceiveQuantities] = useState<Record<string, number>>({});
  const [receiveInvoice, setReceiveInvoice] = useState("");
  const [receiveNotes, setReceiveNotes] = useState("");

  // Inward Modal
  const [showInwardModal, setShowInwardModal] = useState(false);
  const [inwardVariantId, setInwardVariantId] = useState("");
  const [inwardQty, setInwardQty] = useState<number>(50);
  const [inwardCost, setInwardCost] = useState<number>(35);
  const [inwardSupplier, setInwardSupplier] = useState("Surat Textile Mill");
  const [inwardBatch, setInwardBatch] = useState("BATCH-2026-001");
  const [inwardLoading, setInwardLoading] = useState(false);

  // BOM Configuration Modal
  const [showBomModal, setShowBomModal] = useState(false);
  const [bomProductId, setBomProductId] = useState("");
  const [bomComponents, setBomComponents] = useState<Array<{ constituent_variant_id: string; quantity: number }>>([
    { constituent_variant_id: "", quantity: 1 },
  ]);
  const [bomLoading, setBomLoading] = useState(false);

  // Deduct Sale Modal
  const [showSaleModal, setShowSaleModal] = useState(false);
  const [saleProductId, setSaleProductId] = useState("");
  const [salePacksSold, setSalePacksSold] = useState<number>(1);
  const [saleOrderRef, setSaleOrderRef] = useState(`ORD-${Date.now().toString().slice(-6)}`);
  const [saleLoading, setSaleLoading] = useState(false);

  // Return Modal
  const [showReturnModal, setShowReturnModal] = useState(false);
  const [returnProductId, setReturnProductId] = useState("");
  const [returnOrderRef, setReturnOrderRef] = useState("");
  const [returnPacks, setReturnPacks] = useState<number>(1);
  const [returnCondition, setReturnCondition] = useState<"SELLABLE" | "DAMAGED">("SELLABLE");
  const [returnLoading, setReturnLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [sum, vars, movs, prods, pos] = await Promise.all([
        api.getInventorySummary(),
        api.listInventoryVariants(),
        api.listStockMovements({ limit: 100 }),
        api.getProducts(),
        api.getPurchaseOrders().catch(() => []),
      ]);
      setSummary(sum);
      setVariants(vars);
      setMovements(movs);
      setProducts(prods);
      setPurchaseOrders(pos || []);
    } catch (err: any) {
      console.error("Failed to load inventory data", err);
    } finally {
      setLoading(false);
    }
  };

  const handleInwardSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inwardVariantId || inwardQty <= 0) return;
    setInwardLoading(true);
    try {
      await api.inwardStock({
        variant_id: inwardVariantId,
        quantity: inwardQty,
        purchase_cost_per_unit: inwardCost,
        supplier_name: inwardSupplier,
        batch_reference: inwardBatch,
      });
      setShowInwardModal(false);
      await loadData();
    } catch (err: any) {
      alert("Inward failed: " + err.message);
    } finally {
      setInwardLoading(false);
    }
  };

  const handleBomSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bomProductId) return;
    setBomLoading(true);
    try {
      await api.configureBOM({
        bundle_product_id: bomProductId,
        components: bomComponents.filter((c) => c.constituent_variant_id),
      });
      setShowBomModal(false);
      alert("BOM successfully configured!");
      await loadData();
    } catch (err: any) {
      alert("BOM setup failed: " + err.message);
    } finally {
      setBomLoading(false);
    }
  };

  const handleDeductSaleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!saleProductId || salePacksSold <= 0) return;
    setSaleLoading(true);
    try {
      const res = await api.deductSale({
        product_id: saleProductId,
        packs_sold: salePacksSold,
        order_reference: saleOrderRef,
      });
      setShowSaleModal(false);
      alert(`Sale deducted successfully! ${res.deductions?.length || 0} component(s) reduced.`);
      setSaleOrderRef(`ORD-${Date.now().toString().slice(-6)}`);
      await loadData();
    } catch (err: any) {
      alert("Sale deduction failed: " + err.message);
    } finally {
      setSaleLoading(false);
    }
  };

  const handleReturnSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!returnProductId || !returnOrderRef) return;
    setReturnLoading(true);
    try {
      // Find variants of product to set condition map
      const prodVars = variants.filter((v) => v.product_id === returnProductId);
      const conditionMap: Record<string, "SELLABLE" | "DAMAGED"> = {};
      prodVars.forEach((v) => {
        conditionMap[v.id] = returnCondition;
      });

      await api.processReturn({
        order_reference: returnOrderRef,
        product_id: returnProductId,
        packs_returned: returnPacks,
        items_condition: conditionMap,
      });
      setShowReturnModal(false);
      alert(`Return processed: items recorded as ${returnCondition}.`);
      await loadData();
    } catch (err: any) {
      alert("Return processing failed: " + err.message);
    } finally {
      setReturnLoading(false);
    }
  };

  const handleCreatePoSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const poNum = newPoNumber || `PO-${Date.now().toString().slice(-6)}`;
    const validItems = newPoItems.filter((it) => it.variant_id && it.ordered_quantity > 0);
    if (validItems.length === 0) {
      alert("Please select at least one garment variant and quantity.");
      return;
    }
    try {
      await api.createPurchaseOrder({
        po_number: poNum,
        items: validItems,
        notes: `Supplier: ${newPoSupplier}`,
      });
      setShowCreatePoModal(false);
      setNewPoNumber("");
      alert(`Purchase order ${poNum} created in ORDERED status.`);
      await loadData();
    } catch (err: any) {
      alert("Failed to create PO: " + err.message);
    }
  };

  const handleReceivePoSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!receivingPo) return;
    try {
      const recItems = Object.entries(receiveQuantities)
        .filter(([_, qty]) => qty > 0)
        .map(([vId, qty]) => ({ variant_id: vId, received_quantity: qty }));
      if (recItems.length === 0) {
        alert("Please enter received quantity for at least one item.");
        return;
      }
      await api.receivePurchaseOrder(receivingPo.id, {
        received_items: recItems,
        invoice_number: receiveInvoice,
        notes: receiveNotes,
      });
      setReceivingPo(null);
      setReceiveQuantities({});
      setReceiveInvoice("");
      setReceiveNotes("");
      alert("Goods received! Stock atomically inwarded into inventory.");
      await loadData();
    } catch (err: any) {
      alert("Goods receipt failed: " + err.message);
    }
  };

  const filteredVariants = variants.filter(
    (v) =>
      v.product_title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      v.variant_sku?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      v.color?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      v.size?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <Boxes className="h-6 w-6 text-indigo-600" />
            Multipack Inventory & BOM Engine
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Bill of Materials for 3-pack & 5-pack bundles, transaction-safe atomic deductions, and condition-aware return restocking.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" size="sm" onClick={loadData} disabled={loading}>
            <RefreshCw className={`h-4 w-4 mr-1.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Button variant="secondary" size="sm" onClick={() => setShowBomModal(true)}>
            <Layers className="h-4 w-4 mr-1.5 text-indigo-600" />
            Configure BOM
          </Button>
          <Button variant="secondary" size="sm" onClick={() => setShowSaleModal(true)}>
            <ArrowUpRight className="h-4 w-4 mr-1.5 text-rose-600" />
            Dispatch Sale
          </Button>
          <Button variant="secondary" size="sm" onClick={() => setShowReturnModal(true)}>
            <RotateCcw className="h-4 w-4 mr-1.5 text-amber-600" />
            Process Return
          </Button>
          <Button variant="primary" size="sm" onClick={() => setShowInwardModal(true)}>
            <PlusCircle className="h-4 w-4 mr-1.5 text-emerald-300" />
            Inward Stock
          </Button>
        </div>
      </div>

      {/* Summary KPI Cards */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
              Total Stock Units
            </span>
            <div className="text-2xl font-black text-slate-900 mt-1 font-mono">
              {summary.total_units} <span className="text-xs font-normal text-slate-400">pcs</span>
            </div>
            <span className="text-[10px] text-slate-500 mt-0.5 block">{summary.total_variants} active variants</span>
          </div>

          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
              Inventory Valuation
            </span>
            <div className="text-2xl font-black text-indigo-600 mt-1 font-mono">
              ₹{summary.total_valuation.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
            </div>
            <span className="text-[10px] text-indigo-400 mt-0.5 block">At cost basis</span>
          </div>

          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
              Low Stock Alerts
            </span>
            <div className="text-2xl font-black text-amber-600 mt-1 font-mono">
              {summary.low_stock_variants_count}
            </div>
            <span className="text-[10px] text-amber-600 mt-0.5 block">Below reorder threshold</span>
          </div>

          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
              Total Audit Movements
            </span>
            <div className="text-2xl font-black text-slate-800 mt-1 font-mono">
              {summary.recent_movements_count}
            </div>
            <span className="text-[10px] text-slate-400 mt-0.5 block">Immutable ledger entries</span>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs">
        <div className="flex border-b border-slate-200 px-4 pt-3">
          <button
            onClick={() => setActiveTab("variants")}
            className={`pb-3 px-4 text-xs font-bold uppercase tracking-wider border-b-2 transition-all ${
              activeTab === "variants"
                ? "border-indigo-600 text-indigo-600"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            Variant Stock Levels ({variants.length})
          </button>
          <button
            onClick={() => setActiveTab("bom")}
            className={`pb-3 px-4 text-xs font-bold uppercase tracking-wider border-b-2 transition-all ${
              activeTab === "bom"
                ? "border-indigo-600 text-indigo-600"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            Multipack BOM Structure
          </button>
          <button
            onClick={() => setActiveTab("movements")}
            className={`pb-3 px-4 text-xs font-bold uppercase tracking-wider border-b-2 transition-all ${
              activeTab === "movements"
                ? "border-indigo-600 text-indigo-600"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            Stock Audit Ledger ({movements.length})
          </button>
          <button
            onClick={() => setActiveTab("pos")}
            className={`pb-3 px-4 text-xs font-bold uppercase tracking-wider border-b-2 transition-all ${
              activeTab === "pos"
                ? "border-indigo-600 text-indigo-600"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            Purchase Orders ({purchaseOrders.length})
          </button>
        </div>

        {/* Tab 1: Variants Stock */}
        {activeTab === "variants" && (
          <div className="p-4 space-y-4">
            <div className="flex items-center gap-3">
              <div className="relative flex-1 max-w-sm">
                <Search className="h-4 w-4 absolute left-3 top-2.5 text-slate-400" />
                <input
                  type="text"
                  placeholder="Filter by SKU, size, color, or product..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-9 pr-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
                />
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                    <th className="py-2.5 px-3 font-semibold">Variant SKU</th>
                    <th className="py-2.5 px-3 font-semibold">Product Title</th>
                    <th className="py-2.5 px-3 font-semibold text-center">Size</th>
                    <th className="py-2.5 px-3 font-semibold">Color</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Physical Stock</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Unit Cost</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Valuation</th>
                    <th className="py-2.5 px-3 font-semibold text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono">
                  {filteredVariants.map((v) => (
                    <tr key={v.id} className="hover:bg-slate-50/50">
                      <td className="py-2.5 px-3 font-bold text-slate-900">{v.variant_sku}</td>
                      <td className="py-2.5 px-3 font-sans text-slate-700 max-w-xs truncate">
                        {v.product_title}
                      </td>
                      <td className="py-2.5 px-3 text-center">
                        <span className="px-1.5 py-0.5 bg-slate-100 rounded text-[11px] font-bold text-slate-700">
                          {v.size}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 font-sans text-slate-600">{v.color}</td>
                      <td className="py-2.5 px-3 text-right font-bold text-slate-900">
                        {v.stock_quantity}
                      </td>
                      <td className="py-2.5 px-3 text-right text-slate-600">
                        ₹{(v.purchase_cost || 0).toFixed(2)}
                      </td>
                      <td className="py-2.5 px-3 text-right font-bold text-indigo-700">
                        ₹{((v.stock_quantity || 0) * (v.purchase_cost || 0)).toFixed(2)}
                      </td>
                      <td className="py-2.5 px-3 text-center font-sans">
                        {v.stock_quantity === 0 ? (
                          <Badge variant="danger">OUT OF STOCK</Badge>
                        ) : v.stock_quantity <= (v.low_stock_threshold || 5) ? (
                          <Badge variant="warning">LOW STOCK</Badge>
                        ) : (
                          <Badge variant="success">IN STOCK</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 2: Multipack BOM Structure */}
        {activeTab === "bom" && (
          <div className="p-6 space-y-4 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                Multipack Bill of Materials (BOM) Architecture
              </span>
              <Button variant="primary" size="sm" onClick={() => setShowBomModal(true)}>
                <Layers className="h-4 w-4 mr-1.5" />
                Configure Bundle BOM
              </Button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {products
                .filter((p) => (p.multipack_count || 1) > 1)
                .map((bundleProd) => (
                  <div key={bundleProd.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/50 space-y-3">
                    <div className="flex items-start justify-between">
                      <div>
                        <span className="text-xs font-bold text-slate-900 block">{bundleProd.title}</span>
                        <span className="text-[10px] text-slate-500 font-mono">
                          SKU: {bundleProd.sku} • {bundleProd.multipack_count}-Piece Multipack Bundle
                        </span>
                      </div>
                      <Badge variant="info">{bundleProd.multipack_count}X BUNDLE</Badge>
                    </div>

                    <p className="text-[11px] text-slate-600 leading-relaxed">
                      When this {bundleProd.multipack_count}-pack is sold, the inventory engine automatically
                      deducts {bundleProd.multipack_count} individual garments from constituent stock without
                      manual intervention.
                    </p>

                    <div className="pt-2 border-t border-slate-200 flex justify-between items-center text-[11px]">
                      <span className="text-slate-500">Target Selling Price:</span>
                      <span className="font-bold text-slate-900 font-mono">₹{bundleProd.target_mrp || 499}</span>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        )}

        {/* Tab 3: Movements Audit Ledger */}
        {activeTab === "movements" && (
          <div className="p-4 space-y-3">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                    <th className="py-2.5 px-3 font-semibold">Timestamp</th>
                    <th className="py-2.5 px-3 font-semibold">Movement Type</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Qty Change</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Balance After</th>
                    <th className="py-2.5 px-3 font-semibold">Reference ID</th>
                    <th className="py-2.5 px-3 font-semibold">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono">
                  {movements.map((m) => (
                    <tr key={m.id} className="hover:bg-slate-50/50">
                      <td className="py-2.5 px-3 font-sans text-slate-500">
                        {new Date(m.created_at).toLocaleString()}
                      </td>
                      <td className="py-2.5 px-3 font-sans">
                        {m.movement_type === "INWARD" && <Badge variant="success">INWARD</Badge>}
                        {m.movement_type === "DISPATCH" && <Badge variant="danger">DISPATCH</Badge>}
                        {m.movement_type === "RETURN_RESTOCK" && <Badge variant="info">RESTOCK</Badge>}
                        {m.movement_type === "DAMAGE_WRITEOFF" && <Badge variant="warning">DAMAGED</Badge>}
                      </td>
                      <td
                        className={`py-2.5 px-3 text-right font-bold ${
                          m.quantity_change > 0 ? "text-emerald-600" : "text-rose-600"
                        }`}
                      >
                        {m.quantity_change > 0 ? `+${m.quantity_change}` : m.quantity_change}
                      </td>
                      <td className="py-2.5 px-3 text-right font-bold text-slate-900">
                        {m.balance_after}
                      </td>
                      <td className="py-2.5 px-3 text-slate-700">{m.reference_id || "—"}</td>
                      <td className="py-2.5 px-3 font-sans text-slate-500">{m.notes || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 4: Purchase Orders & Inwarding */}
        {activeTab === "pos" && (
          <div className="p-4 space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-700">
                Purchase Orders ({purchaseOrders.length})
              </span>
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  setNewPoNumber(`PO-${Date.now().toString().slice(-6)}`);
                  setShowCreatePoModal(true);
                }}
                className="text-xs bg-indigo-600 hover:bg-indigo-500"
              >
                <PlusCircle className="h-3.5 w-3.5 mr-1.5" />
                New Purchase Order
              </Button>
            </div>

            {purchaseOrders.length === 0 ? (
              <div className="p-12 text-center text-slate-400 text-xs">
                No purchase orders recorded yet. Click "New Purchase Order" to register incoming supplier orders.
              </div>
            ) : (
              <div className="overflow-x-auto border border-slate-200 rounded-lg">
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider font-sans">
                    <tr>
                      <th className="py-2.5 px-3">PO Number</th>
                      <th className="py-2.5 px-3">Date</th>
                      <th className="py-2.5 px-3">Supplier</th>
                      <th className="py-2.5 px-3">Lines</th>
                      <th className="py-2.5 px-3 text-right">Amount (₹)</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {purchaseOrders.map((po) => (
                      <tr key={po.id} className="hover:bg-slate-50">
                        <td className="py-2.5 px-3 font-bold text-slate-900">{po.po_number}</td>
                        <td className="py-2.5 px-3 text-slate-600">{po.order_date}</td>
                        <td className="py-2.5 px-3 text-slate-700 font-sans">{po.supplier_name || "Surat Mill"}</td>
                        <td className="py-2.5 px-3 text-slate-600 font-sans">{po.items_count} SKUs</td>
                        <td className="py-2.5 px-3 text-right font-bold text-slate-900">
                          ₹{po.total_amount?.toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 font-sans">
                          {po.status === "RECEIVED" ? (
                            <Badge variant="success">RECEIVED</Badge>
                          ) : po.status === "PARTIALLY_RECEIVED" ? (
                            <Badge variant="warning">PARTIAL</Badge>
                          ) : (
                            <Badge variant="info">ORDERED</Badge>
                          )}
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          {po.status !== "RECEIVED" ? (
                            <Button
                              size="sm"
                              variant="secondary"
                              className="text-xs py-1 px-2.5 text-indigo-600 border-indigo-200 hover:bg-indigo-50 font-sans"
                              onClick={() => {
                                setReceivingPo(po);
                                const initQ: Record<string, number> = {};
                                (po.items || []).forEach((it: any) => {
                                  initQ[it.variant_id] = it.ordered_quantity - it.received_quantity;
                                });
                                setReceiveQuantities(initQ);
                              }}
                            >
                              Receive Goods
                            </Button>
                          ) : (
                            <span className="text-slate-400 text-[11px] font-sans">Fulfilled</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Inward Modal */}
      <Modal
        isOpen={showInwardModal}
        onClose={() => setShowInwardModal(false)}
        title="Inward Physical Garment Stock"
      >
        <form onSubmit={handleInwardSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
              Select Garment Variant *
            </label>
            <select
              value={inwardVariantId}
              onChange={(e) => setInwardVariantId(e.target.value)}
              required
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white"
            >
              <option value="">-- Choose Variant --</option>
              {variants.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.variant_sku} ({v.size} - {v.color}) — Current: {v.stock_quantity}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Quantity Received (Units) *
              </label>
              <input
                type="number"
                min="1"
                value={inwardQty}
                onChange={(e) => setInwardQty(parseInt(e.target.value) || 0)}
                required
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Purchase Cost / Unit (₹) *
              </label>
              <input
                type="number"
                step="0.5"
                min="0"
                value={inwardCost}
                onChange={(e) => setInwardCost(parseFloat(e.target.value) || 0)}
                required
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono font-bold"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Supplier Name
              </label>
              <input
                type="text"
                value={inwardSupplier}
                onChange={(e) => setInwardSupplier(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Batch / Invoice Reference
              </label>
              <input
                type="text"
                value={inwardBatch}
                onChange={(e) => setInwardBatch(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" type="button" onClick={() => setShowInwardModal(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={inwardLoading || !inwardVariantId}>
              {inwardLoading ? "Inwarding..." : "Confirm Stock Inward"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* BOM Configuration Modal */}
      <Modal
        isOpen={showBomModal}
        onClose={() => setShowBomModal(false)}
        title="Configure Multipack Bill of Materials (BOM)"
      >
        <form onSubmit={handleBomSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
              Select Multipack Bundle Product *
            </label>
            <select
              value={bomProductId}
              onChange={(e) => setBomProductId(e.target.value)}
              required
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white"
            >
              <option value="">-- Choose Multipack Bundle --</option>
              {products
                .filter((p) => (p.multipack_count || 1) > 1)
                .map((p) => (
                  <option key={p.id} value={p.id}>
                    [{p.sku}] {p.title} ({p.multipack_count}-Pack)
                  </option>
                ))}
            </select>
          </div>

          <div className="space-y-2">
            <label className="block text-xs font-bold text-slate-700 uppercase">
              Constituent Variants Required per Pack
            </label>
            {bomComponents.map((comp, idx) => (
              <div key={idx} className="flex items-center gap-2">
                <select
                  value={comp.constituent_variant_id}
                  onChange={(e) => {
                    const updated = [...bomComponents];
                    updated[idx].constituent_variant_id = e.target.value;
                    setBomComponents(updated);
                  }}
                  required
                  className="flex-1 px-3 py-1.5 text-xs border border-slate-300 rounded-lg bg-white"
                >
                  <option value="">-- Select Constituent Variant --</option>
                  {variants.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.variant_sku} ({v.size} {v.color}) — Stock: {v.stock_quantity}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min="1"
                  max="10"
                  value={comp.quantity}
                  onChange={(e) => {
                    const updated = [...bomComponents];
                    updated[idx].quantity = parseInt(e.target.value) || 1;
                    setBomComponents(updated);
                  }}
                  className="w-16 px-2 py-1.5 text-xs border border-slate-300 rounded-lg text-center font-mono"
                />
                {bomComponents.length > 1 && (
                  <Button
                    variant="secondary"
                    size="sm"
                    type="button"
                    onClick={() => setBomComponents(bomComponents.filter((_, i) => i !== idx))}
                    className="text-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                )}
              </div>
            ))}
            <Button
              variant="secondary"
              size="sm"
              type="button"
              onClick={() => setBomComponents([...bomComponents, { constituent_variant_id: "", quantity: 1 }])}
            >
              + Add Component
            </Button>
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" type="button" onClick={() => setShowBomModal(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={bomLoading || !bomProductId}>
              {bomLoading ? "Configuring..." : "Save BOM Mapping"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Deduct Sale Modal */}
      <Modal
        isOpen={showSaleModal}
        onClose={() => setShowSaleModal(false)}
        title="Deduct Stock for Sale (Atomic Dispatch)"
      >
        <form onSubmit={handleDeductSaleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
              Select Product Sold *
            </label>
            <select
              value={saleProductId}
              onChange={(e) => setSaleProductId(e.target.value)}
              required
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white"
            >
              <option value="">-- Choose Product --</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  [{p.sku}] {p.title} ({p.multipack_count || 1}-Pack)
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Packs Sold *
              </label>
              <input
                type="number"
                min="1"
                value={salePacksSold}
                onChange={(e) => setSalePacksSold(parseInt(e.target.value) || 1)}
                required
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Order Reference ID *
              </label>
              <input
                type="text"
                value={saleOrderRef}
                onChange={(e) => setSaleOrderRef(e.target.value)}
                required
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" type="button" onClick={() => setShowSaleModal(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={saleLoading || !saleProductId}>
              {saleLoading ? "Deducting..." : "Confirm Dispatch"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Return Modal */}
      <Modal
        isOpen={showReturnModal}
        onClose={() => setShowReturnModal(false)}
        title="Process Return Restocking"
      >
        <form onSubmit={handleReturnSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
              Original Order Reference *
            </label>
            <input
              type="text"
              placeholder="e.g. ORD-9021"
              value={returnOrderRef}
              onChange={(e) => setReturnOrderRef(e.target.value)}
              required
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
              Select Product Returned *
            </label>
            <select
              value={returnProductId}
              onChange={(e) => setReturnProductId(e.target.value)}
              required
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white"
            >
              <option value="">-- Choose Product --</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  [{p.sku}] {p.title}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Packs Returned
              </label>
              <input
                type="number"
                min="1"
                value={returnPacks}
                onChange={(e) => setReturnPacks(parseInt(e.target.value) || 1)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Condition Assessment
              </label>
              <select
                value={returnCondition}
                onChange={(e) => setReturnCondition(e.target.value as any)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white"
              >
                <option value="SELLABLE">SELLABLE (Restores Stock)</option>
                <option value="DAMAGED">DAMAGED (Write-Off Only)</option>
              </select>
            </div>
          </div>

          <p className="text-[11px] text-slate-500">
            Note: If marked as <strong>DAMAGED</strong>, inventory will NOT be inflated, and a write-off
            movement is logged.
          </p>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" type="button" onClick={() => setShowReturnModal(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={returnLoading || !returnOrderRef}>
              {returnLoading ? "Processing..." : "Confirm Return"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Create Purchase Order Modal */}
      <Modal
        isOpen={showCreatePoModal}
        onClose={() => setShowCreatePoModal(false)}
        title="Create Supplier Purchase Order"
      >
        <form onSubmit={handleCreatePoSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                PO Reference Number *
              </label>
              <input
                type="text"
                value={newPoNumber}
                onChange={(e) => setNewPoNumber(e.target.value)}
                required
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                Supplier Name
              </label>
              <input
                type="text"
                value={newPoSupplier}
                onChange={(e) => setNewPoSupplier(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              />
            </div>
          </div>

          <div className="space-y-2 border-t border-slate-100 pt-3">
            <label className="block text-xs font-bold text-slate-700 uppercase">
              Ordered Garment Variants
            </label>
            {newPoItems.map((item, idx) => (
              <div key={idx} className="grid grid-cols-12 gap-2 items-center bg-slate-50 p-2 rounded-lg">
                <div className="col-span-6">
                  <select
                    value={item.variant_id}
                    onChange={(e) => {
                      const updated = [...newPoItems];
                      const selectedV = variants.find((v) => v.id === e.target.value);
                      updated[idx].variant_id = e.target.value;
                      if (selectedV) updated[idx].unit_cost = selectedV.purchase_cost || 35;
                      setNewPoItems(updated);
                    }}
                    required
                    className="w-full px-2 py-1.5 text-xs border border-slate-300 rounded bg-white"
                  >
                    <option value="">-- Choose SKU --</option>
                    {variants.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.variant_sku} ({v.size}/{v.color})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="col-span-3">
                  <input
                    type="number"
                    min="1"
                    placeholder="Qty"
                    value={item.ordered_quantity}
                    onChange={(e) => {
                      const updated = [...newPoItems];
                      updated[idx].ordered_quantity = parseInt(e.target.value) || 0;
                      setNewPoItems(updated);
                    }}
                    className="w-full px-2 py-1.5 text-xs border border-slate-300 rounded font-mono"
                  />
                </div>
                <div className="col-span-3">
                  <input
                    type="number"
                    min="0"
                    step="0.5"
                    placeholder="Cost ₹"
                    value={item.unit_cost}
                    onChange={(e) => {
                      const updated = [...newPoItems];
                      updated[idx].unit_cost = parseFloat(e.target.value) || 0;
                      setNewPoItems(updated);
                    }}
                    className="w-full px-2 py-1.5 text-xs border border-slate-300 rounded font-mono"
                  />
                </div>
              </div>
            ))}

            <Button
              size="sm"
              variant="secondary"
              type="button"
              className="text-xs"
              onClick={() => setNewPoItems([...newPoItems, { variant_id: "", ordered_quantity: 100, unit_cost: 35 }])}
            >
              + Add Another SKU
            </Button>
          </div>

          <p className="text-[11px] text-slate-500">
            Note: Creating a PO records the commitment in <strong>ORDERED</strong> status. Stock is only incremented when goods are physically received.
          </p>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" type="button" onClick={() => setShowCreatePoModal(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit">
              Save Purchase Order
            </Button>
          </div>
        </form>
      </Modal>

      {/* Receive Purchase Order Modal */}
      {receivingPo && (
        <Modal
          isOpen={true}
          onClose={() => setReceivingPo(null)}
          title={`Inward Physical Delivery — ${receivingPo.po_number}`}
        >
          <form onSubmit={handleReceivePoSubmit} className="space-y-4">
            <div className="p-3 bg-indigo-50 border border-indigo-200 rounded-xl text-xs text-indigo-900">
              <span className="font-bold block">Goods Receipt & Audit Inwarding</span>
              <p className="mt-0.5">
                Enter the verified received quantities from your physical delivery inspection. Inventory will be updated atomically with immutable audit ledger entries.
              </p>
            </div>

            <div className="space-y-3">
              {(receivingPo.items || []).map((it: any) => {
                const remaining = it.ordered_quantity - it.received_quantity;
                return (
                  <div key={it.variant_id} className="p-3 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between gap-3 text-xs">
                    <div>
                      <span className="font-bold text-slate-900 block">{it.variant_sku}</span>
                      <span className="text-[11px] text-slate-500">
                        Ordered: {it.ordered_quantity} | Already Received: {it.received_quantity} | Remaining: {remaining}
                      </span>
                    </div>
                    <div className="w-28 shrink-0">
                      <label className="text-[10px] text-slate-500 block mb-0.5">Receive Qty</label>
                      <input
                        type="number"
                        min="0"
                        max={remaining}
                        value={receiveQuantities[it.variant_id] ?? remaining}
                        onChange={(e) =>
                          setReceiveQuantities({
                            ...receiveQuantities,
                            [it.variant_id]: parseInt(e.target.value) || 0,
                          })
                        }
                        className="w-full px-2 py-1 text-xs border border-slate-300 rounded font-mono font-bold"
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                  Delivery Invoice / Challan #
                </label>
                <input
                  type="text"
                  placeholder="e.g. INV-2026-99"
                  value={receiveInvoice}
                  onChange={(e) => setReceiveInvoice(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                  Warehouse Notes
                </label>
                <input
                  type="text"
                  placeholder="e.g. Inspected 100% undamaged"
                  value={receiveNotes}
                  onChange={(e) => setReceiveNotes(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
                />
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
              <Button variant="secondary" size="sm" type="button" onClick={() => setReceivingPo(null)}>
                Cancel
              </Button>
              <Button variant="primary" size="sm" type="submit" className="bg-emerald-600 hover:bg-emerald-500">
                Confirm Physical Inwarding
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
