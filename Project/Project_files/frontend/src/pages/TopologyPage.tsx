import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Plus, RefreshCw, Trash2 } from "lucide-react";
import { SourceBadge, StatusBadge } from "../components/Badge";
import { DataSourceBanner, LoadingSpinner, Modal } from "../components/UiPrimitives";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import type { TopologyNode, TopologyResponse } from "../types";

const LAYER_ORDER = ["core", "distribution", "access", "server", "management", "endpoint"] as const;

const LAYER_Y: Record<string, number> = {
  core: 90,
  server: 230,
  management: 230,
  distribution: 250,
  access: 410,
  endpoint: 575,
};

const STATUS_COLORS: Record<string, { fill: string; stroke: string; dot: string }> = {
  online: { fill: "#ffffff", stroke: "#10b981", dot: "#10b981" },
  degraded: { fill: "#fffbeb", stroke: "#f59e0b", dot: "#f59e0b" },
  offline: { fill: "#fff1f2", stroke: "#f43f5e", dot: "#f43f5e" },
  unknown: { fill: "#f8fafc", stroke: "#94a3b8", dot: "#94a3b8" },
};

const LINK_COLORS: Record<string, string> = {
  uplink: "#1d4ed8",
  trunk: "#0f766e",
  mgmt: "#7c3aed",
  access: "#64748b",
};

