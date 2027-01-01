"""Validation helpers for IPv4, CIDR, MAC addresses, and authorized ranges."""
from __future__ import annotations

import ipaddress
import re
from typing import Iterable, Tuple

MAC_REGEX = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$")


def validate_ipv4_address(value: str) -> str:
    """Validate and normalize a strict IPv4 address string."""
    cleaned = value.strip()
    try:
        addr = ipaddress.IPv4Address(cleaned)
    except ipaddress.AddressValueError as exc:
        raise ValueError(f"Invalid IPv4 address: '{value}'.") from exc
    return str(addr)


def validate_ipv4_network(network_address: str, subnet_mask: str) -> Tuple[str, str, ipaddress.IPv4Network]:
    """Validate network address and subnet mask and return normalized values."""
    try:
        net = ipaddress.IPv4Network(f"{network_address.strip()}/{subnet_mask.strip()}", strict=True)
    except (ipaddress.AddressValueError, ipaddress.NetmaskValueError, ValueError) as exc:
        raise ValueError(
            f"Invalid IPv4 network/mask combination: '{network_address}' / '{subnet_mask}'."
        ) from exc
    return str(net.network_address), str(net.netmask), net


def validate_gateway_in_network(gateway: str, network_address: str, subnet_mask: str) -> str:
    """Ensure the gateway IP is a valid usable host inside the given subnet."""
    gw_str = validate_ipv4_address(gateway)
    _, _, net = validate_ipv4_network(network_address, subnet_mask)
    gw = ipaddress.IPv4Address(gw_str)
    if gw not in net:
        raise ValueError(f"Default gateway {gw_str} must belong to subnet {net}.")
    if net.prefixlen <= 30 and (gw == net.network_address or gw == net.broadcast_address):
        raise ValueError(f"Default gateway {gw_str} cannot be the network or broadcast address of {net}.")
    return gw_str


def validate_ip_in_vlan(ip_addr: str, network_address: str, subnet_mask: str) -> bool:
    """Return True if IP address is a usable host inside the VLAN subnet."""
    ip = ipaddress.IPv4Address(ip_addr)
    net = ipaddress.IPv4Network(f"{network_address}/{subnet_mask}", strict=True)
    if ip not in net:
        return False
    if net.prefixlen <= 30 and (ip == net.network_address or ip == net.broadcast_address):
        return False
    return True


def validate_mac_address(value: str) -> str:
    """Validate and normalize MAC address to uppercase colon-separated form."""
    cleaned = value.strip()
    if not MAC_REGEX.match(cleaned):
        raise ValueError(f"Invalid MAC address format: '{value}'. Expected XX:XX:XX:XX:XX:XX.")
    return cleaned.replace("-", ":").upper()


def is_ip_authorized(ip_addr: str, authorized_cidrs: Iterable[str]) -> bool:
    """Check if an IPv4 address is within at least one configured authorized CIDR range."""
    try:
        target = ipaddress.IPv4Address(ip_addr.strip())
    except ipaddress.AddressValueError:
        return False

    # Reject multicast, unspecified, or reserved non-monitorable addresses
    if target.is_multicast or target.is_unspecified:
        return False

    for raw_cidr in authorized_cidrs:
        cidr = raw_cidr.strip()
        if not cidr:
            continue
        try:
            network = ipaddress.IPv4Network(cidr, strict=False)
            if target in network:
                return True
        except ValueError:
            continue
    return False
