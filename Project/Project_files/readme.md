# Campus Network Management System (CampusNet NOC)

> **Design and Implementation of a Secure, Scalable, and Intelligent Campus Network Management System**

CampusNet NOC is a full-stack **Network Operations Center (NOC)** web application for managing, segmenting, monitoring, and analyzing a college campus computer network. Built with **FastAPI**, **SQLAlchemy**, and **React 18 + TypeScript + Tailwind CSS**, it brings device inventory, department-wise VLANs, authorized connectivity checks, logical topology mapping, rule-based health scoring, alerts, and CSV audit reports into one clean dashboard.

---

## Quick Start (1-Command Launch)

From the project root (`CNN_project`), run:

```cmd
start_app.cmd
```

*(In PowerShell: `.\start_app.cmd`)*

This opens two windows automatically:
- **Frontend Dashboard:** `http://localhost:5173`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000/api/docs`

| Demo Login | Value |
|---|---|
| **Username** | `admin` |
| **Password** | `CampusAdmin@2027` |

> **Security Note:** These credentials are for local demonstration only. Change the password in **Settings** (or `DEFAULT_ADMIN_PASSWORD` in `backend/.env`) before deploying on any shared network.

---

## Concepts Used & Their Purpose

Every computer networking and software engineering concept in this project has a clear, practical job:

| Concept | Where It Is Used | Purpose (Why We Used It) |
|---|---|---|
| **3-Tier Hierarchical Network Design** | Campus Topology & Device `hierarchy_layer` | Separates the network into **Core** (backbone), **Distribution** (aggregation & policy), **Access** (end-user switches/APs), and **Management (VLAN 99)** so traffic stays organized, scalable, and easy to troubleshoot. |
| **VLAN Segmentation & IPv4 Subnetting** | `VLAN` model, `validators.py`, Packet Tracer lab | Isolates campus departments (Students, Faculty, Labs, Admin, Guest Wi-Fi, Management) into separate `/24` broadcast domains, prevents IP/MAC conflicts, and enforces that every device IP belongs to its VLAN's subnet. |
| **802.1Q Trunking & Inter-VLAN Routing** | [PACKET_TRACER_GUIDE.md](docs/PACKET_TRACER_GUIDE.md) | Carries multiple VLANs across switch-to-router links using tagged trunks and routes traffic between departments via Router-on-a-Stick subinterfaces. |
| **ICMP Echo (`ping`) Probing** | `backend/app/monitoring/engine.py` | Measures real-time reachability, round-trip latency (ms), and packet loss (%) for devices inside authorized IP ranges. |
| **TCP 3-Way Handshake Probing** | `backend/app/monitoring/engine.py` | Checks whether a specific service port (e.g., SSH `22`, HTTP `80`, DNS `53`) is accepting connections when ICMP is blocked or insufficient. |
| **CIDR Allow-Listing (Access Control)** | `AUTHORIZED_MONITOR_CIDRS` guard | Prevents the app from being abused as an open network scanner by blocking (`HTTP 403`) probes to unauthorized external IPs like `8.8.8.8`. |
| **Rule-Based Health Model (Non-ML)** | `backend/app/analytics/health.py` | Evaluates device availability, latency, and packet loss against configurable warning/critical thresholds to produce a transparent `0–100` health score and plain-English reasons (no black-box ML). |
| **Live vs. Demo Data Separation** | `data_source` (`live` / `demo`) column across DB, API & UI | Clearly labels simulated classroom telemetry (`demo`) separately from real network probes (`live`) so demonstration data is never mistaken for live measurements. |
| **PBKDF2-HMAC-SHA256 & Signed Tokens** | `backend/app/core/security.py` | Protects admin login using salted password hashing (310,000 iterations) and stateless HMAC-SHA256 signed bearer tokens with expiration checks. |
| **Relational ORM & Audit CSVs** | SQLAlchemy 2.0 + `csv` streamer | Ensures referential integrity (e.g., cannot delete a VLAN that still has devices) and exports live database tables directly to downloadable CSV reports. |

---

## Main Features

### 1. Enterprise NOC Dashboard
- Live KPI cards: **Total Devices**, **Online**, **Offline**, **Active VLANs**, and **Rule-Based Health Score (0–100)**.
- Average latency & packet loss metrics, trend charts, VLAN device-distribution bar chart, recent alerts, and recent monitoring activity.

### 2. Device Inventory Management
- Full Create, Read, Update, Delete (CRUD) for routers, switches, servers, access points, and workstations.
- Search and filter by department, VLAN, or status (`online`, `degraded`, `offline`).
- Automatic MAC normalization, duplicate IP/MAC prevention, and strict check that each device's IP falls inside its assigned VLAN subnet.

### 3. Department-Wise VLAN Management
- Full CRUD for campus VLANs with automatic CIDR/usable-host calculation and gateway-in-subnet validation.
- Safe deletion protection (`HTTP 409`) so a VLAN cannot be deleted while devices are still attached to it.

### 4. Restricted Monitoring Engine (Live + Demo)
- **Live Checks:** Run on-demand ICMP ping or single-port TCP checks on registered devices or ad-hoc targets—strictly restricted to configured `AUTHORIZED_MONITOR_CIDRS`.
- **Demo Mode:** Generate clearly labeled `demo` telemetry cycles for classroom/offline demonstrations without faking `live` status.

### 5. Interactive Logical Topology
- Layered SVG diagram showing **Core → Distribution → Access → Services/Management → Departmental Endpoints**.
- Click any node to inspect details, highlight VLANs, and add or remove manual links (explicitly marked as manually configured, not auto-discovered).

### 6. Performance Analytics & Rule-Based Health
- Recharts visualizations for latency, packet loss, and availability with `all` / `live` / `demo` source filtering.
- Deterministic health breakdown showing exact rule deductions and human-readable explanations.

### 7. Operational Alerts & CSV Reports
- Automatic deduplicated alert generation (`critical`, `high`, `medium`, `low`) with severity/status/source filters and admin resolution notes.
- One-click CSV downloads for **Devices**, **VLANs**, **Monitoring History**, **Performance Metrics**, and **Alert History**.

### 8. System Settings
- Persistent configuration of authorized CIDR ranges, ping count/timeout, background monitoring toggle, and latency/packet-loss warning & critical thresholds.

---

## Architecture Overview

### 1. System Architecture (How the App Works)

```mermaid
flowchart LR
    Admin["Network Administrator\n(Web Browser)"]
    UI["Frontend NOC Dashboard\nReact 18 + TypeScript + Vite\nTailwind CSS + Recharts"]
    API["Backend REST API\nFastAPI + Pydantic v2\nPBKDF2 & Signed Tokens"]
    Mon["Restricted Monitoring Engine\nAuthorized CIDR Guard\nICMP Ping & TCP Connect"]
    Rules["Rule-Based Health Model\nLatency / Loss / Availability\nThreshold Evaluator"]
    DB[("Relational Database\nSQLAlchemy 2.0\nSQLite (dev) / PostgreSQL")]
    CSV["CSV Report Streamer\n(Inventory, VLANs, Logs, Alerts)"]

    Admin --> UI
    UI -->|HTTPS / JSON + Bearer Token| API
    API --> Mon
    API --> Rules
    API --> CSV
    API --> DB
    Mon --> DB
    Rules --> DB
    CSV --> DB
