import type { HealthResponse } from "../types/health";
import type { Product, ProductCreatePayload } from "../types/product";
import type {
  Category,
  AttributeDefinition,
  Competitor,
  Keyword,
  Opportunity,
  MarketSummary,
  UrlExtractResult,
} from "../types/market";
import type {
  CatalogueDraft,
  GenerateCataloguePayload,
  UpdateCataloguePayload,
} from "../types/catalogue";
import type {
  PricingCalculationRequest,
  PricingCalculationResponse,
  TaxRule,
} from "../types/pricing";
import type {
  InventorySummary,
  VariantInventoryItem,
  StockMovement,
  ConfigureBOMPayload,
  DeductSalePayload,
  ProcessReturnPayload,
  InwardStockPayload,
} from "../types/inventory";
import type {
  StudioImage,
  ImageVersion,
  EnhanceImagePayload,
  SizeChartPayload,
  MultipackGridPayload,
} from "../types/studio";
import type {
  ImportPreviewResponse,
  ImportConfirmRequest,
  SalesImportBatch,
  SalesOverview,
  ProductPerformanceItem,
  ReconciliationItem,
  ReconciliationSummary,
  ReturnAnalytics,
  InventoryVelocityItem,
  BusinessReport,
} from "../types/sales";
import type {
  AdvisorAskResponse,
  AdvisorRecommendationsResponse,
} from "../types/advisor";

const BASE_URL = "http://127.0.0.1:8000/api";

class ApiService {
  async getHealth(): Promise<HealthResponse> {
    const res = await fetch(`${BASE_URL}/health`);
    if (!res.ok) throw new Error("Health check failed");
    return res.json();
  }

  // --- Products ---

  async getProducts(params?: { sub_category?: string; status?: string; search?: string }): Promise<Product[]> {
    const query = new URLSearchParams();
    if (params?.sub_category) query.append("sub_category", params.sub_category);
    if (params?.status) query.append("status", params.status);
    if (params?.search) query.append("search", params.search);

    const res = await fetch(`${BASE_URL}/products?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch products");
    return res.json();
  }

  async getProduct(id: string): Promise<Product> {
    const res = await fetch(`${BASE_URL}/products/${id}`);
    if (!res.ok) throw new Error("Failed to fetch product");
    return res.json();
  }

  async createProduct(data: ProductCreatePayload): Promise<Product> {
    const res = await fetch(`${BASE_URL}/products`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Failed to create product");
    }
    return res.json();
  }

  async updateProduct(id: string, data: Partial<ProductCreatePayload>): Promise<Product> {
    const res = await fetch(`${BASE_URL}/products/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Failed to update product");
    return res.json();
  }

  async deleteProduct(id: string): Promise<boolean> {
    const res = await fetch(`${BASE_URL}/products/${id}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error("Failed to delete product");
    return true;
  }

  async uploadProductImage(productId: string, file: File, isPrimary: boolean = false): Promise<unknown> {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("is_primary", isPrimary.toString());

    const res = await fetch(`${BASE_URL}/products/${productId}/images`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Failed to upload image");
    }
    return res.json();
  }

  async analyzeVision(productId: string, imageId?: string): Promise<unknown> {
    const res = await fetch(`${BASE_URL}/products/${productId}/analyze-vision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image_id: imageId }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Vision analysis failed");
    }
    return res.json();
  }

  // --- Categories & Dynamic Attributes ---

  async getCategoryTree(): Promise<Category[]> {
    const res = await fetch(`${BASE_URL}/categories/tree`);
    if (!res.ok) throw new Error("Failed to load category tree");
    return res.json();
  }

  async getCategoryAttributes(categoryId: string): Promise<AttributeDefinition[]> {
    const res = await fetch(`${BASE_URL}/categories/${categoryId}/attributes`);
    if (!res.ok) throw new Error("Failed to load category attributes");
    return res.json();
  }

  // --- Market & Competitor Intelligence ---

