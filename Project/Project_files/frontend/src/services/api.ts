import type {
  AdHocMonitorResult,
  AdminUser,
  AlertItem,
  AnalyticsResponse,
  BatchMonitorSummary,
  DashboardSummary,
  Device,
  MonitoringRecord,
  SystemSettings,
  TokenResponse,
  TopologyLink,
  TopologyResponse,
  Vlan,
} from "../types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
const TOKEN_KEY = "cnms_auth_token";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

let unauthorizedHandler: (() => void) | null = null;
export function registerUnauthorizedHandler(cb: (() => void) | null): void {
  unauthorizedHandler = cb;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && path !== "/api/auth/login") {
    unauthorizedHandler?.();
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) {
        detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // keep default message
    }
    throw new ApiError(detail, response.status);
  }

  return response.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | number | undefined | null>): string {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && String(v).trim() !== "") {
      qs.set(k, String(v));
    }
  });
  const s = qs.toString();
  return s ? `?${s}` : "";
}

export const api = {
  // Auth
  login: (username: string, password: string) =>
    request<TokenResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  getMe: () => request<AdminUser>("/api/auth/me"),
  changePassword: (current_password: string, new_password: string) =>
    request<{ message: string }>("/api/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password, new_password }),
    }),

  // Dashboard
  getDashboardSummary: () => request<DashboardSummary>("/api/dashboard/summary"),

  // VLANs
  getVlans: (department?: string) => request<Vlan[]>(`/api/vlans${buildQuery({ department })}`),
  createVlan: (payload: {
    vlan_id: number;
    name: string;
    department: string;
    network_address: string;
    subnet_mask: string;
    default_gateway: string;
    description?: string;
  }) => request<Vlan>("/api/vlans", { method: "POST", body: JSON.stringify(payload) }),
  updateVlan: (
    vlanId: number,
    payload: Partial<{
      name: string;
      department: string;
      network_address: string;
      subnet_mask: string;
      default_gateway: string;
      description: string;
    }>
  ) => request<Vlan>(`/api/vlans/${vlanId}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteVlan: (vlanId: number) => request<{ message: string }>(`/api/vlans/${vlanId}`, { method: "DELETE" }),

  // Devices
  getDevices: (filters?: {
    search?: string;
    department?: string;
    vlan_id?: number | string;
    status?: string;
    device_type?: string;
  }) => request<Device[]>(`/api/devices${buildQuery(filters ?? {})}`),
  createDevice: (payload: Record<string, unknown>) =>
    request<Device>("/api/devices", { method: "POST", body: JSON.stringify(payload) }),
  updateDevice: (id: number, payload: Record<string, unknown>) =>
    request<Device>(`/api/devices/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteDevice: (id: number) => request<{ message: string }>(`/api/devices/${id}`, { method: "DELETE" }),

  // Monitoring
  getMonitoringHistory: (filters?: { device_id?: number; data_source?: string; limit?: number }) =>
    request<MonitoringRecord[]>(`/api/monitoring/history${buildQuery(filters ?? {})}`),
  checkDevice: (deviceId: number, check_type: "icmp" | "tcp", port?: number | null) =>
    request<MonitoringRecord>(`/api/monitoring/devices/${deviceId}/check`, {
      method: "POST",
      body: JSON.stringify({ check_type, port: port ?? undefined }),
    }),
  runLiveBatch: (checkType: "icmp" | "tcp" = "icmp") =>
    request<BatchMonitorSummary>(`/api/monitoring/run-live${buildQuery({ check_type: checkType })}`, {
      method: "POST",
    }),
  runDemoBatch: () => request<BatchMonitorSummary>("/api/monitoring/run-demo", { method: "POST" }),
  checkAuthorizedTarget: (payload: { target_ip: string; check_type: "icmp" | "tcp"; port?: number }) =>
    request<AdHocMonitorResult>("/api/monitoring/check-target", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Topology
  getTopology: () => request<TopologyResponse>("/api/topology"),
  createTopologyLink: (payload: {
    source_device_id: number;
    target_device_id: number;
    link_type: "trunk" | "access" | "uplink" | "mgmt";
    bandwidth: string;
    vlan_tags: string;
    description?: string;
  }) => request<TopologyLink>("/api/topology/links", { method: "POST", body: JSON.stringify(payload) }),
  deleteTopologyLink: (id: number) =>
    request<{ message: string }>(`/api/topology/links/${id}`, { method: "DELETE" }),

  // Analytics
  getAnalytics: (dataSource: "all" | "live" | "demo" = "all", limit = 30) =>
    request<AnalyticsResponse>(`/api/analytics${buildQuery({ data_source: dataSource, limit })}`),

  // Alerts
  getAlerts: (filters?: { severity?: string; status?: string; data_source?: string }) =>
    request<AlertItem[]>(`/api/alerts${buildQuery(filters ?? {})}`),
  resolveAlert: (id: number, resolution_note: string) =>
    request<AlertItem>(`/api/alerts/${id}/resolve`, {
      method: "POST",
      body: JSON.stringify({ resolution_note }),
    }),

  // Reports (returns CSV blob)
  downloadReport: async (reportType: string): Promise<{ filename: string; blob: Blob }> => {
    const token = getStoredToken();
    const response = await fetch(`${API_BASE}/api/reports/${reportType}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) {
      let detail = `Failed to download report (${response.status})`;
      try {
        const data = await response.json();
        if (data?.detail) detail = data.detail;
      } catch {
        // ignore
      }
      throw new ApiError(detail, response.status);
    }
    const disposition = response.headers.get("Content-Disposition") ?? "";
    const match = disposition.match(/filename="?([^"]+)"?/i);
    const filename = match?.[1] ?? `campus_${reportType}.csv`;
    return { filename, blob: await response.blob() };
  },

  // Settings
  getSettings: () => request<SystemSettings>("/api/settings"),
  updateSettings: (payload: Partial<SystemSettings>) =>
    request<SystemSettings>("/api/settings", { method: "PUT", body: JSON.stringify(payload) }),
};
