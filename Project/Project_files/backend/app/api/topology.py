"""Manually configured logical network topology API."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.database.session import get_db
from app.models.admin import Admin
from app.models.device import Device
from app.models.topology import TopologyLink
from app.schemas.analytics import TopologyLinkCreate, TopologyLinkOut, TopologyNodeOut, TopologyResponse
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/topology", tags=["Network Topology"])


@router.get("", response_model=TopologyResponse)
def get_topology(
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> TopologyResponse:
    devices = db.scalars(select(Device).order_by(Device.hierarchy_layer, Device.vlan_id, Device.name)).all()
    links = db.scalars(select(TopologyLink).order_by(TopologyLink.id)).all()

    nodes = [
        TopologyNodeOut(
            id=d.id,
            name=d.name,
            ip_address=d.ip_address,
            device_type=d.device_type,
            hierarchy_layer=d.hierarchy_layer,
            department=d.department,
            vlan_id=d.vlan_id,
            location=d.location,
            monitoring_status=d.monitoring_status,
            status_source=d.status_source,
            last_latency_ms=d.last_latency_ms,
        )
        for d in devices
    ]
    return TopologyResponse(
        is_manually_configured=True,
        disclaimer=(
            "This logical campus topology is manually configured and maintained in the database. "
            "It is not automatically discovered via LLDP/CDP/SNMP."
        ),
        nodes=nodes,
        links=[TopologyLinkOut.model_validate(link) for link in links],
    )


@router.post("/links", response_model=TopologyLinkOut, status_code=status.HTTP_201_CREATED)
def create_link(
    payload: TopologyLinkCreate,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> TopologyLinkOut:
    if payload.source_device_id == payload.target_device_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Source and target devices must be different.",
        )
    src = db.get(Device, payload.source_device_id)
    dst = db.get(Device, payload.target_device_id)
    if not src or not dst:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source or target device not found.")

    existing = db.scalar(
        select(TopologyLink).where(
            or_(
                (TopologyLink.source_device_id == payload.source_device_id)
                & (TopologyLink.target_device_id == payload.target_device_id),
                (TopologyLink.source_device_id == payload.target_device_id)
                & (TopologyLink.target_device_id == payload.source_device_id),
            )
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A logical link between these two devices already exists.",
        )

    link = TopologyLink(**payload.model_dump(), is_manual=True)
    db.add(link)
    db.commit()
    db.refresh(link)
    return TopologyLinkOut.model_validate(link)


@router.delete("/links/{link_id}", response_model=MessageResponse)
def delete_link(
    link_id: int,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> MessageResponse:
    link = db.get(TopologyLink, link_id)
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topology link not found.")
    db.delete(link)
    db.commit()
    return MessageResponse(message="Topology link removed.")
