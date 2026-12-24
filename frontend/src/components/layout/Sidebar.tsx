import React from "react";
import {
  LayoutDashboard,
  Package,
  Search,
  KeyRound,
  TrendingUp,
  FileText,
  Calculator,
  Image as ImageIcon,
  Boxes,
  BarChart3,
  Bot,
  Settings as SettingsIcon,
  ChevronLeft,
  ChevronRight,
  Globe,
  Megaphone,
  Cpu,
} from "lucide-react";

export type NavItem =
  | "dashboard"
  | "products"
  | "marketplaces"
  | "marketing"
  | "byok"
  | "research"
  | "keywords"
  | "opportunities"
  | "catalogue"
  | "pricing"
  | "studio"
  | "inventory"
  | "analytics"
  | "advisor"
  | "reports"
  | "settings";

interface SidebarProps {
  activeTab: NavItem;
  setActiveTab: (tab: NavItem) => void;
  collapsed: boolean;
  setCollapsed: (collapsed: boolean) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  collapsed,
  setCollapsed,
}) => {
  const navItems = [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "products", label: "Universal Catalog", icon: Package },
    { id: "marketplaces", label: "Multi-Marketplace", icon: Globe },
    { id: "marketing", label: "Marketing Studio", icon: Megaphone },
    { id: "byok", label: "AI Connections (BYOK)", icon: Cpu },
    { id: "research", label: "Market Research", icon: Search },
    { id: "keywords", label: "Keyword Intel", icon: KeyRound },
    { id: "opportunities", label: "Product Opportunities", icon: TrendingUp },
    { id: "catalogue", label: "AI Catalogue Builder", icon: FileText },
    { id: "pricing", label: "Pricing Intelligence", icon: Calculator },
    { id: "studio", label: "Image Studio", icon: ImageIcon },
    { id: "inventory", label: "Inventory", icon: Boxes },
    { id: "analytics", label: "Sales Analytics", icon: BarChart3 },
    { id: "advisor", label: "AI Business Advisor", icon: Bot },
    { id: "reports", label: "Business Reports", icon: FileText },
    { id: "settings", label: "Settings", icon: SettingsIcon },
  ];

  return (
    <aside
      className={`relative flex flex-col border-r border-slate-200 bg-white transition-all duration-300 z-20 ${
        collapsed ? "w-16" : "w-64"
      }`}
    >
      {/* Brand Header */}
      <div className="flex h-16 items-center justify-between px-4 border-b border-slate-100">
        {!collapsed && (
          <div className="flex items-center space-x-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-950 text-white font-bold text-sm shadow-sm">
              SP
            </div>
            <div>
              <span className="font-bold text-sm text-slate-900 tracking-tight block">
                SellerPilot AI
              </span>
              <span className="text-[10px] text-blue-600 font-semibold tracking-wider uppercase block">
                Universal OS v2.0
              </span>
            </div>
          </div>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors mx-auto"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      {/* Navigation List */}
      <nav className="flex-1 space-y-1 p-2 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id as NavItem)}
              className={`w-full flex items-center px-3 py-2 text-xs font-medium rounded-lg transition-colors group relative ${
                isActive
                  ? "bg-blue-50 text-blue-700 font-semibold shadow-xs"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
              }`}
            >
              <Icon
                className={`h-4 w-4 shrink-0 transition-colors ${
                  isActive ? "text-blue-600" : "text-slate-400 group-hover:text-slate-600"
                } ${collapsed ? "mx-auto" : "mr-3"}`}
              />
              {!collapsed && <span>{item.label}</span>}
              {collapsed && (
                <div className="absolute left-full ml-2 px-2 py-1 bg-slate-900 text-white text-[11px] rounded shadow-md opacity-0 pointer-events-none group-hover:opacity-100 transition-opacity z-30 whitespace-nowrap">
                  {item.label}
                </div>
              )}
            </button>
          );
        })}
      </nav>

      {/* Footer Info */}
      <div className="p-3 border-t border-slate-100 text-[11px] text-slate-400">
        {!collapsed ? (
          <div className="flex flex-col space-y-0.5">
            <span className="font-medium text-slate-700">Single Owner Sandbox</span>
            <span>Localhost: 127.0.0.1</span>
          </div>
        ) : (
          <div className="w-2 h-2 rounded-full bg-emerald-500 mx-auto" title="Localhost Active" />
        )}
      </div>
    </aside>
  );
};
