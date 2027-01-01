export type HierarchyLayer = "core" | "distribution" | "access" | "server" | "management" | "endpoint";
export type MonitoringStatus = "online" | "offline" | "degraded" | "unknown";
export type AlertSeverity = "critical" | "high" | "medium" | "low";
export type AlertStatus = "open" | "resolved";
export type DataSource = "live" | "demo" | "manual";

export interface AdminUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  admin: AdminUser;
}

export interface Vlan {
  id: number;
  vlan_id: number;
  name: string;
  department: string;
  network_address: string;
  subnet_mask: string;
  default_gateway: string;
  cidr: string;
  description: string | null;
  device_count: number;
  online_count: number;
  created_at: string;
  updated_at: string;
}

export interface Device {
  id: number;
  name: string;
  ip_address: string;
  mac_address: string;
  device_type: string;
  hierarchy_layer: HierarchyLayer;
  department: string;
  vlan_id: number;
  vlan_name: string | null;
  location: string;
  monitoring_status: MonitoringStatus;
  status_source: DataSource;
  tcp_port: number | null;
  last_latency_ms: number | null;
  last_packet_loss_pct: number | null;
  last_checked_at: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface MonitoringRecord {
  id: number;
  device_id: number;
  device_name: string | null;
  target_ip: string;
  check_type: "icmp" | "tcp" | "demo";
  data_source: "live" | "demo";
  target_port: number | null;
  is_reachable: boolean;
  latency_ms: number | null;
  packet_loss_pct: number | null;
  status_label: "online" | "offline" | "degraded" | "blocked";
  error_message: string | null;
  checked_at: string;
}

export interface BatchMonitorSummary {
  checked_count: number;
  online_count: number;
  degraded_count: number;
  offline_count: number;
  blocked_count: number;
  alerts_created: number;
  data_source: "live" | "demo";
  records: MonitoringRecord[];
}

export interface AdHocMonitorResult {
  target_ip: string;
  check_type: string;
  target_port: number | null;
  authorized: boolean;
  is_reachable: boolean;
  latency_ms: number | null;
  packet_loss_pct: number | null;
  status_label: string;
  error_message: string | null;
  checked_at: string;
  data_source: "live";
}

export interface AlertItem {
  id: number;
  device_id: number | null;
  device_name: string | null;
  title: string;
  description: string;
  severity: AlertSeverity;
  status: AlertStatus;
  rule_name: string;
  metric_value: number | null;
  threshold_value: number | null;
  data_source: "live" | "demo";
  resolution_note: string | null;
  resolved_by: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface TopologyNode {
  id: number;
  name: string;
  ip_address: string;
  device_type: string;
  hierarchy_layer: HierarchyLayer;
  department: string;
  vlan_id: number;
  location: string;
  monitoring_status: MonitoringStatus;
  status_source: DataSource;
  last_latency_ms: number | null;
}

export interface TopologyLink {
  id: number;
  source_device_id: number;
  target_device_id: number;
  link_type: "trunk" | "access" | "uplink" | "mgmt";
  bandwidth: string;
  vlan_tags: string;
  description: string | null;
  is_manual: boolean;
}

export interface TopologyResponse {
  is_manually_configured: boolean;
  disclaimer: string;
  nodes: TopologyNode[];
  links: TopologyLink[];
}

export interface PerformanceMetric {
  id: number;
  data_source: "live" | "demo";
  avg_latency_ms: number | null;
  packet_loss_pct: number | null;
  availability_pct: number;
  throughput_mbps: number | null;
  online_devices: number;
  total_devices: number;
  recorded_at: string;
}

export interface HealthFinding {
  rule_name: string;
  severity: AlertSeverity;
  summary: string;
  reason: string;
  device_name: string | null;
  metric_value: number | null;
  threshold_value: number | null;
  penalty: number;
}

export interface HealthSummary {
  score: number;
  status: "Healthy" | "Degraded" | "Critical";
  methodology: string;
  active_thresholds: Record<string, number>;
  findings: HealthFinding[];
}

export interface DashboardSummary {
  totals: {
    total_devices: number;
    online_devices: number;
    offline_devices: number;
    degraded_devices: number;
    total_vlans: number;
    open_alerts: number;
  };
  metrics_summary: {
    avg_latency_ms: number | null;
    packet_loss_pct: number | null;
    has_live_data: boolean;
    has_demo_data: boolean;
  };
  health: HealthSummary;
  traffic_trends: PerformanceMetric[];
  vlan_breakdown: Array<{
    vlan_id: number;
    name: string;
    department: string;
    total: number;
    online: number;
    offline: number;
  }>;
  recent_alerts: AlertItem[];
  recent_monitoring: Array<{
    id: number;
    device_id: number;
    device_name: string | null;
    target_ip: string;
    check_type: string;
    data_source: "live" | "demo";
    is_reachable: boolean;
    latency_ms: number | null;
    packet_loss_pct: number | null;
    status_label: string;
    checked_at: string;
  }>;
}

export interface AnalyticsResponse {
  data_source_filter: string;
  has_live_metrics: boolean;
  has_demo_metrics: boolean;
  metrics: PerformanceMetric[];
  health: HealthSummary;
  department_summary: Array<{
    department: string;
    total: number;
    online: number;
    degraded: number;
    offline: number;
    avg_latency_ms: number | null;
  }>;
  status_breakdown: Record<string, number>;
}

export interface SystemSettings {
  authorized_cidrs: string;
  monitor_interval_seconds: number;
  monitor_timeout_seconds: number;
  monitor_ping_count: number;
  background_monitor_enabled: boolean;
  latency_warning_ms: number;
  latency_critical_ms: number;
  packet_loss_warning_pct: number;
  packet_loss_critical_pct: number;
  updated_at: string;
}
