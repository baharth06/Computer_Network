import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, RefreshCw } from "lucide-react";
import { SourceBadge, StatusBadge } from "../components/Badge";
import { EmptyState, LoadingSpinner, Modal } from "../components/UiPrimitives";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import type { AlertItem } from "../types";

export function AlertsPage() {
  const { notify } = useToast();
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [severity, setSeverity] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [resolving, setResolving] = useState<AlertItem | null>(null);
  const [note, setNote] = useState("Investigated and resolved by network administrator.");
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setAlerts(
        await api.getAlerts({
          severity: severity || undefined,
          status: statusFilter || undefined,
          data_source: sourceFilter || undefined,
        })
      );
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to load alerts.");
    } finally {
      setLoading(false);
    }
  }, [severity, statusFilter, sourceFilter, notify]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleResolve = async (e: FormEvent) => {
    e.preventDefault();
    if (!resolving) return;
    setSubmitting(true);
    try {
      await api.resolveAlert(resolving.id, note.trim() || "Resolved by administrator.");
      notify("success", `Alert #${resolving.id} marked as resolved.`);
      setResolving(null);
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to resolve alert.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Operational Alert Management</h2>
          <p className="text-sm text-slate-500">
            Track rule-generated warnings by severity, filter alert history, and record administrator resolutions.
          </p>
        </div>
        <button type="button" onClick={load} className="noc-btn-secondary">
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="noc-card grid gap-3 p-4 sm:grid-cols-3">
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="noc-input">
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="noc-input">
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="resolved">Resolved</option>
        </select>
        <select value={sourceFilter} onChange={(e) => setSourceFilter(e.target.value)} className="noc-input">
          <option value="">All Data Sources</option>
          <option value="live">Live Checks</option>
          <option value="demo">Demo Data</option>
        </select>
      </div>

      <div className="noc-card overflow-hidden">
        {loading ? (
          <LoadingSpinner label="Loading operational alerts..." />
        ) : alerts.length === 0 ? (
          <div className="p-6">
            <EmptyState title="No alerts found" description="No operational alerts match the current filters." />
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {alerts.map((a) => (
              <div key={a.id} className="flex flex-wrap items-start justify-between gap-4 p-5 hover:bg-slate-50/70">
                <div className="min-w-0 flex-1 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge status={a.severity} />
                    <StatusBadge status={a.status} />
                    <SourceBadge source={a.data_source} />
                    <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
                      {a.rule_name}
                    </code>
                  </div>
                  <h3 className="text-sm font-bold text-slate-900">{a.title}</h3>
                  <p className="text-xs text-slate-600">{a.description}</p>
                  <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-400">
                    <span>Created: {new Date(a.created_at).toLocaleString()}</span>
                    {a.device_name && <span>Device: {a.device_name}</span>}
                    {a.metric_value !== null && a.threshold_value !== null && (
                      <span>
                        Metric: {a.metric_value} / Threshold: {a.threshold_value}
                      </span>
                    )}
                  </div>
                  {a.status === "resolved" && (
                    <div className="mt-2 rounded-lg border border-emerald-100 bg-emerald-50/70 px-3 py-2 text-xs text-emerald-800">
                      <strong>Resolved by {a.resolved_by ?? "admin"}:</strong> {a.resolution_note}
                    </div>
                  )}
                </div>

                {a.status === "open" && (
                  <button
                    type="button"
                    onClick={() => {
                      setResolving(a);
                      setNote("Investigated and resolved by network administrator.");
                    }}
                    className="noc-btn-secondary shrink-0 border-emerald-300 text-emerald-700 hover:bg-emerald-50"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    Resolve
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <Modal open={Boolean(resolving)} title={`Resolve Alert — #${resolving?.id ?? ""}`} onClose={() => setResolving(null)}>
        <form onSubmit={handleResolve} className="space-y-4">
          <p className="text-xs text-slate-600">{resolving?.title}</p>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Resolution Note</label>
            <textarea
              required
              rows={3}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              className="noc-input"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setResolving(null)} className="noc-btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="noc-btn-primary">
              {submitting ? "Resolving..." : "Confirm Resolution"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
