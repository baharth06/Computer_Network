"""Alert creation and lifecycle service."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.device import Device
from app.models.monitoring import MonitoringRecord
from app.models.settings import SystemSetting


def _create_or_skip_open_alert(
    db: Session,
    device: Device,
    rule_name: str,
    severity: str,
    title: str,
    description: str,
    metric_value: Optional[float],
    threshold_value: Optional[float],
    data_source: str,
) -> bool:
    """Avoid duplicate open alerts for the same device and rule."""
    existing = db.scalar(
        select(Alert).where(
            Alert.device_id == device.id,
            Alert.rule_name == rule_name,
            Alert.status == "open",
        )
    )
    if existing:
        return False

    db.add(
        Alert(
            device_id=device.id,
            title=title,
            description=description,
            severity=severity,
            status="open",
            rule_name=rule_name,
            metric_value=metric_value,
            threshold_value=threshold_value,
            data_source=data_source,
        )
    )
    return True


def evaluate_record_for_alerts(
    db: Session,
    device: Device,
    record: MonitoringRecord,
    config: SystemSetting,
) -> int:
    """Generate operational alerts based on deterministic monitoring thresholds."""
    if record.status_label == "blocked":
        return 0

    created = 0
    if not record.is_reachable:
        sev = "critical" if device.hierarchy_layer in ("core", "distribution") else "high"
        if _create_or_skip_open_alert(
            db=db,
            device=device,
            rule_name="device_unreachable",
            severity=sev,
            title=f"Device Unreachable: {device.name}",
            description=(
                f"{record.check_type.upper()} check ({record.data_source}) failed for "
                f"{device.name} ({device.ip_address}). {record.error_message or ''}"
            ).strip(),
            metric_value=record.packet_loss_pct,
            threshold_value=config.packet_loss_critical_pct,
            data_source=record.data_source,
        ):
            created += 1
        return created

    if record.latency_ms is not None:
        if record.latency_ms >= config.latency_critical_ms:
            if _create_or_skip_open_alert(
                db=db,
                device=device,
                rule_name="latency_critical",
                severity="high",
                title=f"Critical Latency: {device.name}",
                description=(
                    f"Latency {record.latency_ms:.1f} ms exceeded critical threshold "
                    f"{config.latency_critical_ms:.1f} ms on {device.ip_address}."
                ),
                metric_value=record.latency_ms,
                threshold_value=config.latency_critical_ms,
                data_source=record.data_source,
            ):
                created += 1
        elif record.latency_ms >= config.latency_warning_ms:
            if _create_or_skip_open_alert(
                db=db,
                device=device,
                rule_name="latency_warning",
                severity="medium",
                title=f"Elevated Latency: {device.name}",
                description=(
                    f"Latency {record.latency_ms:.1f} ms exceeded warning threshold "
                    f"{config.latency_warning_ms:.1f} ms on {device.ip_address}."
                ),
                metric_value=record.latency_ms,
                threshold_value=config.latency_warning_ms,
                data_source=record.data_source,
            ):
                created += 1

    if record.packet_loss_pct is not None:
        if record.packet_loss_pct >= config.packet_loss_critical_pct:
            if _create_or_skip_open_alert(
                db=db,
                device=device,
                rule_name="packet_loss_critical",
                severity="high",
                title=f"Critical Packet Loss: {device.name}",
                description=(
                    f"Packet loss {record.packet_loss_pct:.1f}% exceeded critical threshold "
                    f"{config.packet_loss_critical_pct:.1f}% on {device.ip_address}."
                ),
                metric_value=record.packet_loss_pct,
                threshold_value=config.packet_loss_critical_pct,
                data_source=record.data_source,
            ):
                created += 1
        elif record.packet_loss_pct >= config.packet_loss_warning_pct:
            if _create_or_skip_open_alert(
                db=db,
                device=device,
                rule_name="packet_loss_warning",
                severity="medium",
                title=f"Elevated Packet Loss: {device.name}",
                description=(
                    f"Packet loss {record.packet_loss_pct:.1f}% exceeded warning threshold "
                    f"{config.packet_loss_warning_pct:.1f}% on {device.ip_address}."
                ),
                metric_value=record.packet_loss_pct,
                threshold_value=config.packet_loss_warning_pct,
                data_source=record.data_source,
            ):
                created += 1

    return created


def resolve_alert(db: Session, alert: Alert, admin_username: str, note: Optional[str]) -> Alert:
    alert.status = "resolved"
    alert.resolved_by = admin_username
    alert.resolution_note = (note or "Resolved by network administrator.").strip()
    alert.resolved_at = datetime.now(timezone.utc)
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert
