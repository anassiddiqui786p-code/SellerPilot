import React, { useState } from "react";
import { Sidebar, type NavItem } from "./Sidebar";
import { Header } from "./Header";

interface LayoutProps {
  activeTab: NavItem;
  setActiveTab: (tab: NavItem) => void;
  children: React.ReactNode;
}

export const Layout: React.FC<LayoutProps> = ({ activeTab, setActiveTab, children }) => {
  const [collapsed, setCollapsed] = useState(false);

  const titles: Record<NavItem, string> = {
    dashboard: "Business Dashboard",
    products: "Universal Product Catalog",
    marketplaces: "Multi-Marketplace Management",
    marketing: "Marketing & Growth Studio",
    byok: "AI Connections (BYOK)",
    research: "Market Research",
    keywords: "Keyword Intelligence",
    opportunities: "Product Opportunities",
    catalogue: "AI Catalogue Builder",
    pricing: "Pricing Calculator",
    studio: "Image Studio",
    inventory: "Inventory Manager",
    analytics: "Sales & Settlement Analytics",
    advisor: "AI Business Advisor",
    reports: "Executive Business Reports",
    settings: "System Settings",
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50">
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        collapsed={collapsed}
        setCollapsed={setCollapsed}
      />
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <Header currentTitle={titles[activeTab]} />
        <main className="flex-1 overflow-y-auto p-6">{children}</main>
      </div>
    </div>
  );
};
