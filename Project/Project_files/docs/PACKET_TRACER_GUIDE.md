# Cisco Packet Tracer Implementation Guide

> **Important Academic Distinction:** Cisco Packet Tracer provides a **simulated** campus network lab for verifying switching, VLAN segmentation, 802.1Q trunking, inter-VLAN routing, DHCP, and ACL policies. The **Campus Network Management System web application** does *not* connect directly to Packet Tracer `.pkt` files; its topology view is manually configured in the database, and its live monitoring engine executes bounded ICMP/TCP checks only against reachable authorized IPv4 ranges on the host network.

---

## 1. Hierarchical Campus Topology

Build a three-tier campus topology inside Cisco Packet Tracer:

| Layer | Device Name | Model (Packet Tracer) | Management IP | Role |
|---|---|---|---|---|
| **Edge / Core** | `RTR-EDGE-01` | Cisco 2911 Router | `192.168.99.1` | Router-on-a-Stick gateway / WAN edge |
| **Core** | `SW-CORE-01` | Catalyst 3560-24PS (L3) | `192.168.99.2` | High-speed core aggregation & SVI routing (alternative to ROAS) |
| **Distribution** | `SW-DIST-ACAD-01` | Catalyst 3560-24PS | `192.168.99.10` | Aggregates Students, Faculty, and Computer Labs |
| **Distribution** | `SW-DIST-ADMIN-01` | Catalyst 3560-24PS | `192.168.99.11` | Aggregates Administration and Guest Wi-Fi |
| **Access** | `SW-ACC-STU-01` | Catalyst 2960-24TT | `192.168.99.21` | Student PCs & library workstations (VLAN 10) |
| **Access** | `SW-ACC-FAC-01` | Catalyst 2960-24TT | `192.168.99.22` | Faculty systems & printers (VLAN 20) |
| **Access** | `SW-ACC-LAB-01` | Catalyst 2960-24TT | `192.168.99.23` | Computer lab workstations (VLAN 30) |
| **Access** | `SW-ACC-ADM-01` | Catalyst 2960-24TT | `192.168.99.24` | Administration workstations (VLAN 40) |
| **Access / Wi-Fi** | `AP-GUEST-01` | Wireless Access Point | `192.168.50.10` | Isolated Guest Wi-Fi access (VLAN 50) |
| **Services** | `SRV-DHCP-DNS-01` | Server-PT | `192.168.99.50` | Campus DHCP/DNS/Syslog lab server |
| **Management** | `SRV-NMS-01` | Server-PT | `192.168.99.51` | Dedicated Network Management station |

### Logical Cabling
- `RTR-EDGE-01 Gi0/0` ↔ `SW-CORE-01 Gi0/1` (802.1Q trunk, VLANs 10,20,30,40,50,99)
- `SW-CORE-01 Gi0/2` ↔ `SW-DIST-ACAD-01 Gi0/1` (802.1Q trunk, VLANs 10,20,30,99)
- `SW-CORE-01 Fa0/2` ↔ `SW-DIST-ADMIN-01 Gi0/1` (802.1Q trunk, VLANs 40,50,99)
- `SW-DIST-ACAD-01` ↔ `SW-ACC-STU-01`, `SW-ACC-FAC-01`, `SW-ACC-LAB-01` (802.1Q trunks)
- `SW-DIST-ADMIN-01` ↔ `SW-ACC-ADM-01` (trunk), `AP-GUEST-01` (access VLAN 50)

---

## 2. VLAN & IPv4 Addressing Plan

| VLAN ID | Name | Department | Network Address | Subnet Mask | Default Gateway |
|---:|---|---|---|---|---|
| 10 | Students | Students | `192.168.10.0/24` | `255.255.255.0` | `192.168.10.1` |
| 20 | Faculty | Faculty | `192.168.20.0/24` | `255.255.255.0` | `192.168.20.1` |
| 30 | Computer_Labs | Computer Labs | `192.168.30.0/24` | `255.255.255.0` | `192.168.30.1` |
| 40 | Administration | Administration | `192.168.40.0/24` | `255.255.255.0` | `192.168.40.1` |
| 50 | Guest_WiFi | Guest Wi-Fi | `192.168.50.0/24` | `255.255.255.0` | `192.168.50.1` |
| 99 | Management | Network Management | `192.168.99.0/24` | `255.255.255.0` | `192.168.99.1` |

---

## 3. Switch VLAN Creation & 802.1Q Trunk Configuration

Run on `SW-CORE-01`, `SW-DIST-ACAD-01`, `SW-DIST-ADMIN-01`, and access switches:

```cisco
enable
configure terminal
hostname SW-CORE-01

vlan 10
 name Students
vlan 20
 name Faculty
vlan 30
 name Computer_Labs
vlan 40
 name Administration
vlan 50
 name Guest_WiFi
vlan 99
 name Management
exit

! Dedicated Management SVI (change IP per switch)
interface vlan 99
 ip address 192.168.99.2 255.255.255.0
 no shutdown
exit
ip default-gateway 192.168.99.1

! 802.1Q Trunk uplinks
interface range gigabitEthernet 0/1 - 2
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,40,50,99
 no shutdown
exit
```

---

## 4. Access Port Assignment

Example on `SW-ACC-STU-01`:

