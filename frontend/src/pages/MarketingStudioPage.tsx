import React, { useState, useEffect } from "react";
import {
  Megaphone,
  Sparkles,
  Copy,
  Check,
  Video,
  MessageSquare,
  FileText,
  Languages,
  RefreshCw,
  Camera
} from "lucide-react";

interface MarketingAsset {
  id: string;
  asset_type: string;
  title: string;
  content: string;
  language: string;
  creative_prompt?: string;
  created_at: string;
}

export const MarketingStudioPage: React.FC = () => {
  const [products, setProducts] = useState<any[]>([]);
  const [selectedProduct, setSelectedProduct] = useState<string>("");
  const [assets, setAssets] = useState<MarketingAsset[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedLang, setSelectedLang] = useState<string>("ALL");
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const fetchProducts = async () => {
    try {
      const res = await fetch("/api/products");
      if (res.ok) {
        const data = await res.json();
        setProducts(data);
        if (data.length > 0) {
          setSelectedProduct(data[0].id);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchAssets = async (pId: string) => {
    if (!pId) return;
    try {
      setLoading(true);
      const res = await fetch(`/api/marketing/assets?product_id=${pId}`);
      if (res.ok) {
        const data = await res.json();
        setAssets(data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProducts();
  }, []);

  useEffect(() => {
    if (selectedProduct) {
      fetchAssets(selectedProduct);
    }
  }, [selectedProduct]);

  const handleGenerateAssets = async () => {
    if (!selectedProduct) return;
    try {
      setLoading(true);
      const res = await fetch("/api/marketing/generate-assets", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          product_id: selectedProduct,
          asset_types: ["INSTAGRAM_REEL", "WHATSAPP_BROADCAST", "AD_COPY"],
          languages: ["EN", "HINGLISH", "HI"]
        })
      });
      if (res.ok) {
        fetchAssets(selectedProduct);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const filteredAssets = selectedLang === "ALL"
    ? assets
    : assets.filter((a) => a.language === selectedLang);

  const getAssetIcon = (type: string) => {
    switch (type) {
      case "INSTAGRAM_REEL":
        return <Video className="w-4 h-4 text-pink-600" />;
      case "WHATSAPP_BROADCAST":
        return <MessageSquare className="w-4 h-4 text-emerald-600" />;
      case "AD_COPY":
        return <Megaphone className="w-4 h-4 text-blue-600" />;
      default:
        return <FileText className="w-4 h-4 text-slate-600" />;
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex items-center space-x-2">
            <div className="p-2 bg-pink-50 text-pink-700 rounded-lg">
              <Sparkles className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">Marketing & Growth Studio</h1>
              <p className="text-sm text-slate-500">
                AI-driven multilingual creative copywriter: Viral 3s Reel Hooks, WhatsApp VIP Broadcasts, and Ad scripts.
              </p>
            </div>
          </div>
        </div>

        {/* Product selector & generate button */}
        <div className="flex items-center space-x-3">
          <select
            value={selectedProduct}
            onChange={(e) => setSelectedProduct(e.target.value)}
            className="text-xs px-3 py-2 bg-white border border-slate-300 rounded-lg shadow-xs"
          >
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title} ({p.sku})
              </option>
            ))}
          </select>

          <button
            onClick={handleGenerateAssets}
            disabled={loading || !selectedProduct}
            className="inline-flex items-center px-4 py-2 bg-pink-600 hover:bg-pink-700 text-white text-xs font-semibold rounded-lg shadow-xs disabled:opacity-50"
          >
            {loading ? (
              <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" />
            ) : (
              <Sparkles className="w-3.5 h-3.5 mr-1.5" />
            )}
            {loading ? "Crafting Copy..." : "Generate Marketing Copy"}
          </button>
        </div>
      </div>

      {/* Language filter pills */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Languages className="w-4 h-4 text-slate-400 mr-1" />
          <span className="text-xs text-slate-500 font-medium">Filter Language:</span>
          {["ALL", "EN", "HINGLISH", "HI"].map((lang) => (
            <button
              key={lang}
              onClick={() => setSelectedLang(lang)}
              className={`px-3 py-1 rounded-md text-xs font-semibold transition-colors ${
                selectedLang === lang
                  ? "bg-slate-900 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {lang === "ALL" ? "All Languages" : lang}
            </button>
          ))}
        </div>
        <span className="text-xs text-slate-400 font-mono">
          {filteredAssets.length} asset(s) ready
        </span>
      </div>

      {/* Assets Grid */}
      {filteredAssets.length === 0 ? (
        <div className="bg-white rounded-xl border border-dashed border-slate-300 p-12 text-center space-y-3">
          <Sparkles className="w-10 h-10 text-pink-400 mx-auto" />
          <h3 className="text-base font-bold text-slate-800">No Marketing Assets Generated Yet</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            Click "Generate Marketing Copy" above to automatically create English, Hindi, and Hinglish reel scripts, WhatsApp deals, and ad hooks tailored for your product.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredAssets.map((asset) => (
            <div
              key={asset.id}
              className="bg-white rounded-xl border border-slate-200 shadow-xs p-5 flex flex-col justify-between hover:shadow-sm transition-shadow"
            >
              <div>
                {/* Header */}
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center space-x-2">
                    {getAssetIcon(asset.asset_type)}
                    <span className="text-xs font-bold text-slate-900">{asset.title}</span>
                  </div>
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-700">
                    {asset.language}
                  </span>
                </div>

                {/* Content */}
                <div className="bg-slate-50 p-3 rounded-lg border border-slate-100 text-xs text-slate-800 whitespace-pre-line font-sans mb-3 leading-relaxed max-h-64 overflow-y-auto">
                  {asset.content}
                </div>

                {/* Creative Shoot Guidance Prompt */}
                {asset.creative_prompt && (
                  <div className="p-2.5 bg-indigo-50/50 rounded-lg border border-indigo-100/70 text-[11px] text-indigo-900 space-y-1 mb-3">
                    <span className="font-semibold flex items-center">
                      <Camera className="w-3 h-3 mr-1 text-indigo-600" /> Photo Shoot Prompt:
                    </span>
                    <p className="italic text-slate-600">{asset.creative_prompt}</p>
                  </div>
                )}
              </div>

              {/* Copy Button */}
              <div className="pt-3 border-t border-slate-100 flex justify-end">
                <button
                  onClick={() => copyToClipboard(asset.content, asset.id)}
                  className="inline-flex items-center px-3 py-1.5 text-xs font-medium text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 rounded-lg shadow-xs transition-colors"
                >
                  {copiedId === asset.id ? (
                    <>
                      <Check className="w-3.5 h-3.5 mr-1.5 text-emerald-600" /> Copied!
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5 mr-1.5 text-slate-500" /> Copy to Clipboard
                    </>
                  )}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
export default MarketingStudioPage;
