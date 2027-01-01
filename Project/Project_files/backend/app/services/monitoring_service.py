"""Monitoring orchestration service separating live checks from demo telemetry."""
from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.device import Device
from app.models.monitoring import MonitoringRecord, PerformanceMetric
from app.models.settings import SystemSetting
from app.monitoring.engine import CheckOutcome, perform_icmp_ping, perform_tcp_check
from app.services.alert_service import evaluate_record_for_alerts


def get_system_settings(db: Session) -> SystemSetting:
    cfg = db.get(SystemSetting, 1)
    if not cfg:
        raise AppError("System settings are not initialized.", status_code=500)
    return cfg


def _authorized_cidrs(cfg: SystemSetting) -> List[str]:
    return [c.strip() for c in cfg.authorized_cidrs.split(",") if c.strip()]


def run_live_check_for_device(
    db: Session,
    device: Device,
    check_type: str = "icmp",
    port: Optional[int] = None,
) -> tuple[MonitoringRecord, int]:
    cfg = get_system_settings(db)
    cidrs = _authorized_cidrs(cfg)

    if check_type == "tcp":
        target_port = port or device.tcp_port or 80
        outcome: CheckOutcome = perform_tcp_check(
            target_ip=device.ip_address,
            port=target_port,
            authorized_cidrs=cidrs,
            timeout_seconds=cfg.monitor_timeout_seconds,
            latency_warning_ms=cfg.latency_warning_ms,
        )
    else:
        outcome = perform_icmp_ping(
            target_ip=device.ip_address,
            authorized_cidrs=cidrs,
            count=cfg.monitor_ping_count,
            timeout_seconds=cfg.monitor_timeout_seconds,
            latency_warning_ms=cfg.latency_warning_ms,
            packet_loss_warning_pct=cfg.packet_loss_warning_pct,
        )

    now = datetime.now(timezone.utc)
    record = MonitoringRecord(
        device_id=device.id,
        target_ip=outcome.target_ip,
        check_type=outcome.check_type,
        data_source="live",
        target_port=outcome.target_port,
        is_reachable=outcome.is_reachable,
        latency_ms=outcome.latency_ms,
        packet_loss_pct=outcome.packet_loss_pct,
        status_label=outcome.status_label,
        error_message=outcome.error_message,
        checked_at=now,
    )
    db.add(record)

    if outcome.status_label != "blocked":
        device.monitoring_status = outcome.status_label
        device.status_source = "live"
        device.last_latency_ms = outcome.latency_ms
        device.last_packet_loss_pct = outcome.packet_loss_pct
        device.last_checked_at = now
        db.add(device)

    db.flush()
    alerts_created = evaluate_record_for_alerts(db, device, record, cfg)
    db.commit()
    db.refresh(record)
    return record, alerts_created


def run_batch_live_check(db: Session, check_type: str = "icmp") -> dict:
    devices = list(db.scalars(select(Device).order_by(Device.id)).all())
    records: List[MonitoringRecord] = []
    alerts_created = 0
    online = degraded = offline = blocked = 0

    for dev in devices:
        rec, created = run_live_check_for_device(db, dev, check_type=check_type)
        records.append(rec)
        alerts_created += created
        if rec.status_label == "online":
            online += 1
        elif rec.status_label == "degraded":
            degraded += 1
        elif rec.status_label == "offline":
            offline += 1
        elif rec.status_label == "blocked":
            blocked += 1

    # Record an aggregate live PerformanceMetric snapshot (throughput stays None — never fabricated for live checks)
    valid_lat = [r.latency_ms for r in records if r.latency_ms is not None and r.status_label != "blocked"]
    valid_loss = [r.packet_loss_pct for r in records if r.packet_loss_pct is not None and r.status_label != "blocked"]
    evaluated = online + degraded + offline
    if evaluated > 0:
        avail = ((online + degraded) / evaluated) * 100.0
        db.add(
            PerformanceMetric(
                data_source="live",
                avg_latency_ms=round(sum(valid_lat) / len(valid_lat), 2) if valid_lat else None,
                packet_loss_pct=round(sum(valid_loss) / len(valid_loss), 2) if valid_loss else None,
                availability_pct=round(avail, 1),
                throughput_mbps=None,  # ICMP/TCP checks do not measure interface throughput
                online_devices=online + degraded,
                total_devices=evaluated,
                recorded_at=datetime.now(timezone.utc),
            )
        )
        db.commit()

    return {
        "checked_count": len(records),
        "online_count": online,
        "degraded_count": degraded,
        "offline_count": offline,
        "blocked_count": blocked,
        "alerts_created": alerts_created,
        "data_source": "live",
        "records": records,
    }


def run_demo_monitoring_cycle(db: Session) -> dict:
    """Generate explicitly labeled DEMO sample monitoring records for classroom demonstration."""
    cfg = get_system_settings(db)
    devices = list(db.scalars(select(Device).order_by(Device.id)).all())
    records: List[MonitoringRecord] = []
    alerts_created = 0
    online = degraded = offline = 0
    now = datetime.now(timezone.utc)
    rng = random.Random()

    for dev in devices:
        roll = rng.random()
        if roll < 0.08:
            is_up = False
            latency = None
            loss = 100.0
            status_label = "offline"
            err = "DEMO simulation: host timeout."
            offline += 1
        elif roll < 0.22:
            is_up = True
            latency = round(rng.uniform(cfg.latency_warning_ms, cfg.latency_critical_ms + 30.0), 1)
            loss = round(rng.uniform(cfg.packet_loss_warning_pct, 15.0), 1)
            status_label = "degraded"
            err = None
            degraded += 1
        else:
            is_up = True
            latency = round(rng.uniform(1.5, min(28.0, cfg.latency_warning_ms - 5.0)), 1)
            loss = 0.0
            status_label = "online"
            err = None
            online += 1

        rec = MonitoringRecord(
            device_id=dev.id,
            target_ip=dev.ip_address,
            check_type="demo",
            data_source="demo",
            target_port=dev.tcp_port,
            is_reachable=is_up,
            latency_ms=latency,
            packet_loss_pct=loss,
            status_label=status_label,
            error_message=err,
            checked_at=now,
        )
        db.add(rec)
        dev.monitoring_status = status_label
        dev.status_source = "demo"
        dev.last_latency_ms = latency
        dev.last_packet_loss_pct = loss
        dev.last_checked_at = now
        db.add(dev)
        db.flush()
        alerts_created += evaluate_record_for_alerts(db, dev, rec, cfg)
        records.append(rec)

    valid_lat = [r.latency_ms for r in records if r.latency_ms is not None]
    valid_loss = [r.packet_loss_pct for r in records if r.packet_loss_pct is not None]
    total = len(records)
    if total > 0:
        db.add(
            PerformanceMetric(
                data_source="demo",
                avg_latency_ms=round(sum(valid_lat) / len(valid_lat), 2) if valid_lat else None,
                packet_loss_pct=round(sum(valid_loss) / len(valid_loss), 2) if valid_loss else None,
                availability_pct=round(((online + degraded) / total) * 100.0, 1),
                throughput_mbps=round(rng.uniform(290.0, 520.0), 1),
                online_devices=online + degraded,
                total_devices=total,
                recorded_at=now,
            )
        )

    db.commit()
    for r in records:
        db.refresh(r)

    return {
        "checked_count": total,
        "online_count": online,
        "degraded_count": degraded,
        "offline_count": offline,
        "blocked_count": 0,
        "alerts_created": alerts_created,
        "data_source": "demo",
        "records": records,
    }
