import React, { useEffect, useState } from "react";
import { api } from "../../services/api";
import type { HealthResponse } from "../../types/health";
import { Badge } from "../ui/Badge";
import { Activity, Database, Cpu, Sparkles } from "lucide-react";

interface HeaderProps {
  currentTitle: string;
}

export const Header: React.FC<HeaderProps> = ({ currentTitle }) => {
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    const fetchHealth = async () => {
      try {
        const data = await api.getHealth();
        setHealth(data);
      } catch (err) {
        console.error("Health check poll failed", err);
      }
    };
    fetchHealth();
    const interval = setInterval(fetchHealth, 15000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="h-16 border-b border-slate-200 bg-white/80 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-10">
      {/* Title */}
      <div>
        <h1 className="text-lg font-bold text-slate-900 capitalize tracking-tight">
          {currentTitle}
        </h1>
        <p className="text-xs text-slate-500">Meesho India • Women's Innerwear Intelligence</p>
      </div>

      {/* System Status Indicators */}
      <div className="flex items-center space-x-3 text-xs">
        {/* Database Status */}
        <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-md bg-slate-50 border border-slate-200 text-slate-600">
          <Database className="h-3.5 w-3.5 text-slate-400" />
          <span>SQLite {health?.database.wal_active ? "WAL" : "DB"}</span>
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
        </div>

        {/* RAM Status */}
        {health && (
          <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-md bg-slate-50 border border-slate-200 text-slate-600">
            <Cpu className="h-3.5 w-3.5 text-slate-400" />
            <span>{health.system_resources.process_ram_mb} MB</span>
          </div>
        )}

        {/* AI Model Indicator */}
        <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-md bg-blue-50 border border-blue-100 text-blue-700">
          <Sparkles className="h-3.5 w-3.5 text-blue-500" />
          <span className="font-medium">
            {health?.ai_status.gemini_model || "Gemini Flash"}
          </span>
        </div>

        {/* Health Status Badge */}
        <Badge variant={health?.status === "healthy" ? "success" : "warning"}>
          <Activity className="h-3 w-3 mr-1 inline" />
          {health?.status === "healthy" ? "Backend Online" : "Connecting..."}
        </Badge>
      </div>
    </header>
  );
};
