import React, { useState, useEffect } from "react";
import {
  Plus,
  RefreshCw,
  Globe,
  Tag,
  TrendingUp,
  AlertCircle,
  CheckCircle,
  ShieldAlert,
  Sliders,
  DollarSign,
  Package,
  Sparkles,
  Clock,
} from "lucide-react";
import { api } from "../services/api";
import type {
  Category,
  AttributeDefinition,
  Competitor,
  Keyword,
  Opportunity,
  MarketSummary,
  UrlExtractResult,
} from "../types/market";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Modal } from "../components/ui/Modal";

interface ResearchPageProps {
  initialTab?: "overview" | "competitors" | "url_extract" | "keywords" | "radar";
}

export const ResearchPage: React.FC<ResearchPageProps> = ({ initialTab = "overview" }) => {
  const [activeTab, setActiveTab] = useState<"overview" | "competitors" | "url_extract" | "keywords" | "radar">(initialTab);
  const [loading, setLoading] = useState(false);

  // Category State
  const [categories, setCategories] = useState<Category[]>([]);
  const [selectedMainCat, setSelectedMainCat] = useState<string>("womens_innerwear");
  const [selectedSubCat, setSelectedSubCat] = useState<string>("womens_panties");
  const [selectedProductType, setSelectedProductType] = useState<string>("");
  const [activeAttributes, setActiveAttributes] = useState<AttributeDefinition[]>([]);

  // Data State
  const [summary, setSummary] = useState<MarketSummary | null>(null);
  const [competitors, setCompetitors] = useState<Competitor[]>([]);
  const [keywords, setKeywords] = useState<Keyword[]>([]);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);

  // URL Extract State
  const [extractUrlInput, setExtractUrlInput] = useState("");
  const [extractLoading, setExtractLoading] = useState(false);
  const [extractResult, setExtractResult] = useState<UrlExtractResult | null>(null);

  // Modals
  const [isAddCompModalOpen, setIsAddCompModalOpen] = useState(false);
  const [isCompDetailsModalOpen, setIsCompDetailsModalOpen] = useState(false);
  const [selectedComp, setSelectedComp] = useState<Competitor | null>(null);
  const [isEvaluateModalOpen, setIsEvaluateModalOpen] = useState(false);

  // Add Competitor Form State
  const [compForm, setCompForm] = useState({
    title: "",
    brand: "",
    competitor_name: "",
    observed_price: 299,
    mrp: 499,
    pack_size: 3,
    competitor_url: "",
    category_attributes: {} as Record<string, string>,
  });

  // Opportunity Evaluation Form
  const [oppForm, setOppForm] = useState({
    target_niche: "Pack of 3 High Waist Pure Cotton Briefs",
    fabric_composition: "95% Combed Cotton, 5% Spandex",
    cotton_percentage: 95,
    purchase_cost: 110,
  });

  // Keywords Filter State
  const [kwLangFilter, setKwLangFilter] = useState("ALL");
  const [generatingKeywords, setGeneratingKeywords] = useState(false);

  // Load Categories on mount
  useEffect(() => {
    loadCategoryTree();
  }, []);

  // Reload data when active subcategory changes
  useEffect(() => {
    if (selectedSubCat) {
      loadCategoryData();
    }
  }, [selectedSubCat, selectedProductType]);

  const loadCategoryTree = async () => {
    try {
      const tree = await api.getCategoryTree();
      setCategories(tree);
    } catch (err) {
      console.error("Failed to load category tree:", err);
    }
  };

  const loadCategoryData = async () => {
    setLoading(true);
    try {
      // Find subcategory object
      let targetCatId = "";
      let subCatName = "Women's Briefs & Panties";

      for (const main of categories) {
        const sub = main.children?.find((c) => c.code === selectedSubCat);
        if (sub) {
          targetCatId = sub.id;
          subCatName = sub.name;
          break;
        }
      }

      // Fetch Attributes
      if (targetCatId) {
        const attrs = await api.getCategoryAttributes(targetCatId);
        setActiveAttributes(attrs);
      }

      // Fetch Summary
      const summaryData = await api.getMarketSummary(undefined, subCatName);
      setSummary(summaryData);

      // Fetch Competitors
      const comps = await api.getCompetitors({
        sub_category: subCatName,
        product_type: selectedProductType || undefined,
      });
      setCompetitors(comps);

      // Fetch Keywords
      const kws = await api.getKeywords({
        sub_category: subCatName,
        language: kwLangFilter !== "ALL" ? kwLangFilter : undefined,
      });
      setKeywords(kws);

      // Fetch Opportunities
      const opps = await api.getOpportunities({
        sub_category: subCatName,
      });
      setOpportunities(opps);
    } catch (err) {
      console.error("Error loading category data:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleExtractUrl = async () => {
    if (!extractUrlInput.trim()) return;
    setExtractLoading(true);
    setExtractResult(null);
    try {
      const res = await api.extractUrl(extractUrlInput.trim());
      setExtractResult(res);
      if (res.success && res.extracted_data) {
        // Pre-fill add competitor form
        setCompForm({
          title: res.extracted_data.title || "",
          brand: res.extracted_data.brand || "",
          competitor_name: res.extracted_data.competitor_name || "",
          observed_price: res.extracted_data.observed_price || 299,
          mrp: res.extracted_data.mrp || 499,
          pack_size: res.extracted_data.pack_size || 1,
          competitor_url: res.extracted_data.competitor_url || extractUrlInput,
          category_attributes: (res.extracted_data.category_attributes as Record<string, string>) || {},
        });
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "URL extraction failed";
      setExtractResult({
        success: false,
        status: "FAILED",
        reason: message,
        url: extractUrlInput,
        extracted_data: { competitor_url: extractUrlInput },
      });
    } finally {
      setExtractLoading(false);
    }
  };

  const handleSaveCompetitor = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const currentSub = categories
        .flatMap((m) => m.children || [])
        .find((s) => s.code === selectedSubCat);

      await api.createCompetitor({
        title: compForm.title,
        brand: compForm.brand,
        competitor_name: compForm.competitor_name,
        observed_price: Number(compForm.observed_price),
        mrp: Number(compForm.mrp),
        pack_size: Number(compForm.pack_size),
        competitor_url: compForm.competitor_url,
        category: "Women Innerwear",
        sub_category: currentSub?.name || "Women's Briefs & Panties",
        product_type: selectedProductType || "Daily Wear Cotton Panty",
        category_attributes: compForm.category_attributes,
        data_source: "MANUAL",
      });
      setIsAddCompModalOpen(false);
      loadCategoryData();
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Failed to save competitor";
      alert(message);
    }
  };

  const handleGenerateKeywords = async () => {
    setGeneratingKeywords(true);
    try {
      await api.generateKeywords({
        category_code: selectedSubCat,
        product_type: selectedProductType || undefined,
        language: kwLangFilter,
        include_ai_expansion: true,
        save_to_database: true,
      });
      loadCategoryData();
    } catch (err) {
      console.error("Failed to generate keywords:", err);
    } finally {
      setGeneratingKeywords(false);
    }
  };

  const handleEvaluateOpportunity = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.evaluateOpportunity({
        category_code: selectedSubCat,
        product_type: selectedProductType || "Daily Wear Cotton Panty",
        target_niche: oppForm.target_niche,
        hypothesis_attributes: {
          fabric_composition: oppForm.fabric_composition,
          cotton_percentage: Number(oppForm.cotton_percentage),
          purchase_cost: Number(oppForm.purchase_cost),
        },
        save_result: true,
      });
      setIsEvaluateModalOpen(false);
      loadCategoryData();
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Evaluation failed";
      alert(message);
    }
  };

  // Find active subcategories for selected main category
  const activeMainObj = categories.find((c) => c.code === selectedMainCat);
  const availableSubCats = activeMainObj?.children || [];
  const activeSubObj = availableSubCats.find((s) => s.code === selectedSubCat);
  const availableProductTypes = activeSubObj?.children || [];

  return (
    <div className="space-y-6">
      {/* Top Filter and Category Selector Bar */}
      <div className="bg-white rounded-xl shadow-xs border border-gray-100 p-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-gray-900">Multi-Category Market Research</h1>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700 border border-indigo-200">
                Priority: Women's Briefs (Panties)
              </span>
            </div>
            <p className="text-sm text-gray-500 mt-1">
              Category-isolated competitor benchmarking, URL extraction, multi-lingual keyword intelligence & opportunity scoring.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Main Category */}
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Main Category</label>
              <select
                value={selectedMainCat}
                onChange={(e) => {
                  setSelectedMainCat(e.target.value);
                  const main = categories.find((c) => c.code === e.target.value);
                  if (main && main.children && main.children.length > 0) {
                    setSelectedSubCat(main.children[0].code);
                  }
                }}
                className="text-sm border border-gray-200 rounded-lg px-3 py-1.5 bg-gray-50 text-gray-900 focus:ring-2 focus:ring-indigo-500 font-medium"
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.code}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Subcategory */}
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Subcategory</label>
              <select
                value={selectedSubCat}
                onChange={(e) => {
                  setSelectedSubCat(e.target.value);
                  setSelectedProductType("");
                }}
                className="text-sm border border-indigo-200 rounded-lg px-3 py-1.5 bg-indigo-50/50 text-indigo-900 focus:ring-2 focus:ring-indigo-500 font-medium"
              >
                {availableSubCats.map((s) => (
                  <option key={s.id} value={s.code}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Product Type (Level 3) */}
            {availableProductTypes.length > 0 && (
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Product Type</label>
                <select
                  value={selectedProductType}
                  onChange={(e) => setSelectedProductType(e.target.value)}
                  className="text-sm border border-gray-200 rounded-lg px-3 py-1.5 bg-gray-50 text-gray-900 focus:ring-2 focus:ring-indigo-500 font-medium"
                >
                  <option value="">All Types</option>
                  {availableProductTypes.map((pt) => (
                    <option key={pt.id} value={pt.name}>
                      {pt.name}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Refresh Button */}
            <div className="pt-5">
              <button
                onClick={loadCategoryData}
                disabled={loading}
                className="p-2 border border-gray-200 rounded-lg text-gray-600 hover:bg-gray-50 transition"
                title="Refresh Category Data"
              >
                <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
              </button>
            </div>
          </div>
        </div>

        {/* Dynamic Category Navigation Tabs */}
        <div className="flex items-center gap-2 mt-5 pt-4 border-t border-gray-100 overflow-x-auto">
          {[
            { id: "overview", label: "Category Overview", icon: Sliders },
            { id: "competitors", label: `Competitor Database (${competitors.length})`, icon: DollarSign },
            { id: "url_extract", label: "Public URL Extractor", icon: Globe },
            { id: "keywords", label: `Keyword Intelligence (${keywords.length})`, icon: Tag },
            { id: "radar", label: `Opportunity Radar (${opportunities.length})`, icon: TrendingUp },
          ].map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium transition whitespace-nowrap ${
                  isActive
                    ? "bg-indigo-600 text-white shadow-xs"
                    : "text-gray-600 hover:text-gray-900 hover:bg-gray-100"
                }`}
              >
                <Icon size={16} />
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* TAB 1: OVERVIEW & ATTRIBUTES */}
      {activeTab === "overview" && summary && (
        <div className="space-y-6">
          {/* Summary Metric Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-xl border border-gray-100 shadow-xs">
              <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Active Competitors</span>
              <p className="text-2xl font-bold text-gray-900 mt-2">{summary.total_competitors}</p>
              <span className="text-xs text-gray-500 mt-1 block">In {summary.sub_category}</span>
            </div>
            <div className="bg-white p-5 rounded-xl border border-gray-100 shadow-xs">
              <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Median Price</span>
              <p className="text-2xl font-bold text-indigo-600 mt-2">₹{summary.median_price.toFixed(0)}</p>
              <span className="text-xs text-gray-500 mt-1 block">
                Range: ₹{summary.min_price.toFixed(0)} – ₹{summary.max_price.toFixed(0)}
              </span>
            </div>
            <div className="bg-white p-5 rounded-xl border border-gray-100 shadow-xs">
              <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Keyword Intelligence</span>
              <p className="text-2xl font-bold text-emerald-600 mt-2">{summary.total_keywords}</p>
              <span className="text-xs text-gray-500 mt-1 block">Mapped Buyer Search Seeds</span>
            </div>
            <div className="bg-white p-5 rounded-xl border border-gray-100 shadow-xs">
              <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Top Opportunity</span>
              <p className="text-2xl font-bold text-amber-600 mt-2">
                {summary.top_opportunities.length > 0
                  ? `${summary.top_opportunities[0].composite_opportunity_score.toFixed(0)}/100`
                  : "N/A"}
              </p>
              <span className="text-xs text-gray-500 mt-1 block truncate">
                {summary.top_opportunities[0]?.target_niche || "Run opportunity radar to evaluate"}
              </span>
            </div>
          </div>

          {/* Dynamic Attribute Definitions Inspector */}
          <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-semibold text-gray-900">
                  Configured Attributes for {summary.sub_category}
                </h3>
                <p className="text-xs text-gray-500 mt-0.5">
                  Dynamic attribute schema ensuring strict isolation between innerwear garment types.
                </p>
              </div>
              <Badge variant="info">{activeAttributes.length} Defined Attributes</Badge>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {activeAttributes.map((attr) => (
                <div key={attr.id} className="p-3 bg-gray-50 rounded-lg border border-gray-100 text-xs">
                  <div className="flex items-center justify-between font-semibold text-gray-800">
                    <span>{attr.label}</span>
                    <Badge variant={attr.epistemic_level === "SELLER_CONFIRMED" ? "warning" : "neutral"}>
                      {attr.epistemic_level.replace("_", " ")}
                    </Badge>
                  </div>
                  <div className="text-gray-500 mt-1">
                    <span className="font-mono text-indigo-600">[{attr.data_type}]</span>
                    {attr.unit ? ` (${attr.unit})` : ""}
                  </div>
                  {attr.options && (
                    <p className="text-[11px] text-gray-400 mt-1 truncate" title={attr.options.join(", ")}>
                      Options: {attr.options.slice(0, 4).join(", ")}
                      {attr.options.length > 4 ? "..." : ""}
                    </p>
                  )}
                  {attr.help_text && <p className="text-[11px] text-gray-500 italic mt-1">{attr.help_text}</p>}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: COMPETITOR DATABASE */}
      {activeTab === "competitors" && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Button onClick={() => setIsAddCompModalOpen(true)} className="flex items-center gap-1.5">
                <Plus size={16} /> Add Competitor Listing
              </Button>
              <Button
                variant="secondary"
                onClick={() => setActiveTab("url_extract")}
                className="flex items-center gap-1.5"
              >
                <Globe size={16} /> Extract from Meesho URL
              </Button>
            </div>
            <div className="text-xs text-gray-500">
              Showing {competitors.length} recorded listings for {selectedSubCat}
            </div>
          </div>

          {/* Competitor Listing Cards */}
          {competitors.length === 0 ? (
            <div className="bg-white rounded-xl border border-dashed border-gray-200 p-12 text-center">
              <Package size={40} className="mx-auto text-gray-400 mb-3" />
              <h3 className="text-base font-semibold text-gray-800">No Competitors Recorded Yet</h3>
              <p className="text-sm text-gray-500 max-w-md mx-auto mt-1 mb-5">
                Add your first competitor listing manually or extract public details from a Meesho product URL to begin
                benchmarking.
              </p>
              <Button onClick={() => setIsAddCompModalOpen(true)}>Add Competitor</Button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {competitors.map((comp) => (
                <div
                  key={comp.id}
                  className="bg-white rounded-xl border border-gray-200 p-5 shadow-xs hover:border-indigo-300 transition flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-xs font-semibold px-2 py-0.5 rounded bg-gray-100 text-gray-700">
                        {comp.marketplace}
                      </span>
                      <div className="flex items-center gap-1 text-xs font-medium text-amber-600 bg-amber-50 px-2 py-0.5 rounded">
                        ★ {comp.rating || "N/A"} ({comp.review_count || 0})
                      </div>
                    </div>

                    <h4 className="text-sm font-bold text-gray-900 mt-2 line-clamp-2" title={comp.title || ""}>
                      {comp.title || "Competitor Listing"}
                    </h4>
                    {comp.brand && <p className="text-xs text-gray-500 mt-0.5">Brand: {comp.brand}</p>}

                    {/* Price and Pack Quantity */}
                    <div className="flex items-baseline gap-2 mt-3">
                      <span className="text-xl font-extrabold text-indigo-700">₹{comp.observed_price.toFixed(0)}</span>
                      {comp.mrp && <span className="text-xs text-gray-400 line-through">₹{comp.mrp.toFixed(0)}</span>}
                      <Badge variant="neutral">Pack of {comp.pack_size}</Badge>
                    </div>

                    {/* Category Specific Attributes */}
                    <div className="flex flex-wrap gap-1.5 mt-3">
                      {comp.category_attributes &&
                        Object.entries(comp.category_attributes).map(([key, val]) => (
                          <span
                            key={key}
                            className="inline-block text-[11px] font-medium bg-gray-100 text-gray-600 px-2 py-0.5 rounded"
                          >
                            {String(val)}
                          </span>
                        ))}
                    </div>
                  </div>

                  {/* Footer & Actions */}
                  <div className="pt-4 mt-4 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
                    <span className="flex items-center gap-1">
                      <Clock size={12} /> {comp.price_history?.length || 1} snapshots
                    </span>
                    <button
                      onClick={() => {
                        setSelectedComp(comp);
                        setIsCompDetailsModalOpen(true);
                      }}
                      className="text-indigo-600 hover:text-indigo-800 font-semibold"
                    >
                      History & Details →
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: PUBLIC URL EXTRACTOR */}
      {activeTab === "url_extract" && (
        <div className="bg-white rounded-xl border border-gray-100 p-6 shadow-xs max-w-3xl mx-auto space-y-6">
          <div>
            <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
              <Globe className="text-indigo-600" size={20} /> Best-Effort Public Listing Extraction
            </h3>
            <p className="text-xs text-gray-500 mt-1">
              Extracts public title, price, MRP, ratings, and pack sizes from Meesho product links. Enforces SSRF
              protections and gracefully enables manual research if an anti-bot challenge is encountered.
            </p>
          </div>

          <div className="flex gap-2">
            <input
              type="url"
              placeholder="https://www.meesho.com/s/p/..."
              value={extractUrlInput}
              onChange={(e) => setExtractUrlInput(e.target.value)}
              className="flex-1 text-sm border border-gray-300 rounded-lg px-4 py-2.5 focus:ring-2 focus:ring-indigo-500"
            />
            <Button onClick={handleExtractUrl} disabled={extractLoading || !extractUrlInput.trim()}>
              {extractLoading ? "Extracting..." : "Extract Data"}
            </Button>
          </div>

          {/* Results Display */}
          {extractResult && (
            <div
              className={`p-4 rounded-xl border ${
                extractResult.status === "SUCCESS"
                  ? "bg-emerald-50 border-emerald-200"
                  : extractResult.status === "MANUAL_ENTRY_REQUIRED"
                  ? "bg-amber-50 border-amber-200"
                  : "bg-rose-50 border-rose-200"
              }`}
            >
              <div className="flex items-start gap-3">
                {extractResult.status === "SUCCESS" ? (
                  <CheckCircle className="text-emerald-600 mt-0.5" size={20} />
                ) : extractResult.status === "MANUAL_ENTRY_REQUIRED" ? (
                  <ShieldAlert className="text-amber-600 mt-0.5" size={20} />
                ) : (
                  <AlertCircle className="text-rose-600 mt-0.5" size={20} />
                )}

                <div className="flex-1">
                  <h4 className="text-sm font-bold text-gray-900">
                    {extractResult.status === "SUCCESS"
                      ? "Listing Extracted Successfully"
                      : extractResult.status === "MANUAL_ENTRY_REQUIRED"
                      ? "Interactive Verification Required (Safe Fallback)"
                      : "Extraction Failed"}
                  </h4>
                  {extractResult.reason && <p className="text-xs text-gray-600 mt-1">{extractResult.reason}</p>}

                  {extractResult.status === "SUCCESS" && (
                    <div className="mt-4 p-3 bg-white rounded-lg border border-emerald-100 text-xs space-y-2">
                      <p>
                        <strong>Title:</strong> {extractResult.extracted_data.title}
                      </p>
                      <p>
                        <strong>Detected Subcategory:</strong> {extractResult.extracted_data.sub_category}
                      </p>
                      <p>
                        <strong>Observed Price:</strong> ₹{extractResult.extracted_data.observed_price} (MRP: ₹
                        {extractResult.extracted_data.mrp})
                      </p>
                      <p>
                        <strong>Pack Quantity:</strong> {extractResult.extracted_data.pack_size}
                      </p>
                      <div className="pt-2">
                        <Button
                          size="sm"
                          onClick={() => {
                            setIsAddCompModalOpen(true);
                          }}
                        >
                          Review & Save to Competitor Database
                        </Button>
                      </div>
                    </div>
                  )}

                  {extractResult.status === "MANUAL_ENTRY_REQUIRED" && (
                    <div className="mt-3">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => {
                          setCompForm((prev) => ({
                            ...prev,
                            competitor_url: extractResult.url,
                          }));
                          setIsAddCompModalOpen(true);
                        }}
                      >
                        Open Manual Entry Form with Saved URL
                      </Button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: KEYWORD INTELLIGENCE */}
      {activeTab === "keywords" && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Button
                onClick={handleGenerateKeywords}
                disabled={generatingKeywords}
                className="flex items-center gap-1.5"
              >
                <Sparkles size={16} />
                {generatingKeywords ? "Generating Seeds..." : "Expand Category Keywords"}
              </Button>

              {/* Language Filter */}
              <div className="flex items-center bg-gray-100 p-1 rounded-lg text-xs font-semibold">
                {["ALL", "EN", "HI", "HINGLISH"].map((lang) => (
                  <button
                    key={lang}
                    onClick={() => {
                      setKwLangFilter(lang);
                      loadCategoryData();
                    }}
                    className={`px-2.5 py-1 rounded-md transition ${
                      kwLangFilter === lang ? "bg-white text-indigo-700 shadow-xs" : "text-gray-500 hover:text-gray-900"
                    }`}
                  >
                    {lang}
                  </button>
                ))}
              </div>
            </div>

            <span className="text-xs text-gray-500">
              {keywords.length} keywords • Strictly no fabricated volume numbers
            </span>
          </div>

          {/* Keywords Table */}
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-xs">
            <table className="w-full text-left text-xs">
              <thead className="bg-gray-50 text-gray-500 font-medium uppercase tracking-wider border-b border-gray-200">
                <tr>
                  <th className="py-3 px-4">Keyword</th>
                  <th className="py-3 px-4">Language</th>
                  <th className="py-3 px-4">Intent</th>
                  <th className="py-3 px-4">Demand Indicator</th>
                  <th className="py-3 px-4">Source</th>
                  <th className="py-3 px-4">Relevance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {keywords.map((kw) => (
                  <tr key={kw.id} className="hover:bg-gray-50/70 transition">
                    <td className="py-3 px-4 font-semibold text-gray-900">{kw.keyword}</td>
                    <td className="py-3 px-4">
                      <Badge variant="neutral">{kw.language}</Badge>
                    </td>
                    <td className="py-3 px-4">
                      <span className="text-gray-600 font-mono text-[11px]">{kw.search_intent}</span>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`font-semibold ${
                          kw.search_volume_indicator === "HIGH"
                            ? "text-emerald-600"
                            : kw.search_volume_indicator === "MEDIUM"
                            ? "text-indigo-600"
                            : "text-gray-400"
                        }`}
                      >
                        {kw.search_volume_indicator}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <Badge variant={kw.is_verified ? "success" : "info"}>
                        {kw.source.replace("_", " ")}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 font-mono font-medium text-gray-700">{kw.relevance_score}/100</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 5: OPPORTUNITY RADAR */}
      {activeTab === "radar" && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-gray-900">Explainable Product Opportunity Radar</h3>
              <p className="text-xs text-gray-500">
                Mathematical multi-factor scoring discounted by evidence completeness. Hypotheses, not guaranteed profits.
              </p>
            </div>
            <Button onClick={() => setIsEvaluateModalOpen(true)} className="flex items-center gap-1.5">
              <Plus size={16} /> Evaluate New Hypothesis
            </Button>
          </div>

          {/* Opportunity Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {opportunities.map((opp) => (
              <div key={opp.id} className="bg-white rounded-xl border border-gray-200 p-5 shadow-xs space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="text-xs font-semibold text-indigo-600 uppercase tracking-wider">
                      {opp.sub_category}
                    </span>
                    <h4 className="text-base font-bold text-gray-900 mt-1">{opp.target_niche}</h4>
                  </div>
                  <div className="text-right">
                    <span
                      className={`text-2xl font-black ${
                        opp.composite_opportunity_score >= 70
                          ? "text-emerald-600"
                          : opp.composite_opportunity_score >= 50
                          ? "text-amber-600"
                          : "text-rose-500"
                      }`}
                    >
                      {opp.composite_opportunity_score.toFixed(0)}
                    </span>
                    <span className="text-xs text-gray-400 block font-medium">Composite Score</span>
                  </div>
                </div>

                {/* Radar Breakdown Bars */}
                <div className="space-y-2 bg-gray-50 p-3 rounded-lg text-xs">
                  <div>
                    <div className="flex justify-between text-gray-600 mb-1">
                      <span>Demand Indicator</span>
                      <span className="font-semibold">{opp.demand_score.toFixed(0)}/100</span>
                    </div>
                    <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                      <div className="h-full bg-emerald-500" style={{ width: `${opp.demand_score}%` }}></div>
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-gray-600 mb-1">
                      <span>Margin Feasibility</span>
                      <span className="font-semibold">{opp.margin_score.toFixed(0)}/100</span>
                    </div>
                    <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                      <div className="h-full bg-indigo-500" style={{ width: `${opp.margin_score}%` }}></div>
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-gray-600 mb-1">
                      <span>Evidence Completeness</span>
                      <span className="font-semibold text-amber-600">{opp.data_completeness_pct.toFixed(0)}%</span>
                    </div>
                    <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                      <div className="h-full bg-amber-500" style={{ width: `${opp.data_completeness_pct}%` }}></div>
                    </div>
                  </div>
                </div>

                {/* Differentiation & Pricing */}
                {opp.pricing_position && (
                  <div className="flex items-center justify-between text-xs p-2.5 bg-indigo-50/50 rounded-lg text-indigo-900">
                    <span>
                      Recommended Price: <strong>₹{opp.pricing_position.recommended_selling_price || "—"}</strong>
                    </span>
                    <span>
                      Launch MRP: <strong>₹{opp.pricing_position.recommended_launch_mrp || "—"}</strong>
                    </span>
                  </div>
                )}

                {/* Missing Research Alert */}
                {opp.missing_research && opp.missing_research.length > 0 && (
                  <div className="text-[11px] text-amber-700 bg-amber-50 p-2.5 rounded-lg border border-amber-100">
                    <strong>Missing Evidence:</strong>
                    <ul className="list-disc pl-4 mt-1 space-y-0.5">
                      {opp.missing_research.map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* MODAL: ADD COMPETITOR LISTING */}
      <Modal isOpen={isAddCompModalOpen} onClose={() => setIsAddCompModalOpen(false)} title="Record Competitor Listing">
        <form onSubmit={handleSaveCompetitor} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Listing Title *</label>
            <input
              type="text"
              required
              value={compForm.title}
              onChange={(e) => setCompForm({ ...compForm, title: e.target.value })}
              placeholder="e.g. Women Pure Cotton Hipster Panties Pack of 3"
              className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Brand</label>
              <input
                type="text"
                value={compForm.brand}
                onChange={(e) => setCompForm({ ...compForm, brand: e.target.value })}
                placeholder="e.g. Clovia Style"
                className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Pack Size *</label>
              <input
                type="number"
                min="1"
                required
                value={compForm.pack_size}
                onChange={(e) => setCompForm({ ...compForm, pack_size: Number(e.target.value) })}
                className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Observed Selling Price (₹) *</label>
              <input
                type="number"
                step="0.01"
                required
                value={compForm.observed_price}
                onChange={(e) => setCompForm({ ...compForm, observed_price: Number(e.target.value) })}
                className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2 font-semibold text-indigo-700"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">MRP (₹)</label>
              <input
                type="number"
                step="0.01"
                value={compForm.mrp}
                onChange={(e) => setCompForm({ ...compForm, mrp: Number(e.target.value) })}
                className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Competitor Public URL</label>
            <input
              type="url"
              value={compForm.competitor_url}
              onChange={(e) => setCompForm({ ...compForm, competitor_url: e.target.value })}
              placeholder="https://www.meesho.com/..."
              className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
            />
          </div>

          {/* Dynamic Category Attributes */}
          <div className="pt-2 border-t border-gray-100">
            <h5 className="text-xs font-bold text-gray-700 mb-2">Category Attributes ({selectedSubCat})</h5>
            <div className="grid grid-cols-2 gap-3">
              {activeAttributes.slice(0, 4).map((attr) => (
                <div key={attr.id}>
                  <label className="block text-[11px] font-medium text-gray-600 mb-1">{attr.label}</label>
                  {attr.options ? (
                    <select
                      value={compForm.category_attributes[attr.attribute_key] || ""}
                      onChange={(e) =>
                        setCompForm({
                          ...compForm,
                          category_attributes: {
                            ...compForm.category_attributes,
                            [attr.attribute_key]: e.target.value,
                          },
                        })
                      }
                      className="w-full text-xs border border-gray-300 rounded-lg px-2 py-1.5"
                    >
                      <option value="">Select...</option>
                      {attr.options.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="text"
                      value={compForm.category_attributes[attr.attribute_key] || ""}
                      onChange={(e) =>
                        setCompForm({
                          ...compForm,
                          category_attributes: {
                            ...compForm.category_attributes,
                            [attr.attribute_key]: e.target.value,
                          },
                        })
                      }
                      className="w-full text-xs border border-gray-300 rounded-lg px-2 py-1.5"
                    />
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="pt-4 flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setIsAddCompModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Listing</Button>
          </div>
        </form>
      </Modal>

      {/* MODAL: EVALUATE OPPORTUNITY */}
      <Modal
        isOpen={isEvaluateModalOpen}
        onClose={() => setIsEvaluateModalOpen(false)}
        title="Evaluate Product Opportunity"
      >
        <form onSubmit={handleEvaluateOpportunity} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Target Product Niche *</label>
            <input
              type="text"
              required
              value={oppForm.target_niche}
              onChange={(e) => setOppForm({ ...oppForm, target_niche: e.target.value })}
              className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Confirmed Fabric Composition</label>
            <input
              type="text"
              value={oppForm.fabric_composition}
              onChange={(e) => setOppForm({ ...oppForm, fabric_composition: e.target.value })}
              className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Cotton % (Seller Confirmed)</label>
              <input
                type="number"
                value={oppForm.cotton_percentage}
                onChange={(e) => setOppForm({ ...oppForm, cotton_percentage: Number(e.target.value) })}
                className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Supplier Pack Cost (₹)</label>
              <input
                type="number"
                step="0.01"
                value={oppForm.purchase_cost}
                onChange={(e) => setOppForm({ ...oppForm, purchase_cost: Number(e.target.value) })}
                className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2 font-semibold text-indigo-700"
              />
            </div>
          </div>
          <div className="pt-4 flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setIsEvaluateModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Run Scoring Algorithm</Button>
          </div>
        </form>
      </Modal>

      {/* MODAL: COMPETITOR DETAILS & PRICE HISTORY */}
      {selectedComp && (
        <Modal
          isOpen={isCompDetailsModalOpen}
          onClose={() => setIsCompDetailsModalOpen(false)}
          title={selectedComp.title || "Competitor Details"}
        >
          <div className="space-y-4 text-xs">
            <div className="p-3 bg-gray-50 rounded-lg space-y-1">
              <p>
                <strong>Marketplace:</strong> {selectedComp.marketplace}
              </p>
              <p>
                <strong>Current Price:</strong> ₹{selectedComp.observed_price} (MRP: ₹{selectedComp.mrp || "N/A"})
              </p>
              <p>
                <strong>Pack Size:</strong> {selectedComp.pack_size}
              </p>
              {selectedComp.competitor_url && (
                <p className="truncate">
                  <strong>URL:</strong>{" "}
                  <a
                    href={selectedComp.competitor_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-indigo-600 underline"
                  >
                    {selectedComp.competitor_url}
                  </a>
                </p>
              )}
            </div>

            {/* Historical Price Observations */}
            <div>
              <h5 className="font-bold text-gray-800 mb-2">Historical Price Observations</h5>
              <div className="border border-gray-200 rounded-lg overflow-hidden">
                <table className="w-full text-left">
                  <thead className="bg-gray-100 text-gray-600">
                    <tr>
                      <th className="p-2">Date</th>
                      <th className="p-2">Price</th>
                      <th className="p-2">MRP</th>
                      <th className="p-2">Rating</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {selectedComp.price_history?.map((h) => (
                      <tr key={h.id}>
                        <td className="p-2 text-gray-500">{new Date(h.recorded_at).toLocaleDateString()}</td>
                        <td className="p-2 font-bold text-indigo-700">₹{h.observed_price}</td>
                        <td className="p-2 text-gray-400">₹{h.mrp || "—"}</td>
                        <td className="p-2 text-amber-600">★ {h.rating || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="pt-2 flex justify-end">
              <Button onClick={() => setIsCompDetailsModalOpen(false)}>Close</Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};