```cisco
enable
configure terminal
hostname SW-ACC-STU-01

interface range fastEthernet 0/1 - 20
 switchport mode access
 switchport access vlan 10
 spanning-tree portfast
 switchport port-security
 switchport port-security maximum 2
 switchport port-security violation restrict
 switchport port-security mac-address sticky
exit

! Uplink to SW-DIST-ACAD-01
interface gigabitEthernet 0/1
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,99
exit
```

Repeat similarly for:
- `SW-ACC-FAC-01` → `switchport access vlan 20`
- `SW-ACC-LAB-01` → `switchport access vlan 30`
- `SW-ACC-ADM-01` → `switchport access vlan 40`
- Guest AP switch port → `switchport access vlan 50`

---

## 5. Inter-VLAN Routing (Router-on-a-Stick on `RTR-EDGE-01`)

```cisco
enable
configure terminal
hostname RTR-EDGE-01

interface gigabitEthernet 0/0
 no ip address
 no shutdown
exit

interface gigabitEthernet 0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0

interface gigabitEthernet 0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0

interface gigabitEthernet 0/0.30
 encapsulation dot1Q 30
 ip address 192.168.30.1 255.255.255.0

interface gigabitEthernet 0/0.40
 encapsulation dot1Q 40
 ip address 192.168.40.1 255.255.255.0

interface gigabitEthernet 0/0.50
 encapsulation dot1Q 50
 ip address 192.168.50.1 255.255.255.0

interface gigabitEthernet 0/0.99
 encapsulation dot1Q 99 native
 ip address 192.168.99.1 255.255.255.0
exit
```

---

## 6. DHCP Pools (on `RTR-EDGE-01`)

```cisco
ip dhcp excluded-address 192.168.10.1 192.168.10.10
ip dhcp excluded-address 192.168.20.1 192.168.20.10
ip dhcp excluded-address 192.168.30.1 192.168.30.10
ip dhcp excluded-address 192.168.40.1 192.168.40.10
ip dhcp excluded-address 192.168.50.1 192.168.50.9

ip dhcp pool POOL_STUDENTS
 network 192.168.10.0 255.255.255.0
 default-router 192.168.10.1
 dns-server 192.168.99.50

ip dhcp pool POOL_FACULTY
 network 192.168.20.0 255.255.255.0
 default-router 192.168.20.1
 dns-server 192.168.99.50

ip dhcp pool POOL_LABS
 network 192.168.30.0 255.255.255.0
 default-router 192.168.30.1
 dns-server 192.168.99.50

ip dhcp pool POOL_ADMIN
 network 192.168.40.0 255.255.255.0
 default-router 192.168.40.1
 dns-server 192.168.99.50

ip dhcp pool POOL_GUEST
 network 192.168.50.0 255.255.255.0
 default-router 192.168.50.1
 dns-server 192.168.99.50
exit
```

---

## 7. Security ACL Policies

1. Isolate **Guest Wi-Fi (VLAN 50)** from all internal campus subnets.
2. Restrict **Students (VLAN 10)** from accessing **Administration (VLAN 40)** and **Management (VLAN 99)**.

```cisco
! Isolate Guest Wi-Fi
ip access-list extended ACL_GUEST_ISOLATE
 deny ip 192.168.50.0 0.0.0.255 192.168.10.0 0.0.0.255
 deny ip 192.168.50.0 0.0.0.255 192.168.20.0 0.0.0.255
 deny ip 192.168.50.0 0.0.0.255 192.168.30.0 0.0.0.255
 deny ip 192.168.50.0 0.0.0.255 192.168.40.0 0.0.0.255
 deny ip 192.168.50.0 0.0.0.255 192.168.99.0 0.0.0.255
 permit ip 192.168.50.0 0.0.0.255 any
exit

interface gigabitEthernet 0/0.50
 ip access-group ACL_GUEST_ISOLATE in
exit

! Restrict Students from Admin & Management planes
ip access-list extended ACL_STUDENT_RESTRICT
 deny ip 192.168.10.0 0.0.0.255 192.168.40.0 0.0.0.255
 deny ip 192.168.10.0 0.0.0.255 192.168.99.0 0.0.0.255
 permit ip 192.168.10.0 0.0.0.255 any
exit

interface gigabitEthernet 0/0.10
 ip access-group ACL_STUDENT_RESTRICT in
exit
```

---

## 8. Verification & Connectivity Testing Commands

Run the following Cisco IOS commands and PC tests:

```cisco
show vlan brief
show interfaces trunk
show ip interface brief
show ip route
show ip dhcp binding
show access-lists
show port-security
```

### Expected Test Matrix
| Source | Destination | Expected Result |
|---|---|---|
| Student PC (`192.168.10.21`) | Gateway (`192.168.10.1`) | Reply (Success) |
| Student PC (`192.168.10.21`) | Faculty PC (`192.168.20.15`) | Reply (Inter-VLAN routing) |
| Student PC (`192.168.10.21`) | Admin PC (`192.168.40.12`) | Destination host unreachable (Blocked by `ACL_STUDENT_RESTRICT`) |
| Guest Wi-Fi (`192.168.50.10`) | Admin / Mgmt / Labs | Blocked by `ACL_GUEST_ISOLATE` |
| Mgmt Host (`192.168.99.51`) | Core / Dist / Access SVIs | Reply (Full management reachability) |
