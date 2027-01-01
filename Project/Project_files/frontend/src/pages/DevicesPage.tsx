import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Eye, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { SourceBadge, StatusBadge } from "../components/Badge";
import { EmptyState, LoadingSpinner, Modal } from "../components/UiPrimitives";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import type { Device, HierarchyLayer, Vlan } from "../types";

const DEVICE_TYPES = ["Router", "Core Switch", "Distribution Switch", "Access Switch", "Server", "Workstation", "Lab Workstation", "Printer", "Wireless AP"];
const LAYERS: HierarchyLayer[] = ["core", "distribution", "access", "server", "management", "endpoint"];

interface DeviceFormState {
  name: string;
  ip_address: string;
  mac_address: string;
  device_type: string;
  hierarchy_layer: HierarchyLayer;
  department: string;
  vlan_id: string;
  location: string;
  tcp_port: string;
  monitoring_status: "online" | "offline" | "degraded" | "unknown";
  notes: string;
}

const EMPTY_FORM: DeviceFormState = {
  name: "",
  ip_address: "",
  mac_address: "",
  device_type: "Workstation",
  hierarchy_layer: "endpoint",
  department: "Students",
  vlan_id: "10",
  location: "",
  tcp_port: "",
  monitoring_status: "unknown",
  notes: "",
};

