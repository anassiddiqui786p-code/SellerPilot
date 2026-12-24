import React, { useState, useEffect } from "react";
import {
  Cpu,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ShieldCheck,
  RefreshCw,
  Zap,
  ArrowRightLeft
} from "lucide-react";

interface ProviderModel {
  id: string;
  name: string;
  vision: boolean;
  speed: string;
}

interface ProviderInfo {
  provider: string;
  has_key: boolean;
  masked_api_key: string;
  active_model: string;
  available_models: ProviderModel[];
  connection_status: string;
  is_preferred: boolean;
  is_fallback: boolean;
  api_base_url?: string;
  last_tested_at?: string;
  last_error?: string;
}

export const AIConnectionsPage: React.FC = () => {
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [, setLoading] = useState(true);
  const [editingProvider, setEditingProvider] = useState<string | null>(null);
  const [keyInput, setKeyInput] = useState("");
  const [modelInput, setModelInput] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [testingProvider, setTestingProvider] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<any | null>(null);

  const fetchProviders = async () => {
    try {
      setLoading(true);
      const res = await fetch("/api/byok/providers");
      if (res.ok) {
        const data = await res.json();
        setProviders(data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProviders();
  }, []);

  const handleSave = async (pName: string) => {
    try {
      const payload: any = { provider_name: pName };
      if (keyInput) payload.api_key = keyInput;
      if (modelInput) payload.active_model = modelInput;
      if (urlInput) payload.api_base_url = urlInput;

      const res = await fetch("/api/byok/credentials", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      if (res.ok) {
        setEditingProvider(null);
        setKeyInput("");
        fetchProviders();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleTest = async (p: ProviderInfo) => {
    try {
      setTestingProvider(p.provider);
      setTestResult(null);
      const res = await fetch("/api/byok/test-connection", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider_name: p.provider,
          model_id: p.active_model,
          base_url: p.api_base_url
        })
      });
      const data = await res.json();
      setTestResult(data);
      fetchProviders();
    } catch (e) {
      console.error(e);
    } finally {
      setTestingProvider(null);
    }
  };

  const handleSetPriority = async (preferred?: string, fallback?: string) => {
    try {
      await fetch("/api/byok/set-priority", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          preferred_provider: preferred,
          fallback_provider: fallback
        })
      });
      fetchProviders();
    } catch (e) {
      console.error(e);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "CONNECTED_AND_VERIFIED":
      case "CONNECTED":
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-100 text-emerald-800">
            <CheckCircle2 className="w-3.5 h-3.5 mr-1" /> Connected & Verified
          </span>
        );
      case "QUOTA_EXCEEDED":
      case "RATE_LIMITED":
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-amber-100 text-amber-800">
            <AlertTriangle className="w-3.5 h-3.5 mr-1" /> Quota / Rate Limited
          </span>
        );
      case "INVALID_API_KEY":
      case "ENDPOINT_UNREACHABLE":
      case "MODEL_NOT_FOUND":
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-rose-100 text-rose-800">
            <XCircle className="w-3.5 h-3.5 mr-1" /> {status.replace(/_/g, " ")}
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-600">
            Not Configured
          </span>
        );
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex items-center space-x-2">
            <div className="p-2 bg-indigo-50 text-indigo-700 rounded-lg">
              <Cpu className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">AI Connections (BYOK)</h1>
              <p className="text-sm text-slate-500">
                Bring Your Own Key: Encrypted at rest locally with machine-derived keys. Never logged, never transmitted.
              </p>
            </div>
          </div>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={fetchProviders}
            className="inline-flex items-center px-3 py-1.5 text-xs font-medium text-slate-700 bg-white border border-slate-300 rounded-md hover:bg-slate-50 shadow-xs"
          >
            <RefreshCw className="h-3.5 w-3.5 mr-1.5" /> Refresh Probes
          </button>
        </div>
      </div>

      {/* Security Banner */}
      <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 flex items-start space-x-3 text-xs text-blue-900">
        <ShieldCheck className="h-5 w-5 text-blue-600 shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="font-semibold text-blue-950">Zero-Trust Local Key Encryption</p>
          <p>
            All API keys are encrypted immediately with 256-bit Fernet encryption in your local SQLite WAL database.
            SellerPilot operates strictly on <code className="bg-blue-100 px-1 py-0.5 rounded font-mono">127.0.0.1</code> and never shares keys with third parties or telemetry servers.
          </p>
        </div>
      </div>

      {/* Test Result Toast/Banner */}
      {testResult && (
        <div className={`p-4 rounded-xl border text-xs flex items-center justify-between ${
          testResult.connection_status === "CONNECTED_AND_VERIFIED" || testResult.connection_status === "CONNECTED"
            ? "bg-emerald-50 border-emerald-200 text-emerald-900"
            : "bg-amber-50 border-amber-200 text-amber-900"
        }`}>
          <div>
            <span className="font-bold mr-2">{testResult.provider}:</span>
            <span>{testResult.message}</span>
            {testResult.latency_ms > 0 && (
              <span className="ml-2 font-mono text-[11px] bg-white/70 px-1.5 py-0.5 rounded">
                ⚡ {testResult.latency_ms}ms
              </span>
            )}
          </div>
          <button
            onClick={() => setTestResult(null)}
            className="text-slate-400 hover:text-slate-700 font-bold ml-4"
          >
            ✕
          </button>
        </div>
      )}

      {/* Provider Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {providers.map((p) => {
          const isEditing = editingProvider === p.provider;
          const isTesting = testingProvider === p.provider;

          return (
            <div
              key={p.provider}
              className={`bg-white rounded-xl border p-5 shadow-xs flex flex-col justify-between transition-all ${
                p.is_preferred
                  ? "border-indigo-400 ring-1 ring-indigo-400"
                  : p.is_fallback
                  ? "border-amber-300"
                  : "border-slate-200"
              }`}
            >
              <div>
                {/* Header row */}
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center space-x-2">
                    <span className="font-bold text-slate-900 text-base">{p.provider}</span>
                    {p.is_preferred && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-indigo-100 text-indigo-700">
                        PREFERRED
                      </span>
                    )}
                    {p.is_fallback && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-700">
                        FALLBACK
                      </span>
                    )}
                  </div>
                  {getStatusBadge(p.connection_status)}
                </div>

                {/* Details */}
                <div className="space-y-2 text-xs text-slate-600 mb-4">
                  <div className="flex justify-between items-center py-1 border-b border-slate-100">
                    <span className="text-slate-400">Stored Key:</span>
                    <span className="font-mono bg-slate-50 px-1.5 py-0.5 rounded text-slate-700">
                      {p.masked_api_key}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-1 border-b border-slate-100">
                    <span className="text-slate-400">Active Model:</span>
                    <span className="font-medium text-slate-800">{p.active_model}</span>
                  </div>
                  {p.api_base_url && (
                    <div className="flex justify-between items-center py-1 border-b border-slate-100">
                      <span className="text-slate-400">Endpoint:</span>
                      <span className="font-mono text-[11px] text-slate-600 truncate max-w-[160px]">{p.api_base_url}</span>
                    </div>
                  )}
                  {p.last_tested_at && (
                    <div className="flex justify-between items-center py-1 text-[11px]">
                      <span className="text-slate-400">Last Probe:</span>
                      <span>{new Date(p.last_tested_at).toLocaleTimeString()}</span>
                    </div>
                  )}
                </div>

                {/* Edit Drawer / Inline Form */}
                {isEditing ? (
                  <div className="space-y-3 bg-slate-50 p-3 rounded-lg border border-slate-200 mb-4">
                    {p.provider !== "MOCK" && p.provider !== "OLLAMA" && (
                      <div>
                        <label className="block text-[11px] font-medium text-slate-700 mb-1">
                          API Key (Plaintext will be encrypted immediately)
                        </label>
                        <input
                          type="password"
                          value={keyInput}
                          onChange={(e) => setKeyInput(e.target.value)}
                          placeholder="Paste new API key..."
                          className="w-full text-xs px-2.5 py-1.5 border border-slate-300 rounded focus:ring-1 focus:ring-indigo-500 bg-white"
                        />
                      </div>
                    )}
                    <div>
                      <label className="block text-[11px] font-medium text-slate-700 mb-1">
                        Select Model
                      </label>
                      <select
                        value={modelInput || p.active_model}
                        onChange={(e) => setModelInput(e.target.value)}
                        className="w-full text-xs px-2 py-1.5 border border-slate-300 rounded bg-white"
                      >
                        {p.available_models.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.name} ({m.speed})
                          </option>
                        ))}
                      </select>
                    </div>
                    {p.provider === "OLLAMA" && (
                      <div>
                        <label className="block text-[11px] font-medium text-slate-700 mb-1">
                          Ollama Host URL
                        </label>
                        <input
                          type="text"
                          value={urlInput}
                          onChange={(e) => setUrlInput(e.target.value)}
                          placeholder="http://localhost:11434"
                          className="w-full text-xs px-2.5 py-1.5 border border-slate-300 rounded bg-white"
                        />
                      </div>
                    )}
                    <div className="flex justify-end space-x-2 pt-1">
                      <button
                        onClick={() => setEditingProvider(null)}
                        className="px-2.5 py-1 text-xs text-slate-600 hover:text-slate-800"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => handleSave(p.provider)}
                        className="px-3 py-1 bg-indigo-600 text-white rounded text-xs font-medium hover:bg-indigo-700"
                      >
                        Save & Encrypt
                      </button>
                    </div>
                  </div>
                ) : null}
              </div>

              {/* Action Buttons */}
              <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                <button
                  onClick={() => handleTest(p)}
                  disabled={isTesting}
                  className="flex-1 inline-flex items-center justify-center px-3 py-1.5 text-xs font-medium text-slate-700 bg-slate-50 border border-slate-200 rounded-lg hover:bg-slate-100 disabled:opacity-50"
                >
                  {isTesting ? (
                    <RefreshCw className="h-3.5 w-3.5 mr-1.5 animate-spin" />
                  ) : (
                    <Zap className="h-3.5 w-3.5 mr-1.5 text-amber-500" />
                  )}
                  {isTesting ? "Probing..." : "Test Probe"}
                </button>

                {!isEditing && (
                  <button
                    onClick={() => {
                      setEditingProvider(p.provider);
                      setKeyInput("");
                      setModelInput(p.active_model);
                      setUrlInput(p.api_base_url || "");
                    }}
                    className="px-3 py-1.5 text-xs font-medium text-indigo-600 bg-indigo-50 hover:bg-indigo-100 rounded-lg"
                  >
                    Configure
                  </button>
                )}

                <div className="flex items-center">
                  {!p.is_preferred && (
                    <button
                      onClick={() => handleSetPriority(p.provider, undefined)}
                      className="p-1.5 text-slate-400 hover:text-indigo-600 rounded"
                      title="Set as Preferred Primary Provider"
                    >
                      <ArrowRightLeft className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
export default AIConnectionsPage;
