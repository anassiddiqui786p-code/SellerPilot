import React, { useState, useEffect } from "react";
import {
  Globe,
  Download,
  PlusCircle,
  CheckCircle,
  AlertCircle,
  Layers,
  TrendingUp,
  RefreshCw
} from "lucide-react";

interface MarketplaceListing {
  id: string;
  product_id: string;
  marketplace: string;
  listing_status: string;
  marketplace_sku: string;
  title: string;
  selling_price: number;
  mrp: number;
  allocated_stock: number;
  validation_status: string;
  validation_errors: string[];
}

export const MarketplacesPage: React.FC = () => {
  const [listings, setListings] = useState<MarketplaceListing[]>([]);
  const [selectedChannel, setSelectedChannel] = useState<string>("ALL");
  const [, setLoading] = useState(true);
  const [products, setProducts] = useState<any[]>([]);
  const [selectedProductForGen, setSelectedProductForGen] = useState<string>("");
  const [generating, setGenerating] = useState(false);

  // Comparative Calculator State
  const [compPrice, setCompPrice] = useState<number>(299);
  const [compCost, setCompCost] = useState<number>(80);
  const [compMrp, setCompMrp] = useState<number>(499);
  const [compReport, setCompReport] = useState<any | null>(null);

  const fetchListings = async () => {
    try {
      setLoading(true);
      const url = selectedChannel === "ALL"
        ? "/api/marketplaces/listings"
        : `/api/marketplaces/listings?marketplace=${selectedChannel}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setListings(data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const fetchProducts = async () => {
    try {
      const res = await fetch("/api/products");
      if (res.ok) {
        const data = await res.json();
        setProducts(data);
        if (data.length > 0) setSelectedProductForGen(data[0].id);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const runComparison = async () => {
    try {
      const res = await fetch("/api/marketplaces/compare-pricing", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          selling_price: compPrice,
          purchase_cost: compCost,
          mrp: compMrp
        })
      });
      if (res.ok) {
        const data = await res.json();
        setCompReport(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchListings();
    fetchProducts();
    runComparison();
  }, [selectedChannel]);

  const handleGenerateAll = async () => {
    if (!selectedProductForGen) return;
    try {
      setGenerating(true);
      const res = await fetch(`/api/marketplaces/generate-all/${selectedProductForGen}`, {
        method: "POST"
      });
      if (res.ok) {
        fetchListings();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setGenerating(false);
    }
  };

  const getChannelBadge = (ch: string) => {
    switch (ch) {
      case "Amazon":
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-amber-100 text-amber-900 border border-amber-200">Amazon.in</span>;
      case "Flipkart":
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-blue-100 text-blue-900 border border-blue-200">Flipkart</span>;
      case "Meesho":
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-pink-100 text-pink-900 border border-pink-200">Meesho</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-slate-100 text-slate-800">{ch}</span>;
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex items-center space-x-2">
            <div className="p-2 bg-indigo-50 text-indigo-700 rounded-lg">
              <Globe className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">Multi-Marketplace Management</h1>
              <p className="text-sm text-slate-500">
                Single master catalog syndicated to Amazon India, Flipkart, and Meesho with zero double-counting.
              </p>
            </div>
          </div>
        </div>

        {/* Export Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          <a
            href="/api/marketplaces/export/Amazon"
            download
            className="inline-flex items-center px-3 py-1.5 text-xs font-medium text-amber-900 bg-amber-50 border border-amber-300 rounded-lg hover:bg-amber-100 shadow-xs"
          >
            <Download className="w-3.5 h-3.5 mr-1" /> Amazon Flat-File (TSV)
          </a>
          <a
            href="/api/marketplaces/export/Flipkart"
            download
            className="inline-flex items-center px-3 py-1.5 text-xs font-medium text-blue-900 bg-blue-50 border border-blue-300 rounded-lg hover:bg-blue-100 shadow-xs"
          >
            <Download className="w-3.5 h-3.5 mr-1" /> Flipkart CSV
          </a>
          <a
            href="/api/marketplaces/export/Meesho"
            download
            className="inline-flex items-center px-3 py-1.5 text-xs font-medium text-pink-900 bg-pink-50 border border-pink-300 rounded-lg hover:bg-pink-100 shadow-xs"
          >
            <Download className="w-3.5 h-3.5 mr-1" /> Meesho Batch CSV
          </a>
        </div>
      </div>

      {/* Generator Banner */}
      <div className="bg-slate-900 text-white rounded-xl p-5 shadow-sm flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center space-x-2">
            <Layers className="h-5 w-5 text-indigo-400" />
            <h3 className="font-semibold text-sm">One-Click Multi-Channel Syndication</h3>
          </div>
          <p className="text-xs text-slate-300">
            Select any universal product to instantly draft Amazon bullets, Flipkart specifications, and Meesho catalog rows.
          </p>
        </div>
        <div className="flex items-center space-x-3 w-full md:w-auto">
          <select
            value={selectedProductForGen}
            onChange={(e) => setSelectedProductForGen(e.target.value)}
            className="text-xs px-3 py-2 bg-slate-800 text-white border border-slate-700 rounded-lg focus:ring-1 focus:ring-indigo-400"
          >
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title} ({p.sku})
              </option>
            ))}
          </select>
          <button
            onClick={handleGenerateAll}
            disabled={generating}
            className="inline-flex items-center px-4 py-2 bg-indigo-500 hover:bg-indigo-600 text-white text-xs font-semibold rounded-lg shadow-xs whitespace-nowrap disabled:opacity-50"
          >
            {generating ? (
              <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" />
            ) : (
              <PlusCircle className="w-3.5 h-3.5 mr-1.5" />
            )}
            {generating ? "Generating..." : "Generate Listings"}
          </button>
        </div>
      </div>

      {/* Side-by-Side Unit Economics Comparison */}
      {compReport && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <div>
              <h2 className="text-sm font-bold text-slate-900 flex items-center">
                <TrendingUp className="h-4 w-4 mr-1.5 text-indigo-600" />
                Side-by-Side Marketplace Unit Economics
              </h2>
              <p className="text-xs text-slate-500">
                Compare fees, logistics, statutory tax withholdings, and net in-hand bank settlements.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-slate-500">Price:</span>
              <input
                type="number"
                value={compPrice}
                onChange={(e) => setCompPrice(Number(e.target.value))}
                className="w-16 px-2 py-1 border border-slate-300 rounded text-center font-bold"
              />
              <span className="text-slate-500">Cost:</span>
              <input
                type="number"
                value={compCost}
                onChange={(e) => setCompCost(Number(e.target.value))}
                className="w-16 px-2 py-1 border border-slate-300 rounded text-center font-bold"
              />
              <span className="text-slate-500">MRP:</span>
              <input
                type="number"
                value={compMrp}
                onChange={(e) => setCompMrp(Number(e.target.value))}
                className="w-16 px-2 py-1 border border-slate-300 rounded text-center font-bold"
              />
              <button
                onClick={runComparison}
                className="px-2.5 py-1 bg-slate-900 text-white rounded font-medium hover:bg-slate-800"
              >
                Recalculate
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {Object.entries(compReport.channels).map(([mName, data]: [string, any]) => (
              <div
                key={mName}
                className={`p-4 rounded-xl border ${
                  mName === compReport.best_margin_channel
                    ? "border-emerald-300 bg-emerald-50/40 ring-1 ring-emerald-300"
                    : "border-slate-200 bg-slate-50/50"
                }`}
              >
                <div className="flex justify-between items-center mb-3">
                  <span className="font-bold text-sm text-slate-900">{mName}</span>
                  {mName === compReport.best_margin_channel && (
                    <span className="text-[10px] font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">
                      BEST MARGIN
                    </span>
                  )}
                </div>

                <div className="space-y-1.5 text-xs text-slate-600">
                  <div className="flex justify-between">
                    <span>Commission / Referral:</span>
                    <span className="font-mono">₹{data.referral_or_commission_fee.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Closing / Fixed Fee:</span>
                    <span className="font-mono">₹{data.closing_or_fixed_fee.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Logistics / Easy Ship:</span>
                    <span className="font-mono">₹{data.logistics_fee.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>18% GST on Courier/Fees:</span>
                    <span className="font-mono text-slate-500">₹{data.gst_on_services_18pct.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between pt-1 border-t border-slate-200 text-slate-900 font-semibold">
                    <span>Total Deductions:</span>
                    <span className="font-mono text-rose-600">-₹{data.total_channel_deductions.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-[11px] text-blue-700">
                    <span>Tax Credits (TCS + TDS):</span>
                    <span className="font-mono">+₹{(data.gst_tcs_0_5pct + data.it_tds_0_1pct).toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between pt-2 border-t border-slate-200 font-bold text-slate-900 text-sm">
                    <span>Net Bank Settlement:</span>
                    <span className="font-mono text-indigo-700">₹{data.expected_bank_settlement.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-xs font-bold pt-1">
                    <span>Expected Net Profit:</span>
                    <span className={`font-mono ${data.expected_net_profit >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
                      ₹{data.expected_net_profit.toFixed(2)} ({data.net_profit_margin_pct}%)
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Listings Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        {/* Filter bar */}
        <div className="p-4 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            {["ALL", "Amazon", "Flipkart", "Meesho"].map((ch) => (
              <button
                key={ch}
                onClick={() => setSelectedChannel(ch)}
                className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
                  selectedChannel === ch
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {ch}
              </button>
            ))}
          </div>
          <span className="text-xs text-slate-500 font-mono">
            {listings.length} channel listing(s)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <th className="py-3 px-4">Marketplace</th>
                <th className="py-3 px-4">Channel SKU</th>
                <th className="py-3 px-4">Listing Title</th>
                <th className="py-3 px-4 text-right">Selling Price</th>
                <th className="py-3 px-4 text-right">MRP</th>
                <th className="py-3 px-4 text-center">Allocated Stock</th>
                <th className="py-3 px-4 text-center">Validation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {listings.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No channel listings generated yet. Use the syndication generator above to draft listings.
                  </td>
                </tr>
              ) : (
                listings.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50 transition-colors">
                    <td className="py-3 px-4">{getChannelBadge(item.marketplace)}</td>
                    <td className="py-3 px-4 font-mono font-medium text-slate-800">{item.marketplace_sku}</td>
                    <td className="py-3 px-4 max-w-xs truncate text-slate-700" title={item.title}>
                      {item.title}
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-bold text-slate-900">
                      ₹{item.selling_price.toFixed(2)}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-slate-500">
                      ₹{item.mrp.toFixed(2)}
                    </td>
                    <td className="py-3 px-4 text-center">
                      <span className="px-2 py-0.5 rounded font-mono font-bold bg-slate-100 text-slate-800">
                        {item.allocated_stock}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-center">
                      {item.validation_status === "VALID" ? (
                        <span className="inline-flex items-center text-emerald-700 font-semibold">
                          <CheckCircle className="w-3.5 h-3.5 mr-1" /> Valid
                        </span>
                      ) : (
                        <span className="inline-flex items-center text-amber-700 font-semibold">
                          <AlertCircle className="w-3.5 h-3.5 mr-1" /> {item.validation_status}
                        </span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
export default MarketplacesPage;
