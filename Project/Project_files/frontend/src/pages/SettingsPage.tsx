import { useEffect, useState, type FormEvent } from "react";
import { KeyRound, Save, Shield } from "lucide-react";
import { LoadingSpinner } from "../components/UiPrimitives";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import type { SystemSettings } from "../types";

export function SettingsPage() {
  const { notify } = useToast();
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [pwSaving, setPwSaving] = useState(false);

  useEffect(() => {
    api
      .getSettings()
      .then(setSettings)
      .catch((err) => notify("error", err instanceof Error ? err.message : "Failed to load settings."))
      .finally(() => setLoading(false));
  }, [notify]);

  const handleSaveSettings = async (e: FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setSaving(true);
    try {
      const updated = await api.updateSettings({
        authorized_cidrs: settings.authorized_cidrs,
        monitor_interval_seconds: Number(settings.monitor_interval_seconds),
        monitor_timeout_seconds: Number(settings.monitor_timeout_seconds),
        monitor_ping_count: Number(settings.monitor_ping_count),
        background_monitor_enabled: settings.background_monitor_enabled,
        latency_warning_ms: Number(settings.latency_warning_ms),
        latency_critical_ms: Number(settings.latency_critical_ms),
        packet_loss_warning_pct: Number(settings.packet_loss_warning_pct),
        packet_loss_critical_pct: Number(settings.packet_loss_critical_pct),
      });
      setSettings(updated);
      notify("success", "Monitoring and threshold settings saved.");
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to update settings.");
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (e: FormEvent) => {
    e.preventDefault();
    setPwSaving(true);
    try {
      await api.changePassword(currentPassword, newPassword);
      setCurrentPassword("");
      setNewPassword("");
      notify("success", "Administrator password updated successfully.");
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Password change failed.");
    } finally {
      setPwSaving(false);
    }
  };

  if (loading || !settings) return <LoadingSpinner label="Loading system settings..." />;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">System &amp; Security Settings</h2>
        <p className="text-sm text-slate-500">
          Configure authorized monitoring ranges, probe intervals, rule-based thresholds, and administrator password.
        </p>
      </div>

      <form onSubmit={handleSaveSettings} className="noc-card space-y-5 p-6">
        <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
          <Shield className="h-4 w-4 text-blue-600" />
          <h3 className="text-sm font-bold text-slate-900">Monitoring Boundaries &amp; Rule Thresholds</h3>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">
            Authorized Monitoring CIDR Ranges (comma-separated)
          </label>
          <textarea
            rows={2}
            value={settings.authorized_cidrs}
            onChange={(e) => setSettings({ ...settings, authorized_cidrs: e.target.value })}
            className="noc-input font-mono text-xs"
          />
          <p className="mt-1 text-[11px] text-slate-500">
            Only IPv4 addresses inside these ranges may be probed. Prefix lengths narrower than /8 are enforced.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Interval (seconds)</label>
            <input
              type="number"
              min={10}
              max={86400}
              value={settings.monitor_interval_seconds}
              onChange={(e) => setSettings({ ...settings, monitor_interval_seconds: Number(e.target.value) })}
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Timeout (seconds)</label>
            <input
              type="number"
              step={0.1}
              min={0.2}
              max={10}
              value={settings.monitor_timeout_seconds}
              onChange={(e) => setSettings({ ...settings, monitor_timeout_seconds: Number(e.target.value) })}
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">ICMP Ping Count</label>
            <input
              type="number"
              min={1}
              max={5}
              value={settings.monitor_ping_count}
              onChange={(e) => setSettings({ ...settings, monitor_ping_count: Number(e.target.value) })}
              className="noc-input"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Latency Warning (ms)</label>
            <input
              type="number"
              step={0.5}
              value={settings.latency_warning_ms}
              onChange={(e) => setSettings({ ...settings, latency_warning_ms: Number(e.target.value) })}
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Latency Critical (ms)</label>
            <input
              type="number"
              step={0.5}
              value={settings.latency_critical_ms}
              onChange={(e) => setSettings({ ...settings, latency_critical_ms: Number(e.target.value) })}
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Loss Warning (%)</label>
            <input
              type="number"
              step={0.5}
              value={settings.packet_loss_warning_pct}
              onChange={(e) => setSettings({ ...settings, packet_loss_warning_pct: Number(e.target.value) })}
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Loss Critical (%)</label>
            <input
              type="number"
              step={0.5}
              value={settings.packet_loss_critical_pct}
              onChange={(e) => setSettings({ ...settings, packet_loss_critical_pct: Number(e.target.value) })}
              className="noc-input"
            />
          </div>
        </div>

        <label className="flex items-center gap-2.5 text-xs font-medium text-slate-700">
          <input
            type="checkbox"
            checked={settings.background_monitor_enabled}
            onChange={(e) => setSettings({ ...settings, background_monitor_enabled: e.target.checked })}
            className="h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
          />
          Enable periodic background monitoring loop (only effective when backend scheduler is active)
        </label>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="noc-btn-primary">
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Configuration"}
          </button>
        </div>
      </form>

      <form onSubmit={handlePasswordChange} className="noc-card space-y-4 p-6">
        <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
          <KeyRound className="h-4 w-4 text-blue-600" />
          <h3 className="text-sm font-bold text-slate-900">Change Administrator Password</h3>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="noc-input"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">New Password (min 8 chars)</label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="noc-input"
            />
          </div>
        </div>
        <div className="flex justify-end">
          <button type="submit" disabled={pwSaving} className="noc-btn-secondary">
            {pwSaving ? "Updating..." : "Update Password"}
          </button>
        </div>
      </form>
    </div>
  );
}
