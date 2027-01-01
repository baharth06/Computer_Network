"""Dashboard, analytics, alerts, reports, and settings endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analytics.health import evaluate_network_health
from app.api.deps import get_current_admin
from app.database.session import get_db
from app.models.admin import Admin
from app.models.alert import Alert
from app.models.device import Device
from app.models.monitoring import MonitoringRecord, PerformanceMetric
from app.models.settings import SystemSetting
from app.models.vlan import VLAN
from app.schemas.analytics import (
    AlertOut,
    AlertResolveRequest,
    AnalyticsResponse,
    PerformanceMetricOut,
    SystemSettingsOut,
    SystemSettingsUpdate,
)
from app.services.alert_service import resolve_alert
from app.services.monitoring_service import get_system_settings
from app.services.report_service import REPORT_GENERATORS

dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
analytics_router = APIRouter(prefix="/analytics", tags=["Performance Analytics"])
alerts_router = APIRouter(prefix="/alerts", tags=["Alerts"])
reports_router = APIRouter(prefix="/reports", tags=["Reports"])
settings_router = APIRouter(prefix="/settings", tags=["Settings"])


@dashboard_router.get("/summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> dict:
    devices = list(db.scalars(select(Device)).all())
    vlans = list(db.scalars(select(VLAN).order_by(VLAN.vlan_id)).all())
    cfg = get_system_settings(db)
    health = evaluate_network_health(devices, cfg)

    total_devices = len(devices)
    online_devices = sum(1 for d in devices if d.monitoring_status in ("online", "degraded"))
    offline_devices = sum(1 for d in devices if d.monitoring_status == "offline")
    degraded_devices = sum(1 for d in devices if d.monitoring_status == "degraded")

    lat_values = [d.last_latency_ms for d in devices if d.last_latency_ms is not None]
    loss_values = [d.last_packet_loss_pct for d in devices if d.last_packet_loss_pct is not None]

    avg_latency = round(sum(lat_values) / len(lat_values), 2) if lat_values else None
    avg_loss = round(sum(loss_values) / len(loss_values), 2) if loss_values else None

    has_live_devices = any(d.status_source == "live" for d in devices)
    has_demo_devices = any(d.status_source == "demo" for d in devices)

    open_alerts = db.scalar(select(func.count(Alert.id)).where(Alert.status == "open")) or 0
    recent_alerts_rows = db.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(6)).all()
    dev_names = {d.id: d.name for d in devices}

    recent_monitoring_rows = db.scalars(
        select(MonitoringRecord).order_by(MonitoringRecord.checked_at.desc()).limit(8)
    ).all()

    metrics_rows = db.scalars(
        select(PerformanceMetric).order_by(PerformanceMetric.recorded_at.desc()).limit(12)
    ).all()
    metrics_rows.reverse()

    vlan_breakdown = []
    for v in vlans:
        v_devs = [d for d in devices if d.vlan_id == v.vlan_id]
        vlan_breakdown.append(
            {
                "vlan_id": v.vlan_id,
                "name": v.name,
                "department": v.department,
                "total": len(v_devs),
                "online": sum(1 for d in v_devs if d.monitoring_status in ("online", "degraded")),
                "offline": sum(1 for d in v_devs if d.monitoring_status == "offline"),
            }
        )

    return {
        "totals": {
            "total_devices": total_devices,
            "online_devices": online_devices,
            "offline_devices": offline_devices,
            "degraded_devices": degraded_devices,
            "total_vlans": len(vlans),
            "open_alerts": open_alerts,
        },
        "metrics_summary": {
            "avg_latency_ms": avg_latency,
            "packet_loss_pct": avg_loss,
            "has_live_data": has_live_devices,
            "has_demo_data": has_demo_devices,
        },
        "health": health.model_dump(),
        "traffic_trends": [PerformanceMetricOut.model_validate(m).model_dump() for m in metrics_rows],
        "vlan_breakdown": vlan_breakdown,
        "recent_alerts": [
            {
                **AlertOut.model_validate(a).model_dump(),
                "device_name": dev_names.get(a.device_id) if a.device_id else None,
            }
            for a in recent_alerts_rows
        ],
        "recent_monitoring": [
            {
                "id": r.id,
                "device_id": r.device_id,
                "device_name": dev_names.get(r.device_id),
                "target_ip": r.target_ip,
                "check_type": r.check_type,
                "data_source": r.data_source,
                "is_reachable": r.is_reachable,
                "latency_ms": r.latency_ms,
                "packet_loss_pct": r.packet_loss_pct,
                "status_label": r.status_label,
                "checked_at": r.checked_at,
            }
            for r in recent_monitoring_rows
        ],
    }


@analytics_router.get("", response_model=AnalyticsResponse)
def get_analytics(
    data_source: str = Query(default="all", pattern="^(all|live|demo)$"),
    limit: int = Query(default=30, ge=5, le=200),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> AnalyticsResponse:
    devices = list(db.scalars(select(Device)).all())
    cfg = get_system_settings(db)
    health = evaluate_network_health(devices, cfg)

    stmt = select(PerformanceMetric).order_by(PerformanceMetric.recorded_at.desc()).limit(limit)
    if data_source in ("live", "demo"):
        stmt = stmt.where(PerformanceMetric.data_source == data_source)
    rows = list(db.scalars(stmt).all())
    rows.reverse()

    has_live = (db.scalar(select(func.count(PerformanceMetric.id)).where(PerformanceMetric.data_source == "live")) or 0) > 0
    has_demo = (db.scalar(select(func.count(PerformanceMetric.id)).where(PerformanceMetric.data_source == "demo")) or 0) > 0

    dept_map: dict[str, dict] = {}
    status_breakdown: dict[str, int] = {"online": 0, "degraded": 0, "offline": 0, "unknown": 0}
    for d in devices:
        st = d.monitoring_status if d.monitoring_status in status_breakdown else "unknown"
        status_breakdown[st] += 1
        entry = dept_map.setdefault(
            d.department,
            {"department": d.department, "total": 0, "online": 0, "degraded": 0, "offline": 0, "latencies": []},
        )
        entry["total"] += 1
        if d.monitoring_status == "online":
            entry["online"] += 1
        elif d.monitoring_status == "degraded":
            entry["degraded"] += 1
        elif d.monitoring_status == "offline":
            entry["offline"] += 1
        if d.last_latency_ms is not None:
            entry["latencies"].append(d.last_latency_ms)

    department_summary = []
    for entry in sorted(dept_map.values(), key=lambda x: x["department"]):
        lats = entry.pop("latencies")
        entry["avg_latency_ms"] = round(sum(lats) / len(lats), 2) if lats else None
        department_summary.append(entry)

    return AnalyticsResponse(
        data_source_filter=data_source,
        has_live_metrics=has_live,
        has_demo_metrics=has_demo,
        metrics=[PerformanceMetricOut.model_validate(m) for m in rows],
        health=health,
        department_summary=department_summary,
        status_breakdown=status_breakdown,
    )


@alerts_router.get("", response_model=List[AlertOut])
def list_alerts(
    severity: Optional[str] = Query(default=None, pattern="^(critical|high|medium|low)$"),
    status_filter: Optional[str] = Query(default=None, alias="status", pattern="^(open|resolved)$"),
    data_source: Optional[str] = Query(default=None, pattern="^(live|demo)$"),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> List[AlertOut]:
    stmt = select(Alert).order_by(Alert.created_at.desc())
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    if status_filter:
        stmt = stmt.where(Alert.status == status_filter)
    if data_source:
        stmt = stmt.where(Alert.data_source == data_source)

    alerts = db.scalars(stmt).all()
    dev_names = {d.id: d.name for d in db.scalars(select(Device)).all()}
    return [
        AlertOut(
            **{
                k: getattr(a, k)
                for k in (
                    "id",
                    "device_id",
                    "title",
                    "description",
                    "severity",
                    "status",
                    "rule_name",
                    "metric_value",
                    "threshold_value",
                    "data_source",
                    "resolution_note",
                    "resolved_by",
                    "created_at",
                    "resolved_at",
                )
            },
            device_name=dev_names.get(a.device_id) if a.device_id else None,
        )
        for a in alerts
    ]


@alerts_router.post("/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert_endpoint(
    alert_id: int,
    payload: AlertResolveRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
) -> AlertOut:
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    if alert.status == "resolved":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Alert is already resolved.")

    updated = resolve_alert(db, alert, current_admin.username, payload.resolution_note)
    dev_name = None
    if updated.device_id:
        dev = db.get(Device, updated.device_id)
        dev_name = dev.name if dev else None

    return AlertOut(
        **{
            k: getattr(updated, k)
            for k in (
                "id",
                "device_id",
                "title",
                "description",
                "severity",
                "status",
                "rule_name",
                "metric_value",
                "threshold_value",
                "data_source",
                "resolution_note",
                "resolved_by",
                "created_at",
                "resolved_at",
            )
        },
        device_name=dev_name,
    )


@reports_router.get("/{report_type}")
def download_csv_report(
    report_type: str,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> Response:
    entry = REPORT_GENERATORS.get(report_type.lower())
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown report type '{report_type}'. Valid types: {', '.join(REPORT_GENERATORS.keys())}.",
        )
    filename, generator = entry
    csv_content = generator(db)
    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@settings_router.get("", response_model=SystemSettingsOut)
def get_settings_endpoint(
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> SystemSettingsOut:
    return SystemSettingsOut.model_validate(get_system_settings(db))


@settings_router.put("", response_model=SystemSettingsOut)
def update_settings_endpoint(
    payload: SystemSettingsUpdate,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
) -> SystemSettingsOut:
    import ipaddress

    cfg: SystemSetting = get_system_settings(db)
    data = payload.model_dump(exclude_unset=True)

    if "authorized_cidrs" in data and data["authorized_cidrs"] is not None:
        raw_list = [c.strip() for c in data["authorized_cidrs"].split(",") if c.strip()]
        if not raw_list:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="At least one authorized CIDR range must be specified.",
            )
        for cidr in raw_list:
            try:
                net = ipaddress.IPv4Network(cidr, strict=False)
                if net.prefixlen < 8:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"CIDR range '{cidr}' is too broad (minimum prefix length /8 required).",
                    )
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Invalid CIDR range '{cidr}'.",
                ) from exc
        data["authorized_cidrs"] = ",".join(raw_list)

    new_lat_warn = data.get("latency_warning_ms", cfg.latency_warning_ms)
    new_lat_crit = data.get("latency_critical_ms", cfg.latency_critical_ms)
    if new_lat_warn >= new_lat_crit:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Latency warning threshold must be lower than critical threshold.",
        )

    new_loss_warn = data.get("packet_loss_warning_pct", cfg.packet_loss_warning_pct)
    new_loss_crit = data.get("packet_loss_critical_pct", cfg.packet_loss_critical_pct)
    if new_loss_warn >= new_loss_crit:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Packet loss warning threshold must be lower than critical threshold.",
        )

    for key, val in data.items():
        setattr(cfg, key, val)

    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return SystemSettingsOut.model_validate(cfg)
