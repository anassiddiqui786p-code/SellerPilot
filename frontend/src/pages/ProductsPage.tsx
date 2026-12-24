import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Product, ProductCreatePayload } from "../types/product";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { Modal } from "../components/ui/Modal";
import {
  Plus,
  Search,
  Trash2,
  Upload,
  Eye,
  Sparkles,
  Layers,
  Image as ImageIcon,
  Tag,
} from "lucide-react";

export const ProductsPage: React.FC = () => {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [subCategoryFilter, setSubCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  // Modals state
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);

  // Vision analysis state
  const [analyzingVision, setAnalyzingVision] = useState(false);
  const [visionResults, setVisionResults] = useState<any | null>(null);

  // Image upload state
  const [uploadingImage, setUploadingImage] = useState(false);

  // New Product Form State
  const initialForm: ProductCreatePayload = {
    sku: "",
    title: "",
    sub_category: "Everyday Bra",
    fabric: "100% Combed Cotton",
    pattern: "Solid",
    padding_type: "Non-Padded",
    wire_type: "Non-Wired",
    closure_type: "Back Hook",
    coverage: "Full Coverage",
    multipack_count: 1,
    hsn_code: "6108",
    purchase_cost: 90.0,
    target_mrp: 249.0,
    status: "ACTIVE",
    visually_observed: {},
    seller_confirmed: {},
    ai_inferred: {},
    variants: [
      { size: "32", cup_size: "B", color: "Beige", stock_quantity: 20, variant_sku: "" },
      { size: "34", cup_size: "B", color: "Beige", stock_quantity: 30, variant_sku: "" },
      { size: "36", cup_size: "B", color: "Beige", stock_quantity: 25, variant_sku: "" },
    ],
  };

  const [form, setForm] = useState<ProductCreatePayload>(initialForm);

  const loadProducts = async () => {
    setLoading(true);
    try {
      const data = await api.getProducts({
        sub_category: subCategoryFilter || undefined,
        status: statusFilter || undefined,
        search: search || undefined,
      });
      setProducts(data);
    } catch (err) {
      console.error("Failed to load products", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, [subCategoryFilter, statusFilter, search]);

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createProduct(form);
      setIsCreateModalOpen(false);
      setForm(initialForm);
      loadProducts();
    } catch (err: any) {
      alert(err.message || "Failed to create product");
    }
  };

  const handleDeleteProduct = async (id: string, title: string) => {
    if (!window.confirm(`Are you sure you want to delete "${title}"? This cannot be undone.`)) return;
    try {
      await api.deleteProduct(id);
      if (selectedProduct?.id === id) {
        setIsDetailModalOpen(false);
        setSelectedProduct(null);
      }
      loadProducts();
    } catch (err) {
      alert("Failed to delete product");
    }
  };

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!selectedProduct || !e.target.files || e.target.files.length === 0) return;
    const file = e.target.files[0];
    setUploadingImage(true);
    try {
      await api.uploadProductImage(selectedProduct.id, file, true);
      // Reload product details
      const refreshed = await api.getProduct(selectedProduct.id);
      setSelectedProduct(refreshed);
      loadProducts();
    } catch (err: any) {
      alert(err.message || "Failed to upload image");
    } finally {
      setUploadingImage(false);
    }
  };

  const handleRunVision = async () => {
    if (!selectedProduct) return;
    setAnalyzingVision(true);
    setVisionResults(null);
    try {
      const res = await api.analyzeVision(selectedProduct.id);
      setVisionResults(res);
      // Refresh product with AI inferences
      const refreshed = await api.getProduct(selectedProduct.id);
      setSelectedProduct(refreshed);
      loadProducts();
    } catch (err: any) {
      alert(err.message || "Vision analysis failed");
    } finally {
      setAnalyzingVision(false);
    }
  };

  const subCategories = [
    "Everyday Bra",
    "Padded Bra",
    "Non-Padded Bra",
    "Sports Bra",
    "Cotton Panty",
    "Seamless Underwear",
    "Camisole",
  ];

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Header & Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Product Catalog</h2>
          <p className="text-xs text-slate-500">
            Manage physical garment SKUs, multipack bundles, innerwear attributes, and product assets.
          </p>
        </div>
        <Button onClick={() => setIsCreateModalOpen(true)}>
          <Plus className="h-4 w-4 mr-1.5" />
          Add Product
        </Button>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs flex flex-col md:flex-row items-center gap-3">
        {/* Search Input */}
        <div className="relative flex-1 w-full">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search by SKU, title, fabric..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Sub Category Filter */}
        <div className="w-full md:w-48">
          <select
            value={subCategoryFilter}
            onChange={(e) => setSubCategoryFilter(e.target.value)}
            className="w-full py-2 px-3 text-xs rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
          >
            <option value="">All Categories</option>
            {subCategories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        {/* Status Filter */}
        <div className="w-full md:w-36">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full py-2 px-3 text-xs rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
          >
            <option value="">All Statuses</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="DRAFT">DRAFT</option>
            <option value="ARCHIVED">ARCHIVED</option>
          </select>
        </div>
      </div>

      {/* Products Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-slate-400 text-sm">Loading products...</div>
        ) : products.length === 0 ? (
          <div className="py-16 px-4 text-center">
            <Tag className="h-10 w-10 text-slate-300 mx-auto mb-3" />
            <h4 className="text-sm font-semibold text-slate-800">No products found</h4>
            <p className="text-xs text-slate-500 max-w-sm mx-auto mt-1 mb-4">
              No products match your current search or filter criteria. Add a product to get started.
            </p>
            <Button size="sm" onClick={() => setIsCreateModalOpen(true)}>
              <Plus className="h-4 w-4 mr-1.5" />
              Add Product
            </Button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider font-semibold">
                <tr>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Sub-Category</th>
                  <th className="px-4 py-3">Fabric & Specs</th>
                  <th className="px-4 py-3">Multipack</th>
                  <th className="px-4 py-3">Cost / MRP</th>
                  <th className="px-4 py-3">Variants</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {products.map((p) => {
                  const primaryImg = p.images?.find((img) => img.is_primary) || p.images?.[0];
                  const totalStock = p.variants?.reduce((sum, v) => sum + (v.stock_quantity || 0), 0) || 0;

                  return (
                    <tr key={p.id} className="hover:bg-slate-50/70 transition-colors">
                      {/* Product Thumbnail & Title */}
                      <td className="px-4 py-3">
                        <div className="flex items-center space-x-3">
                          <div className="h-10 w-10 rounded-lg bg-slate-100 border border-slate-200 overflow-hidden shrink-0 flex items-center justify-center">
                            {primaryImg ? (
                              <img
                                src={`http://127.0.0.1:8000${primaryImg.thumbnail_path || primaryImg.file_path}`}
                                alt={p.title}
                                className="h-full w-full object-cover"
                              />
                            ) : (
                              <ImageIcon className="h-4 w-4 text-slate-400" />
                            )}
                          </div>
                          <div>
                            <span className="font-semibold text-slate-900 block max-w-xs truncate">
                              {p.title}
                            </span>
                            <span className="text-[11px] font-mono text-slate-500 block">
                              {p.sku}
                            </span>
                          </div>
                        </div>
                      </td>

                      {/* Sub-Category */}
                      <td className="px-4 py-3 text-slate-700 font-medium">{p.sub_category}</td>

                      {/* Fabric & Specs */}
                      <td className="px-4 py-3 text-slate-600">
                        <span className="block">{p.fabric}</span>
                        <span className="text-[10px] text-slate-400">
                          {p.padding_type} • {p.wire_type}
                        </span>
                      </td>

                      {/* Multipack */}
                      <td className="px-4 py-3">
                        <Badge variant="neutral">Pack of {p.multipack_count}</Badge>
                      </td>

                      {/* Cost / MRP */}
                      <td className="px-4 py-3">
                        <span className="font-bold text-slate-900 block">₹{p.target_mrp}</span>
                        <span className="text-[10px] text-slate-400">Cost: ₹{p.purchase_cost}</span>
                      </td>

                      {/* Variants & Stock */}
                      <td className="px-4 py-3">
                        <span className="block font-medium text-slate-800">
                          {p.variants?.length || 0} Sizes
                        </span>
                        <span className="text-[10px] text-slate-500">
                          Total stock: {totalStock} units
                        </span>
                      </td>

                      {/* Status */}
                      <td className="px-4 py-3">
                        <Badge variant={p.status === "ACTIVE" ? "success" : "neutral"}>
                          {p.status}
                        </Badge>
                      </td>

                      {/* Actions */}
                      <td className="px-4 py-3 text-right">
                        <div className="flex items-center justify-end space-x-1">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setSelectedProduct(p);
                              setIsDetailModalOpen(true);
                            }}
                            title="View details & images"
                          >
                            <Eye className="h-3.5 w-3.5 text-blue-600" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleDeleteProduct(p.id, p.title)}
                            title="Delete product"
                          >
                            <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* CREATE PRODUCT MODAL */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Add New Innerwear Product"
        maxWidth="2xl"
      >
        <form onSubmit={handleCreateProduct} className="space-y-4 text-xs">
          {/* Title & SKU */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="font-semibold text-slate-700 block mb-1">Product Title *</label>
              <input
                type="text"
                required
                placeholder="e.g. Pure Cotton Daily Comfort Bra"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="font-semibold text-slate-700 block mb-1">
                Custom SKU (Leave blank to auto-generate)
              </label>
              <input
                type="text"
                placeholder="Auto-generated e.g. EVE-COT-SLD-2PK-A1"
                value={form.sku || ""}
                onChange={(e) => setForm({ ...form, sku: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </div>
          </div>

          {/* Sub-Category & Multipack */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="font-semibold text-slate-700 block mb-1">Sub-Category *</label>
              <select
                value={form.sub_category}
                onChange={(e) => setForm({ ...form, sub_category: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white"
              >
                {subCategories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="font-semibold text-slate-700 block mb-1">Fabric *</label>
              <input
                type="text"
                required
                value={form.fabric}
                onChange={(e) => setForm({ ...form, fabric: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
            </div>
            <div>
              <label className="font-semibold text-slate-700 block mb-1">Multipack Count *</label>
              <select
                value={form.multipack_count}
                onChange={(e) => setForm({ ...form, multipack_count: parseInt(e.target.value) })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white"
              >
                {[1, 2, 3, 4, 6].map((num) => (
                  <option key={num} value={num}>
                    Pack of {num}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Padding & Wiring & Coverage */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="font-semibold text-slate-700 block mb-1">Padding *</label>
              <select
                value={form.padding_type}
                onChange={(e) => setForm({ ...form, padding_type: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white"
              >
                <option value="Non-Padded">Non-Padded</option>
                <option value="Lightly Padded">Lightly Padded</option>
                <option value="Padded">Padded</option>
              </select>
            </div>
            <div>
              <label className="font-semibold text-slate-700 block mb-1">Underwire *</label>
              <select
                value={form.wire_type}
                onChange={(e) => setForm({ ...form, wire_type: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white"
              >
                <option value="Non-Wired">Non-Wired</option>
                <option value="Wired">Wired</option>
              </select>
            </div>
            <div>
              <label className="font-semibold text-slate-700 block mb-1">Coverage *</label>
              <select
                value={form.coverage}
                onChange={(e) => setForm({ ...form, coverage: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white"
              >
                <option value="Full Coverage">Full Coverage</option>
                <option value="Demi">Demi</option>
                <option value="Plunge">Plunge</option>
              </select>
            </div>
          </div>

          {/* Costs & Pricing */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 p-3 bg-slate-50 rounded-lg border border-slate-200">
            <div>
              <label className="font-semibold text-slate-700 block mb-1">
                Wholesale Landed Cost (₹) *
              </label>
              <input
                type="number"
                step="0.01"
                required
                value={form.purchase_cost}
                onChange={(e) => setForm({ ...form, purchase_cost: parseFloat(e.target.value) || 0 })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
              <span className="text-[10px] text-slate-400">Total cost for bundle</span>
            </div>
            <div>
              <label className="font-semibold text-slate-700 block mb-1">
                Target Selling Price / MRP (₹) *
              </label>
              <input
                type="number"
                step="0.01"
                required
                value={form.target_mrp}
                onChange={(e) => setForm({ ...form, target_mrp: parseFloat(e.target.value) || 0 })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300"
              />
              <span className="text-[10px] text-slate-400">Customer listing price</span>
            </div>
          </div>

          {/* Initial Variants (Band & Cup) */}
          <div>
            <label className="font-semibold text-slate-700 block mb-1">
              Initial Stock Variants (Sizes & Colors)
            </label>
            <div className="space-y-2 max-h-36 overflow-y-auto p-2 bg-slate-50 rounded-lg border border-slate-200">
              {form.variants?.map((v, i) => (
                <div key={i} className="flex items-center gap-2">
                  <input
                    type="text"
                    placeholder="Size (e.g. 34)"
                    value={v.size}
                    onChange={(e) => {
                      const newV = [...(form.variants || [])];
                      newV[i].size = e.target.value;
                      setForm({ ...form, variants: newV });
                    }}
                    className="w-16 px-2 py-1 rounded border border-slate-300 text-xs"
                  />
                  <input
                    type="text"
                    placeholder="Cup (e.g. B)"
                    value={v.cup_size || ""}
                    onChange={(e) => {
                      const newV = [...(form.variants || [])];
                      newV[i].cup_size = e.target.value;
                      setForm({ ...form, variants: newV });
                    }}
                    className="w-16 px-2 py-1 rounded border border-slate-300 text-xs"
                  />
                  <input
                    type="text"
                    placeholder="Color (e.g. Beige)"
                    value={v.color}
                    onChange={(e) => {
                      const newV = [...(form.variants || [])];
                      newV[i].color = e.target.value;
                      setForm({ ...form, variants: newV });
                    }}
                    className="flex-1 px-2 py-1 rounded border border-slate-300 text-xs"
                  />
                  <input
                    type="number"
                    placeholder="Stock"
                    value={v.stock_quantity}
                    onChange={(e) => {
                      const newV = [...(form.variants || [])];
                      newV[i].stock_quantity = parseInt(e.target.value) || 0;
                      setForm({ ...form, variants: newV });
                    }}
                    className="w-20 px-2 py-1 rounded border border-slate-300 text-xs"
                  />
                </div>
              ))}
            </div>
          </div>

          {/* Submit Buttons */}
          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-100">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setIsCreateModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Save Product
            </Button>
          </div>
        </form>
      </Modal>

      {/* PRODUCT DETAILS & IMAGE ASSETS MODAL */}
      {selectedProduct && (
        <Modal
          isOpen={isDetailModalOpen}
          onClose={() => setIsDetailModalOpen(false)}
          title={`Product Details — ${selectedProduct.sku}`}
          maxWidth="2xl"
        >
          <div className="space-y-6 text-xs">
            {/* Header Summary */}
            <div className="flex items-start justify-between pb-3 border-b border-slate-200">
              <div>
                <h4 className="text-sm font-bold text-slate-900">{selectedProduct.title}</h4>
                <p className="text-slate-500 mt-0.5">
                  {selectedProduct.sub_category} • {selectedProduct.fabric} • Pack of{" "}
                  {selectedProduct.multipack_count}
                </p>
              </div>
              <div className="text-right">
                <span className="text-sm font-bold text-slate-900 block">
                  ₹{selectedProduct.target_mrp}
                </span>
                <span className="text-[10px] text-slate-400">
                  Wholesale: ₹{selectedProduct.purchase_cost}
                </span>
              </div>
            </div>

            {/* Image Gallery & Upload */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <h5 className="font-semibold text-slate-800 flex items-center">
                  <ImageIcon className="h-4 w-4 mr-1.5 text-blue-600" />
                  Product Images ({selectedProduct.images?.length || 0})
                </h5>
                <label className="cursor-pointer inline-flex items-center px-2.5 py-1 text-[11px] font-medium bg-blue-50 text-blue-700 rounded-md border border-blue-200 hover:bg-blue-100 transition-colors">
                  <Upload className="h-3 w-3 mr-1" />
                  {uploadingImage ? "Uploading..." : "Upload Photo"}
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={handleImageUpload}
                    disabled={uploadingImage}
                  />
                </label>
              </div>

              {selectedProduct.images?.length === 0 ? (
                <div className="p-6 text-center rounded-lg border-2 border-dashed border-slate-200 bg-slate-50">
                  <p className="text-slate-400">No images uploaded for this SKU yet.</p>
                  <p className="text-[10px] text-slate-400 mt-1">
                    Upload a high-res photo to test secure magic-byte storage and run AI Vision.
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-4 gap-3">
                  {selectedProduct.images?.map((img) => (
                    <div
                      key={img.id}
                      className="group relative rounded-lg border border-slate-200 overflow-hidden bg-slate-100 aspect-square"
                    >
                      <img
                        src={`http://127.0.0.1:8000${img.thumbnail_path || img.file_path}`}
                        alt="Product visual"
                        className="h-full w-full object-cover"
                      />
                      {img.is_primary && (
                        <span className="absolute top-1 left-1 px-1.5 py-0.5 rounded text-[9px] font-bold bg-blue-600 text-white">
                          PRIMARY
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Product Vision Agent (Milestone 1.6) */}
            <div className="p-4 bg-indigo-50/50 rounded-xl border border-indigo-100">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center space-x-2">
                  <div className="p-1.5 bg-indigo-600 text-white rounded-lg">
                    <Sparkles className="h-4 w-4" />
                  </div>
                  <div>
                    <h5 className="font-bold text-slate-900">Product Vision Agent</h5>
                    <p className="text-[10px] text-slate-500">
                      Multi-tier separation: Visually Observed vs Confirmed vs Inferred
                    </p>
                  </div>
                </div>
                <Button
                  size="sm"
                  variant="primary"
                  onClick={handleRunVision}
                  loading={analyzingVision}
                  disabled={selectedProduct.images?.length === 0}
                >
                  Analyze Garment Image
                </Button>
              </div>

              {visionResults && (
                <div className="mt-3 p-3 bg-white rounded-lg border border-indigo-200 space-y-2 text-xs">
                  <Badge variant="success">Vision Analysis Complete</Badge>
                  <div className="grid grid-cols-3 gap-2 mt-2">
                    <div className="p-2 bg-slate-50 rounded">
                      <span className="font-semibold text-slate-700 block mb-1">
                        1. Visually Observed
                      </span>
                      <pre className="text-[10px] text-slate-600 whitespace-pre-wrap font-mono">
                        {JSON.stringify(visionResults.visually_observed, null, 2)}
                      </pre>
                    </div>
                    <div className="p-2 bg-slate-50 rounded">
                      <span className="font-semibold text-slate-700 block mb-1">
                        2. Seller Confirmed
                      </span>
                      <pre className="text-[10px] text-slate-600 whitespace-pre-wrap font-mono">
                        {JSON.stringify(visionResults.seller_confirmed_required, null, 2)}
                      </pre>
                    </div>
                    <div className="p-2 bg-slate-50 rounded">
                      <span className="font-semibold text-slate-700 block mb-1">
                        3. AI Inferred
                      </span>
                      <pre className="text-[10px] text-slate-600 whitespace-pre-wrap font-mono">
                        {JSON.stringify(visionResults.ai_inferred_suggestions, null, 2)}
                      </pre>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Physical Variant Breakdown */}
            <div>
              <h5 className="font-semibold text-slate-800 mb-2 flex items-center">
                <Layers className="h-4 w-4 mr-1.5 text-blue-600" />
                Physical Variants & Inventory Stock
              </h5>
              <div className="border border-slate-200 rounded-lg overflow-hidden">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-500 font-semibold border-b border-slate-200">
                    <tr>
                      <th className="px-3 py-2">Variant SKU</th>
                      <th className="px-3 py-2">Size & Cup</th>
                      <th className="px-3 py-2">Color</th>
                      <th className="px-3 py-2 text-right">In Stock</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {selectedProduct.variants?.map((v) => (
                      <tr key={v.id}>
                        <td className="px-3 py-2 font-mono text-slate-600">{v.variant_sku}</td>
                        <td className="px-3 py-2 font-medium text-slate-800">
                          {v.size} {v.cup_size ? `Cup ${v.cup_size}` : ""}
                        </td>
                        <td className="px-3 py-2 text-slate-600">{v.color}</td>
                        <td className="px-3 py-2 text-right font-bold text-slate-900">
                          {v.stock_quantity}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};
