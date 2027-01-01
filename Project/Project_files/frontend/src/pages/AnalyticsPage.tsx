import { useCallback, useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatusBadge } from "../components/Badge";
import { DataSourceBanner, EmptyState, LoadingSpinner } from "../components/UiPrimitives";
import { api } from "../services/api";
import type { AnalyticsResponse } from "../types";

export function AnalyticsPage() {
  const [dataSource, setDataSource] = useState<"all" | "live" | "demo">("all");
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getAnalytics(dataSource, 40));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  }, [dataSource]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !data) return <LoadingSpinner label="Calculating network performance analytics..." />;
  if (error && !data) {
    return (
      <div className="noc-card p-6 text-center text-sm text-rose-700">{error}</div>
    );
  }
  if (!data) return null;

  const series = data.metrics.map((m) => ({
    time: new Date(m.recorded_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    latency: m.avg_latency_ms,
    loss: m.packet_loss_pct,
    availability: m.availability_pct,
    throughput: m.throughput_mbps,
    source: m.data_source,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Performance Analytics &amp; Rule-Based Health</h2>
          <p className="text-sm text-slate-500">
            Historical latency, packet loss, availability, and transparent threshold-based anomaly findings.
          </p>
        </div>
        <select
          value={dataSource}
          onChange={(e) => setDataSource(e.target.value as "all" | "live" | "demo")}
          className="noc-input w-48"
        >
          <option value="all">All Sources (Live + Demo)</option>
          <option value="live">Live Measurements Only</option>
          <option value="demo">Demo Telemetry Only</option>
        </select>
      </div>

      <DataSourceBanner
        title="Transparent Data Attribution"
        tone={dataSource === "demo" || (!data.has_live_metrics && data.has_demo_metrics) ? "amber" : "info"}
        description={
          `Live metric records: ${data.has_live_metrics ? "Available" : "None yet"}. ` +
          `Demo metric records: ${data.has_demo_metrics ? "Available" : "None"}. ` +
          "Live ICMP/TCP checks do not fabricate interface throughput (Mbps)."
        }
      />

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="noc-card p-5">
          <h3 className="text-sm font-bold text-slate-900">Latency &amp; Packet Loss</h3>
          <p className="mb-4 text-xs text-slate-500">Average round-trip latency (ms) and packet loss (%).</p>
          {series.length === 0 ? (
            <EmptyState title="No metrics for selected source" description="Run a monitoring cycle to record measurements." />
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis yAxisId="left" tick={{ fontSize: 11, fill: "#64748b" }} unit=" ms" />
                  <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: "#64748b" }} unit="%" />
                  <Tooltip />
                  <Line yAxisId="left" type="monotone" dataKey="latency" name="Latency (ms)" stroke="#2563eb" strokeWidth={2} dot={false} />
                  <Line yAxisId="right" type="monotone" dataKey="loss" name="Packet Loss (%)" stroke="#f43f5e" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="noc-card p-5">
          <h3 className="text-sm font-bold text-slate-900">Availability &amp; Demo Throughput</h3>
          <p className="mb-4 text-xs text-slate-500">Device availability (%) across recorded intervals.</p>
          {series.length === 0 ? (
            <EmptyState title="No metrics for selected source" description="Switch source filter or run monitoring checks." />
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#64748b" }} unit="%" />
                  <Tooltip />
                  <Bar dataKey="availability" name="Availability (%)" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Rule-Based Health & Findings */}
      <div className="noc-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-slate-900 text-white">
              <ShieldCheck className="h-6 w-6 text-blue-400" />
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900">Network Health &amp; Rule-Based Anomaly Detection</h3>
              <p className="text-xs text-slate-500">{data.health.methodology}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-3xl font-extrabold text-slate-900">{data.health.score}/100</span>
            <StatusBadge status={data.health.status} />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2 text-[11px] text-slate-600">
          {Object.entries(data.health.active_thresholds).map(([key, val]) => (
            <span key={key} className="rounded-md bg-slate-100 px-2.5 py-1 font-mono">
              {key}: <strong>{val}</strong>
            </span>
          ))}
        </div>

        <div className="mt-5">
          {data.health.findings.length === 0 ? (
            <EmptyState
              title="No active threshold violations"
              description="All monitored devices are currently within the configured latency, packet-loss, and availability rules."
            />
          ) : (
            <div className="space-y-2.5">
              {data.health.findings.map((f, idx) => (
                <div
                  key={`${f.rule_name}-${f.device_name ?? idx}`}
                  className="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-4"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge status={f.severity} />
                      <span className="text-sm font-bold text-slate-900">{f.summary}</span>
                      <code className="rounded bg-slate-200/70 px-1.5 py-0.5 font-mono text-[10px] text-slate-700">
                        {f.rule_name}
                      </code>
                    </div>
                    <p className="text-xs text-slate-600">{f.reason}</p>
                  </div>
                  <span className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-700">
                    -{f.penalty} pts
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Department Availability Summary */}
      <div className="noc-card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-4">
          <h3 className="text-sm font-bold text-slate-900">Department-Wise Availability Summary</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="px-4 py-3 font-semibold">Department</th>
                <th className="px-4 py-3 font-semibold">Total</th>
                <th className="px-4 py-3 font-semibold">Online</th>
                <th className="px-4 py-3 font-semibold">Degraded</th>
                <th className="px-4 py-3 font-semibold">Offline</th>
                <th className="px-4 py-3 font-semibold">Avg Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.department_summary.map((dept) => (
                <tr key={dept.department} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-semibold text-slate-900">{dept.department}</td>
                  <td className="px-4 py-3">{dept.total}</td>
                  <td className="px-4 py-3 text-emerald-700">{dept.online}</td>
                  <td className="px-4 py-3 text-amber-700">{dept.degraded}</td>
                  <td className="px-4 py-3 text-rose-700">{dept.offline}</td>
                  <td className="px-4 py-3 font-mono">
                    {dept.avg_latency_ms !== null ? `${dept.avg_latency_ms} ms` : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