  async getMarketSummary(category?: string, subCategory?: string): Promise<MarketSummary> {
    const query = new URLSearchParams();
    if (category) query.append("category", category);
    if (subCategory) query.append("sub_category", subCategory);

    const res = await fetch(`${BASE_URL}/market/summary?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch market summary");
    return res.json();
  }

  async getCompetitors(params?: { sub_category?: string; product_type?: string; search?: string }): Promise<Competitor[]> {
    const query = new URLSearchParams();
    if (params?.sub_category) query.append("sub_category", params.sub_category);
    if (params?.product_type) query.append("product_type", params.product_type);
    if (params?.search) query.append("search", params.search);

    const res = await fetch(`${BASE_URL}/market/competitors?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch competitors");
    return res.json();
  }

  async createCompetitor(data: Partial<Competitor>): Promise<Competitor> {
    const res = await fetch(`${BASE_URL}/market/competitors`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to save competitor");
    }
    return res.json();
  }

  async updateCompetitor(id: string, data: Partial<Competitor>): Promise<Competitor> {
    const res = await fetch(`${BASE_URL}/market/competitors/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Failed to update competitor");
    return res.json();
  }

  async deleteCompetitor(id: string): Promise<boolean> {
    const res = await fetch(`${BASE_URL}/market/competitors/${id}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error("Failed to delete competitor");
    return true;
  }

  async uploadCompetitorEvidence(id: string, file: File, evidenceType: string = "SCREENSHOT"): Promise<unknown> {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("evidence_type", evidenceType);

    const res = await fetch(`${BASE_URL}/market/competitors/${id}/evidence`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) throw new Error("Failed to upload evidence");
    return res.json();
  }

  async extractUrl(url: string): Promise<UrlExtractResult> {
    const res = await fetch(`${BASE_URL}/market/extract-url`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "URL extraction failed");
    }
    return res.json();
  }

  // --- Keywords ---

  async getKeywords(params?: { sub_category?: string; language?: string; search?: string }): Promise<Keyword[]> {
    const query = new URLSearchParams();
    if (params?.sub_category) query.append("sub_category", params.sub_category);
    if (params?.language && params.language !== "ALL") query.append("language", params.language);
    if (params?.search) query.append("search", params.search);

    const res = await fetch(`${BASE_URL}/market/keywords?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch keywords");
    return res.json();
  }

  async generateKeywords(payload: {
    category_code: string;
    product_type?: string;
    language?: string;
    include_ai_expansion?: boolean;
    save_to_database?: boolean;
  }): Promise<{ total_generated: number; saved_count: number; keywords: Keyword[] }> {
    const res = await fetch(`${BASE_URL}/market/keywords/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Failed to generate keywords");
    return res.json();
  }

  // --- Opportunity Radar ---

  async getOpportunities(params?: { sub_category?: string }): Promise<Opportunity[]> {
    const query = new URLSearchParams();
    if (params?.sub_category) query.append("sub_category", params.sub_category);

    const res = await fetch(`${BASE_URL}/market/opportunities?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch opportunities");
    return res.json();
  }

  async evaluateOpportunity(payload: {
    category_code: string;
    product_type: string;
    target_niche: string;
    hypothesis_attributes?: Record<string, unknown>;
    save_result?: boolean;
  }): Promise<Opportunity> {
    const res = await fetch(`${BASE_URL}/market/opportunities/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to evaluate opportunity");
    }
    return res.json();
  }

  // --- Phase 3: Catalogue Builder & SEO ---

  async listCatalogues(): Promise<CatalogueDraft[]> {
    const res = await fetch(`${BASE_URL}/catalogue`);
    if (!res.ok) throw new Error("Failed to list catalogues");
    return res.json();
  }

  async getCatalogue(draftId: string): Promise<CatalogueDraft> {
    const res = await fetch(`${BASE_URL}/catalogue/${draftId}`);
    if (!res.ok) throw new Error("Failed to fetch catalogue");
    return res.json();
  }

  async generateCatalogue(payload: GenerateCataloguePayload): Promise<CatalogueDraft> {
    const res = await fetch(`${BASE_URL}/catalogue/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to generate catalogue");
    }
    return res.json();
  }

  async updateCatalogue(draftId: string, payload: UpdateCataloguePayload): Promise<CatalogueDraft> {
    const res = await fetch(`${BASE_URL}/catalogue/${draftId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Failed to update catalogue");
    return res.json();
  }

  async deleteCatalogue(draftId: string): Promise<void> {
    const res = await fetch(`${BASE_URL}/catalogue/${draftId}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error("Failed to delete catalogue");
  }

  exportCatalogueUrl(draftId: string, format: "csv" | "json"): string {
    return `${BASE_URL}/catalogue/${draftId}/export?format=${format}`;
  }

  // --- Phase 3: Pricing & Unit Economics ---

  async calculatePricing(payload: PricingCalculationRequest): Promise<PricingCalculationResponse> {
    const res = await fetch(`${BASE_URL}/pricing/calculate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to calculate pricing");
    }
    return res.json();
  }

  async getPricingHistory(productId: string): Promise<any[]> {
    const res = await fetch(`${BASE_URL}/pricing/${productId}/history`);
    if (!res.ok) throw new Error("Failed to fetch pricing history");
    return res.json();
  }

  async getTaxRules(): Promise<TaxRule[]> {
    const res = await fetch(`${BASE_URL}/pricing/tax-rules`);
    if (!res.ok) throw new Error("Failed to fetch tax rules");
    return res.json();
  }

  // --- Phase 3: Multipack Inventory & BOM ---

  async getInventorySummary(): Promise<InventorySummary> {
    const res = await fetch(`${BASE_URL}/inventory/summary`);
    if (!res.ok) throw new Error("Failed to fetch inventory summary");
    return res.json();
  }

  async listInventoryVariants(): Promise<VariantInventoryItem[]> {
    const res = await fetch(`${BASE_URL}/inventory/variants`);
    if (!res.ok) throw new Error("Failed to list inventory variants");
    return res.json();
  }

  async configureBOM(payload: ConfigureBOMPayload): Promise<{ success: boolean; bundle_product_id: string; components_count: number }> {
    const res = await fetch(`${BASE_URL}/inventory/bom`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to configure BOM");
    }
    return res.json();
  }

  async deductSale(payload: DeductSalePayload): Promise<any> {
    const res = await fetch(`${BASE_URL}/inventory/deduct-sale`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to deduct sale");
    }
    return res.json();
  }

  async processReturn(payload: ProcessReturnPayload): Promise<any> {
    const res = await fetch(`${BASE_URL}/inventory/process-return`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to process return");
    }
    return res.json();
  }

  async inwardStock(payload: InwardStockPayload): Promise<StockMovement> {
    const res = await fetch(`${BASE_URL}/inventory/inward`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        variant_id: payload.variant_id,
        quantity: payload.quantity,
        unit_cost: payload.purchase_cost_per_unit,
        reference_id: payload.batch_reference,
        notes: payload.supplier_name ? `Supplier: ${payload.supplier_name}` : ""
      }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to inward stock");
    }
    return res.json();
  }

  async listStockMovements(params?: { variant_id?: string; movement_type?: string; limit?: number }): Promise<StockMovement[]> {
    const query = new URLSearchParams();
    if (params?.variant_id) query.append("variant_id", params.variant_id);
    if (params?.movement_type) query.append("movement_type", params.movement_type);
    if (params?.limit) query.append("limit", params.limit.toString());

    const res = await fetch(`${BASE_URL}/inventory/movements?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch stock movements");
    return res.json();
  }

  // --- Phase 3: AI Product Image Studio ---

  async getStudioImages(productId: string): Promise<StudioImage[]> {
    const res = await fetch(`${BASE_URL}/studio/images/${productId}`);
    if (!res.ok) throw new Error("Failed to fetch studio images");
    return res.json();
  }

  async enhanceImage(payload: EnhanceImagePayload): Promise<ImageVersion> {
    const res = await fetch(`${BASE_URL}/studio/enhance`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to enhance image");
    }
    return res.json();
  }

  async generateSizeChart(payload: SizeChartPayload): Promise<ImageVersion> {
    const res = await fetch(`${BASE_URL}/studio/size-chart`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to generate size chart");
    }
    return res.json();
  }

  async generateMultipackGrid(payload: MultipackGridPayload): Promise<ImageVersion> {
    const res = await fetch(`${BASE_URL}/studio/multipack-grid`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to generate multipack grid");
    }
    return res.json();
  }

  async deleteImageVersion(versionId: string): Promise<void> {
    const res = await fetch(`${BASE_URL}/studio/versions/${versionId}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error("Failed to delete image version");
  }

  // --- Sales Intelligence, Reconciliation & Returns (Phase 4) ---

  async uploadSalesFile(file: File): Promise<ImportPreviewResponse> {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${BASE_URL}/sales/upload`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Upload failed");
    }
    return res.json();
  }

  async previewSalesImport(
    previewToken: string,
    payload: { report_type?: string; column_mapping?: Record<string, string> }
  ): Promise<ImportPreviewResponse> {
    const res = await fetch(`${BASE_URL}/sales/preview?preview_token=${previewToken}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Preview failed");
    }
    return res.json();
  }

  async confirmSalesImport(payload: ImportConfirmRequest): Promise<SalesImportBatch> {
    const res = await fetch(`${BASE_URL}/sales/confirm`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Import confirmation failed");
    }
    return res.json();
  }

  async getImportBatches(limit: number = 20): Promise<SalesImportBatch[]> {
    const res = await fetch(`${BASE_URL}/sales/batches?limit=${limit}`);
    if (!res.ok) throw new Error("Failed to fetch import batches");
    return res.json();
  }

  async getSalesOverview(period: string = "30d"): Promise<SalesOverview> {
    const res = await fetch(`${BASE_URL}/sales/overview?period=${period}`);
    if (!res.ok) throw new Error("Failed to fetch sales overview");
    return res.json();
  }

  async getProductPerformance(period: string = "30d", category?: string): Promise<ProductPerformanceItem[]> {
    const query = new URLSearchParams({ period });
    if (category) query.append("category", category);
    const res = await fetch(`${BASE_URL}/sales/performance?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch product performance");
    return res.json();
  }

  async getReconciliationSummary(): Promise<ReconciliationSummary> {
    const res = await fetch(`${BASE_URL}/sales/reconciliation/summary`);
    if (!res.ok) throw new Error("Failed to fetch reconciliation summary");
    return res.json();
  }

  async getReconciliationItems(params?: {
    status?: string;
    dispute_status?: string;
    limit?: number;
    offset?: number;
  }): Promise<ReconciliationItem[]> {
    const query = new URLSearchParams();
    if (params?.status) query.append("status", params.status);
    if (params?.dispute_status) query.append("dispute_status", params.dispute_status);
    if (params?.limit) query.append("limit", params.limit.toString());
    if (params?.offset) query.append("offset", params.offset.toString());

    const res = await fetch(`${BASE_URL}/sales/reconciliation/items?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch reconciliation items");
    return res.json();
  }

  async updateDisputeStatus(
    itemId: string,
    disputeStatus: string,
    disputeNotes?: string
  ): Promise<{ status: string; id: string; dispute_status: string }> {
    const res = await fetch(`${BASE_URL}/sales/reconciliation/items/${itemId}/dispute`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dispute_status: disputeStatus, dispute_notes: disputeNotes }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to update dispute status");
    }
    return res.json();
  }

  async runReconciliationAudit(): Promise<{ audited_items_count: number; newly_flagged_underpaid: number; status: string }> {
    const res = await fetch(`${BASE_URL}/sales/reconciliation/audit`, {
      method: "POST",
    });
    if (!res.ok) throw new Error("Failed to run reconciliation audit");
    return res.json();
  }

  async getReturnAnalytics(params?: { product_id?: string; category?: string; days?: number }): Promise<ReturnAnalytics> {
    const query = new URLSearchParams();
    if (params?.product_id) query.append("product_id", params.product_id);
    if (params?.category) query.append("category", params.category);
    if (params?.days) query.append("days", params.days.toString());

    const res = await fetch(`${BASE_URL}/sales/returns?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch return analytics");
    return res.json();
  }

  async getInventoryVelocity(params?: {
    analysis_days?: number;
    lead_time_days?: number;
    safety_stock?: number;
  }): Promise<InventoryVelocityItem[]> {
    const query = new URLSearchParams();
    if (params?.analysis_days) query.append("analysis_days", params.analysis_days.toString());
    if (params?.lead_time_days) query.append("lead_time_days", params.lead_time_days.toString());
    if (params?.safety_stock) query.append("safety_stock", params.safety_stock.toString());

    const res = await fetch(`${BASE_URL}/sales/velocity?${query.toString()}`);
    if (!res.ok) throw new Error("Failed to fetch inventory velocity");
    return res.json();
  }

  async getBusinessReports(limit: number = 20): Promise<BusinessReport[]> {
    const res = await fetch(`${BASE_URL}/sales/reports?limit=${limit}`);
    if (!res.ok) throw new Error("Failed to fetch business reports");
    return res.json();
  }

  async generateBusinessReport(reportType: "WEEKLY" | "MONTHLY"): Promise<BusinessReport> {
    const res = await fetch(`${BASE_URL}/sales/reports/generate?report_type=${reportType}`, {
      method: "POST",
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to generate business report");
    }
    return res.json();
  }

  async exportReportCsv(reportId: string): Promise<string> {
    const res = await fetch(`${BASE_URL}/sales/reports/${reportId}/export-csv`);
    if (!res.ok) throw new Error("Failed to export report CSV");
    return res.text();
  }

  // --- AI Business Advisor (Phase 4) ---

  async askAdvisor(question: string, contextPeriod: string = "30d"): Promise<AdvisorAskResponse> {
    const res = await fetch(`${BASE_URL}/advisor/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, context_period: contextPeriod }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to query AI Business Advisor");
    }
    return res.json();
  }

  async getAdvisorRecommendations(): Promise<AdvisorRecommendationsResponse> {
    const res = await fetch(`${BASE_URL}/advisor/recommendations`);
    if (!res.ok) throw new Error("Failed to fetch advisor recommendations");
    return res.json();
  }

  // --- System Diagnostics & Maintenance (Phase 5) ---

  async getSystemDiagnostics(): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/diagnostics`);
    if (!res.ok) throw new Error("Failed to fetch system diagnostics");
    return res.json();
  }

  async runIntegrityCheck(): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/integrity-check`);
    if (!res.ok) throw new Error("Failed to run integrity check");
    return res.json();
  }