export function TopologyPage() {
  const { notify } = useToast();
  const [data, setData] = useState<TopologyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedNode, setSelectedNode] = useState<TopologyNode | null>(null);
  const [vlanFilter, setVlanFilter] = useState("");
  const [linkModalOpen, setLinkModalOpen] = useState(false);
  const [srcId, setSrcId] = useState("");
  const [dstId, setDstId] = useState("");
  const [linkType, setLinkType] = useState<"trunk" | "access" | "uplink" | "mgmt">("trunk");
  const [bandwidth, setBandwidth] = useState("1 Gbps");
  const [vlanTags, setVlanTags] = useState("All");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getTopology();
      setData(res);
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to load topology.");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    void load();
  }, [load]);

  const width = 1080;
  const height = 670;

  const positions = useMemo(() => {
    const map = new Map<number, { x: number; y: number }>();
    if (!data) return map;

    const groups: Record<string, TopologyNode[]> = {};
    for (const n of data.nodes) {
      const bucket = n.hierarchy_layer === "server" || n.hierarchy_layer === "management" ? "services" : n.hierarchy_layer;
      (groups[bucket] ??= []).push(n);
    }

    const core = groups.core ?? [];
    core.forEach((n, i) => {
      map.set(n.id, { x: width / 2 + (i - (core.length - 1) / 2) * 210, y: LAYER_Y.core });
    });

    const dist = groups.distribution ?? [];
    dist.forEach((n, i) => {
      map.set(n.id, { x: 260 + i * 280, y: LAYER_Y.distribution });
    });

    const services = groups.services ?? [];
    services.forEach((n, i) => {
      map.set(n.id, { x: 840 + i * 165 - (services.length > 1 ? 60 : 0), y: 185 + (i % 2) * 85 });
    });

    const access = groups.access ?? [];
    access.forEach((n, i) => {
      const span = Math.max(1, access.length - 1);
      map.set(n.id, { x: 110 + (i * (width - 220)) / span, y: LAYER_Y.access });
    });

    const endpoints = groups.endpoint ?? [];
    endpoints.forEach((n, i) => {
      const span = Math.max(1, endpoints.length - 1);
      map.set(n.id, { x: 95 + (i * (width - 190)) / span, y: LAYER_Y.endpoint });
    });

    return map;
  }, [data]);

  const handleAddLink = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.createTopologyLink({
        source_device_id: Number(srcId),
        target_device_id: Number(dstId),
        link_type: linkType,
        bandwidth: bandwidth.trim(),
        vlan_tags: vlanTags.trim(),
      });
      notify("success", "Topology link added.");
      setLinkModalOpen(false);
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to create link.");
    }
  };

  const handleDeleteLink = async (id: number) => {
    try {
      await api.deleteTopologyLink(id);
      notify("success", "Topology link removed.");
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to delete link.");
    }
  };

  if (loading && !data) return <LoadingSpinner label="Rendering hierarchical campus topology..." />;
  if (!data) return null;

  const uniqueVlans = Array.from(new Set(data.nodes.map((n) => n.vlan_id))).sort((a, b) => a - b);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Hierarchical Campus Network Topology</h2>
          <p className="text-sm text-slate-500">
            Interactive logical map spanning Core, Distribution, Access, Services, and Departmental Endpoints.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select value={vlanFilter} onChange={(e) => setVlanFilter(e.target.value)} className="noc-input w-40">
            <option value="">Highlight All VLANs</option>
            {uniqueVlans.map((v) => (
              <option key={v} value={v}>
                VLAN {v}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => {
              setSrcId(String(data.nodes[0]?.id ?? ""));
              setDstId(String(data.nodes[1]?.id ?? ""));
              setLinkModalOpen(true);
            }}
            className="noc-btn-primary"
          >
            <Plus className="h-4 w-4" /> Add Link
          </button>
          <button type="button" onClick={load} className="noc-btn-secondary">
            <RefreshCw className="h-4 w-4" /> Refresh
          </button>
        </div>
      </div>

      <DataSourceBanner
        title="Manually Configured Logical Topology"
        description={data.disclaimer}
      />

      <div className="grid gap-6 xl:grid-cols-4">
        <div className="noc-card overflow-x-auto p-3 xl:col-span-3">
          <svg viewBox={`0 0 ${width} ${height}`} className="min-w-[820px] w-full rounded-lg bg-slate-950/[0.02]">
            {/* Layer Swimlanes */}
            {[
              { y: 30, h: 120, label: "CORE LAYER & WAN EDGE" },
              { y: 175, h: 145, label: "DISTRIBUTION LAYER & SERVICES / MGMT" },
              { y: 345, h: 125, label: "ACCESS LAYER (SWITCHES & WIRELESS AP)" },
              { y: 500, h: 140, label: "DEPARTMENTAL ENDPOINTS" },
            ].map((band) => (
              <g key={band.label}>
                <rect
                  x={18}
                  y={band.y}
                  width={width - 36}
                  height={band.h}
                  rx={12}
                  fill="#f8fafc"
                  stroke="#e2e8f0"
                  strokeDasharray="4 4"
                />
                <text x={32} y={band.y + 19} fontSize={10} fontWeight={700} fill="#64748b" letterSpacing={0.8}>
                  {band.label}
                </text>
              </g>
            ))}

            {/* Logical Links */}
            {data.links.map((link) => {
              const p1 = positions.get(link.source_device_id);
              const p2 = positions.get(link.target_device_id);
              if (!p1 || !p2) return null;
              const srcNode = data.nodes.find((n) => n.id === link.source_device_id);
              const dstNode = data.nodes.find((n) => n.id === link.target_device_id);
              const highlighted =
                !vlanFilter ||
                String(srcNode?.vlan_id) === vlanFilter ||
                String(dstNode?.vlan_id) === vlanFilter ||
                link.vlan_tags.split(",").includes(vlanFilter);

              return (
                <g key={link.id} opacity={highlighted ? 0.92 : 0.16}>
                  <line
                    x1={p1.x}
                    y1={p1.y}
                    x2={p2.x}
                    y2={p2.y}
                    stroke={LINK_COLORS[link.link_type] ?? "#64748b"}
                    strokeWidth={link.link_type === "uplink" ? 3 : link.link_type === "trunk" ? 2.2 : 1.5}
                    strokeDasharray={link.link_type === "mgmt" ? "5 4" : undefined}
                  />
                </g>
              );
            })}

            {/* Nodes */}
            {data.nodes.map((node) => {
              const pos = positions.get(node.id);
              if (!pos) return null;
              const palette = STATUS_COLORS[node.monitoring_status] ?? STATUS_COLORS.unknown;
              const isSelected = selectedNode?.id === node.id;
              const matchesVlan = !vlanFilter || String(node.vlan_id) === vlanFilter;
              const boxW = node.hierarchy_layer === "endpoint" ? 132 : 146;
              const boxH = 54;

              return (
                <g
                  key={node.id}
                  transform={`translate(${pos.x - boxW / 2}, ${pos.y - boxH / 2})`}
                  onClick={() => setSelectedNode(node)}
                  className="cursor-pointer transition"
                  opacity={matchesVlan ? 1 : 0.22}
                >
                  <rect
                    width={boxW}
                    height={boxH}
                    rx={10}
                    fill={palette.fill}
                    stroke={isSelected ? "#2563eb" : palette.stroke}
                    strokeWidth={isSelected ? 3 : 1.8}
                  />
                  <circle cx={14} cy={18} r={4.5} fill={palette.dot} />
                  <text x={24} y={21} fontSize={10.5} fontWeight={700} fill="#0f172a">
                    {node.name.length > 16 ? `${node.name.slice(0, 15)}…` : node.name}
                  </text>
                  <text x={14} y={35} fontSize={9} fill="#475569" fontFamily="monospace">
                    {node.ip_address}
                  </text>
                  <text x={14} y={47} fontSize={8.5} fontWeight={600} fill="#2563eb">
                    VLAN {node.vlan_id} · {node.device_type}
                  </text>
                </g>
              );
            })}
          </svg>

          {/* Legend */}
          <div className="mt-3 flex flex-wrap items-center gap-4 px-2 text-[11px] text-slate-600">
            <span className="font-semibold text-slate-700">Links:</span>
            {Object.entries(LINK_COLORS).map(([type, color]) => (
              <span key={type} className="inline-flex items-center gap-1.5 capitalize">
                <span className="h-0.5 w-5" style={{ backgroundColor: color }} />
                {type}
              </span>
            ))}
          </div>
        </div>

        {/* Node Inspector Panel */}
        <div className="space-y-4">
          <div className="noc-card p-5">
            <h3 className="text-sm font-bold text-slate-900">Selected Node</h3>
            {!selectedNode ? (
              <p className="mt-2 text-xs text-slate-500">
                Click any device node in the topology diagram to inspect its layer, VLAN, and connectivity status.
              </p>
            ) : (
              <div className="mt-3 space-y-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-slate-900">{selectedNode.name}</span>
                  <StatusBadge status={selectedNode.monitoring_status} />
                </div>
                <SourceBadge source={selectedNode.status_source} />
                <dl className="space-y-1.5 pt-2">
                  {[
                    ["IP Address", selectedNode.ip_address],
                    ["Device Type", selectedNode.device_type],
                    ["Layer", selectedNode.hierarchy_layer],
                    ["Department", selectedNode.department],
                    ["VLAN", `VLAN ${selectedNode.vlan_id}`],
                    ["Location", selectedNode.location],
                    ["Latency", selectedNode.last_latency_ms !== null ? `${selectedNode.last_latency_ms} ms` : "—"],
                  ].map(([k, v]) => (
                    <div key={String(k)} className="flex justify-between gap-2 border-b border-slate-100 py-1">
                      <dt className="text-slate-500">{k}</dt>
                      <dd className="text-right font-medium text-slate-900">{String(v)}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            )}
          </div>

          <div className="noc-card p-5">
            <h3 className="text-sm font-bold text-slate-900">Configured Links ({data.links.length})</h3>
            <div className="mt-3 max-h-64 space-y-2 overflow-y-auto pr-1 text-xs">
              {data.links.map((link) => {
                const s = data.nodes.find((n) => n.id === link.source_device_id)?.name ?? link.source_device_id;
                const t = data.nodes.find((n) => n.id === link.target_device_id)?.name ?? link.target_device_id;
                return (
                  <div key={link.id} className="flex items-center justify-between gap-2 rounded-lg bg-slate-50 px-2.5 py-2">
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-slate-800">
                        {s} ↔ {t}
                      </p>
                      <p className="text-[10px] text-slate-500">
                        {link.link_type.toUpperCase()} · {link.bandwidth} · VLANs: {link.vlan_tags}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDeleteLink(link.id)}
                      className="rounded p-1 text-rose-500 hover:bg-rose-50"
                      title="Remove link"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      <Modal open={linkModalOpen} title="Add Manual Logical Link" onClose={() => setLinkModalOpen(false)}>
        <form onSubmit={handleAddLink} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Source Device</label>
              <select value={srcId} onChange={(e) => setSrcId(e.target.value)} className="noc-input">
                {data.nodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Target Device</label>
              <select value={dstId} onChange={(e) => setDstId(e.target.value)} className="noc-input">
                {data.nodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Link Type</label>
              <select
                value={linkType}
                onChange={(e) => setLinkType(e.target.value as typeof linkType)}
                className="noc-input"
              >
                <option value="uplink">Uplink</option>
                <option value="trunk">Trunk (802.1Q)</option>
                <option value="access">Access</option>
                <option value="mgmt">Management</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Bandwidth</label>
              <input value={bandwidth} onChange={(e) => setBandwidth(e.target.value)} className="noc-input" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">VLAN Tags</label>
              <input value={vlanTags} onChange={(e) => setVlanTags(e.target.value)} className="noc-input" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setLinkModalOpen(false)} className="noc-btn-secondary">
              Cancel
            </button>
            <button type="submit" className="noc-btn-primary">
              Create Link
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
