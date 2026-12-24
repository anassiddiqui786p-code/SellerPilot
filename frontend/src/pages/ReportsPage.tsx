import React, { useState, useEffect } from "react";
import { api } from "../services/api";
import type { BusinessReport } from "../types/sales";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import {
  Download,
  CheckCircle2,
  PlusCircle,
} from "lucide-react";

export const ReportsPage: React.FC = () => {
  const [reports, setReports] = useState<BusinessReport[]>([]);
  const [selectedReport, setSelectedReport] = useState<BusinessReport | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [generating, setGenerating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadReports();
  }, []);

  const loadReports = async () => {
    setLoading(true);
    try {
      const data = await api.getBusinessReports(20);
      setReports(data);
      if (data.length > 0 && !selectedReport) {
        setSelectedReport(data[0]);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load business reports");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async (type: "WEEKLY" | "MONTHLY") => {
    setGenerating(true);
    setError(null);
    try {
      const rep = await api.generateBusinessReport(type);
      setReports((prev) => [rep, ...prev]);
      setSelectedReport(rep);
    } catch (err: any) {
      setError(err.message || "Failed to generate report");
    } finally {
      setGenerating(false);
    }
  };

  const handleDownloadCsv = async (reportId: string) => {
    try {
      const csvData = await api.exportReportCsv(reportId);
      const blob = new Blob([csvData], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.setAttribute("href", url);
      link.setAttribute("download", `sellerpilot_report_${reportId.substring(0, 8)}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err: any) {
      setError(err.message || "Failed to export report CSV");
    }
  };

  const sm = selectedReport?.summary_metrics || {};
  const cj = selectedReport?.content_json || {};

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Executive Business Performance Reports
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Weekly and monthly financial audits clearly segregating actual settled figures from calculated estimates.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => handleGenerate("WEEKLY")}
            disabled={generating}
          >
            <PlusCircle className="h-4 w-4 mr-1.5" /> Generate Weekly
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={() => handleGenerate("MONTHLY")}
            disabled={generating}
          >
            <PlusCircle className="h-4 w-4 mr-1.5" /> Generate Monthly
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-800">
          {error}
        </div>
      )}

      {/* Main Grid: Report List (Left) and Detail View (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Reports Index */}
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs h-[720px] flex flex-col">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-3">
            <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">Saved Reports</span>
            <span className="text-xs text-slate-400">{reports.length} total</span>
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1">
            {loading ? (
              <div className="text-center py-12 text-slate-400 text-xs">
                Loading saved reports...
              </div>
            ) : reports.length === 0 ? (
              <div className="text-center py-12 text-slate-400 text-xs">
                No reports generated yet. Click above to create one.
              </div>
            ) : (
              reports.map((rep) => (
                <div
                  key={rep.id}
                  onClick={() => setSelectedReport(rep)}
                  className={`p-3 rounded-lg border text-xs cursor-pointer transition-all ${
                    selectedReport?.id === rep.id
                      ? "border-blue-500 bg-blue-50/40 text-blue-900"
                      : "border-slate-200 hover:border-slate-300 bg-white text-slate-800"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <Badge variant={rep.report_type === "WEEKLY" ? "info" : "neutral"}>
                      {rep.report_type}
                    </Badge>
                    <span className="text-[10px] text-slate-400">
                      {new Date(rep.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <h4 className="font-semibold text-slate-900 mt-2 leading-tight">{rep.title}</h4>
                  <div className="flex justify-between text-[11px] text-slate-500 mt-2 pt-2 border-t border-slate-100">
                    <span>Gross: ₹{rep.summary_metrics?.gross_sales?.toFixed(0) || "0"}</span>
                    <span>Delivered: {rep.summary_metrics?.delivered_orders || 0}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Selected Report Details */}
        <div className="lg:col-span-2 space-y-5">
          {selectedReport ? (
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-6">
              {/* Report Header */}
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between border-b border-slate-100 pb-4 gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant={selectedReport.report_type === "WEEKLY" ? "info" : "neutral"}>
                      {selectedReport.report_type} AUDIT
                    </Badge>
                    <span className="text-xs text-slate-500">
                      {selectedReport.period_start} to {selectedReport.period_end}
                    </span>
                  </div>
                  <h2 className="text-lg font-bold text-slate-900 mt-1">{selectedReport.title}</h2>
                </div>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => handleDownloadCsv(selectedReport.id)}
                >
                  <Download className="h-4 w-4 mr-1.5" /> Download CSV Export
                </Button>
              </div>

              {/* Distinction Banner: Actuals vs Estimates */}
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-600 flex items-center justify-between">
                <span>
                  <strong>Data Provenance Notice:</strong> Bank settlements & tax withholdings are actual verified receipts. Operating profits are calculated from Phase 3 probability-weighted BOM and logistics models.
                </span>
                <Badge variant="success" className="text-[10px]">Audit Verified</Badge>
              </div>

              {/* Core Financial Performance Grid */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
                  <span className="text-[11px] font-semibold text-slate-500 uppercase block">Gross Sales</span>
                  <div className="text-xl font-bold text-slate-900 mt-1">₹{sm.gross_sales?.toFixed(2) || "0.00"}</div>
                  <span className="text-[10px] text-slate-400">{sm.total_orders || 0} orders</span>
                </div>

                <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
                  <span className="text-[11px] font-semibold text-slate-500 uppercase block">Realized Revenue</span>
                  <div className="text-xl font-bold text-blue-600 mt-1">₹{sm.realized_sales?.toFixed(2) || "0.00"}</div>
                  <span className="text-[10px] text-slate-400">{sm.delivered_orders || 0} delivered</span>
                </div>

                <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
                  <span className="text-[11px] font-semibold text-emerald-700 uppercase block">Bank Settlement</span>
                  <div className="text-xl font-bold text-emerald-700 mt-1">
                    ₹{sm.actual_settlement_received?.toFixed(2) || "0.00"}
                  </div>
                  <span className="text-[10px] text-emerald-600">Reconciled Actual</span>
                </div>

                <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
                  <span className="text-[11px] font-semibold text-slate-500 uppercase block">Est. Profit</span>
                  <div className="text-xl font-bold text-indigo-900 mt-1">
                    ₹{sm.estimated_operating_profit?.toFixed(2) || "0.00"}
                  </div>
                  <span className="text-[10px] text-slate-400">After BOM & freight</span>
                </div>
              </div>

              {/* Tax Credit Assets */}
              <div className="p-4 bg-indigo-50/60 border border-indigo-100 rounded-xl flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-bold text-indigo-950 uppercase tracking-wider">
                    Recoverable Tax Assets (Not Business Costs)
                  </h4>
                  <p className="text-[11px] text-indigo-800 mt-0.5">
                    Recoverable via GST Electronic Cash Ledger (Form GSTR-8) and Advance Tax Form 26AS/AIS under Section 393(1) of Income-tax Act, 2025.
                  </p>
                </div>
                <div className="flex gap-4">
                  <div>
                    <span className="text-[10px] text-indigo-600 uppercase block font-semibold">GST TCS (0.5%)</span>
                    <span className="font-bold text-sm text-indigo-950">₹{sm.actual_tcs_recoverable?.toFixed(2) || "0.00"}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-indigo-600 uppercase block font-semibold">IT TDS (0.1%)</span>
                    <span className="font-bold text-sm text-indigo-950">₹{sm.actual_tds_recoverable?.toFixed(2) || "0.00"}</span>
                  </div>
                </div>
              </div>

              {/* Top & Bottom SKUs */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="border border-slate-200 rounded-xl p-4">
                  <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider mb-3">
                    Top Contributing SKUs
                  </h4>
                  <div className="space-y-2">
                    {cj.top_performers?.length > 0 ? (
                      cj.top_performers.map((tp: any) => (
                        <div key={tp.sku} className="flex justify-between items-center text-xs p-2 bg-slate-50 rounded">
                          <div>
                            <span className="font-semibold text-slate-900 block">{tp.sku}</span>
                            <span className="text-[10px] text-slate-500">{tp.units} units sold</span>
                          </div>
                          <span className="font-bold text-emerald-600">+₹{tp.estimated_profit.toFixed(2)}</span>
                        </div>
                      ))
                    ) : (
                      <span className="text-xs text-slate-400">No SKU data available.</span>
                    )}
                  </div>
                </div>

                <div className="border border-slate-200 rounded-xl p-4">
                  <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider mb-3">
                    Priority Checklist
                  </h4>
                  <div className="space-y-2">
                    {selectedReport.recommendations?.map((rec, idx) => (
                      <div key={idx} className="flex items-start gap-2 text-xs p-2 bg-slate-50 rounded">
                        <CheckCircle2 className="h-4 w-4 text-blue-600 shrink-0 mt-0.5" />
                        <div>
                          <span className="font-semibold text-slate-900 block">{rec.area}</span>
                          <span className="text-[11px] text-slate-600">{rec.action}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-slate-400 text-xs">
              Select or generate a report to view details.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