```

### 2. Campus Network Architecture (3-Tier + Management Plane)

```mermaid
flowchart TD
    Edge["RTR-EDGE-01 (192.168.99.1)\nEdge Router / Inter-VLAN Gateway"]
    Core["SW-CORE-01 (192.168.99.2)\nCore Layer Switch"]

    DistAcad["SW-DIST-ACAD-01 (192.168.99.10)\nAcademic Distribution"]
    DistAdmin["SW-DIST-ADMIN-01 (192.168.99.11)\nAdmin Distribution"]
    DHCP["SRV-DHCP-DNS-01 (192.168.99.50)\nCore Services"]
    NMS["SRV-NMS-01 (192.168.99.51)\nNetwork Management"]

    AccStu["SW-ACC-STU-01\nStudents Access"]
    AccFac["SW-ACC-FAC-01\nFaculty Access"]
    AccLab["SW-ACC-LAB-01\nLabs Access"]
    AccAdm["SW-ACC-ADM-01\nAdmin Access"]
    APGuest["AP-GUEST-01\nGuest Wi-Fi AP"]

    PCStu["VLAN 10: Students\n192.168.10.0/24"]
    PCFac["VLAN 20: Faculty\n192.168.20.0/24"]
    PCLab["VLAN 30: Computer Labs\n192.168.30.0/24"]
    PCAdm["VLAN 40: Administration\n192.168.40.0/24"]
    Guest["VLAN 50: Guest Wi-Fi\n192.168.50.0/24"]

    Edge -->|"802.1Q Trunk (10 Gbps)"| Core
    Core --> DistAcad
    Core --> DistAdmin
    Core -.->|"VLAN 99 Mgmt"| DHCP
    Core -.->|"VLAN 99 Mgmt"| NMS

    DistAcad --> AccStu
    DistAcad --> AccFac
    DistAcad --> AccLab
    DistAdmin --> AccAdm
    DistAdmin --> APGuest

    AccStu --> PCStu
    AccFac --> PCFac
    AccLab --> PCLab
    AccAdm --> PCAdm
    APGuest --> Guest
