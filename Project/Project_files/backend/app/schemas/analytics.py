"""Alert, topology, analytics, and settings Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

AlertSeverity = Literal["critical", "high", "medium", "low"]
AlertStatus = Literal["open", "resolved"]


class AlertOut(BaseModel):
    id: int
    device_id: Optional[int] = None
    device_name: Optional[str] = None
    title: str
    description: str
    severity: str
    status: str
    rule_name: str
    metric_value: Optional[float] = None
    threshold_value: Optional[float] = None
    data_source: str
    resolution_note: Optional[str] = None
    resolved_by: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AlertResolveRequest(BaseModel):
    resolution_note: Optional[str] = Field(default="Resolved by network administrator.", max_length=500)


class TopologyNodeOut(BaseModel):
    id: int
    name: str
    ip_address: str
    device_type: str
    hierarchy_layer: str
    department: str
    vlan_id: int
    location: str
    monitoring_status: str
    status_source: str
    last_latency_ms: Optional[float] = None


class TopologyLinkCreate(BaseModel):
    source_device_id: int = Field(..., ge=1)
    target_device_id: int = Field(..., ge=1)
    link_type: Literal["trunk", "access", "uplink", "mgmt"] = "trunk"
    bandwidth: str = Field(default="1 Gbps", min_length=2, max_length=32)
    vlan_tags: str = Field(default="All", min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=200)


class TopologyLinkOut(BaseModel):
    id: int
    source_device_id: int
    target_device_id: int
    link_type: str
    bandwidth: str
    vlan_tags: str
    description: Optional[str] = None
    is_manual: bool = True

    model_config = {"from_attributes": True}


class TopologyResponse(BaseModel):
    is_manually_configured: bool = True
    disclaimer: str
    nodes: list[TopologyNodeOut]
    links: list[TopologyLinkOut]


class PerformanceMetricOut(BaseModel):
    id: int
    data_source: str
    avg_latency_ms: Optional[float] = None
    packet_loss_pct: Optional[float] = None
    availability_pct: float
    throughput_mbps: Optional[float] = None
    online_devices: int
    total_devices: int
    recorded_at: datetime

    model_config = {"from_attributes": True}


class HealthFinding(BaseModel):
    rule_name: str
    severity: str
    summary: str
    reason: str
    device_name: Optional[str] = None
    metric_value: Optional[float] = None
    threshold_value: Optional[float] = None
    penalty: float


class HealthSummaryOut(BaseModel):
    score: int
    status: str  # Healthy | Degraded | Critical
    methodology: str
    active_thresholds: dict[str, float]
    findings: list[HealthFinding]


class AnalyticsResponse(BaseModel):
    data_source_filter: str
    has_live_metrics: bool
    has_demo_metrics: bool
    metrics: list[PerformanceMetricOut]
    health: HealthSummaryOut
    department_summary: list[dict]
    status_breakdown: dict[str, int]


class SystemSettingsOut(BaseModel):
    authorized_cidrs: str
    monitor_interval_seconds: int
    monitor_timeout_seconds: float
    monitor_ping_count: int
    background_monitor_enabled: bool
    latency_warning_ms: float
    latency_critical_ms: float
    packet_loss_warning_pct: float
    packet_loss_critical_pct: float
    updated_at: datetime

    model_config = {"from_attributes": True}


class SystemSettingsUpdate(BaseModel):
    authorized_cidrs: Optional[str] = Field(default=None, min_length=7, max_length=2000)
    monitor_interval_seconds: Optional[int] = Field(default=None, ge=10, le=86400)
    monitor_timeout_seconds: Optional[float] = Field(default=None, ge=0.2, le=10.0)
    monitor_ping_count: Optional[int] = Field(default=None, ge=1, le=5)
    background_monitor_enabled: Optional[bool] = None
    latency_warning_ms: Optional[float] = Field(default=None, ge=1.0, le=5000.0)
    latency_critical_ms: Optional[float] = Field(default=None, ge=2.0, le=10000.0)
    packet_loss_warning_pct: Optional[float] = Field(default=None, ge=0.1, le=100.0)
    packet_loss_critical_pct: Optional[float] = Field(default=None, ge=0.5, le=100.0)
