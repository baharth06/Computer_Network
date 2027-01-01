"""VLAN Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from app.core.validators import validate_gateway_in_network, validate_ipv4_network


class VLANBase(BaseModel):
    vlan_id: int = Field(..., ge=1, le=4094)
    name: str = Field(..., min_length=2, max_length=80)
    department: str = Field(..., min_length=2, max_length=80)
    network_address: str = Field(..., min_length=7, max_length=45)
    subnet_mask: str = Field(default="255.255.255.0", min_length=7, max_length=45)
    default_gateway: str = Field(..., min_length=7, max_length=45)
    description: Optional[str] = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_network_fields(self) -> "VLANBase":
        net_addr, mask, _ = validate_ipv4_network(self.network_address, self.subnet_mask)
        gw = validate_gateway_in_network(self.default_gateway, net_addr, mask)
        self.network_address = net_addr
        self.subnet_mask = mask
        self.default_gateway = gw
        self.name = self.name.strip()
        self.department = self.department.strip()
        return self


class VLANCreate(VLANBase):
    pass


class VLANUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    department: Optional[str] = Field(default=None, min_length=2, max_length=80)
    network_address: Optional[str] = Field(default=None, min_length=7, max_length=45)
    subnet_mask: Optional[str] = Field(default=None, min_length=7, max_length=45)
    default_gateway: Optional[str] = Field(default=None, min_length=7, max_length=45)
    description: Optional[str] = Field(default=None, max_length=500)


class VLANOut(BaseModel):
    id: int
    vlan_id: int
    name: str
    department: str
    network_address: str
    subnet_mask: str
    default_gateway: str
    cidr: str
    description: Optional[str] = None
    device_count: int = 0
    online_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
