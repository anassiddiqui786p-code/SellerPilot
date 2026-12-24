import { useState, useEffect } from "react";
import { api } from "../services/api";
import type { Product } from "../types/product";
import type { StudioImage, ImageVersion } from "../types/studio";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import {
  Image as ImageIcon,
  Sparkles,
  Sliders,
  Grid,
  FileSpreadsheet,
  Download,
  Trash2,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";

export function StudioPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedProductId, setSelectedProductId] = useState<string>("");
  const [studioImages, setStudioImages] = useState<StudioImage[]>([]);
  const [selectedImage, setSelectedImage] = useState<StudioImage | null>(null);
  const [loading, setLoading] = useState(false);
  const [processing, setProcessing] = useState(false);

  // Enhancement Sliders
  const [brightness, setBrightness] = useState<number>(1.1);
  const [contrast, setContrast] = useState<number>(1.15);
  const [sharpness, setSharpness] = useState<number>(1.2);
  const [standardizeSquare, setStandardizeSquare] = useState<boolean>(true);

  // Multi-select for collage
  const [selectedImageIds, setSelectedImageIds] = useState<string[]>([]);

  // Preview Version
  const [previewVersion, setPreviewVersion] = useState<ImageVersion | null>(null);

  useEffect(() => {
    loadProducts();
  }, []);

  const loadProducts = async () => {
    try {
      const prods = await api.getProducts();
      setProducts(prods);
      if (prods.length > 0) {
        setSelectedProductId(prods[0].id);
        loadStudioImages(prods[0].id);
      }
    } catch (err: any) {
      console.error("Failed to load products", err);
    }
  };

  const loadStudioImages = async (productId: string) => {
    setLoading(true);
    setPreviewVersion(null);
    try {
      const images = await api.getStudioImages(productId);
      setStudioImages(images);
      if (images.length > 0) {
        setSelectedImage(images[0]);
        if (images[0].versions && images[0].versions.length > 0) {
          setPreviewVersion(images[0].versions[0]);
        }
      } else {
        setSelectedImage(null);
      }
    } catch (err: any) {
      console.error("Failed to load studio images", err);
    } finally {
      setLoading(false);
    }
  };

  const handleProductChange = (productId: string) => {
    setSelectedProductId(productId);
    setSelectedImageIds([]);
    loadStudioImages(productId);
  };

  const handleEnhance = async () => {
    if (!selectedImage) return;
    setProcessing(true);
    try {
      const ver = await api.enhanceImage({
        image_id: selectedImage.id,
        brightness: Number(brightness),
        contrast: Number(contrast),
        sharpness: Number(sharpness),
        standardize_square: standardizeSquare,
      });
      setPreviewVersion(ver);
      await loadStudioImages(selectedProductId);
    } catch (err: any) {
      alert("Image enhancement failed: " + err.message);
    } finally {
      setProcessing(false);
    }
  };

  const handleGenerateSizeChart = async () => {
    if (!selectedProductId) return;
    setProcessing(true);
    try {
      const ver = await api.generateSizeChart({
        product_id: selectedProductId,
      });
      setPreviewVersion(ver);
      await loadStudioImages(selectedProductId);
    } catch (err: any) {
      alert("Size chart generation failed: " + err.message);
    } finally {
      setProcessing(false);
    }
  };

  const handleGenerateCollage = async () => {
    if (selectedImageIds.length < 2) {
      alert("Please select at least 2 images using the checkboxes to build a multipack grid.");
      return;
    }
    setProcessing(true);
    try {
      const ver = await api.generateMultipackGrid({
        image_ids: selectedImageIds,
      });
      setPreviewVersion(ver);
      await loadStudioImages(selectedProductId);
    } catch (err: any) {
      alert("Grid collage generation failed: " + err.message);
    } finally {
      setProcessing(false);
    }
  };

  const handleDeleteVersion = async (versionId: string) => {
    if (!confirm("Delete this edited image version? Master original image remains safe.")) return;
    try {
      await api.deleteImageVersion(versionId);
      if (previewVersion?.id === versionId) setPreviewVersion(null);
      await loadStudioImages(selectedProductId);
    } catch (err: any) {
      alert("Delete failed: " + err.message);
    }
  };

  const toggleSelectImageForCollage = (id: string) => {
    setSelectedImageIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  // Helper to resolve URL for image
  const getFullImageUrl = (pathStr: string) => {
    if (!pathStr) return "";
    if (pathStr.startsWith("http")) return pathStr;
    const cleanPath = pathStr.replace(/\\/g, "/");
    return `http://127.0.0.1:8000${cleanPath.startsWith("/") ? "" : "/"}${cleanPath}`;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <ImageIcon className="h-6 w-6 text-indigo-600" />
            AI Product Image Studio
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Local contrast and sharpness enhancement, 1000x1000 square white canvas framing, official innerwear size charts, and multipack grid collages.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={selectedProductId}
            onChange={(e) => handleProductChange(e.target.value)}
            className="px-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white font-medium"
          >
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                [{p.sku}] {p.title}
              </option>
            ))}
          </select>
          <Button variant="secondary" size="sm" onClick={() => loadStudioImages(selectedProductId)} disabled={loading}>
            <RefreshCw className={`h-4 w-4 mr-1.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Main Studio Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Master Images Gallery */}
        <div className="lg:col-span-3 space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                Original Uploads ({studioImages.length})
              </span>
              <span className="text-[10px] text-emerald-600 flex items-center gap-1 font-semibold">
                <ShieldCheck className="h-3.5 w-3.5" /> Untouched
              </span>
            </div>

            {studioImages.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-400">
                No images uploaded for this product yet.
              </div>
            ) : (
              <div className="space-y-2.5 max-h-[600px] overflow-y-auto pr-1">
                {studioImages.map((img) => {
                  const isSelected = selectedImage?.id === img.id;
                  const isChecked = selectedImageIds.includes(img.id);
                  return (
                    <div
                      key={img.id}
                      className={`p-2 rounded-lg border transition-all ${
                        isSelected
                          ? "border-indigo-600 bg-indigo-50/40 shadow-xs"
                          : "border-slate-200 bg-white hover:border-slate-300"
                      }`}
                    >
                      <div className="flex items-center gap-2.5">
                        <input
                          type="checkbox"
                          checked={isChecked}
                          onChange={() => toggleSelectImageForCollage(img.id)}
                          className="rounded text-indigo-600 focus:ring-indigo-500 h-3.5 w-3.5"
                          title="Select for multipack collage"
                        />
                        <div
                          className="flex-1 flex items-center gap-2 cursor-pointer"
                          onClick={() => {
                            setSelectedImage(img);
                            if (img.versions && img.versions.length > 0) {
                              setPreviewVersion(img.versions[0]);
                            } else {
                              setPreviewVersion(null);
                            }
                          }}
                        >
                          <img
                            src={getFullImageUrl(img.thumbnail_path || img.file_path)}
                            alt="Product"
                            className="h-12 w-12 rounded object-cover border border-slate-200 bg-white"
                          />
                          <div className="flex-1 min-w-0">
                            <span className="text-xs font-semibold text-slate-800 truncate block">
                              {img.is_primary ? "★ Primary Photo" : "Product Angle"}
                            </span>
                            <span className="text-[10px] text-slate-400 block">
                              {img.versions?.length || 0} edited versions
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Collage Action */}
            {selectedImageIds.length >= 2 && (
              <div className="pt-2 border-t border-slate-100">
                <Button
                  variant="primary"
                  size="sm"
                  className="w-full text-xs"
                  onClick={handleGenerateCollage}
                  disabled={processing}
                >
                  <Grid className="h-3.5 w-3.5 mr-1.5" />
                  Create 2x2 Collage ({selectedImageIds.length} Selected)
                </Button>
              </div>
            )}
          </div>
        </div>

        {/* Center Column: Studio Canvas & Interactive Workbench */}
        <div className="lg:col-span-6 space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-5">
            {/* Canvas Header */}
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <span className="text-xs font-bold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
                <Sliders className="h-4 w-4 text-indigo-600" />
                Image Enhancement Workbench
              </span>
              {previewVersion ? (
                <Badge variant="info">Viewing: {previewVersion.version_type}</Badge>
              ) : (
                <Badge variant="neutral">Viewing: Original Master</Badge>
              )}
            </div>

            {/* Canvas Preview Area */}
            <div className="aspect-square w-full max-w-md mx-auto bg-slate-100 rounded-xl border border-slate-200 overflow-hidden flex items-center justify-center relative shadow-inner">
              {previewVersion ? (
                <img
                  src={getFullImageUrl(previewVersion.file_path)}
                  alt="Enhanced Version"
                  className="w-full h-full object-contain"
                />
              ) : selectedImage ? (
                <img
                  src={getFullImageUrl(selectedImage.file_path)}
                  alt="Original Master"
                  className="w-full h-full object-contain"
                />
              ) : (
                <div className="text-center text-slate-400 p-6">
                  <ImageIcon className="h-12 w-12 mx-auto mb-2 text-slate-300" />
                  <p className="text-xs">Select an image to open in studio</p>
                </div>
              )}

              {/* Top Banner on Canvas */}
              {previewVersion && (
                <div className="absolute top-2 left-2 bg-slate-900/80 backdrop-blur-xs text-white text-[10px] font-mono px-2 py-0.5 rounded">
                  {previewVersion.width}x{previewVersion.height}px • {previewVersion.version_type}
                </div>
              )}
            </div>

            {/* Slider Controls */}
            {selectedImage && (
              <div className="space-y-4 pt-2 border-t border-slate-100">
                <div className="grid grid-cols-3 gap-4 text-xs">
                  <div>
                    <div className="flex justify-between text-slate-600 mb-1">
                      <span>Brightness</span>
                      <span className="font-mono font-bold text-slate-800">{brightness}x</span>
                    </div>
                    <input
                      type="range"
                      min="0.8"
                      max="1.5"
                      step="0.05"
                      value={brightness}
                      onChange={(e) => setBrightness(parseFloat(e.target.value))}
                      className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between text-slate-600 mb-1">
                      <span>Contrast</span>
                      <span className="font-mono font-bold text-slate-800">{contrast}x</span>
                    </div>
                    <input
                      type="range"
                      min="0.8"
                      max="1.5"
                      step="0.05"
                      value={contrast}
                      onChange={(e) => setContrast(parseFloat(e.target.value))}
                      className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between text-slate-600 mb-1">
                      <span>Sharpness</span>
                      <span className="font-mono font-bold text-slate-800">{sharpness}x</span>
                    </div>
                    <input
                      type="range"
                      min="0.8"
                      max="2.0"
                      step="0.1"
                      value={sharpness}
                      onChange={(e) => setSharpness(parseFloat(e.target.value))}
                      className="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <label className="flex items-center gap-2 cursor-pointer text-slate-700">
                    <input
                      type="checkbox"
                      checked={standardizeSquare}
                      onChange={(e) => setStandardizeSquare(e.target.checked)}
                      className="rounded text-indigo-600 focus:ring-indigo-500 h-4 w-4"
                    />
                    <span>Standardize 1000x1000 Square White Canvas</span>
                  </label>
                  <Button variant="primary" size="sm" onClick={handleEnhance} disabled={processing}>
                    <Sparkles className="h-4 w-4 mr-1.5" />
                    {processing ? "Processing..." : "Apply Enhancements"}
                  </Button>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Generative Tools & Versions History */}
        <div className="lg:col-span-3 space-y-4">
          {/* Size Chart Generator Card */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs space-y-3">
            <span className="text-xs font-bold text-slate-700 uppercase tracking-wider block">
              Innerwear Size Chart Tool
            </span>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              Generates a clean, 1000x1000 Indian innerwear size guide using verified measurements (Inches & cm)
              to reduce sizing return rates.
            </p>
            <Button
              variant="secondary"
              size="sm"
              className="w-full text-xs"
              onClick={handleGenerateSizeChart}
              disabled={processing}
            >
              <FileSpreadsheet className="h-3.5 w-3.5 mr-1.5 text-indigo-600" />
              Generate Size Chart Graphic
            </Button>
          </div>

          {/* Generated Versions List */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs space-y-3">
            <span className="text-xs font-bold text-slate-700 uppercase tracking-wider block">
              Generated Versions
            </span>

            {selectedImage?.versions && selectedImage.versions.length > 0 ? (
              <div className="space-y-2 max-h-[400px] overflow-y-auto pr-1">
                {selectedImage.versions.map((ver) => (
                  <div
                    key={ver.id}
                    className={`p-2 rounded-lg border text-xs flex items-center justify-between transition-all ${
                      previewVersion?.id === ver.id
                        ? "border-indigo-500 bg-indigo-50/50"
                        : "border-slate-200 bg-slate-50 hover:bg-slate-100"
                    }`}
                  >
                    <div
                      className="flex items-center gap-2 cursor-pointer flex-1 min-w-0"
                      onClick={() => setPreviewVersion(ver)}
                    >
                      <img
                        src={getFullImageUrl(ver.file_path)}
                        alt={ver.version_type}
                        className="h-9 w-9 rounded object-cover border border-slate-200 bg-white"
                      />
                      <div className="min-w-0">
                        <span className="font-semibold text-slate-800 text-[11px] truncate block">
                          {ver.version_type}
                        </span>
                        <span className="text-[10px] text-slate-400">
                          {new Date(ver.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center gap-1">
                      <a
                        href={getFullImageUrl(ver.file_path)}
                        download
                        target="_blank"
                        rel="noreferrer"
                        className="p-1 text-slate-500 hover:text-slate-800"
                      >
                        <Download className="h-3.5 w-3.5" />
                      </a>
                      <button
                        onClick={() => handleDeleteVersion(ver.id)}
                        className="p-1 text-slate-400 hover:text-rose-600"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-[11px] text-slate-400 text-center py-4">
                No versions generated yet for this image.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
