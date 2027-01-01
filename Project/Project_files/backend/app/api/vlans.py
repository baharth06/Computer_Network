"""VLAN management CRUD endpoints."""
from __future__ import annotations

import ipaddress
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.validators import validate_gateway_in_network, validate_ipv4_network
from app.database.session import get_db
from app.models.admin import Admin
from app.models.device import Device
from app.models.vlan import VLAN
from app.schemas.common import MessageResponse
from app.schemas.vlan import VLANCreate, VLANOut, VLANUpdate

router = APIRouter(prefix="/vlans", tags=["VLAN Management"])


def _to_vlan_out(vlan: VLAN, counts: dict[int, tuple[int, int]]) -> VLANOut:
    total, online = counts.get(vlan.vlan_id, (0, 0))
    prefix = ipaddress.IPv4Network(f"{vlan.network_address}/{vlan.subnet_mask}", strict=True).prefixlen
    return VLANOut(
        id=vlan.id,
        vlan_id=vlan.vlan_id,
        name=vlan.name,
        department=vlan.department,
        network_address=vlan.network_address,
        subnet_mask=vlan.subnet_mask,
        default_gateway=vlan.default_gateway,
        cidr=f"{vlan.network_address}/{prefix}",
        description=vlan.description,
        device_count=total,
        online_count=online,
        created_at=vlan.created_at,
        updated_at=vlan.updated_at,
    )


def _device_counts_by_vlan(db: Session) -> dict[int, tuple[int, int]]:
    rows = db.execute(
        select(Device.vlan_id, Device.monitoring_status, func.count(Device.id)).group_by(
            Device.vlan_id, Device.monitoring_status
        )
    ).all()
    totals: dict[int, list[int]] = {}
    for vlan_id, status_val, cnt in rows:
        entry = totals.setdefault(vlan_id, [0, 0])
        entry[0] += cnt
        if status_val in ("online", "degraded"):
            entry[1] += cnt
    return {k: (v[0], v[1]) for k, v in totals.items()}


@router.get("", response_model=List[VLANOut])
def list_vlans(
    department: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> List[VLANOut]:
    stmt = select(VLAN).order_by(VLAN.vlan_id)
    if department:
        stmt = stmt.where(func.lower(VLAN.department) == department.strip().lower())
    vlans = db.scalars(stmt).all()
    counts = _device_counts_by_vlan(db)
    return [_to_vlan_out(v, counts) for v in vlans]


@router.get("/{vlan_id}", response_model=VLANOut)
def get_vlan(
    vlan_id: int,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> VLANOut:
    vlan = db.scalar(select(VLAN).where(VLAN.vlan_id == vlan_id))
    if not vlan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"VLAN {vlan_id} not found.")
    return _to_vlan_out(vlan, _device_counts_by_vlan(db))


@router.post("", response_model=VLANOut, status_code=status.HTTP_201_CREATED)
def create_vlan(
    payload: VLANCreate,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> VLANOut:
    if db.scalar(select(VLAN).where(VLAN.vlan_id == payload.vlan_id)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"VLAN {payload.vlan_id} already exists.",
        )
    if db.scalar(select(VLAN).where(VLAN.network_address == payload.network_address)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Network address {payload.network_address} is already assigned to another VLAN.",
        )

    vlan = VLAN(**payload.model_dump())
    db.add(vlan)
    db.commit()
    db.refresh(vlan)
    return _to_vlan_out(vlan, {})


@router.put("/{vlan_id}", response_model=VLANOut)
def update_vlan(
    vlan_id: int,
    payload: VLANUpdate,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> VLANOut:
    vlan = db.scalar(select(VLAN).where(VLAN.vlan_id == vlan_id))
    if not vlan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"VLAN {vlan_id} not found.")

    data = payload.model_dump(exclude_unset=True)
    new_net = data.get("network_address", vlan.network_address)
    new_mask = data.get("subnet_mask", vlan.subnet_mask)
    new_gw = data.get("default_gateway", vlan.default_gateway)

    try:
        norm_net, norm_mask, _ = validate_ipv4_network(new_net, new_mask)
        norm_gw = validate_gateway_in_network(new_gw, norm_net, norm_mask)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    if norm_net != vlan.network_address:
        conflict = db.scalar(select(VLAN).where(VLAN.network_address == norm_net, VLAN.vlan_id != vlan_id))
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Network address {norm_net} is already assigned to VLAN {conflict.vlan_id}.",
            )

    vlan.network_address = norm_net
    vlan.subnet_mask = norm_mask
    vlan.default_gateway = norm_gw
    if "name" in data and data["name"] is not None:
        vlan.name = data["name"].strip()
    if "department" in data and data["department"] is not None:
        vlan.department = data["department"].strip()
    if "description" in data:
        vlan.description = data["description"]

    db.add(vlan)
    db.commit()
    db.refresh(vlan)
    return _to_vlan_out(vlan, _device_counts_by_vlan(db))


@router.delete("/{vlan_id}", response_model=MessageResponse)
def delete_vlan(
    vlan_id: int,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> MessageResponse:
    vlan = db.scalar(select(VLAN).where(VLAN.vlan_id == vlan_id))
    if not vlan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"VLAN {vlan_id} not found.")

    device_count = db.scalar(select(func.count(Device.id)).where(Device.vlan_id == vlan_id)) or 0
    if device_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot delete VLAN {vlan_id} while {device_count} device(s) are associated with it. "
                "Reassign or remove those devices first."
            ),
        )

    db.delete(vlan)
    db.commit()
    return MessageResponse(message=f"VLAN {vlan_id} deleted successfully.")
