import React, { useState, useEffect } from "react";
import { api } from "../services/api";
import type {
  SalesOverview,
  ProductPerformanceItem,
  ReconciliationSummary,
  ReconciliationItem,
  ReturnAnalytics,
  InventoryVelocityItem,
  ImportPreviewResponse,
  SalesImportBatch,
} from "../types/sales";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { Modal } from "../components/ui/Modal";
import {
  Upload,
  FileSpreadsheet,
  TrendingUp,
  AlertTriangle,
  RotateCcw,
  CheckCircle2,
  DollarSign,
  ShieldCheck,
  RefreshCw,
  Truck,
  Layers,
} from "lucide-react";

export const AnalyticsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<
    "overview" | "importer" | "reconciliation" | "returns" | "velocity"
  >("overview");
  const [period, setPeriod] = useState<string>("30d");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Data states
  const [overview, setOverview] = useState<SalesOverview | null>(null);
  const [performance, setPerformance] = useState<ProductPerformanceItem[]>([]);
  const [reconSummary, setReconSummary] = useState<ReconciliationSummary | null>(null);
  const [reconItems, setReconItems] = useState<ReconciliationItem[]>([]);
  const [reconFilter, setReconFilter] = useState<string>("ALL");
  const [returnAnalytics, setReturnAnalytics] = useState<ReturnAnalytics | null>(null);
  const [velocityItems, setVelocityItems] = useState<InventoryVelocityItem[]>([]);
  const [importBatches, setImportBatches] = useState<SalesImportBatch[]>([]);

  // Importer states
  const [uploading, setUploading] = useState<boolean>(false);
  const [preview, setPreview] = useState<ImportPreviewResponse | null>(null);
  const [columnOverrides, setColumnOverrides] = useState<Record<string, string>>({});
  const [selectedReportType, setSelectedReportType] = useState<string>("ORDERS");
  const [importSuccessMsg, setImportSuccessMsg] = useState<string | null>(null);

  // Dispute modal state
  const [disputeModalItem, setDisputeModalItem] = useState<ReconciliationItem | null>(null);
  const [disputeStatus, setDisputeStatus] = useState<string>("DISPUTED");
  const [disputeNotes, setDisputeNotes] = useState<string>("");
  const [savingDispute, setSavingDispute] = useState<boolean>(false);

  // Load initial data
  useEffect(() => {
    loadData();
  }, [period, activeTab]);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      if (activeTab === "overview") {
        const [ov, perf] = await Promise.all([
          api.getSalesOverview(period),
          api.getProductPerformance(period),
        ]);
        setOverview(ov);
        setPerformance(perf);
      } else if (activeTab === "importer") {
        const batches = await api.getImportBatches(20);
        setImportBatches(batches);
      } else if (activeTab === "reconciliation") {
        const [sum, items] = await Promise.all([
          api.getReconciliationSummary(),
          api.getReconciliationItems({ status: reconFilter === "ALL" ? undefined : reconFilter }),
        ]);
        setReconSummary(sum);
        setReconItems(items);
      } else if (activeTab === "returns") {
        const ret = await api.getReturnAnalytics({ days: period === "7d" ? 7 : period === "90d" ? 90 : 30 });
        setReturnAnalytics(ret);
      } else if (activeTab === "velocity") {
        const vel = await api.getInventoryVelocity({ analysis_days: 30 });
        setVelocityItems(vel);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load sales data");
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setError(null);
    setImportSuccessMsg(null);
    try {
      const p = await api.uploadSalesFile(file);
      setPreview(p);
      setColumnOverrides(p.suggested_mappings || {});
      setSelectedReportType(p.report_type);
    } catch (err: any) {
      setError(err.message || "Failed to parse uploaded file");
    } finally {
      setUploading(false);
    }
  };

  const handleConfirmImport = async () => {
    if (!preview) return;
    setUploading(true);
    setError(null);
    try {
      const res = await api.confirmSalesImport({
        preview_token: preview.preview_token,
        report_type: selectedReportType,
        column_mapping: columnOverrides,
      });
      setImportSuccessMsg(
        `Successfully imported batch ${res.batch_number}: ${res.imported_rows} rows added, ${res.duplicate_rows} duplicates skipped.`
      );
      setPreview(null);
      // Reload batches
      const batches = await api.getImportBatches(20);
      setImportBatches(batches);
    } catch (err: any) {
      setError(err.message || "Import execution failed");
    } finally {
      setUploading(false);
    }
  };

  const handleRunReconAudit = async () => {
    setLoading(true);
    try {
      await api.runReconciliationAudit();
      const [sum, items] = await Promise.all([
        api.getReconciliationSummary(),
        api.getReconciliationItems({ status: reconFilter === "ALL" ? undefined : reconFilter }),
      ]);
      setReconSummary(sum);
      setReconItems(items);
    } catch (err: any) {
      setError(err.message || "Audit run failed");
    } finally {
      setLoading(false);
    }
  };

  const handleSaveDispute = async () => {
    if (!disputeModalItem) return;
    setSavingDispute(true);
    try {
      await api.updateDisputeStatus(disputeModalItem.id, disputeStatus, disputeNotes);
      setDisputeModalItem(null);
      // Refresh items
      const items = await api.getReconciliationItems({ status: reconFilter === "ALL" ? undefined : reconFilter });
      setReconItems(items);
    } catch (err: any) {
      setError(err.message || "Failed to update dispute status");
    } finally {
      setSavingDispute(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Sales Intelligence & Settlement Reconciliation
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Reconcile actual Meesho bank payouts, measure returns with statistically sound denominators, and prevent stockouts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {["overview", "returns"].includes(activeTab) && (
            <div className="flex bg-slate-100 p-1 rounded-lg border border-slate-200">
              {["7d", "30d", "90d", "all"].map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(p)}
                  className={`px-3 py-1 text-xs font-medium rounded-md transition-all ${
                    period === p ? "bg-white text-slate-900 shadow-xs" : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {p.toUpperCase()}
                </button>
              ))}
            </div>
          )}
          <Button variant="secondary" size="sm" onClick={loadData} disabled={loading}>
            <RefreshCw className={`h-4 w-4 mr-1.5 ${loading ? "animate-spin" : ""}`} /> Refresh
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-800 flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 text-red-600 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">Operation Error</p>
            <p className="text-xs mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {/* Main Tabs */}
      <div className="flex border-b border-slate-200 gap-6">
        {[
          { id: "overview", label: "Sales Overview & Performance", icon: TrendingUp },
          { id: "importer", label: "Meesho File Importer", icon: Upload },
          { id: "reconciliation", label: "Settlement Reconciliation", icon: DollarSign },
          { id: "returns", label: "Returns & Quality Radar", icon: RotateCcw },
          { id: "velocity", label: "Inventory Velocity & ROP", icon: Layers },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`flex items-center gap-2 pb-3 text-sm font-medium border-b-2 transition-all ${
                isActive
                  ? "border-blue-600 text-blue-600"
                  : "border-transparent text-slate-500 hover:text-slate-900 hover:border-slate-300"
              }`}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Sales Overview */}
      {activeTab === "overview" && (
        <div className="space-y-6">
          {/* KPI Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Gross Sales</span>
              <div className="text-2xl font-bold text-slate-900 mt-2">
                ₹{overview ? overview.gross_sales.toLocaleString("en-IN") : "0"}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {overview ? overview.total_orders : 0} total orders placed
              </div>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Realized Revenue</span>
              <div className="text-2xl font-bold text-blue-600 mt-2">
                ₹{overview ? overview.realized_sales.toLocaleString("en-IN") : "0"}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {overview ? overview.delivered_orders : 0} orders successfully delivered
              </div>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Bank Settlements</span>
              <div className="text-2xl font-bold text-emerald-600 mt-2">
                ₹{overview ? overview.actual_settlement_received.toLocaleString("en-IN") : "0"}
              </div>
              <div className="text-xs text-emerald-700 font-medium mt-1">
                Actual payout credited to bank
              </div>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Est. Operating Profit</span>
              <div className="text-2xl font-bold text-indigo-900 mt-2">
                ₹{overview ? overview.estimated_operating_profit.toLocaleString("en-IN") : "0"}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                Net margin: {overview && overview.realized_sales > 0
                  ? ((overview.estimated_operating_profit / overview.realized_sales) * 100).toFixed(1)
                  : "0"}%
              </div>
            </div>
          </div>

          {/* Rates Banner */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-slate-50 p-4 rounded-xl border border-slate-200">
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-orange-100 flex items-center justify-center text-orange-700">
                <RotateCcw className="h-5 w-5" />
              </div>
              <div>
                <span className="text-xs font-semibold text-slate-600">Customer Return Rate</span>
                <div className="text-lg font-bold text-slate-900">
                  {overview ? overview.customer_return_rate : 0}%
                </div>
                <span className="text-[11px] text-slate-500">Of delivered orders</span>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-amber-100 flex items-center justify-center text-amber-700">
                <Truck className="h-5 w-5" />
              </div>
              <div>
                <span className="text-xs font-semibold text-slate-600">Courier RTO Rate</span>
                <div className="text-lg font-bold text-slate-900">
                  {overview ? overview.rto_rate : 0}%
                </div>
                <span className="text-[11px] text-slate-500">Of dispatched orders</span>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-rose-100 flex items-center justify-center text-rose-700">
                <AlertTriangle className="h-5 w-5" />
              </div>
              <div>
                <span className="text-xs font-semibold text-slate-600">Cancellation Rate</span>
                <div className="text-lg font-bold text-slate-900">
                  {overview ? overview.cancellation_rate : 0}%
                </div>
                <span className="text-[11px] text-slate-500">Pre-dispatch cancellations</span>
              </div>
            </div>
          </div>

          {/* Performance Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
              <h3 className="font-semibold text-slate-900">Product & SKU Performance</h3>
              <span className="text-xs text-slate-500">Deconstructed costs and contribution</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="py-3 px-4 font-semibold">SKU / Title</th>
                    <th className="py-3 px-4 font-semibold">Category</th>
                    <th className="py-3 px-4 font-semibold text-right">Orders</th>
                    <th className="py-3 px-4 font-semibold text-right">Units</th>
                    <th className="py-3 px-4 font-semibold text-right">Realized Revenue</th>
                    <th className="py-3 px-4 font-semibold text-right">Garment Cost</th>
                    <th className="py-3 px-4 font-semibold text-right">Logistics</th>
                    <th className="py-3 px-4 font-semibold text-right">Net Profit</th>
                    <th className="py-3 px-4 font-semibold text-right">Margin %</th>
                    <th className="py-3 px-4 font-semibold text-right">Return Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {performance.length === 0 ? (
                    <tr>
                      <td colSpan={10} className="py-8 text-center text-slate-400">
                        No performance records found. Import Meesho order CSV to see real figures.
                      </td>
                    </tr>
                  ) : (
                    performance.map((item) => (
                      <tr key={item.sku} className="hover:bg-slate-50/50">
                        <td className="py-3 px-4">
                          <span className="font-medium text-slate-900 block">{item.sku}</span>
                          <span className="text-[11px] text-slate-500 block truncate max-w-xs">{item.product_name}</span>
                        </td>
                        <td className="py-3 px-4 text-slate-600">{item.category}</td>
                        <td className="py-3 px-4 text-right font-medium text-slate-900">{item.orders}</td>
                        <td className="py-3 px-4 text-right text-slate-600">{item.units_sold}</td>
                        <td className="py-3 px-4 text-right font-semibold text-slate-900">₹{item.revenue.toFixed(2)}</td>
                        <td className="py-3 px-4 text-right text-slate-600">₹{item.purchase_cost.toFixed(2)}</td>
                        <td className="py-3 px-4 text-right text-slate-600">₹{item.logistics_cost.toFixed(2)}</td>
                        <td className={`py-3 px-4 text-right font-bold ${item.profit >= 0 ? "text-emerald-600" : "text-rose-600"}`}>
                          ₹{item.profit.toFixed(2)}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <Badge variant={item.margin_pct >= 20 ? "success" : item.margin_pct >= 10 ? "info" : "danger"}>
                            {item.margin_pct.toFixed(1)}%
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-right text-slate-600">{item.return_rate_pct.toFixed(1)}%</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Meesho Importer */}
      {activeTab === "importer" && (
        <div className="space-y-6">
          {importSuccessMsg && (
            <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-sm text-emerald-800 flex items-center gap-3">
              <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" />
              <p className="font-medium">{importSuccessMsg}</p>
            </div>
          )}

          {/* Upload Area */}
          <div className="bg-white p-8 rounded-xl border-2 border-dashed border-slate-300 text-center hover:border-blue-500 transition-all">
            <input
              type="file"
              id="fileInput"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileUpload}
              className="hidden"
            />
            <label htmlFor="fileInput" className="cursor-pointer block">
              <div className="h-16 w-16 bg-blue-50 text-blue-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
                <FileSpreadsheet className="h-8 w-8" />
              </div>
              <h3 className="text-base font-semibold text-slate-900">
                Upload Meesho Sales, Settlement, or Return Report
              </h3>
              <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
                Select or drag & drop native Meesho CSV or XLSX export files. SellerPilot auto-detects report type and columns.
              </p>
              <Button variant="primary" size="sm" className="mt-4" disabled={uploading}>
                {uploading ? "Analyzing File..." : "Select File"}
              </Button>
            </label>
          </div>

          {/* Preview Modal / Step */}
          {preview && (
            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-5">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-lg font-bold text-slate-900">Import File Preview & Column Mapping</h3>
                  <p className="text-xs text-slate-500">
                    File: <span className="font-semibold text-slate-700">{preview.file_name}</span> ({preview.total_rows} total rows)
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <select
                    value={selectedReportType}
                    onChange={(e) => setSelectedReportType(e.target.value)}
                    className="text-xs font-semibold bg-slate-50 border border-slate-300 rounded-lg px-3 py-1.5 text-slate-800"
                  >
                    <option value="ORDERS">Orders Report</option>
                    <option value="SETTLEMENTS">Settlements / Payout Report</option>
                    <option value="RETURNS">Returns & RTO Report</option>
                    <option value="ADVERTISING">Ad Spend Report</option>
                  </select>
                  <Button variant="primary" size="sm" onClick={handleConfirmImport} disabled={uploading}>
                    Confirm & Ingest Data
                  </Button>
                </div>
              </div>

              {/* Duplicate or Warning Bar */}
              {preview.duplicate_rows > 0 && (
                <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800 flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0" />
                  <span>
                    Detected {preview.duplicate_rows} duplicate rows in sample. These will be safely skipped to preserve idempotency.
                  </span>
                </div>
              )}

              {/* Column Mapping Selector Grid */}
              <div>
                <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-3">Column Mappings</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                  {Object.entries(columnOverrides).map(([stdKey, mappedHeader]) => (
                    <div key={stdKey} className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                      <span className="text-[11px] font-semibold text-slate-600 block uppercase">{stdKey.replace(/_/g, " ")}</span>
                      <select
                        value={mappedHeader}
                        onChange={(e) => setColumnOverrides({ ...columnOverrides, [stdKey]: e.target.value })}
                        className="w-full text-xs bg-white border border-slate-300 rounded mt-1.5 px-2 py-1 text-slate-800"
                      >
                        {preview.detected_columns.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>
              </div>

              {/* Sample Rows Preview */}
              <div>
                <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">Sample Rows</h4>
                <div className="overflow-x-auto border border-slate-200 rounded-lg">
                  <table className="w-full text-left text-[11px]">
                    <thead className="bg-slate-100 text-slate-600">
                      <tr>
                        {preview.detected_columns.slice(0, 8).map((col) => (
                          <th key={col} className="p-2 border-r border-slate-200 font-semibold">{col}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {preview.sample_rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-slate-50">
                          {preview.detected_columns.slice(0, 8).map((col) => (
                            <td key={col} className="p-2 border-r border-slate-100 text-slate-700">
                              {String(row[col] ?? "")}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* Import History Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
              <h3 className="font-semibold text-slate-900">Recent Import Batches</h3>
              <span className="text-xs text-slate-500">Immutable audit log</span>
            </div>
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4 font-semibold">Batch Number</th>
                  <th className="py-3 px-4 font-semibold">File Name</th>
                  <th className="py-3 px-4 font-semibold">Type</th>
                  <th className="py-3 px-4 font-semibold text-right">Total Rows</th>
                  <th className="py-3 px-4 font-semibold text-right">Imported</th>
                  <th className="py-3 px-4 font-semibold text-right">Duplicates</th>
                  <th className="py-3 px-4 font-semibold text-right">Errors</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {importBatches.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="py-6 text-center text-slate-400">
                      No import batches recorded yet.
                    </td>
                  </tr>
                ) : (
                  importBatches.map((b) => (
                    <tr key={b.id} className="hover:bg-slate-50/50">
                      <td className="py-3 px-4 font-medium text-slate-900">{b.batch_number}</td>
                      <td className="py-3 px-4 text-slate-700">{b.file_name}</td>
                      <td className="py-3 px-4">
                        <Badge variant="info">{b.report_type}</Badge>
                      </td>
                      <td className="py-3 px-4 text-right text-slate-600">{b.total_rows}</td>
                      <td className="py-3 px-4 text-right font-semibold text-emerald-600">{b.imported_rows}</td>
                      <td className="py-3 px-4 text-right text-amber-600">{b.duplicate_rows}</td>
                      <td className="py-3 px-4 text-right text-rose-600">{b.error_rows}</td>
                      <td className="py-3 px-4">
                        <Badge variant={b.status === "COMPLETED" ? "success" : "warning"}>{b.status}</Badge>
                      </td>
                      <td className="py-3 px-4 text-slate-500">
                        {new Date(b.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 3: Settlement Reconciliation */}
      {activeTab === "reconciliation" && (
        <div className="space-y-6">
          {/* Summary KPIs */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Expected Payout</span>
              <div className="text-2xl font-bold text-slate-900 mt-2">
                ₹{reconSummary ? reconSummary.total_expected_payout.toFixed(2) : "0.00"}
              </div>
              <span className="text-xs text-slate-500 mt-1 block">Phase 3 Unit Economics Model</span>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Actual Bank Payout</span>
              <div className="text-2xl font-bold text-blue-600 mt-2">
                ₹{reconSummary ? reconSummary.total_actual_payout.toFixed(2) : "0.00"}
              </div>
              <span className="text-xs text-slate-500 mt-1 block">
                {reconSummary ? reconSummary.matched_count : 0} matched orders
              </span>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Unexplained Deductions</span>
              <div className="text-2xl font-bold text-rose-600 mt-2">
                ₹{reconSummary ? reconSummary.total_unexplained_deductions.toFixed(2) : "0.00"}
              </div>
              <span className="text-xs text-rose-700 font-medium mt-1 block">
                {reconSummary ? reconSummary.underpaid_count : 0} underpaid orders
              </span>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">Disputed Orders</span>
              <div className="text-2xl font-bold text-amber-600 mt-2">
                {reconSummary ? reconSummary.disputed_count : 0}
              </div>
              <span className="text-xs text-slate-500 mt-1 block">Disputes pending resolution</span>
            </div>
          </div>

          {/* Statutory Tax Asset Callout */}
          <div className="bg-indigo-50 border border-indigo-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-start gap-3">
              <ShieldCheck className="h-6 w-6 text-indigo-700 shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-bold text-indigo-950">Statutory Tax Credits (Balance Sheet Assets)</h4>
                <p className="text-xs text-indigo-800 mt-0.5">
                  TCS and TDS are statutory tax credits recoverable on your GST and Income Tax returns, strictly segregated from marketplace expenses.
                </p>
              </div>
            </div>
            <div className="flex items-center gap-4 shrink-0">
              <div className="text-right">
                <span className="text-[11px] font-semibold text-indigo-700 uppercase block">Recoverable GST TCS (0.5%)</span>
                <span className="text-base font-bold text-indigo-950">₹{reconSummary ? reconSummary.total_tcs.toFixed(2) : "0.00"}</span>
              </div>
              <div className="h-8 w-px bg-indigo-200" />
              <div className="text-right">
                <span className="text-[11px] font-semibold text-indigo-700 uppercase block">Recoverable IT TDS (0.1%)</span>
                <span className="text-base font-bold text-indigo-950">₹{reconSummary ? reconSummary.total_tds.toFixed(2) : "0.00"}</span>
              </div>
            </div>
          </div>

          {/* Table Filters & Audit Action */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-slate-600">Filter Status:</span>
              {["ALL", "MATCHED", "UNDERPAID", "OVERPAID", "UNMATCHED"].map((st) => (
                <button
                  key={st}
                  onClick={() => setReconFilter(st)}
                  className={`px-2.5 py-1 text-xs font-medium rounded-lg border transition-all ${
                    reconFilter === st
                      ? "bg-slate-900 text-white border-slate-900"
                      : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  {st}
                </button>
              ))}
            </div>
            <Button variant="secondary" size="sm" onClick={handleRunReconAudit}>
              <RefreshCw className="h-3.5 w-3.5 mr-1" /> Re-audit Expected Payouts
            </Button>
          </div>

          {/* Reconciliation Items Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="py-3 px-4 font-semibold">Sub-Order ID</th>
                    <th className="py-3 px-4 font-semibold">Settlement ID</th>
                    <th className="py-3 px-4 font-semibold text-right">Gross Sale</th>
                    <th className="py-3 px-4 font-semibold text-right">Shipping</th>
                    <th className="py-3 px-4 font-semibold text-right">TCS/TDS</th>
                    <th className="py-3 px-4 font-semibold text-right">Actual Payout</th>
                    <th className="py-3 px-4 font-semibold text-right">Expected Payout</th>
                    <th className="py-3 px-4 font-semibold text-right">Variance</th>
                    <th className="py-3 px-4 font-semibold">Recon Status</th>
                    <th className="py-3 px-4 font-semibold">Dispute</th>
                    <th className="py-3 px-4 font-semibold text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {reconItems.length === 0 ? (
                    <tr>
                      <td colSpan={11} className="py-8 text-center text-slate-400">
                        No reconciled settlement items found for this filter.
                      </td>
                    </tr>
                  ) : (
                    reconItems.map((item) => (
                      <tr key={item.id} className="hover:bg-slate-50/50">
                        <td className="py-3 px-4 font-medium text-slate-900">{item.sub_order_id}</td>
                        <td className="py-3 px-4 text-slate-600">{item.settlement_id}</td>
                        <td className="py-3 px-4 text-right text-slate-900">₹{item.gross_amount.toFixed(2)}</td>
                        <td className="py-3 px-4 text-right text-slate-600">₹{item.forward_shipping.toFixed(2)}</td>
                        <td className="py-3 px-4 text-right text-slate-600">
                          ₹{(item.tcs + item.tds).toFixed(2)}
                        </td>
                        <td className="py-3 px-4 text-right font-semibold text-slate-900">₹{item.net_payout.toFixed(2)}</td>
                        <td className="py-3 px-4 text-right text-slate-600">₹{item.expected_net_payout.toFixed(2)}</td>
                        <td className={`py-3 px-4 text-right font-bold ${item.variance < -1 ? "text-rose-600" : item.variance > 1 ? "text-emerald-600" : "text-slate-700"}`}>
                          {item.variance > 0 ? `+₹${item.variance.toFixed(2)}` : `₹${item.variance.toFixed(2)}`}
                        </td>
                        <td className="py-3 px-4">
                          <Badge
                            variant={
                              item.reconciliation_status === "MATCHED" || item.reconciliation_status === "MATCHED_ROUNDING"
                                ? "success"
                                : item.reconciliation_status === "UNDERPAID"
                                ? "danger"
                                : "warning"
                            }
                          >
                            {item.reconciliation_status}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={item.dispute_status === "DISPUTED" ? "danger" : "neutral"}>
                            {item.dispute_status}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-right">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setDisputeModalItem(item);
                              setDisputeStatus(item.dispute_status);
                              setDisputeNotes(item.dispute_notes || "");
                            }}
                          >
                            Update
                          </Button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Returns & Quality Radar */}
      {activeTab === "returns" && (
        <div className="space-y-6">
          {returnAnalytics?.low_sample_warning && (
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800 flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0" />
              <span>{returnAnalytics.low_sample_warning}</span>
            </div>
          )}

          {/* Quality Alerts */}
          {returnAnalytics && returnAnalytics.quality_alerts.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Active Quality Alerts</h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {returnAnalytics.quality_alerts.map((alert, i) => (
                  <div
                    key={i}
                    className={`p-4 rounded-xl border flex items-start gap-3 ${
                      alert.severity === "CRITICAL"
                        ? "bg-rose-50 border-rose-200 text-rose-900"
                        : "bg-amber-50 border-amber-200 text-amber-900"
                    }`}
                  >
                    <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-xs uppercase tracking-wide">{alert.entity_name}</span>
                        {alert.is_low_sample && (
                          <Badge variant="warning" className="text-[10px]">Low Sample Size</Badge>
                        )}
                      </div>
                      <p className="text-xs mt-1">{alert.message}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Breakdown by Return Reason */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <h4 className="text-sm font-bold text-slate-900 mb-4">Customer Return Reason Breakdown</h4>
              <div className="space-y-3">
                {returnAnalytics?.return_reasons_breakdown.map((r) => (
                  <div key={r.reason_category} className="space-y-1">
                    <div className="flex justify-between text-xs font-medium">
                      <span className="text-slate-700">{r.reason_category.replace(/_/g, " ")}</span>
                      <span className="text-slate-900 font-bold">{r.percentage}% ({r.count})</span>
                    </div>
                    <div className="w-full bg-slate-100 rounded-full h-2">
                      <div
                        className="bg-blue-600 h-2 rounded-full transition-all"
                        style={{ width: `${Math.min(100, r.percentage)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Breakdown by Size */}
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <h4 className="text-sm font-bold text-slate-900 mb-4">Return Rate by Size</h4>
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="py-2 px-3 font-semibold">Size</th>
                    <th className="py-2 px-3 font-semibold text-right">Dispatched</th>
                    <th className="py-2 px-3 font-semibold text-right">Delivered</th>
                    <th className="py-2 px-3 font-semibold text-right">Customer Return %</th>
                    <th className="py-2 px-3 font-semibold text-right">RTO %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {returnAnalytics?.size_breakdown.map((sz) => (
                    <tr key={sz.size}>
                      <td className="py-2.5 px-3 font-semibold text-slate-900">{sz.size}</td>
                      <td className="py-2.5 px-3 text-right text-slate-600">{sz.dispatched}</td>
                      <td className="py-2.5 px-3 text-right text-slate-600">{sz.delivered}</td>
                      <td className="py-2.5 px-3 text-right font-bold text-slate-900">{sz.customer_return_rate.toFixed(1)}%</td>
                      <td className="py-2.5 px-3 text-right text-slate-600">{sz.rto_rate.toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Inventory Velocity */}
      {activeTab === "velocity" && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-slate-900">Inventory Velocity & Reorder Points</h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Formula: ROP = (Average Daily Demand × Lead Time) + Safety Stock
                </p>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="py-3 px-4 font-semibold">Product SKU</th>
                    <th className="py-3 px-4 font-semibold">Size / Color</th>
                    <th className="py-3 px-4 font-semibold text-right">Current Stock</th>
                    <th className="py-3 px-4 font-semibold text-right">Daily Velocity</th>
                    <th className="py-3 px-4 font-semibold text-right">Stock Cover</th>
                    <th className="py-3 px-4 font-semibold text-right">Reorder Point (ROP)</th>
                    <th className="py-3 px-4 font-semibold text-right">Suggested Reorder</th>
                    <th className="py-3 px-4 font-semibold">Urgency Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {velocityItems.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="py-8 text-center text-slate-400">
                        No product variants found to forecast.
                      </td>
                    </tr>
                  ) : (
                    velocityItems.map((item) => (
                      <tr key={item.variant_sku} className="hover:bg-slate-50/50">
                        <td className="py-3 px-4">
                          <span className="font-semibold text-slate-900 block">{item.variant_sku}</span>
                          <span className="text-[11px] text-slate-500 block truncate max-w-xs">{item.product_name}</span>
                        </td>
                        <td className="py-3 px-4 text-slate-600">
                          {item.size} / {item.color}
                        </td>
                        <td className="py-3 px-4 text-right font-bold text-slate-900">{item.current_stock}</td>
                        <td className="py-3 px-4 text-right text-slate-700 font-medium">{item.avg_daily_sales.toFixed(1)} / day</td>
                        <td className="py-3 px-4 text-right text-slate-700">
                          {item.stock_cover_days > 365 ? "> 1 yr" : `${item.stock_cover_days.toFixed(0)} days`}
                        </td>
                        <td className="py-3 px-4 text-right font-semibold text-slate-900">{item.reorder_point} units</td>
                        <td className="py-3 px-4 text-right font-bold text-blue-600">
                          {item.suggested_reorder_qty > 0 ? `+${item.suggested_reorder_qty} units` : "0"}
                        </td>
                        <td className="py-3 px-4">
                          <Badge
                            variant={
                              item.recommendation_status === "RESTOCK_IMMEDIATELY"
                                ? "danger"
                                : item.recommendation_status === "RESTOCK_SOON"
                                ? "warning"
                                : "success"
                            }
                          >
                            {item.recommendation_status.replace(/_/g, " ")}
                          </Badge>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Dispute Status Update Modal */}
      {disputeModalItem && (
        <Modal
          isOpen={!!disputeModalItem}
          onClose={() => setDisputeModalItem(null)}
          title={`Update Settlement Dispute (${disputeModalItem.sub_order_id})`}
        >
          <div className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-700 block mb-1">Dispute Status</label>
              <select
                value={disputeStatus}
                onChange={(e) => setDisputeStatus(e.target.value)}
                className="w-full text-xs border border-slate-300 rounded-lg p-2.5 text-slate-900 bg-white"
              >
                <option value="PENDING_INVESTIGATION">Pending Investigation</option>
                <option value="VERIFIED">Verified / Accurate</option>
                <option value="DISPUTED">Disputed (Ticket Raised with Meesho)</option>
                <option value="EXPLAINED">Explained / Reconciled Variance</option>
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-slate-700 block mb-1">Investigation Notes & Ticket ID</label>
              <textarea
                value={disputeNotes}
                onChange={(e) => setDisputeNotes(e.target.value)}
                placeholder="Enter Meesho helpdesk ticket ID, date raised, or reason for deduction..."
                rows={3}
                className="w-full text-xs border border-slate-300 rounded-lg p-2.5 text-slate-900 bg-white"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
              <Button variant="secondary" size="sm" onClick={() => setDisputeModalItem(null)}>
                Cancel
              </Button>
              <Button variant="primary" size="sm" onClick={handleSaveDispute} disabled={savingDispute}>
                {savingDispute ? "Saving..." : "Save Dispute Status"}
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};