```

### 3. Data Model Architecture (Database Tables)

The backend uses 8 SQLAlchemy ORM models (`backend/app/models/`):

| Model | Purpose | Key Relationships & Rules |
|---|---|---|
| `Admin` | Stores administrator login accounts | Salted PBKDF2-HMAC-SHA256 password hash; single admin role. |
| `VLAN` | Stores campus network segments (`10, 20, 30, 40, 50, 99`) | Unique `vlan_id`, network address, subnet mask, and gateway validated inside subnet. |
| `Device` | Stores managed network hardware & endpoints | Belongs to a `VLAN`; enforces unique IP/MAC and `hierarchy_layer` (`core`, `distribution`, `access`, `endpoint`). |
| `MonitoringRecord` | Stores every ICMP/TCP probe result | Linked to `Device`; tagged with `data_source` (`live` or `demo`), latency, loss, and status. |
| `PerformanceMetric` | Stores time-series telemetry for charts | Linked to `Device`; stores latency, packet loss, availability, and `demo` throughput. |
| `Alert` | Stores threshold violations & offline events | Linked to `Device`; tracks severity (`critical`–`low`), `data_source`, open/resolved state, and resolution notes. |
| `TopologyLink` | Stores logical connections between devices | References source & target `Device` IDs with `is_manual = true`. |
| `SystemSetting` | Singleton configuration row | Stores `authorized_cidrs`, probe timeout/count, and health thresholds. |

### 4. Rule-Based Health Model (How Scoring Works)

Instead of an opaque machine learning model, `evaluate_network_health()` in `backend/app/analytics/health.py` starts at **100 points** and applies transparent, deterministic deductions:

- **Offline Device (`device_unreachable`):** `-15` points for `core` or `distribution` devices (`critical`), `-8` points for `access` or `endpoint` devices (`high`).
- **High Latency:** `-7` points if latency ≥ `latency_critical_ms` (default `120 ms`), or `-3.5` points if ≥ `latency_warning_ms` (default `50 ms`).
- **Packet Loss:** `-8` points if loss ≥ `packet_loss_critical_pct` (default `20%`), or `-3` points if ≥ `packet_loss_warning_pct` (default `5%`).

Every deduction generates a `HealthFinding` explaining the exact device, observed value, threshold, and penalty.

---

## VLAN & IP Addressing Plan

| VLAN ID | Department | Network / CIDR | Subnet Mask | Default Gateway | Purpose |
|---:|---|---|---|---|---|
| **10** | Students | `192.168.10.0/24` | `255.255.255.0` | `192.168.10.1` | Student workstations, lecture halls, library terminals |
| **20** | Faculty | `192.168.20.0/24` | `255.255.255.0` | `192.168.20.1` | Faculty offices, staff systems, departmental printers |
| **30** | Computer Labs | `192.168.30.0/24` | `255.255.255.0` | `192.168.30.1` | Programming, networking, and research laboratories |
| **40** | Administration | `192.168.40.0/24` | `255.255.255.0` | `192.168.40.1` | Registrar, finance, HR, and campus administration |
| **50** | Guest Wi-Fi | `192.168.50.0/24` | `255.255.255.0` | `192.168.50.1` | Isolated wireless network for campus visitors |
| **99** | Network Management | `192.168.99.0/24` | `255.255.255.0` | `192.168.99.1` | Switch SVIs, routers, DHCP/DNS, NMS management host |

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript 5, Vite 6, Tailwind CSS 3, Recharts 2, Lucide React, React Router 6 |
| **Backend** | Python 3.10+, FastAPI 0.115, Pydantic 2.10, pydantic-settings 2.7, SQLAlchemy 2.0, Uvicorn |
| **Database** | SQLite (default local dev with WAL & FK enforcement), PostgreSQL 16 compatible (`psycopg2-binary`) |
| **Testing** | Pytest 8 + HTTPX TestClient (backend), Vitest 2 + React Testing Library + jsdom (frontend) |
| **Containerization** | Docker, Docker Compose (with optional `postgres` profile), Nginx |
| **Network Lab Docs** | Cisco Packet Tracer IOS CLI guide ([docs/PACKET_TRACER_GUIDE.md](docs/PACKET_TRACER_GUIDE.md)) |

---

## Project Directory Structure

```text
CNN_project/
├── backend/
│   ├── app/
│   │   ├── api/                 # FastAPI routers (auth, devices, vlans, monitoring, topology, operations)
│   │   ├── analytics/           # Deterministic rule-based health scorer
│   │   ├── core/                # Config, PBKDF2/token security, validators, error handlers
│   │   ├── database/            # SQLAlchemy engine, safe migrations, idempotent seed data
│   │   ├── models/              # 8 SQLAlchemy ORM models
│   │   ├── monitoring/          # Restricted ICMP/TCP probe engine & optional scheduler
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/            # Monitoring orchestration, alert lifecycle, CSV generator
│   │   └── main.py              # FastAPI application entrypoint
│   ├── tests/                   # Isolated SQLite fixtures & 11 automated API tests
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Reusable UI components (Badges, StatCard, Modal, DataSourceBanner)
│   │   ├── hooks/               # AuthProvider, ToastProvider
│   │   ├── layouts/             # Responsive NOC sidebar & header layout
│   │   ├── pages/               # 10 pages (Login, Dashboard, Devices, VLANs, Topology, Monitoring, Analytics, Alerts, Reports, Settings)
│   │   ├── services/            # Type-safe API client with bearer token injection
│   │   ├── tests/               # Vitest component & page tests
│   │   └── types/               # Shared TypeScript interfaces
│   ├── .env.example
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docs/
│   └── PACKET_TRACER_GUIDE.md   # Step-by-step Cisco Packet Tracer lab guide
├── docker-compose.yml
├── start_app.cmd                # One-command Windows launcher
└── README.md
```

---

## Installation & Running Manually

### Prerequisites
- **Python** 3.10+
- **Node.js** 18+ and **npm**
- **Optional:** Docker Desktop / Cisco Packet Tracer

### 1. First-Time Setup

**Backend:**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

**Frontend:**
```powershell
cd frontend
npm install
Copy-Item .env.example .env
```

### 2. Run the Application

**Option A — One-Click Windows Launcher:**
```cmd
start_app.cmd
```

**Option B — Two Separate Terminals:**
```powershell
# Terminal 1 (Backend API on http://127.0.0.1:8000)
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
```powershell
# Terminal 2 (Frontend UI on http://localhost:5173)
cd frontend
npm run dev
```

