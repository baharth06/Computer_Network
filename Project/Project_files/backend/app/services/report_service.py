"""CSV report generation directly from database records."""
from __future__ import annotations

import csv
import io
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.device import Device
from app.models.monitoring import MonitoringRecord, PerformanceMetric
from app.models.vlan import VLAN


def _csv_from_rows(headers: list[str], rows: list[list[object]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if val is None else val for val in row])
    return buffer.getvalue()


def generate_devices_csv(db: Session) -> str:
    devices = db.scalars(select(Device).order_by(Device.vlan_id, Device.name)).all()
    return _csv_from_rows(
        [
            "ID",
            "Device Name",
            "IP Address",
            "MAC Address",
            "Device Type",
            "Hierarchy Layer",
            "Department",
            "VLAN ID",
            "Location",
            "Monitoring Status",
            "Status Source",
            "TCP Port",
            "Last Latency (ms)",
            "Last Packet Loss (%)",
            "Last Checked (UTC)",
        ],
        [
            [
                d.id,
                d.name,
                d.ip_address,
                d.mac_address,
                d.device_type,
                d.hierarchy_layer,
                d.department,
                d.vlan_id,
                d.location,
                d.monitoring_status,
                d.status_source,
                d.tcp_port,
                d.last_latency_ms,
                d.last_packet_loss_pct,
                d.last_checked_at.isoformat() if d.last_checked_at else "",
            ]
            for d in devices
        ],
    )


def generate_vlans_csv(db: Session) -> str:
    vlans = db.scalars(select(VLAN).order_by(VLAN.vlan_id)).all()
    devices = db.scalars(select(Device)).all()
    counts: dict[int, int] = {}
    for d in devices:
        counts[d.vlan_id] = counts.get(d.vlan_id, 0) + 1
    return _csv_from_rows(
        [
            "VLAN ID",
            "Name",
            "Department",
            "Network Address",
            "Subnet Mask",
            "Default Gateway",
            "Associated Devices",
            "Description",
        ],
        [
            [
                v.vlan_id,
                v.name,
                v.department,
                v.network_address,
                v.subnet_mask,
                v.default_gateway,
                counts.get(v.vlan_id, 0),
                v.description or "",
            ]
            for v in vlans
        ],
    )


def generate_monitoring_csv(db: Session) -> str:
    records = db.scalars(select(MonitoringRecord).order_by(MonitoringRecord.checked_at.desc()).limit(2000)).all()
    dev_names = {d.id: d.name for d in db.scalars(select(Device)).all()}
    return _csv_from_rows(
        [
            "ID",
            "Device ID",
            "Device Name",
            "Target IP",
            "Check Type",
            "Data Source",
            "Target Port",
            "Reachable",
            "Latency (ms)",
            "Packet Loss (%)",
            "Status Label",
            "Error Message",
            "Checked At (UTC)",
        ],
        [
            [
                r.id,
                r.device_id,
                dev_names.get(r.device_id, ""),
                r.target_ip,
                r.check_type,
                r.data_source,
                r.target_port,
                r.is_reachable,
                r.latency_ms,
                r.packet_loss_pct,
                r.status_label,
                r.error_message or "",
                r.checked_at.isoformat() if r.checked_at else "",
            ]
            for r in records
        ],
    )


def generate_performance_csv(db: Session) -> str:
    metrics = db.scalars(select(PerformanceMetric).order_by(PerformanceMetric.recorded_at.desc()).limit(2000)).all()
    return _csv_from_rows(
        [
            "ID",
            "Data Source",
            "Avg Latency (ms)",
            "Packet Loss (%)",
            "Availability (%)",
            "Throughput (Mbps)",
            "Online Devices",
            "Total Devices",
            "Recorded At (UTC)",
        ],
        [
            [
                m.id,
                m.data_source,
                m.avg_latency_ms,
                m.packet_loss_pct,
                m.availability_pct,
                m.throughput_mbps,
                m.online_devices,
                m.total_devices,
                m.recorded_at.isoformat() if m.recorded_at else "",
            ]
            for m in metrics
        ],
    )


def generate_alerts_csv(db: Session) -> str:
    alerts = db.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(2000)).all()
    dev_names = {d.id: d.name for d in db.scalars(select(Device)).all()}
    return _csv_from_rows(
        [
            "ID",
            "Device Name",
            "Title",
            "Severity",
            "Status",
            "Rule Name",
            "Metric Value",
            "Threshold Value",
            "Data Source",
            "Description",
            "Resolution Note",
            "Resolved By",
            "Created At (UTC)",
            "Resolved At (UTC)",
        ],
        [
            [
                a.id,
                dev_names.get(a.device_id, "") if a.device_id else "",
                a.title,
                a.severity,
                a.status,
                a.rule_name,
                a.metric_value,
                a.threshold_value,
                a.data_source,
                a.description,
                a.resolution_note or "",
                a.resolved_by or "",
                a.created_at.isoformat() if a.created_at else "",
                a.resolved_at.isoformat() if a.resolved_at else "",
            ]
            for a in alerts
        ],
    )


REPORT_GENERATORS: dict[str, tuple[str, Callable[[Session], str]]] = {
    "devices": ("campus_devices_inventory.csv", generate_devices_csv),
    "vlans": ("campus_vlans_report.csv", generate_vlans_csv),
    "monitoring": ("campus_monitoring_history.csv", generate_monitoring_csv),
    "performance": ("campus_performance_metrics.csv", generate_performance_csv),
    "alerts": ("campus_alert_history.csv", generate_alerts_csv),
}
