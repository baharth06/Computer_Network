"""Monitoring schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.core.validators import validate_ipv4_address


class MonitorDeviceRequest(BaseModel):
    check_type: Literal["icmp", "tcp"] = "icmp"
    port: Optional[int] = Field(default=None, ge=1, le=65535)


class MonitorTargetRequest(BaseModel):
    target_ip: str = Field(..., min_length=7, max_length=45)
    check_type: Literal["icmp", "tcp"] = "icmp"
    port: Optional[int] = Field(default=80, ge=1, le=65535)

    @field_validator("target_ip")
    @classmethod
    def check_ip(cls, v: str) -> str:
        return validate_ipv4_address(v)


class MonitoringRecordOut(BaseModel):
    id: int
    device_id: int
    device_name: Optional[str] = None
    target_ip: str
    check_type: str
    data_source: str
    target_port: Optional[int] = None
    is_reachable: bool
    latency_ms: Optional[float] = None
    packet_loss_pct: Optional[float] = None
    status_label: str
    error_message: Optional[str] = None
    checked_at: datetime

    model_config = {"from_attributes": True}


class AdHocMonitorResult(BaseModel):
    target_ip: str
    check_type: str
    target_port: Optional[int] = None
    authorized: bool
    is_reachable: bool
    latency_ms: Optional[float] = None
    packet_loss_pct: Optional[float] = None
    status_label: str
    error_message: Optional[str] = None
    checked_at: datetime
    data_source: str = "live"


class BatchMonitorSummary(BaseModel):
    checked_count: int
    online_count: int
    degraded_count: int
    offline_count: int
    blocked_count: int
    alerts_created: int
    data_source: str
    records: list[MonitoringRecordOut]