**Option C — Docker Compose:**
```bash
docker compose up --build
```
*(Frontend on `http://localhost:8080`, Backend API on `http://localhost:8000/api/docs`. Add `--profile postgres` to include PostgreSQL.)*

---

## Key API Endpoints

Interactive documentation is available at `http://127.0.0.1:8000/api/docs` (Swagger UI) and `/api/redoc`.

| Module | Method & Path | Description | Auth |
|---|---|---|---|
| System | `GET /api/health` | Service health check | No |
| Auth | `POST /api/auth/login` | Authenticate & issue signed bearer token | No |
| Auth | `GET /api/auth/me`, `POST /api/auth/change-password` | Profile & password update | Yes |
| Dashboard | `GET /api/dashboard/summary` | KPI totals, trends, VLAN breakdown, health score | Yes |
| VLANs | `GET/POST /api/vlans`, `GET/PUT/DELETE /api/vlans/{vlan_id}` | VLAN CRUD & subnet validation | Yes |
| Devices | `GET/POST /api/devices`, `GET/PUT/DELETE /api/devices/{id}` | Device CRUD, search, and filtering | Yes |
| Monitoring | `GET /api/monitoring/history` | Filterable `live`/`demo` check history | Yes |
| Monitoring | `POST /api/monitoring/devices/{id}/check`, `POST /api/monitoring/run-live` | Live authorized ICMP/TCP checks | Yes |
| Monitoring | `POST /api/monitoring/run-demo` | Generate explicitly labeled `demo` telemetry | Yes |
| Monitoring | `POST /api/monitoring/check-target` | Ad-hoc authorized IP probe (blocks external IPs with `403`) | Yes |
| Topology | `GET /api/topology`, `POST/DELETE /api/topology/links` | Manually configured logical topology | Yes |
| Analytics | `GET /api/analytics` | Performance series & rule-based health findings | Yes |
| Alerts | `GET /api/alerts`, `POST /api/alerts/{id}/resolve` | Alert listing, filtering & resolution | Yes |
| Reports | `GET /api/reports/{devices\|vlans\|monitoring\|performance\|alerts}` | Downloadable CSV exports | Yes |
| Settings | `GET/PUT /api/settings` | Authorized CIDRs, intervals, thresholds | Yes |

