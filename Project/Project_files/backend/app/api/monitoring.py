"""Restricted monitoring API endpoints (live checks & demo cycles)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.database.session import get_db
from app.models.admin import Admin
from app.models.device import Device
from app.models.monitoring import MonitoringRecord
from app.monitoring.engine import perform_icmp_ping, perform_tcp_check
from app.schemas.monitoring import (
    AdHocMonitorResult,
    BatchMonitorSummary,
    MonitorDeviceRequest,
    MonitoringRecordOut,
    MonitorTargetRequest,
)
from app.services.monitoring_service import (
    get_system_settings,
    run_batch_live_check,
    run_demo_monitoring_cycle,
    run_live_check_for_device,
)

router = APIRouter(prefix="/monitoring", tags=["Network Monitoring"])


def _to_record_out(rec: MonitoringRecord, dev_names: dict[int, str]) -> MonitoringRecordOut:
    return MonitoringRecordOut(
        id=rec.id,
        device_id=rec.device_id,
        device_name=dev_names.get(rec.device_id),
        target_ip=rec.target_ip,
        check_type=rec.check_type,
        data_source=rec.data_source,
        target_port=rec.target_port,
        is_reachable=rec.is_reachable,
        latency_ms=rec.latency_ms,
        packet_loss_pct=rec.packet_loss_pct,
        status_label=rec.status_label,
        error_message=rec.error_message,
        checked_at=rec.checked_at,
    )


@router.get("/history", response_model=List[MonitoringRecordOut])
def get_monitoring_history(
    device_id: Optional[int] = Query(default=None),
    data_source: Optional[str] = Query(default=None, pattern="^(live|demo)$"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> List[MonitoringRecordOut]:
    stmt = select(MonitoringRecord).order_by(MonitoringRecord.checked_at.desc()).limit(limit)
    if device_id is not None:
        stmt = stmt.where(MonitoringRecord.device_id == device_id)
    if data_source:
        stmt = stmt.where(MonitoringRecord.data_source == data_source)
    records = db.scalars(stmt).all()
    dev_names = {d.id: d.name for d in db.scalars(select(Device)).all()}
    return [_to_record_out(r, dev_names) for r in records]


@router.post("/devices/{device_id}/check", response_model=MonitoringRecordOut)
def check_single_device(
    device_id: int,
    payload: MonitorDeviceRequest,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> MonitoringRecordOut:
    dev = db.get(Device, device_id)
    if not dev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    rec, _ = run_live_check_for_device(db, dev, check_type=payload.check_type, port=payload.port)
    return _to_record_out(rec, {dev.id: dev.name})


@router.post("/run-live", response_model=BatchMonitorSummary)
def run_all_live_checks(
    check_type: str = Query(default="icmp", pattern="^(icmp|tcp)$"),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> BatchMonitorSummary:
    summary = run_batch_live_check(db, check_type=check_type)
    dev_names = {d.id: d.name for d in db.scalars(select(Device)).all()}
    return BatchMonitorSummary(
        checked_count=summary["checked_count"],
        online_count=summary["online_count"],
        degraded_count=summary["degraded_count"],
        offline_count=summary["offline_count"],
        blocked_count=summary["blocked_count"],
        alerts_created=summary["alerts_created"],
        data_source="live",
        records=[_to_record_out(r, dev_names) for r in summary["records"]],
    )


@router.post("/run-demo", response_model=BatchMonitorSummary)
def run_demo_checks(
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> BatchMonitorSummary:
    summary = run_demo_monitoring_cycle(db)
    dev_names = {d.id: d.name for d in db.scalars(select(Device)).all()}
    return BatchMonitorSummary(
        checked_count=summary["checked_count"],
        online_count=summary["online_count"],
        degraded_count=summary["degraded_count"],
        offline_count=summary["offline_count"],
        blocked_count=0,
        alerts_created=summary["alerts_created"],
        data_source="demo",
        records=[_to_record_out(r, dev_names) for r in summary["records"]],
    )


@router.post("/check-target", response_model=AdHocMonitorResult)
def check_authorized_target(
    payload: MonitorTargetRequest,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> AdHocMonitorResult:
    cfg = get_system_settings(db)
    cidrs = [c.strip() for c in cfg.authorized_cidrs.split(",") if c.strip()]

    if payload.check_type == "tcp":
        outcome = perform_tcp_check(
            target_ip=payload.target_ip,
            port=payload.port or 80,
            authorized_cidrs=cidrs,
            timeout_seconds=cfg.monitor_timeout_seconds,
            latency_warning_ms=cfg.latency_warning_ms,
        )
    else:
        outcome = perform_icmp_ping(
            target_ip=payload.target_ip,
            authorized_cidrs=cidrs,
            count=cfg.monitor_ping_count,
            timeout_seconds=cfg.monitor_timeout_seconds,
            latency_warning_ms=cfg.latency_warning_ms,
            packet_loss_warning_pct=cfg.packet_loss_warning_pct,
        )

    if not outcome.authorized:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=outcome.error_message or "Target IP is not authorized for monitoring.",
        )

    return AdHocMonitorResult(
        target_ip=outcome.target_ip,
        check_type=outcome.check_type,
        target_port=outcome.target_port,
        authorized=outcome.authorized,
        is_reachable=outcome.is_reachable,
        latency_ms=outcome.latency_ms,
        packet_loss_pct=outcome.packet_loss_pct,
        status_label=outcome.status_label,
        error_message=outcome.error_message,
        checked_at=datetime.now(timezone.utc),
        data_source="live",
    )
