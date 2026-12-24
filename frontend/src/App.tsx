import { useState } from "react";
import { Layout } from "./components/layout/Layout";
import type { NavItem } from "./components/layout/Sidebar";
import { DashboardPage } from "./pages/DashboardPage";
import { ProductsPage } from "./pages/ProductsPage";
import { ResearchPage } from "./pages/ResearchPage";
import { CataloguePage } from "./pages/CataloguePage";
import { PricingPage } from "./pages/PricingPage";
import { InventoryPage } from "./pages/InventoryPage";
import { StudioPage } from "./pages/StudioPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { AdvisorPage } from "./pages/AdvisorPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { MarketplacesPage } from "./pages/MarketplacesPage";
import { MarketingStudioPage } from "./pages/MarketingStudioPage";
import { AIConnectionsPage } from "./pages/AIConnectionsPage";

export function App() {
  const [activeTab, setActiveTab] = useState<NavItem>("dashboard");

  return (
    <Layout activeTab={activeTab} setActiveTab={setActiveTab}>
      {activeTab === "dashboard" && <DashboardPage onNavigate={setActiveTab} />}
      {activeTab === "products" && <ProductsPage />}
      {activeTab === "marketplaces" && <MarketplacesPage />}
      {activeTab === "marketing" && <MarketingStudioPage />}
      {activeTab === "byok" && <AIConnectionsPage />}
      {activeTab === "research" && <ResearchPage initialTab="overview" />}
      {activeTab === "keywords" && <ResearchPage initialTab="keywords" />}
      {activeTab === "opportunities" && <ResearchPage initialTab="radar" />}
      {activeTab === "catalogue" && <CataloguePage />}
      {activeTab === "pricing" && <PricingPage />}
      {activeTab === "studio" && <StudioPage />}
      {activeTab === "inventory" && <InventoryPage />}
      {activeTab === "analytics" && <AnalyticsPage />}
      {activeTab === "advisor" && <AdvisorPage />}
      {activeTab === "reports" && <ReportsPage />}
      {activeTab === "settings" && <SettingsPage />}
    </Layout>
  );
}

export default App;