export function DevicesPage() {
  const { notify } = useToast();
  const [devices, setDevices] = useState<Device[]>([]);
  const [vlans, setVlans] = useState<Vlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [vlanFilter, setVlanFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Device | null>(null);
  const [viewing, setViewing] = useState<Device | null>(null);
  const [form, setForm] = useState<DeviceFormState>(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [devRes, vlanRes] = await Promise.all([
        api.getDevices({
          search: search || undefined,
          department: deptFilter || undefined,
          vlan_id: vlanFilter || undefined,
          status: statusFilter || undefined,
        }),
        api.getVlans(),
      ]);
      setDevices(devRes);
      setVlans(vlanRes);
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to load devices.");
    } finally {
      setLoading(false);
    }
  }, [search, deptFilter, vlanFilter, statusFilter, notify]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const openCreate = () => {
    setEditing(null);
    const defaultVlan = vlans[0];
    setForm({
      ...EMPTY_FORM,
      vlan_id: defaultVlan ? String(defaultVlan.vlan_id) : "10",
      department: defaultVlan ? defaultVlan.department : "Students",
    });
    setModalOpen(true);
  };

  const openEdit = (d: Device) => {
    setEditing(d);
    setForm({
      name: d.name,
      ip_address: d.ip_address,
      mac_address: d.mac_address,
      device_type: d.device_type,
      hierarchy_layer: d.hierarchy_layer,
      department: d.department,
      vlan_id: String(d.vlan_id),
      location: d.location,
      tcp_port: d.tcp_port ? String(d.tcp_port) : "",
      monitoring_status: d.monitoring_status,
      notes: d.notes ?? "",
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        name: form.name.trim(),
        ip_address: form.ip_address.trim(),
        mac_address: form.mac_address.trim(),
        device_type: form.device_type,
        hierarchy_layer: form.hierarchy_layer,
        department: form.department.trim(),
        vlan_id: Number(form.vlan_id),
        location: form.location.trim(),
        tcp_port: form.tcp_port ? Number(form.tcp_port) : null,
        monitoring_status: form.monitoring_status,
        notes: form.notes.trim() || null,
      };
      if (editing) {
        await api.updateDevice(editing.id, payload);
        notify("success", `Updated device ${payload.name}.`);
      } else {
        await api.createDevice(payload);
        notify("success", `Registered device ${payload.name}.`);
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to save device.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (d: Device) => {
    if (!window.confirm(`Delete device "${d.name}" (${d.ip_address})? This also removes its monitoring history.`)) return;
    try {
      await api.deleteDevice(d.id);
      notify("success", `Deleted device ${d.name}.`);
      await loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to delete device.");
    }
  };

  const departments = Array.from(new Set(vlans.map((v) => v.department)));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Device Inventory Management</h2>
          <p className="text-sm text-slate-500">
            Add, edit, validate, and monitor campus infrastructure and departmental endpoints.
          </p>
        </div>
        <button type="button" onClick={openCreate} className="noc-btn-primary">
          <Plus className="h-4 w-4" />
          Add Device
        </button>
      </div>

      {/* Filters */}
      <div className="noc-card grid gap-3 p-4 md:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search name, IP, MAC, location..."
            className="noc-input pl-9"
          />
        </div>
        <select value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)} className="noc-input">
          <option value="">All Departments</option>
          {departments.map((dept) => (
            <option key={dept} value={dept}>
              {dept}
            </option>
          ))}
        </select>
        <select value={vlanFilter} onChange={(e) => setVlanFilter(e.target.value)} className="noc-input">
          <option value="">All VLANs</option>
          {vlans.map((v) => (
            <option key={v.vlan_id} value={v.vlan_id}>
              VLAN {v.vlan_id} — {v.name}
            </option>
          ))}
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="noc-input">
          <option value="">All Statuses</option>
          <option value="online">Online</option>
          <option value="degraded">Degraded</option>
          <option value="offline">Offline</option>
          <option value="unknown">Unknown</option>
        </select>
      </div>

      {/* Table */}
      <div className="noc-card overflow-hidden">
        {loading ? (
          <LoadingSpinner label="Loading device inventory..." />
        ) : devices.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="No matching devices"
              description="Adjust your search filters or register a new campus device."
              action={
                <button type="button" onClick={openCreate} className="noc-btn-primary">
                  <Plus className="h-4 w-4" /> Register Device
                </button>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-semibold">Device</th>
                  <th className="px-4 py-3 font-semibold">IP / MAC</th>
                  <th className="px-4 py-3 font-semibold">Type &amp; Layer</th>
                  <th className="px-4 py-3 font-semibold">VLAN / Dept</th>
                  <th className="px-4 py-3 font-semibold">Location</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold">Source</th>
                  <th className="px-4 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {devices.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50/80">
                    <td className="px-4 py-3 font-semibold text-slate-900">{d.name}</td>
                    <td className="px-4 py-3 font-mono text-[11px] text-slate-700">
                      <div>{d.ip_address}</div>
                      <div className="text-slate-400">{d.mac_address}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{d.device_type}</div>
                      <div className="capitalize text-slate-400">{d.hierarchy_layer} layer</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-blue-700">VLAN {d.vlan_id}</div>
                      <div className="text-slate-500">{d.department}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{d.location}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={d.monitoring_status} />
                    </td>
                    <td className="px-4 py-3">
                      <SourceBadge source={d.status_source} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-1">
                        <button
                          type="button"
                          onClick={() => setViewing(d)}
                          className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                          title="View details"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => openEdit(d)}
                          className="rounded-md p-1.5 text-blue-600 hover:bg-blue-50"
                          title="Edit device"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(d)}
                          className="rounded-md p-1.5 text-rose-600 hover:bg-rose-50"
                          title="Delete device"
                        >
                          <Trash2 className="h-4 w-4" />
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

      {/* Add/Edit Modal */}
      <Modal
        open={modalOpen}
        title={editing ? `Edit Device: ${editing.name}` : "Register Network Device"}
        onClose={() => setModalOpen(false)}
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Device Name</label>
            <input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="PC-STU-LIB-02"
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">VLAN Assignment</label>
            <select
              value={form.vlan_id}
              onChange={(e) => {
                const vid = e.target.value;
                const matched = vlans.find((v) => String(v.vlan_id) === vid);
                setForm({
                  ...form,
                  vlan_id: vid,
                  department: matched ? matched.department : form.department,
                });
              }}
              className="noc-input"
            >
              {vlans.map((v) => (
                <option key={v.vlan_id} value={v.vlan_id}>
                  VLAN {v.vlan_id} ({v.cidr})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">IPv4 Address</label>
            <input
              required
              value={form.ip_address}
              onChange={(e) => setForm({ ...form, ip_address: e.target.value })}
              placeholder="192.168.10.25"
              className="noc-input font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">MAC Address</label>
            <input
              required
              value={form.mac_address}
              onChange={(e) => setForm({ ...form, mac_address: e.target.value })}
              placeholder="00:1A:2B:10:00:25"
              className="noc-input font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Device Type</label>
            <select
              value={form.device_type}
              onChange={(e) => setForm({ ...form, device_type: e.target.value })}
              className="noc-input"
            >
              {DEVICE_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Hierarchy Layer</label>
            <select
              value={form.hierarchy_layer}
              onChange={(e) => setForm({ ...form, hierarchy_layer: e.target.value as HierarchyLayer })}
              className="noc-input capitalize"
            >
              {LAYERS.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Department</label>
            <input
              required
              value={form.department}
              onChange={(e) => setForm({ ...form, department: e.target.value })}
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Location</label>
            <input
              required
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              placeholder="Central Library - Floor 2"
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">TCP Check Port (optional)</label>
            <input
              type="number"
              min={1}
              max={65535}
              value={form.tcp_port}
              onChange={(e) => setForm({ ...form, tcp_port: e.target.value })}
              placeholder="22 / 80 / 443"
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Monitoring Status</label>
            <select
              value={form.monitoring_status}
              onChange={(e) =>
                setForm({
                  ...form,
                  monitoring_status: e.target.value as DeviceFormState["monitoring_status"],
                })
              }
              className="noc-input"
            >
              <option value="unknown">Unknown</option>
              <option value="online">Online</option>
              <option value="degraded">Degraded</option>
              <option value="offline">Offline</option>
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-slate-700">Notes</label>
            <textarea
              rows={2}
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="noc-input"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" onClick={() => setModalOpen(false)} className="noc-btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="noc-btn-primary">
              {saving ? "Saving..." : editing ? "Save Changes" : "Create Device"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Detail Modal */}
      <Modal
        open={Boolean(viewing)}
        title={viewing ? `Device Details — ${viewing.name}` : ""}
        onClose={() => setViewing(null)}
      >
        {viewing && (
          <dl className="grid grid-cols-2 gap-4 text-xs">
            {[
              ["IP Address", viewing.ip_address],
              ["MAC Address", viewing.mac_address],
              ["Device Type", viewing.device_type],
              ["Hierarchy Layer", viewing.hierarchy_layer],
              ["Department", viewing.department],
              ["VLAN", `VLAN ${viewing.vlan_id} (${viewing.vlan_name ?? ""})`],
              ["Location", viewing.location],
              ["TCP Port", viewing.tcp_port ?? "Default (80)"],
              ["Last Latency", viewing.last_latency_ms !== null ? `${viewing.last_latency_ms} ms` : "Not measured"],
              ["Last Packet Loss", viewing.last_packet_loss_pct !== null ? `${viewing.last_packet_loss_pct}%` : "Not measured"],
            ].map(([label, value]) => (
              <div key={String(label)} className="rounded-lg bg-slate-50 p-3">
                <dt className="font-semibold text-slate-500">{label}</dt>
                <dd className="mt-0.5 font-mono text-slate-900">{String(value)}</dd>
              </div>
            ))}
            <div className="col-span-2 flex items-center gap-3 rounded-lg bg-slate-50 p-3">
              <span className="font-semibold text-slate-500">Status:</span>
              <StatusBadge status={viewing.monitoring_status} />
              <SourceBadge source={viewing.status_source} />
            </div>
            {viewing.notes && (
              <div className="col-span-2 rounded-lg bg-slate-50 p-3">
                <dt className="font-semibold text-slate-500">Notes</dt>
                <dd className="mt-1 text-slate-700">{viewing.notes}</dd>
              </div>
            )}
          </dl>
        )}
      </Modal>
    </div>
  );
}
