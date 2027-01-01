"""Device inventory CRUD endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.validators import validate_ip_in_vlan
from app.database.session import get_db
from app.models.admin import Admin
from app.models.device import Device
from app.models.vlan import VLAN
from app.schemas.common import MessageResponse
from app.schemas.device import DeviceCreate, DeviceOut, DeviceUpdate

router = APIRouter(prefix="/devices", tags=["Device Management"])


def _to_device_out(dev: Device, vlan_names: dict[int, str]) -> DeviceOut:
    return DeviceOut(
        id=dev.id,
        name=dev.name,
        ip_address=dev.ip_address,
        mac_address=dev.mac_address,
        device_type=dev.device_type,
        hierarchy_layer=dev.hierarchy_layer,
        department=dev.department,
        vlan_id=dev.vlan_id,
        vlan_name=vlan_names.get(dev.vlan_id),
        location=dev.location,
        monitoring_status=dev.monitoring_status,
        status_source=dev.status_source,
        tcp_port=dev.tcp_port,
        last_latency_ms=dev.last_latency_ms,
        last_packet_loss_pct=dev.last_packet_loss_pct,
        last_checked_at=dev.last_checked_at,
        notes=dev.notes,
        created_at=dev.created_at,
        updated_at=dev.updated_at,
    )


def _check_vlan_and_ip(db: Session, vlan_id: int, ip_address: str) -> VLAN:
    vlan = db.scalar(select(VLAN).where(VLAN.vlan_id == vlan_id))
    if not vlan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Referenced VLAN {vlan_id} does not exist.",
        )
    if not validate_ip_in_vlan(ip_address, vlan.network_address, vlan.subnet_mask):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"IP address {ip_address} is not a usable host inside VLAN {vlan.vlan_id} "
                f"({vlan.network_address}/{vlan.subnet_mask})."
            ),
        )
    return vlan


@router.get("", response_model=List[DeviceOut])
def list_devices(
    search: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    vlan_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    device_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> List[DeviceOut]:
    stmt = select(Device).order_by(Device.vlan_id, Device.name)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Device.name.ilike(pattern),
                Device.ip_address.ilike(pattern),
                Device.mac_address.ilike(pattern),
                Device.location.ilike(pattern),
            )
        )
    if department:
        stmt = stmt.where(func.lower(Device.department) == department.strip().lower())
    if vlan_id is not None:
        stmt = stmt.where(Device.vlan_id == vlan_id)
    if status_filter:
        stmt = stmt.where(func.lower(Device.monitoring_status) == status_filter.strip().lower())
    if device_type:
        stmt = stmt.where(func.lower(Device.device_type) == device_type.strip().lower())

    devices = db.scalars(stmt).all()
    vlan_names = {v.vlan_id: v.name for v in db.scalars(select(VLAN)).all()}
    return [_to_device_out(d, vlan_names) for d in devices]


@router.get("/{device_id}", response_model=DeviceOut)
def get_device(
    device_id: int,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> DeviceOut:
    dev = db.get(Device, device_id)
    if not dev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    vlan = db.scalar(select(VLAN).where(VLAN.vlan_id == dev.vlan_id))
    return _to_device_out(dev, {dev.vlan_id: vlan.name} if vlan else {})


@router.post("", response_model=DeviceOut, status_code=status.HTTP_201_CREATED)
def create_device(
    payload: DeviceCreate,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> DeviceOut:
    vlan = _check_vlan_and_ip(db, payload.vlan_id, payload.ip_address)

    if db.scalar(select(Device).where(func.lower(Device.name) == payload.name.lower())):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Device name '{payload.name}' already exists.")
    if db.scalar(select(Device).where(Device.ip_address == payload.ip_address)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"IP address '{payload.ip_address}' is already registered.")
    if db.scalar(select(Device).where(Device.mac_address == payload.mac_address)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"MAC address '{payload.mac_address}' is already registered.")

    dev = Device(**payload.model_dump(), status_source="manual")
    db.add(dev)
    db.commit()
    db.refresh(dev)
    return _to_device_out(dev, {vlan.vlan_id: vlan.name})


@router.put("/{device_id}", response_model=DeviceOut)
def update_device(
    device_id: int,
    payload: DeviceUpdate,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> DeviceOut:
    dev = db.get(Device, device_id)
    if not dev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")

    data = payload.model_dump(exclude_unset=True)
    target_vlan_id = data.get("vlan_id", dev.vlan_id)
    target_ip = data.get("ip_address", dev.ip_address)
    vlan = _check_vlan_and_ip(db, target_vlan_id, target_ip)

    if "name" in data and data["name"]:
        conflict = db.scalar(
            select(Device).where(func.lower(Device.name) == data["name"].strip().lower(), Device.id != device_id)
        )
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Device name '{data['name']}' already exists.")
        data["name"] = data["name"].strip()

    if "ip_address" in data and data["ip_address"]:
        conflict = db.scalar(select(Device).where(Device.ip_address == data["ip_address"], Device.id != device_id))
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"IP address '{data['ip_address']}' already exists.")

    if "mac_address" in data and data["mac_address"]:
        conflict = db.scalar(select(Device).where(Device.mac_address == data["mac_address"], Device.id != device_id))
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"MAC address '{data['mac_address']}' already exists.")

    for key, val in data.items():
        setattr(dev, key, val)

    db.add(dev)
    db.commit()
    db.refresh(dev)
    return _to_device_out(dev, {vlan.vlan_id: vlan.name})


@router.delete("/{device_id}", response_model=MessageResponse)
def delete_device(
    device_id: int,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> MessageResponse:
    dev = db.get(Device, device_id)
    if not dev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    db.delete(dev)
    db.commit()
    return MessageResponse(message=f"Device '{dev.name}' deleted successfully.")
