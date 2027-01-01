"""Idempotent database seeding for initial admin, VLANs, hierarchical campus devices, and demo data."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.admin import Admin
from app.models.alert import Alert
from app.models.device import Device
from app.models.monitoring import MonitoringRecord, PerformanceMetric
from app.models.settings import SystemSetting
from app.models.topology import TopologyLink
from app.models.vlan import VLAN

CAMPUS_VLANS = [
    {
        "vlan_id": 10,
        "name": "Students",
        "department": "Students",
        "network_address": "192.168.10.0",
        "subnet_mask": "255.255.255.0",
        "default_gateway": "192.168.10.1",
        "description": "Student workstations, lecture halls, and library terminals.",
    },
    {
        "vlan_id": 20,
        "name": "Faculty",
        "department": "Faculty",
        "network_address": "192.168.20.0",
        "subnet_mask": "255.255.255.0",
        "default_gateway": "192.168.20.1",
        "description": "Faculty offices, department heads, and staff systems.",
    },
    {
        "vlan_id": 30,
        "name": "Computer Labs",
        "department": "Computer Labs",
        "network_address": "192.168.30.0",
        "subnet_mask": "255.255.255.0",
        "default_gateway": "192.168.30.1",
        "description": "Programming, networking, and research laboratory workstations.",
    },
    {
        "vlan_id": 40,
        "name": "Administration",
        "department": "Administration",
        "network_address": "192.168.40.0",
        "subnet_mask": "255.255.255.0",
        "default_gateway": "192.168.40.1",
        "description": "Registrar, finance, HR, and campus administrative offices.",
    },
    {
        "vlan_id": 50,
        "name": "Guest Wi-Fi",
        "department": "Guest Wi-Fi",
        "network_address": "192.168.50.0",
        "subnet_mask": "255.255.255.0",
        "default_gateway": "192.168.50.1",
        "description": "Isolated wireless access network for campus visitors.",
    },
    {
        "vlan_id": 99,
        "name": "Network Management",
        "department": "Network Management",
        "network_address": "192.168.99.0",
        "subnet_mask": "255.255.255.0",
        "default_gateway": "192.168.99.1",
        "description": "Dedicated management plane for switches, routers, servers, and monitoring.",
    },
]

DEMO_DEVICES = [
    # Core & WAN Gateway
    {
        "name": "RTR-EDGE-01",
        "ip_address": "192.168.99.1",
        "mac_address": "00:1A:2B:99:00:01",
        "device_type": "Router",
        "hierarchy_layer": "core",
        "department": "Network Management",
        "vlan_id": 99,
        "location": "Main Data Center - Rack A1",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 2.4,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "SW-CORE-01",
        "ip_address": "192.168.99.2",
        "mac_address": "00:1A:2B:99:00:02",
        "device_type": "Core Switch",
        "hierarchy_layer": "core",
        "department": "Network Management",
        "vlan_id": 99,
        "location": "Main Data Center - Rack A2",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 1.8,
        "last_packet_loss_pct": 0.0,
    },
    # Distribution Layer
    {
        "name": "SW-DIST-ACAD-01",
        "ip_address": "192.168.99.10",
        "mac_address": "00:1A:2B:99:00:10",
        "device_type": "Distribution Switch",
        "hierarchy_layer": "distribution",
        "department": "Network Management",
        "vlan_id": 99,
        "location": "Academic Block - MDF",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 4.2,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "SW-DIST-ADMIN-01",
        "ip_address": "192.168.99.11",
        "mac_address": "00:1A:2B:99:00:11",
        "device_type": "Distribution Switch",
        "hierarchy_layer": "distribution",
        "department": "Network Management",
        "vlan_id": 99,
        "location": "Admin Building - MDF",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 5.1,
        "last_packet_loss_pct": 0.0,
    },
    # Access Layer Switches
    {
        "name": "SW-ACC-STU-01",
        "ip_address": "192.168.99.21",
        "mac_address": "00:1A:2B:99:00:21",
        "device_type": "Access Switch",
        "hierarchy_layer": "access",
        "department": "Students",
        "vlan_id": 99,
        "location": "Library & Lecture Hall - IDF-1",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 8.4,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "SW-ACC-FAC-01",
        "ip_address": "192.168.99.22",
        "mac_address": "00:1A:2B:99:00:22",
        "device_type": "Access Switch",
        "hierarchy_layer": "access",
        "department": "Faculty",
        "vlan_id": 99,
        "location": "Faculty Wing - IDF-2",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 6.9,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "SW-ACC-LAB-01",
        "ip_address": "192.168.99.23",
        "mac_address": "00:1A:2B:99:00:23",
        "device_type": "Access Switch",
        "hierarchy_layer": "access",
        "department": "Computer Labs",
        "vlan_id": 99,
        "location": "CS Lab Building - IDF-3",
        "monitoring_status": "degraded",
        "tcp_port": 22,
        "last_latency_ms": 68.5,
        "last_packet_loss_pct": 8.0,
    },
    {
        "name": "SW-ACC-ADM-01",
        "ip_address": "192.168.99.24",
        "mac_address": "00:1A:2B:99:00:24",
        "device_type": "Access Switch",
        "hierarchy_layer": "access",
        "department": "Administration",
        "vlan_id": 99,
        "location": "Admin Building - IDF-4",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 7.3,
        "last_packet_loss_pct": 0.0,
    },
    # Core Servers & Management Host
    {
        "name": "SRV-DHCP-DNS-01",
        "ip_address": "192.168.99.50",
        "mac_address": "00:1A:2B:99:00:50",
        "device_type": "Server",
        "hierarchy_layer": "server",
        "department": "Network Management",
        "vlan_id": 99,
        "location": "Main Data Center - Rack B1",
        "monitoring_status": "online",
        "tcp_port": 53,
        "last_latency_ms": 3.1,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "SRV-NMS-01",
        "ip_address": "192.168.99.51",
        "mac_address": "00:1A:2B:99:00:51",
        "device_type": "Server",
        "hierarchy_layer": "management",
        "department": "Network Management",
        "vlan_id": 99,
        "location": "Main Data Center - Rack B2",
        "monitoring_status": "online",
        "tcp_port": 443,
        "last_latency_ms": 1.2,
        "last_packet_loss_pct": 0.0,
    },
    # Departmental Endpoints
    {
        "name": "PC-STU-LIB-01",
        "ip_address": "192.168.10.21",
        "mac_address": "00:1A:2B:10:00:21",
        "device_type": "Workstation",
        "hierarchy_layer": "endpoint",
        "department": "Students",
        "vlan_id": 10,
        "location": "Central Library - Desk 04",
        "monitoring_status": "online",
        "tcp_port": 80,
        "last_latency_ms": 12.6,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "PC-FAC-CS-01",
        "ip_address": "192.168.20.15",
        "mac_address": "00:1A:2B:20:00:15",
        "device_type": "Workstation",
        "hierarchy_layer": "endpoint",
        "department": "Faculty",
        "vlan_id": 20,
        "location": "CS Department - Room 204",
        "monitoring_status": "online",
        "tcp_port": 445,
        "last_latency_ms": 10.4,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "PRT-FAC-01",
        "ip_address": "192.168.20.40",
        "mac_address": "00:1A:2B:20:00:40",
        "device_type": "Printer",
        "hierarchy_layer": "endpoint",
        "department": "Faculty",
        "vlan_id": 20,
        "location": "Faculty Lounge - Floor 2",
        "monitoring_status": "online",
        "tcp_port": 9100,
        "last_latency_ms": 14.2,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "PC-LAB-NET-01",
        "ip_address": "192.168.30.10",
        "mac_address": "00:1A:2B:30:00:10",
        "device_type": "Lab Workstation",
        "hierarchy_layer": "endpoint",
        "department": "Computer Labs",
        "vlan_id": 30,
        "location": "Networking Lab - Bench 01",
        "monitoring_status": "online",
        "tcp_port": 22,
        "last_latency_ms": 24.7,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "PC-LAB-AI-02",
        "ip_address": "192.168.30.11",
        "mac_address": "00:1A:2B:30:00:11",
        "device_type": "Lab Workstation",
        "hierarchy_layer": "endpoint",
        "department": "Computer Labs",
        "vlan_id": 30,
        "location": "AI Research Lab - Bench 02",
        "monitoring_status": "offline",
        "tcp_port": 22,
        "last_latency_ms": None,
        "last_packet_loss_pct": 100.0,
    },
    {
        "name": "PC-ADM-REG-01",
        "ip_address": "192.168.40.12",
        "mac_address": "00:1A:2B:40:00:12",
        "device_type": "Workstation",
        "hierarchy_layer": "endpoint",
        "department": "Administration",
        "vlan_id": 40,
        "location": "Registrar Office - Desk 02",
        "monitoring_status": "online",
        "tcp_port": 445,
        "last_latency_ms": 9.1,
        "last_packet_loss_pct": 0.0,
    },
    {
        "name": "AP-GUEST-01",
        "ip_address": "192.168.50.10",
        "mac_address": "00:1A:2B:50:00:10",
        "device_type": "Wireless AP",
        "hierarchy_layer": "access",
        "department": "Guest Wi-Fi",
        "vlan_id": 50,
        "location": "Auditorium Lobby Ceiling",
        "monitoring_status": "degraded",
        "tcp_port": 443,
        "last_latency_ms": 132.4,
        "last_packet_loss_pct": 12.0,
    },
]

DEMO_LINKS = [
    ("RTR-EDGE-01", "SW-CORE-01", "uplink", "10 Gbps", "10,20,30,40,50,99", "WAN edge router to core switch trunk"),
    ("SW-CORE-01", "SW-DIST-ACAD-01", "trunk", "10 Gbps", "10,20,30,99", "Core to academic distribution fiber"),
    ("SW-CORE-01", "SW-DIST-ADMIN-01", "trunk", "10 Gbps", "40,50,99", "Core to admin distribution fiber"),
    ("SW-CORE-01", "SRV-DHCP-DNS-01", "mgmt", "1 Gbps", "99", "Core services DHCP/DNS server link"),
    ("SW-CORE-01", "SRV-NMS-01", "mgmt", "1 Gbps", "99", "Campus NMS management host link"),
    ("SW-DIST-ACAD-01", "SW-ACC-STU-01", "trunk", "1 Gbps", "10,99", "Academic dist to student access switch"),
    ("SW-DIST-ACAD-01", "SW-ACC-FAC-01", "trunk", "1 Gbps", "20,99", "Academic dist to faculty access switch"),
    ("SW-DIST-ACAD-01", "SW-ACC-LAB-01", "trunk", "1 Gbps", "30,99", "Academic dist to computer lab access switch"),
    ("SW-DIST-ADMIN-01", "SW-ACC-ADM-01", "trunk", "1 Gbps", "40,99", "Admin dist to administration access switch"),
    ("SW-DIST-ADMIN-01", "AP-GUEST-01", "access", "1 Gbps", "50", "Admin dist to guest Wi-Fi AP"),
    ("SW-ACC-STU-01", "PC-STU-LIB-01", "access", "1 Gbps", "10", "Library workstation access port"),
    ("SW-ACC-FAC-01", "PC-FAC-CS-01", "access", "1 Gbps", "20", "Faculty office workstation access port"),
    ("SW-ACC-FAC-01", "PRT-FAC-01", "access", "100 Mbps", "20", "Faculty lounge network printer"),
    ("SW-ACC-LAB-01", "PC-LAB-NET-01", "access", "1 Gbps", "30", "Networking lab bench 01"),
    ("SW-ACC-LAB-01", "PC-LAB-AI-02", "access", "1 Gbps", "30", "AI research lab bench 02"),
    ("SW-ACC-ADM-01", "PC-ADM-REG-01", "access", "1 Gbps", "40", "Registrar office desk 02"),
]


def seed_database(db: Session) -> None:
    """Populate initial admin, system settings, required VLANs, and optional demo records."""
    settings = get_settings()

    # 1. Default admin
    if not db.scalar(select(Admin).where(Admin.username == settings.default_admin_username)):
        admin = Admin(
            username=settings.default_admin_username,
            email=settings.default_admin_email,
            full_name=settings.default_admin_full_name,
            password_hash=hash_password(settings.default_admin_password),
            is_active=True,
        )
        db.add(admin)

    # 2. System settings singleton
    if not db.scalar(select(SystemSetting).where(SystemSetting.id == 1)):
        db.add(
            SystemSetting(
                id=1,
                authorized_cidrs=settings.authorized_monitor_cidrs,
                monitor_interval_seconds=settings.monitor_interval_seconds,
                monitor_timeout_seconds=settings.monitor_timeout_seconds,
                monitor_ping_count=settings.monitor_ping_count,
                background_monitor_enabled=settings.enable_background_monitor,
                latency_warning_ms=settings.latency_warning_ms,
                latency_critical_ms=settings.latency_critical_ms,
                packet_loss_warning_pct=settings.packet_loss_warning_pct,
                packet_loss_critical_pct=settings.packet_loss_critical_pct,
            )
        )

    # 3. Required 6 campus VLANs
    for vlan_data in CAMPUS_VLANS:
        existing = db.scalar(select(VLAN).where(VLAN.vlan_id == vlan_data["vlan_id"]))
        if not existing:
            db.add(VLAN(**vlan_data))

    db.commit()

    # 4. Demo devices, manual topology, and clearly labeled demo telemetry/alerts
    if not settings.seed_demo_data:
        return

    now = datetime.now(timezone.utc)
    has_devices = db.scalar(select(Device.id).limit(1)) is not None
    if not has_devices:
        device_map: dict[str, Device] = {}
        for item in DEMO_DEVICES:
            dev = Device(
                **item,
                status_source="demo",
                last_checked_at=now - timedelta(minutes=5),
                notes="Seeded campus inventory device (demo status until live monitoring executes).",
            )
            db.add(dev)
            db.flush()
            device_map[dev.name] = dev

        for src_name, dst_name, link_type, bandwidth, vlan_tags, desc in DEMO_LINKS:
            if src_name in device_map and dst_name in device_map:
                db.add(
                    TopologyLink(
                        source_device_id=device_map[src_name].id,
                        target_device_id=device_map[dst_name].id,
                        link_type=link_type,
                        bandwidth=bandwidth,
                        vlan_tags=vlan_tags,
                        description=desc,
                        is_manual=True,
                    )
                )

        # Seed clearly labeled demo monitoring history (last 12 intervals)
        for dev in device_map.values():
            for i in range(6):
                ts = now - timedelta(minutes=30 * (6 - i))
                if dev.monitoring_status == "offline":
                    is_up = i < 2
                    latency = 26.0 + i * 5 if is_up else None
                    loss = 0.0 if is_up else 100.0
                    status_label = "online" if is_up else "offline"
                    err = None if is_up else "Demo record: host unreachable during simulated check."
                elif dev.monitoring_status == "degraded":
                    is_up = True
                    latency = round((dev.last_latency_ms or 70.0) - 8 + (i % 3) * 6, 1)
                    loss = round((dev.last_packet_loss_pct or 8.0) - 2 + (i % 3) * 2, 1)
                    status_label = "degraded"
                    err = None
                else:
                    is_up = True
                    base = dev.last_latency_ms or 8.0
                    latency = round(max(0.8, base + ((i % 3) - 1) * 1.4), 1)
                    loss = 0.0
                    status_label = "online"
                    err = None

                db.add(
                    MonitoringRecord(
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
                        checked_at=ts,
                    )
                )

        # Seed clearly labeled demo performance trend series
        total_devs = len(device_map)
        demo_series = [
            (18.2, 0.8, 94.1, 312.0, total_devs - 1),
            (20.5, 1.2, 94.1, 348.5, total_devs - 1),
            (24.1, 1.5, 94.1, 412.2, total_devs - 1),
            (28.9, 2.3, 88.2, 468.0, total_devs - 2),
            (26.4, 1.9, 94.1, 445.7, total_devs - 1),
            (22.7, 1.4, 94.1, 389.4, total_devs - 1),
            (25.3, 2.1, 94.1, 421.8, total_devs - 1),
            (29.8, 2.9, 88.2, 488.3, total_devs - 2),
            (31.2, 3.4, 88.2, 504.6, total_devs - 2),
            (27.5, 2.6, 94.1, 456.1, total_devs - 1),
            (24.0, 1.8, 94.1, 405.9, total_devs - 1),
            (19.6, 1.2, 94.1, 362.4, total_devs - 1),
        ]
        for idx, (lat, loss, avail, tput, online_cnt) in enumerate(demo_series):
            db.add(
                PerformanceMetric(
                    data_source="demo",
                    avg_latency_ms=lat,
                    packet_loss_pct=loss,
                    availability_pct=avail,
                    throughput_mbps=tput,
                    online_devices=online_cnt,
                    total_devices=total_devs,
                    recorded_at=now - timedelta(minutes=30 * (len(demo_series) - idx)),
                )
            )

        # Seed clearly labeled demo operational alerts
        demo_alerts = [
            (
                "PC-LAB-AI-02",
                "Device Unreachable: PC-LAB-AI-02",
                "Simulated check reported 100% packet loss for PC-LAB-AI-02 (192.168.30.11) in AI Research Lab.",
                "critical",
                "device_unreachable",
                100.0,
                20.0,
                "open",
            ),
            (
                "AP-GUEST-01",
                "Critical Latency: AP-GUEST-01",
                "Demo latency 132.4 ms exceeded critical threshold of 120.0 ms on Guest Wi-Fi AP.",
                "high",
                "latency_critical",
                132.4,
                120.0,
                "open",
            ),
            (
                "SW-ACC-LAB-01",
                "Elevated Latency & Loss: SW-ACC-LAB-01",
                "Demo latency 68.5 ms exceeded warning threshold (50.0 ms) with 8.0% packet loss.",
                "medium",
                "latency_warning",
                68.5,
                50.0,
                "open",
            ),
            (
                "SW-DIST-ACAD-01",
                "Resolved Packet Loss Spike: SW-DIST-ACAD-01",
                "Temporary packet loss spike (6.5%) returned to normal levels after trunk interface review.",
                "low",
                "packet_loss_warning",
                6.5,
                5.0,
                "resolved",
            ),
        ]
        for dev_name, title, desc, sev, rule, mval, tval, status in demo_alerts:
            target = device_map.get(dev_name)
            db.add(
                Alert(
                    device_id=target.id if target else None,
                    title=title,
                    description=desc,
                    severity=sev,
                    status=status,
                    rule_name=rule,
                    metric_value=mval,
                    threshold_value=tval,
                    data_source="demo",
                    resolution_note="Auto-cleared in demo dataset after verification." if status == "resolved" else None,
                    resolved_by="admin" if status == "resolved" else None,
                    created_at=now - timedelta(minutes=45 if status == "open" else 180),
                    resolved_at=(now - timedelta(minutes=90)) if status == "resolved" else None,
                )
            )

        db.commit()
