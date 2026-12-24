import React, { useState, useEffect } from "react";
import { api } from "../services/api";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import {
  ShieldCheck,
  Cpu,
  HardDrive,
  Database,
  Archive,
  AlertTriangle,
  Download,
  Trash2,
  RefreshCw,
  Box,
  Sliders,
  Lock,
  Key
} from "lucide-react";

export const SettingsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<"diagnostics" | "backups" | "security" | "packaging" | "statutory">("diagnostics");
  const [diagnostics, setDiagnostics] = useState<any>(null);
  const [backups, setBackups] = useState<any[]>([]);
  const [packagingConfig, setPackagingConfig] = useState<any>(null);
  const [pinStatus, setPinStatus] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<{ text: string; type: "success" | "error" | "info" } | null>(null);

  // Backup modal / input state
  const [backupNotes, setBackupNotes] = useState("");
  const [restoreId, setRestoreId] = useState<string | null>(null);
  const [ownerPin, setOwnerPin] = useState("");

  // PIN Setup state
  const [newPin, setNewPin] = useState("");
  const [confirmPin, setConfirmPin] = useState("");
  const [currentPin, setCurrentPin] = useState("");
  const [pinLoading, setPinLoading] = useState(false);

  // AI Connection test state
  const [aiTestResult, setAiTestResult] = useState<any>(null);
  const [aiTesting, setAiTesting] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [diag, bks, pkg, pinSt] = await Promise.all([
        api.getSystemDiagnostics().catch(() => null),
        api.getBackups().catch(() => []),
        api.getPackagingConfig().catch(() => null),
        api.getPinStatus().catch(() => null),
      ]);
      setDiagnostics(diag);
      setBackups(bks);
      setPackagingConfig(pkg);
      setPinStatus(pinSt);
    } catch (err) {
      console.error("Failed to load settings data", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSetupPin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPin || !confirmPin) {
      setMessage({ text: "PIN and PIN confirmation are required.", type: "error" });
      return;
    }
    if (newPin !== confirmPin) {
      setMessage({ text: "New PIN and confirmation do not match.", type: "error" });
      return;
    }
    if (!/^\d{6,16}$/.test(newPin.trim())) {
      setMessage({ text: "PIN must consist of 6 to 16 numeric digits only.", type: "error" });
      return;
    }
    setPinLoading(true);
    try {
      const res = await api.setupOwnerPin({
        pin: newPin,
        pin_confirm: confirmPin,
        current_pin: currentPin || undefined,
      });
      setMessage({ text: res.message || "Owner PIN saved successfully.", type: "success" });
      setNewPin("");
      setConfirmPin("");
      setCurrentPin("");
      const updatedStatus = await api.getPinStatus();
      setPinStatus(updatedStatus);
    } catch (err: any) {
      setMessage({ text: `PIN Setup failed: ${err.message}`, type: "error" });
    } finally {
      setPinLoading(false);
    }
  };

  const handleTestAi = async () => {
    setAiTesting(true);
    setAiTestResult(null);
    try {
      const res = await api.testAiConnection();
      setAiTestResult(res);
      if (res.connected) {
        setMessage({ text: res.message, type: "success" });
      } else {
        setMessage({ text: res.message, type: "error" });
      }
    } catch (err: any) {
      setAiTestResult({ connected: false, message: err.message, status: "ERROR" });
      setMessage({ text: `AI test error: ${err.message}`, type: "error" });
    } finally {
      setAiTesting(false);
    }
  };

  const handleCreateBackup = async () => {
    try {
      setMessage({ text: "Creating verified backup archive...", type: "info" });
      const res = await api.createBackup(backupNotes || "Manual operational backup");
      setMessage({ text: `Backup created successfully: ${res.filename} (${res.size_kb} KB)`, type: "success" });
      setBackupNotes("");
      const updated = await api.getBackups();
      setBackups(updated);
    } catch (err: any) {
      setMessage({ text: `Backup creation failed: ${err.message}`, type: "error" });
    }
  };

  const handleVerifyBackup = async (id: string) => {
    try {
      const res = await api.verifyBackup(id);
      if (res.valid) {
        setMessage({ text: `Backup ${id} cryptographically verified! Zero checksum mismatches.`, type: "success" });
      } else {
        setMessage({ text: `Backup verification failed: ${res.error || res.discrepancies?.join(", ")}`, type: "error" });
      }
    } catch (err: any) {
      setMessage({ text: `Verification error: ${err.message}`, type: "error" });
    }
  };

  const handleRestoreBackup = async () => {
    if (!restoreId) return;
    try {
      setMessage({ text: "Initiating safe restoration with pre-restore safety snapshot...", type: "info" });
      const res = await api.restoreBackup(restoreId, ownerPin);
      setMessage({ text: `Restored successfully! Snapshot: ${res.pre_restore_snapshot}`, type: "success" });
      setRestoreId(null);
      setOwnerPin("");
      await loadAll();
    } catch (err: any) {
      setMessage({ text: `Restoration failed: ${err.message}`, type: "error" });
    }
  };

  const handleDeleteBackup = async (id: string) => {
    const pin = prompt("Enter Owner PIN to delete this backup archive:") || "";
    if (!pin) return;
    try {
      await api.deleteBackup(id, pin);
      setMessage({ text: `Backup ${id} deleted.`, type: "success" });
      const updated = await api.getBackups();
      setBackups(updated);
    } catch (err: any) {
      setMessage({ text: `Deletion failed: ${err.message}`, type: "error" });
    }
  };

  const handleRunIntegrityCheck = async () => {
    try {
      const res = await api.runIntegrityCheck();
      if (res.status === "ok") {
        setMessage({ text: "PRAGMA integrity_check: OK! Database is healthy with zero page corruption.", type: "success" });
      } else {
        setMessage({ text: `Integrity check error: ${JSON.stringify(res.messages)}`, type: "error" });
      }
    } catch (err: any) {
      setMessage({ text: `Check failed: ${err.message}`, type: "error" });
    }
  };

  const handleVacuum = async () => {
    try {
      const res = await api.vacuumDatabase();
      setMessage({ text: `Database optimized! Reclaimed ${res.bytes_reclaimed || 0} bytes.`, type: "success" });
      await loadAll();
    } catch (err: any) {
      setMessage({ text: `Vacuum failed: ${err.message}`, type: "error" });
    }
  };

  const handleClearTemp = async () => {
    try {
      const res = await api.clearTempFiles();
      setMessage({ text: `Cleaned ${res.deleted_files} temporary export files.`, type: "success" });
      await loadAll();
    } catch (err: any) {
      setMessage({ text: `Clear temp failed: ${err.message}`, type: "error" });
    }
  };

  const handleExportDiagnostics = async () => {
    try {
      const data = await api.exportDiagnostics();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `sellerpilot_diagnostics_${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setMessage({ text: `Export failed: ${err.message}`, type: "error" });
    }
  };

  const handleUpdatePackaging = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!packagingConfig) return;
    try {
      const res = await api.updatePackagingConfig({
        components: packagingConfig.components,
        default_rates: packagingConfig.default_rates
      });
      setPackagingConfig(res);
      setMessage({ text: "Packaging and logistics parameters updated successfully.", type: "success" });
    } catch (err: any) {
      setMessage({ text: `Update failed: ${err.message}`, type: "error" });
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            System Diagnostics, Backups & Statutory Settings
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Platform health monitoring, disaster recovery archives, operational parameters, and Indian statutory tax compliance.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button size="sm" variant="secondary" onClick={loadAll} disabled={loading} className="text-xs">
            <RefreshCw className={`h-3.5 w-3.5 mr-1.5 ${loading ? "animate-spin" : ""}`} />
            Refresh Diagnostics
          </Button>
        </div>
      </div>

      {/* Notification Banner */}
      {message && (
        <div
          className={`p-4 rounded-xl border flex items-center justify-between text-xs ${
            message.type === "success"
              ? "bg-emerald-50 border-emerald-200 text-emerald-800"
              : message.type === "error"
              ? "bg-rose-50 border-rose-200 text-rose-800"
              : "bg-blue-50 border-blue-200 text-blue-800"
          }`}
        >
          <span>{message.text}</span>
          <button onClick={() => setMessage(null)} className="font-bold underline ml-3">
            Dismiss
          </button>
        </div>
      )}

      {/* Top Warning Banner if PIN is unconfigured */}
      {pinStatus && !pinStatus.is_configured && (
        <div className="p-4 bg-amber-50 border border-amber-300 rounded-xl flex items-center justify-between text-xs text-amber-900">
          <div className="flex items-center gap-2">
            <Lock className="h-4 w-4 text-amber-700" />
            <span>
              <strong>First-Launch Security Notice:</strong> No Owner PIN is configured. Destructive actions (database restore, purge) are safely blocked until you set a private PIN.
            </span>
          </div>
          <Button
            size="sm"
            variant="secondary"
            className="text-xs border-amber-400 bg-amber-100 hover:bg-amber-200 text-amber-950 font-bold"
            onClick={() => setActiveTab("security")}
          >
            Set Owner PIN Now
          </Button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex border-b border-slate-200 space-x-6 text-sm font-semibold">
        <button
          onClick={() => setActiveTab("diagnostics")}
          className={`pb-3 border-b-2 flex items-center gap-2 ${
            activeTab === "diagnostics"
              ? "border-blue-600 text-blue-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <HardDrive className="h-4 w-4" />
          Diagnostics & Maintenance
        </button>
        <button
          onClick={() => setActiveTab("backups")}
          className={`pb-3 border-b-2 flex items-center gap-2 ${
            activeTab === "backups"
              ? "border-blue-600 text-blue-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <Archive className="h-4 w-4" />
          Disaster Recovery & Backups
        </button>
        <button
          onClick={() => setActiveTab("security")}
          className={`pb-3 border-b-2 flex items-center gap-2 ${
            activeTab === "security"
              ? "border-blue-600 text-blue-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <Lock className="h-4 w-4" />
          Owner PIN & Security
          {pinStatus && !pinStatus.is_configured && (
            <span className="h-2 w-2 rounded-full bg-amber-500 inline-block animate-pulse" />
          )}
        </button>
        <button
          onClick={() => setActiveTab("packaging")}
          className={`pb-3 border-b-2 flex items-center gap-2 ${
            activeTab === "packaging"
              ? "border-blue-600 text-blue-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <Box className="h-4 w-4" />
          Packaging & Logistics
        </button>
        <button
          onClick={() => setActiveTab("statutory")}
          className={`pb-3 border-b-2 flex items-center gap-2 ${
            activeTab === "statutory"
              ? "border-blue-600 text-blue-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <ShieldCheck className="h-4 w-4" />
          Tax Slabs & AI Engines
        </button>
      </div>

      {/* TAB 1: DIAGNOSTICS & MAINTENANCE */}
      {activeTab === "diagnostics" && (
        <div className="space-y-6">
          {/* Engine & Disk Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs text-slate-500 block">Database Engine</span>
              <span className="text-lg font-bold text-slate-900 mt-1 block">
                {diagnostics?.database?.journal_mode || "WAL"} Mode
              </span>
              <span className="text-[11px] text-emerald-600 block mt-0.5">
                Foreign Keys: {diagnostics?.database?.foreign_keys || "ON"}
              </span>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs text-slate-500 block">Database File Size</span>
              <span className="text-lg font-bold text-slate-900 mt-1 block">
                {diagnostics?.database?.file_size_mb ?? 0} MB
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                Page count: {diagnostics?.database?.page_count ?? 0}
              </span>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs text-slate-500 block">Free Disk Storage</span>
              <span className="text-lg font-bold text-slate-900 mt-1 block">
                {diagnostics?.disk?.free_gb ?? 0} GB
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {diagnostics?.disk?.percent_used ?? 0}% disk utilized
              </span>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <span className="text-xs text-slate-500 block">Backend Process Memory</span>
              <span className="text-lg font-bold text-slate-900 mt-1 block">
                {diagnostics?.server?.process_ram_mb ?? 0} MB
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                Python 3.13 RSS RAM
              </span>
            </div>
          </div>

          {/* Database Table Counts */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-3">
            <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
              <Database className="h-4 w-4 text-blue-600" />
              Live Database Row Inventory
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-3 text-xs">
              {Object.entries(diagnostics?.table_record_counts || {}).map(([tbl, count]: any) => (
                <div key={tbl} className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                  <span className="text-slate-500 text-[11px] block truncate">{tbl}</span>
                  <span className="text-base font-bold text-slate-900 mt-0.5 block">{count}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Maintenance Tools */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Sliders className="h-4 w-4 text-slate-700" />
                <h3 className="font-bold text-sm text-slate-900">Database & System Maintenance Tasks</h3>
              </div>
              <Badge variant="success">Engine Ready</Badge>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-xs">
              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <span className="font-bold text-slate-900 block">Integrity Verification</span>
                <p className="text-slate-500 text-[11px]">
                  Executes low-level PRAGMA integrity_check across all B-tree pages and indices.
                </p>
                <Button size="sm" variant="secondary" onClick={handleRunIntegrityCheck} className="w-full text-xs">
                  Run Integrity Check
                </Button>
              </div>

              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <span className="font-bold text-slate-900 block">Vacuum & Optimize</span>
                <p className="text-slate-500 text-[11px]">
                  Reclaims freed pages and executes WAL truncate checkpointing to minimize file size.
                </p>
                <Button size="sm" variant="secondary" onClick={handleVacuum} className="w-full text-xs">
                  Vacuum Database
                </Button>
              </div>

              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <span className="font-bold text-slate-900 block">Clear Temp Files</span>
                <p className="text-slate-500 text-[11px]">
                  Removes cached export spreadsheets and transient report buffers.
                </p>
                <Button size="sm" variant="secondary" onClick={handleClearTemp} className="w-full text-xs">
                  Clear Exports
                </Button>
              </div>

              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <span className="font-bold text-slate-900 block">Export Diagnostics</span>
                <p className="text-slate-500 text-[11px]">
                  Generates a sanitized JSON report of system health with credentials masked.
                </p>
                <Button size="sm" variant="secondary" onClick={handleExportDiagnostics} className="w-full text-xs">
                  <Download className="h-3 w-3 mr-1" />
                  Save Diagnostics
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: BACKUPS & DISASTER RECOVERY */}
      {activeTab === "backups" && (
        <div className="space-y-6">
          {/* Create Backup Box */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-4">
            <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
              <Archive className="h-4 w-4 text-indigo-600" />
              Create Cryptographically Verified Snapshot
            </h3>
            <p className="text-xs text-slate-500">
              Checkpoints the SQLite WAL journal, exports database tables and product media, and calculates individual SHA-256 hashes inside a secure ZIP archive.
            </p>

            <div className="flex flex-col sm:flex-row items-center gap-3">
              <input
                type="text"
                placeholder="Optional backup note (e.g. Before Meesho Catalogue Batch Upload)"
                value={backupNotes}
                onChange={(e) => setBackupNotes(e.target.value)}
                className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2"
              />
              <Button size="sm" variant="primary" onClick={handleCreateBackup} className="shrink-0 bg-blue-600 hover:bg-blue-500">
                Create Backup Archive
              </Button>
            </div>
          </div>

          {/* Backup Archives Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
            <div className="p-4 border-b border-slate-100 flex items-center justify-between">
              <span className="text-xs font-bold text-slate-900">Available Disaster Recovery Archives ({backups.length})</span>
              <span className="text-[11px] text-slate-400">Stored in ./data/backups</span>
            </div>

            {backups.length === 0 ? (
              <div className="py-12 text-center text-slate-400 text-xs">No backups created yet.</div>
            ) : (
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-100">
                  <tr>
                    <th className="p-3">Archive Filename</th>
                    <th className="p-3">Created</th>
                    <th className="p-3">Notes</th>
                    <th className="p-3">Files / Size</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {backups.map((b) => (
                    <tr key={b.backup_id} className="hover:bg-slate-50">
                      <td className="p-3 font-mono font-medium text-slate-800">{b.filename}</td>
                      <td className="p-3 text-slate-500">{new Date(b.created_at).toLocaleString()}</td>
                      <td className="p-3 text-slate-600 max-w-xs truncate">{b.notes}</td>
                      <td className="p-3 text-slate-600">{b.file_count} files • {b.size_kb} KB</td>
                      <td className="p-3 text-right space-x-2">
                        <Button
                          size="sm"
                          variant="secondary"
                          className="text-[11px] py-1 px-2"
                          onClick={() => handleVerifyBackup(b.backup_id)}
                        >
                          Verify
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          className="text-[11px] py-1 px-2 text-rose-600 border-rose-200 hover:bg-rose-50"
                          onClick={() => {
                            setRestoreId(b.backup_id);
                            setOwnerPin("");
                          }}
                        >
                          Restore
                        </Button>
                        <button
                          onClick={() => handleDeleteBackup(b.backup_id)}
                          className="text-slate-400 hover:text-rose-600 p-1 align-middle"
                          title="Delete archive"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* Restore Modal Dialog */}
          {restoreId && (
            <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
              <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl space-y-4">
                <div className="flex items-center gap-2 text-rose-600">
                  <AlertTriangle className="h-5 w-5" />
                  <h3 className="font-bold text-base text-slate-900">Confirm System Restoration</h3>
                </div>
                <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900 space-y-1">
                  <span className="font-bold block">Safety Rollback Guarantee</span>
                  <p>
                    SellerPilot will automatically create a pre-restore safety snapshot (pre_restore_timestamp.db) before modifying live data. If any verification fails, the database will automatically roll back.
                  </p>
                </div>
                {!pinStatus?.is_configured ? (
                  <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-800 space-y-2">
                    <strong>Action Required:</strong> Owner PIN is not configured. Destructive restore is blocked. Please configure your PIN in the Owner PIN & Security tab first.
                  </div>
                ) : (
                  <div>
                    <label className="text-xs font-semibold text-slate-700 block mb-1">
                      Enter Owner Authorization PIN:
                    </label>
                    <input
                      type="password"
                      value={ownerPin}
                      onChange={(e) => setOwnerPin(e.target.value)}
                      placeholder="Enter your personal PIN"
                      className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2"
                    />
                  </div>
                )}
                <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
                  <Button size="sm" variant="secondary" onClick={() => setRestoreId(null)}>
                    Cancel
                  </Button>
                  <Button size="sm" variant="primary" className="bg-rose-600 hover:bg-rose-500" onClick={handleRestoreBackup}>
                    Execute Restoration
                  </Button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB: OWNER PIN & SECURITY */}
      {activeTab === "security" && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Lock className="h-5 w-5 text-indigo-700" />
                <div>
                  <h3 className="font-bold text-sm text-slate-900">Owner Authorization & Access Control</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Secures destructive actions (disaster recovery restore, data purge). Zero hardcoded defaults.
                  </p>
                </div>
              </div>
              <Badge variant={pinStatus?.is_configured ? "success" : "warning"}>
                {pinStatus?.is_configured ? "PIN Configured & Protected" : "Action Required: PIN Not Configured"}
              </Badge>
            </div>

            {/* Status cards */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                <span className="text-slate-500 text-[11px] block">Cryptographic Protection</span>
                <span className="text-sm font-bold text-slate-900 block">{pinStatus?.algorithm ? pinStatus.algorithm.toUpperCase() : "PBKDF2-SHA256"}</span>
                <span className="text-[10px] text-slate-400 block">{(pinStatus?.iterations || 600000).toLocaleString()} rounds + 16-byte random salt</span>
              </div>

              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                <span className="text-slate-500 text-[11px] block">Failed Attempts Tracking</span>
                <span className="text-sm font-bold text-slate-900 block">
                  {pinStatus?.failed_attempts || 0} / 5 attempts
                </span>
                <span className="text-[10px] text-slate-400 block">Max 5 attempts before lockout</span>
              </div>

              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                <span className="text-slate-500 text-[11px] block">Lockout Status</span>
                <span className={`text-sm font-bold block ${pinStatus?.is_locked ? "text-rose-600" : "text-emerald-600"}`}>
                  {pinStatus?.is_locked
                    ? `Locked (${pinStatus?.lockout_remaining_seconds || 0}s remaining)`
                    : "Active & Unlocked"}
                </span>
                <span className="text-[10px] text-slate-400 block">15-minute progressive delay on violation</span>
              </div>
            </div>

            {/* PIN Setup / Change Form */}
            <div className="pt-4 border-t border-slate-100">
              <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider mb-3">
                {pinStatus?.is_configured ? "Change Owner Authorization PIN" : "Create Personal Owner PIN"}
              </h4>

              <form onSubmit={handleSetupPin} className="max-w-md space-y-3 text-xs">
                {pinStatus?.is_configured && (
                  <div>
                    <label className="text-slate-700 font-semibold block mb-1">Current PIN:</label>
                    <input
                      type="password"
                      inputMode="numeric"
                      value={currentPin}
                      onChange={(e) => setCurrentPin(e.target.value.replace(/\D/g, ""))}
                      placeholder="Enter current numeric PIN"
                      required
                      className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2 font-mono"
                    />
                  </div>
                )}

                <div>
                  <label className="text-slate-700 font-semibold block mb-1">
                    {pinStatus?.is_configured ? "New Personal PIN (6-16 numeric digits):" : "Personal PIN (6-16 numeric digits):"}
                  </label>
                  <input
                    type="password"
                    inputMode="numeric"
                    value={newPin}
                    onChange={(e) => setNewPin(e.target.value.replace(/\D/g, ""))}
                    placeholder="Enter 6-16 numeric digits"
                    required
                    minLength={6}
                    maxLength={16}
                    className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2 font-mono"
                  />
                  <span className="text-[10px] text-slate-400 mt-0.5 block">Numeric digits only (0-9). Predictable sequences (e.g. 123456, 111111) are rejected.</span>
                </div>

                <div>
                  <label className="text-slate-700 font-semibold block mb-1">Confirm Personal PIN:</label>
                  <input
                    type="password"
                    inputMode="numeric"
                    value={confirmPin}
                    onChange={(e) => setConfirmPin(e.target.value.replace(/\D/g, ""))}
                    placeholder="Confirm 6-16 numeric digits"
                    required
                    minLength={6}
                    maxLength={16}
                    className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2 font-mono"
                  />
                </div>

                <div className="pt-2">
                  <Button size="sm" variant="primary" type="submit" disabled={pinLoading}>
                    <Key className="h-3.5 w-3.5 mr-1.5" />
                    {pinLoading
                      ? "Saving..."
                      : pinStatus?.is_configured
                      ? "Update Owner PIN"
                      : "Set Personal Owner PIN"}
                  </Button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: PACKAGING & LOGISTICS CONFIG */}
      {activeTab === "packaging" && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-6">
          <div className="border-b border-slate-100 pb-3">
            <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
              <Box className="h-4 w-4 text-emerald-600" />
              Configurable Packaging Components & Freight Slabs
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Accurate packaging unit costs and reverse logistics fees used in pricing simulations and expected profit margins.
            </p>
          </div>

          <form onSubmit={handleUpdatePackaging} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 text-xs">
              {packagingConfig?.components &&
                Object.entries(packagingConfig.components).map(([k, v]: any) => (
                  <div key={k} className="p-3 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                    <label className="font-semibold text-slate-700 capitalize block">
                      {k.replace(/_/g, " ")} (₹)
                    </label>
                    <input
                      type="number"
                      step="0.5"
                      value={v}
                      onChange={(e) =>
                        setPackagingConfig({
                          ...packagingConfig,
                          components: { ...packagingConfig.components, [k]: parseFloat(e.target.value) || 0 }
                        })
                      }
                      className="w-full text-xs border border-slate-300 rounded px-2 py-1 bg-white font-mono"
                    />
                  </div>
                ))}
            </div>

            <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center justify-between text-xs">
              <span className="font-bold text-emerald-900">
                Total Landed Packaging Cost: ₹
                {packagingConfig?.components
                  ? (Object.values(packagingConfig.components) as number[]).reduce((a: number, b: number) => a + Number(b), 0).toFixed(2)
                  : "15.00"}
              </span>
              <Button size="sm" variant="primary" type="submit" className="text-xs bg-emerald-600 hover:bg-emerald-500">
                Save Packaging Defaults
              </Button>
            </div>
          </form>
        </div>
      )}

      {/* TAB 4: STATUTORY TAX SLABS & AI CONFIG */}
      {activeTab === "statutory" && (
        <div className="space-y-6">
          {/* Statutory Taxes */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-indigo-700" />
                <h3 className="font-bold text-sm text-slate-900">Statutory Tax & Regulatory Slabs (Indian E-Commerce)</h3>
              </div>
              <Badge variant="success">Verified Compliant</Badge>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                <div className="flex justify-between">
                  <span className="font-bold text-slate-900">GST TCS (Section 52 CGST Act)</span>
                  <Badge variant="info">0.50% Rate</Badge>
                </div>
                <p className="text-slate-600 text-[11px]">
                  CBIC Notification No. 15/2024-Central Tax. Credited to the supplier's GST Electronic Cash Ledger (via Form GSTR-8) under Section 52(7) CGST Act. Balance sheet asset, not an operating expense, and NOT GSTR-2B Input Tax Credit.
                </p>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                <div className="flex justify-between">
                  <span className="font-bold text-slate-900">Income Tax TDS (Post-April 2026)</span>
                  <Badge variant="info">0.10% Rate</Badge>
                </div>
                <p className="text-slate-600 text-[11px]">
                  Income-tax Act, 2025, Section 393(1), Table 8(v). (Historical reference: Section 194-O of 1961 Act). Recoverable via Form 26AS/AIS.
                </p>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                <div className="flex justify-between">
                  <span className="font-bold text-slate-900">GST on Garments & Apparel (≤ ₹2,500)</span>
                  <Badge variant="neutral">5.0% GST</Badge>
                </div>
                <p className="text-slate-600 text-[11px]">
                  HSN Code 6108 (Women's briefs and innerwear). Blended selling prices include applicable GST.
                </p>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                <div className="flex justify-between">
                  <span className="font-bold text-slate-900">GST on Courier Logistics Services</span>
                  <Badge variant="neutral">18.0% GST</Badge>
                </div>
                <p className="text-slate-600 text-[11px]">
                  HSN Code 9968. Forward and reverse shipping fees incur 18% GST (fully claimable as ITC).
                </p>
              </div>
            </div>
          </div>

          {/* AI Orchestrators */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Cpu className="h-5 w-5 text-blue-600" />
                <h3 className="font-bold text-sm text-slate-900">AI Intelligence Providers</h3>
              </div>
              <Badge variant="info">Free-First Strategy</Badge>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900 text-sm">Google Gemini Flash</span>
                  <Badge variant="success">gemini-2.5-flash</Badge>
                </div>
                <p className="text-slate-500 text-[11px]">
                  High-speed multimodal reasoning (replacing retired 1.5-flash). Connection is verified only through live authenticated API test.
                </p>
                <div className="pt-2 flex items-center justify-between text-[11px] text-slate-600 border-t border-slate-200">
                  <span>API Probe:</span>
                  <Button
                    size="sm"
                    variant="secondary"
                    className="text-[10px] h-6 px-2"
                    onClick={handleTestAi}
                    disabled={aiTesting}
                  >
                    {aiTesting ? "Verifying..." : "Test Connection"}
                  </Button>
                </div>
                {aiTestResult && (
                  <div
                    className={`p-2 rounded text-[11px] font-mono border ${
                      aiTestResult.connected
                        ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                        : aiTestResult.status === "NOT_CONFIGURED"
                        ? "bg-amber-50 text-amber-800 border-amber-200"
                        : "bg-rose-50 text-rose-800 border-rose-200"
                    }`}
                  >
                    <div className="font-semibold flex items-center justify-between mb-0.5">
                      <span>Status: {aiTestResult.status}</span>
                      <span>{aiTestResult.connected ? "ONLINE" : "OFFLINE FALLBACK"}</span>
                    </div>
                    <div>{aiTestResult.message}</div>
                  </div>
                )}
              </div>

              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900 text-sm">Ollama (Local Offline Fallback)</span>
                  <Badge variant="neutral">Optional Local</Badge>
                </div>
                <p className="text-slate-500 text-[11px]">
                  Completely private offline execution on localhost without internet access or recurring cloud API costs.
                </p>
                <div className="pt-2 flex items-center justify-between text-[11px] text-slate-600 border-t border-slate-200">
                  <span>Endpoint: http://localhost:11434</span>
                  <span className="text-slate-500">Model: qwen2.5:7b / llama3</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
