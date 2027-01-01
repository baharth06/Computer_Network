import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Activity, FlaskConical, Play, ShieldAlert, Terminal } from "lucide-react";
import { SourceBadge, StatusBadge } from "../components/Badge";
import { DataSourceBanner, EmptyState, LoadingSpinner } from "../components/UiPrimitives";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import type { AdHocMonitorResult, Device, MonitoringRecord } from "../types";

export function MonitoringPage() {
  const { notify } = useToast();
  const [devices, setDevices] = useState<Device[]>([]);
  const [history, setHistory] = useState<MonitoringRecord[]>([]);
  const [sourceFilter, setSourceFilter] = useState<"" | "live" | "demo">("");
  const [loading, setLoading] = useState(true);
  const [runningLive, setRunningLive] = useState(false);
  const [runningDemo, setRunningDemo] = useState(false);
  const [checkingId, setCheckingId] = useState<number | null>(null);

  // Ad-hoc authorized target probe
  const [targetIp, setTargetIp] = useState("127.0.0.1");
  const [probeType, setProbeType] = useState<"icmp" | "tcp">("icmp");
  const [probePort, setProbePort] = useState("80");
  const [probeLoading, setProbeLoading] = useState(false);
  const [probeResult, setProbeResult] = useState<AdHocMonitorResult | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [devRes, histRes] = await Promise.all([
        api.getDevices(),
        api.getMonitoringHistory({ data_source: sourceFilter || undefined, limit: 60 }),
      ]);
      setDevices(devRes);
      setHistory(histRes);
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to load monitoring data.");
    } finally {
      setLoading(false);
    }
  }, [sourceFilter, notify]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRunLive = async (type: "icmp" | "tcp") => {
    setRunningLive(true);
    try {
      const res = await api.runLiveBatch(type);
      notify(
        "success",
        `Live ${type.toUpperCase()} batch complete: ${res.online_count} online, ${res.degraded_count} degraded, ${res.offline_count} offline, ${res.blocked_count} blocked (${res.alerts_created} new alerts).`
      );
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Live monitoring batch failed.");
    } finally {
      setRunningLive(false);
    }
  };

  const handleRunDemo = async () => {
    setRunningDemo(true);
    try {
      const res = await api.runDemoBatch();
      notify(
        "info",
        `Demo simulation generated ${res.checked_count} labeled sample records (${res.alerts_created} new alerts).`
      );
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Demo cycle failed.");
    } finally {
      setRunningDemo(false);
    }
  };

  const handleSingleCheck = async (d: Device, type: "icmp" | "tcp") => {
    setCheckingId(d.id);
    try {
      const rec = await api.checkDevice(d.id, type, type === "tcp" ? d.tcp_port ?? 80 : undefined);
      notify("success", `${d.name} (${type.toUpperCase()}): ${rec.status_label}`);
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Device check failed.");
    } finally {
      setCheckingId(null);
    }
  };

  const handleAdHocProbe = async (e: FormEvent) => {
    e.preventDefault();
    setProbeLoading(true);
    setProbeResult(null);
    try {
      const res = await api.checkAuthorizedTarget({
        target_ip: targetIp.trim(),
        check_type: probeType,
        port: probeType === "tcp" ? Number(probePort) || 80 : undefined,
      });
      setProbeResult(res);
      notify("success", `Authorized ${probeType.toUpperCase()} check completed: ${res.status_label}.`);
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Probe rejected.");
    } finally {
      setProbeLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Restricted Network Monitoring Engine</h2>
        <p className="text-sm text-slate-500">
          Run authorized ICMP ping and single-port TCP checks, strictly separated from labeled classroom demo telemetry.
        </p>
      </div>

      <DataSourceBanner
        title="Security Boundary Enforced"
        description="Live checks are restricted to CIDR ranges configured in Settings. Arbitrary external IP scanning is rejected with HTTP 403. Demo data is always explicitly labeled and never presented as live telemetry."
      />

      {/* Mode Cards */}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="noc-card p-5">
          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-emerald-50 p-2.5 text-emerald-600">
              <Activity className="h-5 w-5" />
            </div>
            <div className="flex-1">
              <h3 className="text-sm font-bold text-slate-900">1. Live Authorized Monitoring</h3>
              <p className="mt-1 text-xs text-slate-500">
                Executes real bounded ICMP ping or TCP connect probes against registered devices inside authorized campus subnets.
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={runningLive}
                  onClick={() => handleRunLive("icmp")}
                  className="noc-btn-primary"
                >
                  <Play className="h-3.5 w-3.5" />
                  {runningLive ? "Running Checks..." : "Run Live ICMP Sweep"}
                </button>
                <button
                  type="button"
                  disabled={runningLive}
                  onClick={() => handleRunLive("tcp")}
                  className="noc-btn-secondary"
                >
                  Run Live TCP Sweep
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="noc-card p-5">
          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-purple-50 p-2.5 text-purple-600">
              <FlaskConical className="h-5 w-5" />
            </div>
            <div className="flex-1">
              <h3 className="text-sm font-bold text-slate-900">2. Demo Simulation Cycle</h3>
              <p className="mt-1 text-xs text-slate-500">
                Generates sample monitoring records tagged explicitly as <span className="font-semibold text-purple-700">Demo Data</span> when physical campus hardware is unreachable.
              </p>
              <div className="mt-4">
                <button
                  type="button"
                  disabled={runningDemo}
                  onClick={handleRunDemo}
                  className="inline-flex items-center gap-2 rounded-lg border border-purple-200 bg-purple-50 px-4 py-2 text-sm font-medium text-purple-700 transition hover:bg-purple-100 disabled:opacity-60"
                >
                  <FlaskConical className="h-4 w-4" />
                  {runningDemo ? "Generating..." : "Run Labeled Demo Cycle"}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Ad-hoc Authorized Target Probe */}
      <div className="noc-card p-5">
        <div className="mb-3 flex items-center gap-2">
          <Terminal className="h-4 w-4 text-blue-600" />
          <h3 className="text-sm font-bold text-slate-900">Authorized Target Connectivity Check</h3>
        </div>
        <form onSubmit={handleAdHocProbe} className="grid gap-3 md:grid-cols-5">
          <input
            required
            value={targetIp}
            onChange={(e) => setTargetIp(e.target.value)}
            placeholder="127.0.0.1 or 192.168.10.1"
            className="noc-input font-mono md:col-span-2"
          />
          <select value={probeType} onChange={(e) => setProbeType(e.target.value as "icmp" | "tcp")} className="noc-input">
            <option value="icmp">ICMP Ping</option>
            <option value="tcp">TCP Connect</option>
          </select>
          <input
            type="number"
            min={1}
            max={65535}
            disabled={probeType !== "tcp"}
            value={probePort}
            onChange={(e) => setProbePort(e.target.value)}
            placeholder="Port"
            className="noc-input disabled:bg-slate-100"
          />
          <button type="submit" disabled={probeLoading} className="noc-btn-primary">
            {probeLoading ? "Probing..." : "Test Target"}
          </button>
        </form>
        {probeResult && (
          <div className="mt-4 flex flex-wrap items-center gap-4 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs">
            <StatusBadge status={probeResult.status_label} />
            <SourceBadge source={probeResult.data_source} />
            <span className="font-mono font-semibold text-slate-900">
              {probeResult.target_ip}
              {probeResult.target_port ? `:${probeResult.target_port}` : ""}
            </span>
            <span>Latency: {probeResult.latency_ms !== null ? `${probeResult.latency_ms} ms` : "—"}</span>
            <span>Loss: {probeResult.packet_loss_pct !== null ? `${probeResult.packet_loss_pct}%` : "—"}</span>
            {probeResult.error_message && (
              <span className="inline-flex items-center gap-1 text-rose-700">
                <ShieldAlert className="h-3.5 w-3.5" /> {probeResult.error_message}
              </span>
            )}
          </div>
        )}
      </div>

      {/* Per-device Quick Checks */}
      <div className="noc-card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-4">
          <h3 className="text-sm font-bold text-slate-900">On-Demand Device Checks</h3>
        </div>
        {loading ? (
          <LoadingSpinner label="Loading devices..." />
        ) : (
          <div className="max-h-72 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-2.5 font-semibold">Device</th>
                  <th className="px-4 py-2.5 font-semibold">IP</th>
                  <th className="px-4 py-2.5 font-semibold">Status</th>
                  <th className="px-4 py-2.5 font-semibold">Source</th>
                  <th className="px-4 py-2.5 font-semibold">Last Latency</th>
                  <th className="px-4 py-2.5 text-right font-semibold">Run Live Check</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {devices.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-semibold text-slate-900">{d.name}</td>
                    <td className="px-4 py-2.5 font-mono text-slate-600">{d.ip_address}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={d.monitoring_status} />
                    </td>
                    <td className="px-4 py-2.5">
                      <SourceBadge source={d.status_source} />
                    </td>
                    <td className="px-4 py-2.5">{d.last_latency_ms !== null ? `${d.last_latency_ms} ms` : "—"}</td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="inline-flex gap-1.5">
                        <button
                          type="button"
                          disabled={checkingId === d.id}
                          onClick={() => handleSingleCheck(d, "icmp")}
                          className="rounded border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium hover:bg-slate-50"
                        >
                          ICMP
                        </button>
                        <button
                          type="button"
                          disabled={checkingId === d.id}
                          onClick={() => handleSingleCheck(d, "tcp")}
                          className="rounded border border-blue-200 bg-blue-50 px-2.5 py-1 text-[11px] font-medium text-blue-700 hover:bg-blue-100"
                        >
                          TCP:{d.tcp_port ?? 80}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Monitoring History */}
      <div className="noc-card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-4">
          <h3 className="text-sm font-bold text-slate-900">Monitoring History</h3>
          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value as "" | "live" | "demo")}
            className="noc-input w-44"
          >
            <option value="">All Data Sources</option>
            <option value="live">Live Checks Only</option>
            <option value="demo">Demo Data Only</option>
          </select>
        </div>
        {history.length === 0 ? (
          <div className="p-6">
            <EmptyState title="No monitoring records" description="No checks match the selected filter." />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-2.5 font-semibold">Timestamp</th>
                  <th className="px-4 py-2.5 font-semibold">Device</th>
                  <th className="px-4 py-2.5 font-semibold">Target</th>
                  <th className="px-4 py-2.5 font-semibold">Check</th>
                  <th className="px-4 py-2.5 font-semibold">Source</th>
                  <th className="px-4 py-2.5 font-semibold">Status</th>
                  <th className="px-4 py-2.5 font-semibold">Latency</th>
                  <th className="px-4 py-2.5 font-semibold">Loss</th>
                  <th className="px-4 py-2.5 font-semibold">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="whitespace-nowrap px-4 py-2.5 text-slate-500">
                      {new Date(r.checked_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-2.5 font-medium text-slate-900">{r.device_name ?? `#${r.device_id}`}</td>
                    <td className="px-4 py-2.5 font-mono text-slate-600">
                      {r.target_ip}
                      {r.target_port ? `:${r.target_port}` : ""}
                    </td>
                    <td className="px-4 py-2.5 uppercase text-slate-600">{r.check_type}</td>
                    <td className="px-4 py-2.5">
                      <SourceBadge source={r.data_source} />
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={r.status_label} />
                    </td>
                    <td className="px-4 py-2.5">{r.latency_ms !== null ? `${r.latency_ms} ms` : "—"}</td>
                    <td className="px-4 py-2.5">{r.packet_loss_pct !== null ? `${r.packet_loss_pct}%` : "—"}</td>
                    <td className="max-w-xs truncate px-4 py-2.5 text-slate-500">{r.error_message ?? "OK"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
