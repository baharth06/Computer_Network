import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Network, Pencil, Plus, Trash2 } from "lucide-react";
import { EmptyState, LoadingSpinner, Modal } from "../components/UiPrimitives";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import type { Vlan } from "../types";

interface VlanForm {
  vlan_id: string;
  name: string;
  department: string;
  network_address: string;
  subnet_mask: string;
  default_gateway: string;
  description: string;
}

const EMPTY_VLAN: VlanForm = {
  vlan_id: "",
  name: "",
  department: "",
  network_address: "",
  subnet_mask: "255.255.255.0",
  default_gateway: "",
  description: "",
};

export function VlansPage() {
  const { notify } = useToast();
  const [vlans, setVlans] = useState<Vlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [deptFilter, setDeptFilter] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Vlan | null>(null);
  const [form, setForm] = useState<VlanForm>(EMPTY_VLAN);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setVlans(await api.getVlans(deptFilter || undefined));
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to load VLANs.");
    } finally {
      setLoading(false);
    }
  }, [deptFilter, notify]);

  useEffect(() => {
    void load();
  }, [load]);

  const openCreate = () => {
    setEditing(null);
    setForm(EMPTY_VLAN);
    setModalOpen(true);
  };

  const openEdit = (v: Vlan) => {
    setEditing(v);
    setForm({
      vlan_id: String(v.vlan_id),
      name: v.name,
      department: v.department,
      network_address: v.network_address,
      subnet_mask: v.subnet_mask,
      default_gateway: v.default_gateway,
      description: v.description ?? "",
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editing) {
        await api.updateVlan(editing.vlan_id, {
          name: form.name.trim(),
          department: form.department.trim(),
          network_address: form.network_address.trim(),
          subnet_mask: form.subnet_mask.trim(),
          default_gateway: form.default_gateway.trim(),
          description: form.description.trim(),
        });
        notify("success", `Updated VLAN ${editing.vlan_id}.`);
      } else {
        await api.createVlan({
          vlan_id: Number(form.vlan_id),
          name: form.name.trim(),
          department: form.department.trim(),
          network_address: form.network_address.trim(),
          subnet_mask: form.subnet_mask.trim(),
          default_gateway: form.default_gateway.trim(),
          description: form.description.trim(),
        });
        notify("success", `Created VLAN ${form.vlan_id}.`);
      }
      setModalOpen(false);
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to save VLAN.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (v: Vlan) => {
    if (!window.confirm(`Delete VLAN ${v.vlan_id} (${v.name})?`)) return;
    try {
      await api.deleteVlan(v.vlan_id);
      notify("success", `Deleted VLAN ${v.vlan_id}.`);
      await load();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Cannot delete VLAN.");
    }
  };

  const allDepts = Array.from(new Set(vlans.map((v) => v.department)));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Department-Wise VLAN Management</h2>
          <p className="text-sm text-slate-500">
            IPv4 subnet segmentation across Students, Faculty, Computer Labs, Administration, Guest Wi-Fi, and Management.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={deptFilter}
            onChange={(e) => setDeptFilter(e.target.value)}
            className="noc-input w-48"
          >
            <option value="">All Departments</option>
            {allDepts.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
          <button type="button" onClick={openCreate} className="noc-btn-primary">
            <Plus className="h-4 w-4" />
            Add VLAN
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading VLAN configuration..." />
      ) : vlans.length === 0 ? (
        <EmptyState title="No VLANs found" description="Create a VLAN segment to begin organizing campus subnets." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {vlans.map((v) => (
            <div key={v.vlan_id} className="noc-card flex flex-col justify-between p-5">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
                      <Network className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wider text-blue-600">VLAN {v.vlan_id}</p>
                      <h3 className="text-base font-bold text-slate-900">{v.name}</h3>
                    </div>
                  </div>
                  <div className="flex gap-1">
                    <button
                      type="button"
                      onClick={() => openEdit(v)}
                      className="rounded-md p-1.5 text-slate-500 hover:bg-blue-50 hover:text-blue-600"
                      title="Edit VLAN"
                    >
                      <Pencil className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(v)}
                      className="rounded-md p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                      title="Delete VLAN"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <dl className="mt-4 space-y-2 text-xs">
                  <div className="flex justify-between rounded-lg bg-slate-50 px-3 py-2">
                    <dt className="text-slate-500">Department</dt>
                    <dd className="font-semibold text-slate-900">{v.department}</dd>
                  </div>
                  <div className="flex justify-between rounded-lg bg-slate-50 px-3 py-2">
                    <dt className="text-slate-500">Network / CIDR</dt>
                    <dd className="font-mono font-semibold text-slate-900">{v.cidr}</dd>
                  </div>
                  <div className="flex justify-between rounded-lg bg-slate-50 px-3 py-2">
                    <dt className="text-slate-500">Subnet Mask</dt>
                    <dd className="font-mono text-slate-800">{v.subnet_mask}</dd>
                  </div>
                  <div className="flex justify-between rounded-lg bg-slate-50 px-3 py-2">
                    <dt className="text-slate-500">Default Gateway</dt>
                    <dd className="font-mono font-semibold text-emerald-700">{v.default_gateway}</dd>
                  </div>
                </dl>
                {v.description && <p className="mt-3 text-xs leading-relaxed text-slate-500">{v.description}</p>}
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
                <span className="text-slate-500">Associated Devices</span>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-semibold text-slate-800">
                  {v.online_count} / {v.device_count} online
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={modalOpen} title={editing ? `Edit VLAN ${editing.vlan_id}` : "Create VLAN"} onClose={() => setModalOpen(false)}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">VLAN ID (1–4094)</label>
              <input
                type="number"
                required
                min={1}
                max={4094}
                disabled={Boolean(editing)}
                value={form.vlan_id}
                onChange={(e) => setForm({ ...form, vlan_id: e.target.value })}
                className="noc-input disabled:bg-slate-100"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Department</label>
              <input
                required
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                placeholder="Research"
                className="noc-input"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">VLAN Name</label>
            <input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="IoT Sensors"
              className="noc-input"
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Network Address</label>
              <input
                required
                value={form.network_address}
                onChange={(e) => setForm({ ...form, network_address: e.target.value })}
                placeholder="192.168.70.0"
                className="noc-input font-mono"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Subnet Mask</label>
              <input
                required
                value={form.subnet_mask}
                onChange={(e) => setForm({ ...form, subnet_mask: e.target.value })}
                placeholder="255.255.255.0"
                className="noc-input font-mono"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Default Gateway</label>
            <input
              required
              value={form.default_gateway}
              onChange={(e) => setForm({ ...form, default_gateway: e.target.value })}
              placeholder="192.168.70.1"
              className="noc-input font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Description</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="noc-input"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="noc-btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="noc-btn-primary">
              {saving ? "Saving..." : editing ? "Save Changes" : "Create VLAN"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
