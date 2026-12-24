import { useState, useEffect } from "react";
import { api } from "../services/api";
import type { CatalogueDraft } from "../types/catalogue";
import type { Product } from "../types/product";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { Modal } from "../components/ui/Modal";
import {
  FileText,
  Sparkles,
  Download,
  Trash2,
  CheckCircle,
  AlertTriangle,
  RefreshCw,
  Edit3,
  Layers,
  ShieldCheck,
} from "lucide-react";

export function CataloguePage() {
  const [catalogues, setCatalogues] = useState<CatalogueDraft[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Selected Draft for Viewing/Editing
  const [selectedDraft, setSelectedDraft] = useState<CatalogueDraft | null>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [editTitle, setEditTitle] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editBullets, setEditBullets] = useState<string[]>([]);
  const [isSaving, setIsSaving] = useState(false);

  // Generation Modal State
  const [showGenModal, setShowGenModal] = useState(false);
  const [genProductId, setGenProductId] = useState("");
  const [genInstructions, setGenInstructions] = useState("");
  const [genUseAi, setGenUseAi] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [cats, prods] = await Promise.all([
        api.listCatalogues(),
        api.getProducts(),
      ]);
      setCatalogues(cats);
      setProducts(prods);
      if (cats.length > 0 && !selectedDraft) {
        setSelectedDraft(cats[0]);
        initEditState(cats[0]);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load catalogue drafts");
    } finally {
      setLoading(false);
    }
  };

  const initEditState = (draft: CatalogueDraft) => {
    setEditTitle(draft.selected_title);
    setEditDescription(draft.description);
    setEditBullets([...draft.bullet_points]);
  };

  const handleSelectDraft = (draft: CatalogueDraft) => {
    setSelectedDraft(draft);
    initEditState(draft);
    setIsEditing(false);
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!genProductId) return;
    setIsGenerating(true);
    try {
      const newDraft = await api.generateCatalogue({
        product_id: genProductId,
        custom_instructions: genInstructions,
        use_ai: genUseAi,
        save_draft: true,
      });
      setShowGenModal(false);
      setGenInstructions("");
      await loadData();
      setSelectedDraft(newDraft);
      initEditState(newDraft);
    } catch (err: any) {
      alert("Catalogue generation failed: " + err.message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleSaveDraft = async () => {
    if (!selectedDraft) return;
    setIsSaving(true);
    try {
      const updated = await api.updateCatalogue(selectedDraft.id, {
        selected_title: editTitle,
        description: editDescription,
        bullet_points: editBullets,
        meesho_attributes: selectedDraft.meesho_attributes,
        legal_metrology: selectedDraft.legal_metrology,
        is_approved: selectedDraft.is_approved,
      });
      setSelectedDraft(updated);
      setIsEditing(false);
      setCatalogues((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
    } catch (err: any) {
      alert("Failed to save changes: " + err.message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleToggleApprove = async () => {
    if (!selectedDraft) return;
    try {
      const updated = await api.updateCatalogue(selectedDraft.id, {
        selected_title: selectedDraft.selected_title,
        description: selectedDraft.description,
        bullet_points: selectedDraft.bullet_points,
        meesho_attributes: selectedDraft.meesho_attributes,
        legal_metrology: selectedDraft.legal_metrology,
        is_approved: !selectedDraft.is_approved,
      });
      setSelectedDraft(updated);
      setCatalogues((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
    } catch (err: any) {
      alert("Failed to update status: " + err.message);
    }
  };

  const handleDeleteDraft = async (id: string) => {
    if (!confirm("Are you sure you want to delete this catalogue draft?")) return;
    try {
      await api.deleteCatalogue(id);
      const remaining = catalogues.filter((d) => d.id !== id);
      setCatalogues(remaining);
      if (selectedDraft?.id === id) {
        setSelectedDraft(remaining[0] || null);
        if (remaining[0]) initEditState(remaining[0]);
      }
    } catch (err: any) {
      alert("Delete failed: " + err.message);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "EXCELLENT":
        return <Badge variant="success">EXCELLENT (100% COMPLIANT)</Badge>;
      case "GOOD":
        return <Badge variant="info">GOOD QUALITY</Badge>;
      case "WARNING":
        return <Badge variant="warning">WARNINGS DETECTED</Badge>;
      case "CRITICAL":
        return <Badge variant="danger">CRITICAL ISSUES</Badge>;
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
            <FileText className="h-6 w-6 text-indigo-600" />
            Catalogue Builder & Meesho SEO Intelligence
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Generate compliant listing titles (&lt;100 chars), high-converting bullet points, and mandatory Legal Metrology declarations.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Button variant="secondary" size="sm" onClick={loadData} disabled={loading}>
            <RefreshCw className={`h-4 w-4 mr-1.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Button variant="primary" size="sm" onClick={() => setShowGenModal(true)}>
            <Sparkles className="h-4 w-4 mr-1.5 text-amber-300" />
            Generate New Catalogue
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* Main Grid: Drafts List on Left, Viewer on Right */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Drafts List */}
        <div className="lg:col-span-4 space-y-3">
          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                Catalogue Drafts ({catalogues.length})
              </span>
            </div>

            {catalogues.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-400">
                No catalogue drafts found. Click "Generate New Catalogue" to build your first Meesho listing!
              </div>
            ) : (
              <div className="space-y-2 max-h-[700px] overflow-y-auto pr-1">
                {catalogues.map((draft) => {
                  const isSelected = selectedDraft?.id === draft.id;
                  return (
                    <div
                      key={draft.id}
                      onClick={() => handleSelectDraft(draft)}
                      className={`p-3 rounded-lg border text-left cursor-pointer transition-all ${
                        isSelected
                          ? "border-indigo-600 bg-indigo-50/50 shadow-xs"
                          : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/50"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2 mb-1.5">
                        <span className="text-xs font-semibold text-slate-900 line-clamp-2">
                          {draft.selected_title || "Untitled Catalogue"}
                        </span>
                        {draft.is_approved && (
                          <CheckCircle className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                        )}
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-slate-500 mt-2">
                        {getStatusBadge(draft.quality_check_status)}
                        <span>{new Date(draft.updated_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Selected Draft Details */}
        <div className="lg:col-span-8 space-y-4">
          {selectedDraft ? (
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-6">
              {/* Draft Header Actions */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-100">
                <div className="flex items-center gap-2">
                  {getStatusBadge(selectedDraft.quality_check_status)}
                  <span className="text-xs text-slate-400">|</span>
                  <span className="text-xs font-mono text-slate-500">ID: {selectedDraft.id.slice(0, 8)}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    variant={selectedDraft.is_approved ? "secondary" : "primary"}
                    size="sm"
                    onClick={handleToggleApprove}
                  >
                    <CheckCircle className="h-4 w-4 mr-1.5" />
                    {selectedDraft.is_approved ? "Revoke Approval" : "Approve Listing"}
                  </Button>
                  <a
                    href={api.exportCatalogueUrl(selectedDraft.id, "csv")}
                    download
                    className="inline-flex items-center px-3 py-1.5 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 bg-white hover:bg-slate-50"
                  >
                    <Download className="h-3.5 w-3.5 mr-1" /> CSV
                  </a>
                  <a
                    href={api.exportCatalogueUrl(selectedDraft.id, "json")}
                    download
                    className="inline-flex items-center px-3 py-1.5 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 bg-white hover:bg-slate-50"
                  >
                    <Download className="h-3.5 w-3.5 mr-1" /> JSON
                  </a>
                  <Button
                    variant="secondary"
                    size="sm"
                    className="text-rose-600 hover:bg-rose-50 border-rose-200"
                    onClick={() => handleDeleteDraft(selectedDraft.id)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </div>

              {/* Quality Checker Warnings if any */}
              {selectedDraft.quality_issues && selectedDraft.quality_issues.length > 0 && (
                <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg space-y-2">
                  <div className="flex items-center gap-2 text-xs font-bold text-amber-800">
                    <AlertTriangle className="h-4 w-4 text-amber-600" />
                    Meesho Quality & Compliance Checklist Notices:
                  </div>
                  <ul className="list-disc pl-5 text-xs text-amber-700 space-y-1">
                    {selectedDraft.quality_issues.map((iss, idx) => (
                      <li key={idx}>{iss}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Title Section with Options */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                    <Edit3 className="h-3.5 w-3.5 text-indigo-600" />
                    Meesho Listing Title ({editTitle.length} / 100 characters)
                  </label>
                  {editTitle.length > 100 ? (
                    <span className="text-[11px] font-bold text-rose-600">Exceeds 100 char limit!</span>
                  ) : (
                    <span className="text-[11px] text-emerald-600">Compliant</span>
                  )}
                </div>

                <input
                  type="text"
                  value={editTitle}
                  onChange={(e) => {
                    setEditTitle(e.target.value);
                    setIsEditing(true);
                  }}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-hidden focus:ring-2 focus:ring-indigo-500 font-medium text-slate-900"
                />

                {/* Alternate Title Options */}
                {selectedDraft.title_options && selectedDraft.title_options.length > 1 && (
                  <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 space-y-2">
                    <span className="text-[11px] font-bold text-slate-500 uppercase">
                      Select Alternative Generated Title:
                    </span>
                    <div className="space-y-1.5">
                      {selectedDraft.title_options.map((t, idx) => (
                        <div
                          key={idx}
                          onClick={() => {
                            setEditTitle(t);
                            setIsEditing(true);
                          }}
                          className={`p-2 rounded border text-xs cursor-pointer flex items-center justify-between ${
                            editTitle === t
                              ? "border-indigo-500 bg-indigo-50/50 font-semibold text-indigo-900"
                              : "border-slate-200 bg-white hover:border-slate-300 text-slate-700"
                          }`}
                        >
                          <span className="truncate pr-2">
                            {idx + 1}. {t}
                          </span>
                          <span className="text-[10px] text-slate-400 shrink-0">{t.length}c</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Bullet Points */}
              <div className="space-y-2">
                <label className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                  <Layers className="h-3.5 w-3.5 text-indigo-600" />
                  Key Product Feature Bullets (5 Recommended)
                </label>
                <div className="space-y-2">
                  {editBullets.map((bullet, idx) => (
                    <div key={idx} className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-400 w-4 text-center">{idx + 1}.</span>
                      <input
                        type="text"
                        value={bullet}
                        onChange={(e) => {
                          const updated = [...editBullets];
                          updated[idx] = e.target.value;
                          setEditBullets(updated);
                          setIsEditing(true);
                        }}
                        className="flex-1 px-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
                      />
                    </div>
                  ))}
                </div>
              </div>

              {/* Description */}
              <div className="space-y-2">
                <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                  Detailed Catalogue Description
                </label>
                <textarea
                  rows={4}
                  value={editDescription}
                  onChange={(e) => {
                    setEditDescription(e.target.value);
                    setIsEditing(true);
                  }}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 leading-relaxed font-sans"
                />
              </div>

              {/* Legal Metrology Statutory Declarations */}
              <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-slate-800 uppercase tracking-wider">
                  <ShieldCheck className="h-4 w-4 text-emerald-600" />
                  Statutory Legal Metrology Package Declarations
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  {Object.entries(selectedDraft.legal_metrology || {}).map(([key, val]) => (
                    <div key={key} className="bg-white p-2.5 rounded-lg border border-slate-200">
                      <span className="font-semibold text-slate-500 block text-[10px] uppercase">{key}</span>
                      <span className="font-medium text-slate-800 mt-0.5 block">{String(val)}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Meesho Attributes Table */}
              <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-slate-800 uppercase tracking-wider">
                  Meesho Structured Attributes Mapping
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
                  {Object.entries(selectedDraft.meesho_attributes || {}).map(([key, val]) => (
                    <div key={key} className="bg-white p-2 rounded-lg border border-slate-200">
                      <span className="text-[10px] text-slate-400 block">{key}</span>
                      <span className="font-medium text-slate-700 truncate block">{String(val)}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Save Button */}
              {isEditing && (
                <div className="flex justify-end pt-2">
                  <Button variant="primary" size="sm" onClick={handleSaveDraft} disabled={isSaving}>
                    {isSaving ? "Saving..." : "Save Draft Changes"}
                  </Button>
                </div>
              )}
            </div>
          ) : (
            <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-slate-400 shadow-xs">
              <FileText className="h-12 w-12 mx-auto mb-3 text-slate-300" />
              <p className="text-sm font-medium">Select a catalogue draft or click "Generate New Catalogue"</p>
            </div>
          )}
        </div>
      </div>

      {/* Generation Modal */}
      <Modal
        isOpen={showGenModal}
        onClose={() => setShowGenModal(false)}
        title="Generate Meesho Catalogue & SEO Copy"
      >
        <form onSubmit={handleGenerate} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
              Select Product *
            </label>
            <select
              value={genProductId}
              onChange={(e) => setGenProductId(e.target.value)}
              required
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white"
            >
              <option value="">-- Choose a Product --</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  [{p.sku}] {p.title} ({p.sub_category || p.category})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
              Custom Instructions / Special Highlights (Optional)
            </label>
            <textarea
              rows={3}
              value={genInstructions}
              onChange={(e) => setGenInstructions(e.target.value)}
              placeholder="e.g. Emphasize ultra-soft combed cotton, zero chafing waistband, and vibrant pastel color palette..."
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="useAi"
              checked={genUseAi}
              onChange={(e) => setGenUseAi(e.target.checked)}
              className="rounded text-indigo-600 focus:ring-indigo-500 h-4 w-4"
            />
            <label htmlFor="useAi" className="text-xs text-slate-700 cursor-pointer">
              Use AI Orchestration (Ollama/Gemini fallback with verified deterministic copy)
            </label>
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" type="button" onClick={() => setShowGenModal(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={isGenerating || !genProductId}>
              <Sparkles className="h-4 w-4 mr-1.5" />
              {isGenerating ? "Generating..." : "Generate Catalogue"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
