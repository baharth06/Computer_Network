"""Tests covering auth, VLANs, devices, monitoring restrictions, analytics, alerts, and reports."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_unauthorized_access_blocked(client: TestClient):
    for path in ["/api/dashboard/summary", "/api/devices", "/api/vlans", "/api/alerts", "/api/reports/devices"]:
        resp = client.get(path)
        assert resp.status_code == 401, f"Expected 401 for {path}, got {resp.status_code}"


def test_pbkdf2_password_hashing():
    hashed = hash_password("StrongPass!123")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("StrongPass!123", hashed)
    assert not verify_password("WrongPass!123", hashed)


def test_expired_and_tampered_tokens_rejected(client: TestClient):
    settings = get_settings()
    expired = create_access_token("admin", settings.secret_key, expires_minutes=-1)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token.sig"}).status_code == 401


def test_login_and_me(client: TestClient, auth_headers: dict[str, str]):
    bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401

    me = client.get("/api/auth/me", headers=auth_headers)
    assert me.status_code == 200
    assert me.json()["username"] == "admin"


def test_seeded_campus_vlans_exact(client: TestClient, auth_headers: dict[str, str]):
    resp = client.get("/api/vlans", headers=auth_headers)
    assert resp.status_code == 200
    vlans = {v["vlan_id"]: v for v in resp.json()}
    expected = {
        10: ("Students", "192.168.10.0", "192.168.10.1"),
        20: ("Faculty", "192.168.20.0", "192.168.20.1"),
        30: ("Computer Labs", "192.168.30.0", "192.168.30.1"),
        40: ("Administration", "192.168.40.0", "192.168.40.1"),
        50: ("Guest Wi-Fi", "192.168.50.0", "192.168.50.1"),
        99: ("Network Management", "192.168.99.0", "192.168.99.1"),
    }
    for vid, (dept, net, gw) in expected.items():
        assert vid in vlans
        assert vlans[vid]["department"] == dept
        assert vlans[vid]["network_address"] == net
        assert vlans[vid]["subnet_mask"] == "255.255.255.0"
        assert vlans[vid]["default_gateway"] == gw


def test_vlan_crud_and_validation(client: TestClient, auth_headers: dict[str, str]):
    # Gateway outside subnet must fail
    bad = client.post(
        "/api/vlans",
        headers=auth_headers,
        json={
            "vlan_id": 70,
            "name": "Bad VLAN",
            "department": "Test",
            "network_address": "192.168.70.0",
            "subnet_mask": "255.255.255.0",
            "default_gateway": "192.168.80.1",
        },
    )
    assert bad.status_code == 422

    # Valid create -> update -> delete
    created = client.post(
        "/api/vlans",
        headers=auth_headers,
        json={
            "vlan_id": 70,
            "name": "IoT Sensors",
            "department": "Research",
            "network_address": "192.168.70.0",
            "subnet_mask": "255.255.255.0",
            "default_gateway": "192.168.70.1",
            "description": "Campus environmental sensors",
        },
    )
    assert created.status_code == 201

    updated = client.put(
        "/api/vlans/70",
        headers=auth_headers,
        json={"name": "IoT Lab Sensors", "description": "Updated"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "IoT Lab Sensors"

    # Deleting VLAN 10 with attached devices must fail with 409
    assert client.delete("/api/vlans/10", headers=auth_headers).status_code == 409

    # Deleting empty VLAN 70 succeeds
    assert client.delete("/api/vlans/70", headers=auth_headers).status_code == 200


def test_device_crud_and_ip_validation(client: TestClient, auth_headers: dict[str, str]):
    # IP outside VLAN 10 subnet must fail
    bad_ip = client.post(
        "/api/devices",
        headers=auth_headers,
        json={
            "name": "PC-BAD-01",
            "ip_address": "192.168.20.99",
            "mac_address": "AA:BB:CC:DD:EE:01",
            "device_type": "Workstation",
            "hierarchy_layer": "endpoint",
            "department": "Students",
            "vlan_id": 10,
            "location": "Lab 1",
        },
    )
    assert bad_ip.status_code == 422

    # Invalid MAC must fail
    bad_mac = client.post(
        "/api/devices",
        headers=auth_headers,
        json={
            "name": "PC-BAD-02",
            "ip_address": "192.168.10.99",
            "mac_address": "INVALID-MAC",
            "device_type": "Workstation",
            "hierarchy_layer": "endpoint",
            "department": "Students",
            "vlan_id": 10,
            "location": "Lab 1",
        },
    )
    assert bad_mac.status_code == 422

    # Valid device creation
    created = client.post(
        "/api/devices",
        headers=auth_headers,
        json={
            "name": "PC-STU-TEST-99",
            "ip_address": "192.168.10.99",
            "mac_address": "aa-bb-cc-dd-ee-99",
            "device_type": "Workstation",
            "hierarchy_layer": "endpoint",
            "department": "Students",
            "vlan_id": 10,
            "location": "Library Floor 2",
        },
    )
    assert created.status_code == 201
    dev = created.json()
    assert dev["mac_address"] == "AA:BB:CC:DD:EE:99"
    dev_id = dev["id"]

    # Duplicate IP rejected
    dup = client.post(
        "/api/devices",
        headers=auth_headers,
        json={
            "name": "PC-STU-DUP",
            "ip_address": "192.168.10.99",
            "mac_address": "AA:BB:CC:DD:EE:98",
            "device_type": "Workstation",
            "hierarchy_layer": "endpoint",
            "department": "Students",
            "vlan_id": 10,
            "location": "Library Floor 2",
        },
    )
    assert dup.status_code == 409

    # Filter & search
    search = client.get("/api/devices?search=TEST-99", headers=auth_headers)
    assert search.status_code == 200
    assert len(search.json()) == 1

    # Update & delete
    upd = client.put(f"/api/devices/{dev_id}", headers=auth_headers, json={"location": "Library Floor 3"})
    assert upd.status_code == 200
    assert upd.json()["location"] == "Library Floor 3"
    assert client.delete(f"/api/devices/{dev_id}", headers=auth_headers).status_code == 200


def test_monitoring_blocks_unauthorized_external_targets(client: TestClient, auth_headers: dict[str, str]):
    blocked = client.post(
        "/api/monitoring/check-target",
        headers=auth_headers,
        json={"target_ip": "8.8.8.8", "check_type": "icmp"},
    )
    assert blocked.status_code == 403
    assert "authorized" in blocked.json()["detail"].lower()


def test_monitoring_demo_cycle_and_alerts_flow(client: TestClient, auth_headers: dict[str, str]):
    demo = client.post("/api/monitoring/run-demo", headers=auth_headers)
    assert demo.status_code == 200
    assert demo.json()["data_source"] == "demo"
    assert demo.json()["checked_count"] > 0

    hist = client.get("/api/monitoring/history?data_source=demo&limit=5", headers=auth_headers)
    assert hist.status_code == 200
    assert all(r["data_source"] == "demo" for r in hist.json())

    # Alerts listing and resolution
    alerts = client.get("/api/alerts?status=open", headers=auth_headers)
    assert alerts.status_code == 200
    open_list = alerts.json()
    assert len(open_list) >= 1
    first_id = open_list[0]["id"]
    resolved = client.post(
        f"/api/alerts/{first_id}/resolve",
        headers=auth_headers,
        json={"resolution_note": "Verified in automated test."},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"


def test_dashboard_topology_analytics_and_csv_reports(client: TestClient, auth_headers: dict[str, str]):
    dash = client.get("/api/dashboard/summary", headers=auth_headers)
    assert dash.status_code == 200
    assert dash.json()["totals"]["total_vlans"] == 6

    topo = client.get("/api/topology", headers=auth_headers)
    assert topo.status_code == 200
    assert topo.json()["is_manually_configured"] is True
    assert len(topo.json()["nodes"]) >= 10
    assert len(topo.json()["links"]) >= 10

    analytics = client.get("/api/analytics?data_source=all", headers=auth_headers)
    assert analytics.status_code == 200
    assert "not machine learning" in analytics.json()["health"]["methodology"].lower()

    for report_type in ("devices", "vlans", "monitoring", "performance", "alerts"):
        resp = client.get(f"/api/reports/{report_type}", headers=auth_headers)
        assert resp.status_code == 200
        assert "text/csv" in resp.headers["content-type"]
        lines = resp.text.strip().splitlines()
        assert len(lines) >= 2
