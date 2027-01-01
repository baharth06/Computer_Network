"""Device Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.core.validators import validate_ipv4_address, validate_mac_address

HierarchyLayer = Literal["core", "distribution", "access", "server", "management", "endpoint"]
MonitoringStatus = Literal["online", "offline", "degraded", "unknown"]


class DeviceBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    ip_address: str = Field(..., min_length=7, max_length=45)
    mac_address: str = Field(..., min_length=11, max_length=17)
    device_type: str = Field(..., min_length=2, max_length=50)
    hierarchy_layer: HierarchyLayer = "endpoint"
    department: str = Field(..., min_length=2, max_length=80)
    vlan_id: int = Field(..., ge=1, le=4094)
    location: str = Field(..., min_length=2, max_length=120)
    tcp_port: Optional[int] = Field(default=None, ge=1, le=65535)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("name", "device_type", "department", "location")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: str) -> str:
        return validate_ipv4_address(v)

    @field_validator("mac_address")
    @classmethod
    def check_mac(cls, v: str) -> str:
        return validate_mac_address(v)


class DeviceCreate(DeviceBase):
    monitoring_status: MonitoringStatus = "unknown"


class DeviceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    ip_address: Optional[str] = Field(default=None, min_length=7, max_length=45)
    mac_address: Optional[str] = Field(default=None, min_length=11, max_length=17)
    device_type: Optional[str] = Field(default=None, min_length=2, max_length=50)
    hierarchy_layer: Optional[HierarchyLayer] = None
    department: Optional[str] = Field(default=None, min_length=2, max_length=80)
    vlan_id: Optional[int] = Field(default=None, ge=1, le=4094)
    location: Optional[str] = Field(default=None, min_length=2, max_length=120)
    monitoring_status: Optional[MonitoringStatus] = None
    tcp_port: Optional[int] = Field(default=None, ge=1, le=65535)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: Optional[str]) -> Optional[str]:
        return validate_ipv4_address(v) if v is not None else None

    @field_validator("mac_address")
    @classmethod
    def check_mac(cls, v: Optional[str]) -> Optional[str]:
        return validate_mac_address(v) if v is not None else None


class DeviceOut(BaseModel):
    id: int
    name: str
    ip_address: str
    mac_address: str
    device_type: str
    hierarchy_layer: str
    department: str
    vlan_id: int
    vlan_name: Optional[str] = None
    location: str
    monitoring_status: str
    status_source: str
    tcp_port: Optional[int] = None
    last_latency_ms: Optional[float] = None
    last_packet_loss_pct: Optional[float] = None
    last_checked_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