  async vacuumDatabase(): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/vacuum`, { method: "POST" });
    if (!res.ok) throw new Error("Failed to vacuum database");
    return res.json();
  }

  async clearTempFiles(): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/clear-temp`, { method: "POST" });
    if (!res.ok) throw new Error("Failed to clear temp files");
    return res.json();
  }

  async exportDiagnostics(): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/export-diagnostics`);
    if (!res.ok) throw new Error("Failed to export diagnostics");
    return res.json();
  }

  // --- Backup & Disaster Recovery (Phase 5) ---

  async getBackups(): Promise<any[]> {
    const res = await fetch(`${BASE_URL}/system/backups`);
    if (!res.ok) throw new Error("Failed to list backups");
    return res.json();
  }

  async createBackup(notes?: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/backups`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes: notes || "Manual operational backup" }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to create backup");
    }
    return res.json();
  }

  async verifyBackup(backupId: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/backups/${backupId}/verify`);
    if (!res.ok) throw new Error("Failed to verify backup");
    return res.json();
  }

  async getPinStatus(): Promise<{
    is_configured: boolean;
    is_locked: boolean;
    failed_attempts: number;
    lockout_remaining_seconds: number;
  }> {
    const res = await fetch(`${BASE_URL}/system/pin/status`);
    if (!res.ok) throw new Error("Failed to fetch PIN status");
    return res.json();
  }

  async setupOwnerPin(data: { pin: string; pin_confirm: string; current_pin?: string }): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/pin/setup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to setup Owner PIN");
    }
    return res.json();
  }

  async testAiConnection(): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/ai/test-connection`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to test AI connection");
    }
    return res.json();
  }

  async restoreBackup(backupId: string, ownerPin?: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/backups/${backupId}/restore`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ owner_pin: ownerPin }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to restore backup");
    }
    return res.json();
  }

  async deleteBackup(backupId: string, ownerPin?: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/system/backups/${backupId}`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ owner_pin: ownerPin }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to delete backup");
    }
    return res.json();
  }

  // --- Business Operations & Workflows (Phase 5) ---

  async getDailyChecklist(): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/checklist`);
    if (!res.ok) throw new Error("Failed to fetch daily operational checklist");
    return res.json();
  }

  async acknowledgeChecklistItem(itemId: string, notes?: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/checklist/ack`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ item_id: itemId, notes }),
    });
    if (!res.ok) throw new Error("Failed to acknowledge checklist item");
    return res.json();
  }

  async resetChecklist(): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/checklist/reset`, { method: "POST" });
    if (!res.ok) throw new Error("Failed to reset checklist");
    return res.json();
  }

  async getPurchaseOrders(status?: string): Promise<any[]> {
    const url = status ? `${BASE_URL}/operations/purchase-orders?status=${status}` : `${BASE_URL}/operations/purchase-orders`;
    const res = await fetch(url);
    if (!res.ok) throw new Error("Failed to list purchase orders");
    return res.json();
  }

  async createPurchaseOrder(data: any): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/purchase-orders`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to create purchase order");
    }
    return res.json();
  }

  async receivePurchaseOrder(poId: string, data: any): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/purchase-orders/${poId}/receive`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to receive purchase order");
    }
    return res.json();
  }

  async getPackagingConfig(): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/packaging-config`);
    if (!res.ok) throw new Error("Failed to fetch packaging configuration");
    return res.json();
  }

  async updatePackagingConfig(data: any): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/packaging-config`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Failed to update packaging configuration");
    return res.json();
  }

  async getDashboardSummary(): Promise<any> {
    const res = await fetch(`${BASE_URL}/operations/dashboard`);
    if (!res.ok) throw new Error("Failed to fetch dashboard summary");
    return res.json();
  }
}

export const api = new ApiService();
