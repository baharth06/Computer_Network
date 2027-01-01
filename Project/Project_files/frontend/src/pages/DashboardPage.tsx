import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Gauge,
  Network,
  RefreshCw,
  Router,
  ServerOff,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { SourceBadge, StatusBadge } from "../components/Badge";
import { DataSourceBanner, EmptyState, LoadingSpinner, StatCard } from "../components/UiPrimitives";
import { api } from "../services/api";
import type { DashboardSummary } from "../types";

export function DashboardPage() {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getDashboardSummary();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !data) return <LoadingSpinner label="Loading campus network overview..." />;
  if (error && !data) {
    return (
      <div className="noc-card p-6 text-center">
        <p className="text-sm font-semibold text-rose-700">{error}</p>
        <button type="button" onClick={load} className="noc-btn-secondary mt-4">
          Retry
        </button>
      </div>
    );
  }
  if (!data) return null;

  const { totals, metrics_summary, health, traffic_trends, vlan_breakdown, recent_alerts, recent_monitoring } = data;
  const chartData = traffic_trends.map((m) => ({
    time: new Date(m.recorded_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    latency: m.avg_latency_ms,
    loss: m.packet_loss_pct,
    throughput: m.throughput_mbps,
    source: m.data_source,
  }));

  const onlyDemo = metrics_summary.has_demo_data && !metrics_summary.has_live_data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Campus Network Overview</h2>
          <p className="text-sm text-slate-500">
            Centralized device status, VLAN segmentation, and rule-based operational health.
          </p>
        </div>
        <button type="button" onClick={load} className="noc-btn-secondary">
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {onlyDemo && (
        <DataSourceBanner
          tone="amber"
          title="Demo Telemetry Active"
          description="Current status indicators and trend charts include seeded demo records clearly tagged as Demo Data. Run authorized ICMP/TCP checks on the Network Monitoring page to collect live measurements."
        />
      )}

      {/* Primary KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard
          label="Total Devices"
          value={totals.total_devices}
          subtext={`${totals.total_vlans} active VLAN segments`}
          icon={<Router className="h-5 w-5" />}
          tone="blue"
        />
        <StatCard
          label="Online Devices"
          value={totals.online_devices}
          subtext={totals.degraded_devices > 0 ? `${totals.degraded_devices} degraded` : "All reachable healthy"}
          icon={<CheckCircle2 className="h-5 w-5" />}
          tone="emerald"
        />
        <StatCard
          label="Offline Devices"
          value={totals.offline_devices}
          subtext={`${totals.open_alerts} open alert(s)`}
          icon={<ServerOff className="h-5 w-5" />}
          tone="rose"
        />
        <StatCard
          label="Total VLANs"
          value={totals.total_vlans}
          subtext="Subnets 10/20/30/40/50/99"
          icon={<Network className="h-5 w-5" />}
          tone="indigo"
        />
        <StatCard
          label="Health Score"
          value={`${health.score}/100`}
          subtext={`${health.status} (rule-based)`}
          icon={<Gauge className="h-5 w-5" />}
          tone={health.status === "Healthy" ? "emerald" : health.status === "Degraded" ? "amber" : "rose"}
        />
      </div>

      {/* Latency & Loss Summary Strip */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="noc-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Average Latency</p>
            <p className="mt-1 text-2xl font-bold text-slate-900">
              {metrics_summary.avg_latency_ms !== null ? `${metrics_summary.avg_latency_ms} ms` : "No Data"}
            </p>
          </div>
          <div className="flex flex-col items-end gap-1.5">
            {metrics_summary.has_live_data && <SourceBadge source="live" />}
            {metrics_summary.has_demo_data && <SourceBadge source="demo" />}
          </div>
        </div>

        <div className="noc-card flex items-center justify-between p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Average Packet Loss</p>
            <p className="mt-1 text-2xl font-bold text-slate-900">
              {metrics_summary.packet_loss_pct !== null ? `${metrics_summary.packet_loss_pct}%` : "No Data"}
            </p>
          </div>
          <Link to="/analytics" className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:underline">
            View Analytics <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="noc-card p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Latency &amp; Throughput Trend</h3>
              <p className="text-xs text-slate-500">
                Historical records from database (throughput is recorded only for demo series; live checks capture latency &amp; loss).
              </p>
            </div>
          </div>
          {chartData.length === 0 ? (
            <EmptyState
              title="No trend data yet"
              description="Run a live check or demo cycle from the Network Monitoring page to populate charts."
            />
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="latFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2563eb" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#2563eb" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#64748b" }} unit=" ms" />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="latency"
                    name="Avg Latency (ms)"
                    stroke="#2563eb"
                    strokeWidth={2}
                    fill="url(#latFill)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="noc-card p-5">
          <h3 className="text-sm font-bold text-slate-900">Devices by VLAN</h3>
          <p className="mb-4 text-xs text-slate-500">Online vs offline inventory count per segment.</p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={vlan_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="vlan_id" tick={{ fontSize: 11, fill: "#64748b" }} tickFormatter={(v) => `V${v}`} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} />
                <Tooltip />
                <Bar dataKey="online" name="Online" stackId="a" fill="#10b981" radius={[0, 0, 0, 0]} />
                <Bar dataKey="offline" name="Offline" stackId="a" fill="#f43f5e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Tables Row */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="noc-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-500" />
              <h3 className="text-sm font-bold text-slate-900">Recent Alerts</h3>
            </div>
            <Link to="/alerts" className="text-xs font-semibold text-blue-600 hover:underline">
              Manage all
            </Link>
          </div>
          {recent_alerts.length === 0 ? (
            <div className="p-6">
              <EmptyState title="No alerts recorded" description="Network conditions are currently within thresholds." />
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {recent_alerts.map((a) => (
                <div key={a.id} className="flex items-start justify-between gap-3 px-5 py-3.5">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-900">{a.title}</p>
                    <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">{a.description}</p>
                    <div className="mt-1.5 flex items-center gap-2">
                      <StatusBadge status={a.severity} />
                      <SourceBadge source={a.data_source} />
                    </div>
                  </div>
                  <StatusBadge status={a.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="noc-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-blue-600" />
              <h3 className="text-sm font-bold text-slate-900">Recent Monitoring Activity</h3>
            </div>
            <Link to="/monitoring" className="text-xs font-semibold text-blue-600 hover:underline">
              Run checks
            </Link>
          </div>
          {recent_monitoring.length === 0 ? (
            <div className="p-6">
              <EmptyState title="No monitoring checks" description="Execute a live or demo check to see history here." />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5 font-semibold">Device</th>
                    <th className="px-4 py-2.5 font-semibold">Type</th>
                    <th className="px-4 py-2.5 font-semibold">Status</th>
                    <th className="px-4 py-2.5 font-semibold">Latency</th>
                    <th className="px-4 py-2.5 font-semibold">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {recent_monitoring.map((r) => (
                    <tr key={r.id} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5 font-medium text-slate-900">{r.device_name ?? r.target_ip}</td>
                      <td className="px-4 py-2.5 uppercase text-slate-600">{r.check_type}</td>
                      <td className="px-4 py-2.5">
                        <StatusBadge status={r.status_label} />
                      </td>
                      <td className="px-4 py-2.5 text-slate-700">
                        {r.latency_ms !== null ? `${r.latency_ms} ms` : "—"}
                      </td>
                      <td className="px-4 py-2.5">
                        <SourceBadge source={r.data_source} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