---

## Testing

**Backend (Pytest):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
- Verified: `11 passed` covering auth/token validation, all 6 seeded VLANs, VLAN/device CRUD & conflict checks, `403` external-IP monitoring block, demo cycles, alert resolution, health methodology, and all 5 CSV exports.

**Frontend (Vitest + Production Build):**
```powershell
cd frontend
npm test
npm run build
```
- Verified: `1 passed (4 tests)` in `src/tests/App.test.tsx`, and production build (`tsc -b && vite build`) succeeded.

---

## Security & Implementation Limitations

### Security Highlights
- **Passwords & Tokens:** PBKDF2-HMAC-SHA256 salted hashing (310,000 iterations) + constant-time verification; HMAC-SHA256 signed bearer tokens; `ENVIRONMENT=production` fails closed if `SECRET_KEY` is missing.
- **Safe Probing:** `subprocess.run(..., shell=False)` with bounded probe counts (`1–5`), bounded timeouts (`0.3–5.0s`), and strict `AUTHORIZED_MONITOR_CIDRS` allow-listing.
- **SQL Injection Protection:** Parameterized SQLAlchemy ORM queries across all endpoints.

### Honest Limitations (v1.0)
- **Live vs. Demo Data:** Live checks measure reachability, latency, and packet loss only; throughput (Mbps) charts exist solely in `demo` records. Set `SEED_DEMO_DATA=false` in `backend/.env` for a clean non-demo inventory.
- **Manual Topology:** Topology links are manually configured in the database—not auto-discovered via LLDP, CDP, or SNMP.
- **Rule-Based Analytics:** Health scoring uses deterministic thresholds, not machine learning.
- **Single Admin Role:** Role-based access control (RBAC), SNMPv3 polling, Syslog, NetFlow, and email/Slack notifications are not implemented in v1.0.
