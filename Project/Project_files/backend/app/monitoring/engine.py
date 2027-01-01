"""Restricted network connectivity checks (ICMP ping & TCP connect)."""
from __future__ import annotations

import platform
import re
import socket
import subprocess
import time
from dataclasses import dataclass
from typing import Iterable, Optional

from app.core.validators import is_ip_authorized, validate_ipv4_address


@dataclass
class CheckOutcome:
    target_ip: str
    check_type: str
    target_port: Optional[int]
    authorized: bool
    is_reachable: bool
    latency_ms: Optional[float]
    packet_loss_pct: Optional[float]
    status_label: str  # online | degraded | offline | blocked
    error_message: Optional[str] = None


def _parse_ping_output(output: str) -> tuple[Optional[float], Optional[float]]:
    """Extract average RTT (ms) and packet loss (%) from Windows/Linux ping output."""
    loss_pct: Optional[float] = None
    latency_ms: Optional[float] = None

    loss_match = re.search(r"(\d+(?:\.\d+)?)%\s*(?:packet\s+)?loss", output, re.IGNORECASE)
    if loss_match:
        loss_pct = float(loss_match.group(1))

    # Linux/macOS: rtt min/avg/max/mdev = 0.123/0.456/0.789/0.012 ms
    unix_rtt = re.search(r"=\s*[\d.]+/([\d.]+)/[\d.]+", output)
    if unix_rtt:
        latency_ms = float(unix_rtt.group(1))
    else:
        # Windows: Average = 12ms
        win_rtt = re.search(r"Average\s*=\s*(\d+(?:\.\d+)?)\s*ms", output, re.IGNORECASE)
        if win_rtt:
            latency_ms = float(win_rtt.group(1))

    return latency_ms, loss_pct


def perform_icmp_ping(
    target_ip: str,
    authorized_cidrs: Iterable[str],
    count: int = 2,
    timeout_seconds: float = 1.5,
    latency_warning_ms: float = 50.0,
    packet_loss_warning_pct: float = 5.0,
) -> CheckOutcome:
    """Execute a safe, bounded ICMP ping against an authorized IPv4 target."""
    normalized_ip = validate_ipv4_address(target_ip)
    if not is_ip_authorized(normalized_ip, authorized_cidrs):
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="icmp",
            target_port=None,
            authorized=False,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=None,
            status_label="blocked",
            error_message=(
                f"Target {normalized_ip} is outside the configured authorized monitoring CIDR ranges."
            ),
        )

    bounded_count = max(1, min(int(count), 5))
    bounded_timeout = max(0.3, min(float(timeout_seconds), 5.0))
    is_windows = platform.system().lower().startswith("win")

    if is_windows:
        cmd = ["ping", "-n", str(bounded_count), "-w", str(int(bounded_timeout * 1000)), normalized_ip]
    else:
        cmd = ["ping", "-c", str(bounded_count), "-W", str(max(1, int(round(bounded_timeout)))), normalized_ip]

    start = time.perf_counter()
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=bounded_timeout * bounded_count + 2.0,
            shell=False,
            check=False,
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        combined = f"{completed.stdout}\n{completed.stderr}"
        latency_ms, loss_pct = _parse_ping_output(combined)

        if completed.returncode == 0 and (loss_pct is None or loss_pct < 100.0):
            loss_val = 0.0 if loss_pct is None else loss_pct
            lat_val = round(latency_ms if latency_ms is not None else elapsed_ms / bounded_count, 2)
            label = (
                "degraded"
                if (lat_val >= latency_warning_ms or loss_val >= packet_loss_warning_pct)
                else "online"
            )
            return CheckOutcome(
                target_ip=normalized_ip,
                check_type="icmp",
                target_port=None,
                authorized=True,
                is_reachable=True,
                latency_ms=lat_val,
                packet_loss_pct=loss_val,
                status_label=label,
                error_message=None,
            )

        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="icmp",
            target_port=None,
            authorized=True,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=100.0 if loss_pct is None else loss_pct,
            status_label="offline",
            error_message="Host unreachable or ICMP echo blocked.",
        )
    except FileNotFoundError:
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="icmp",
            target_port=None,
            authorized=True,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=None,
            status_label="offline",
            error_message="System ping utility is not available in this runtime environment.",
        )
    except subprocess.TimeoutExpired:
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="icmp",
            target_port=None,
            authorized=True,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=100.0,
            status_label="offline",
            error_message=f"ICMP ping timed out after {bounded_timeout:.1f}s per probe.",
        )
    except OSError as exc:
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="icmp",
            target_port=None,
            authorized=True,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=None,
            status_label="offline",
            error_message=f"ICMP probe failed in runtime environment: {exc}",
        )


def perform_tcp_check(
    target_ip: str,
    port: int,
    authorized_cidrs: Iterable[str],
    timeout_seconds: float = 1.5,
    latency_warning_ms: float = 50.0,
) -> CheckOutcome:
    """Execute a safe, single-port TCP connectivity check against an authorized IPv4 target."""
    normalized_ip = validate_ipv4_address(target_ip)
    if not is_ip_authorized(normalized_ip, authorized_cidrs):
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="tcp",
            target_port=port,
            authorized=False,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=None,
            status_label="blocked",
            error_message=(
                f"Target {normalized_ip} is outside the configured authorized monitoring CIDR ranges."
            ),
        )

    bounded_timeout = max(0.2, min(float(timeout_seconds), 5.0))
    start = time.perf_counter()
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(bounded_timeout)
    try:
        sock.connect((normalized_ip, int(port)))
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        label = "degraded" if latency_ms >= latency_warning_ms else "online"
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="tcp",
            target_port=int(port),
            authorized=True,
            is_reachable=True,
            latency_ms=latency_ms,
            packet_loss_pct=0.0,
            status_label=label,
            error_message=None,
        )
    except socket.timeout:
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="tcp",
            target_port=int(port),
            authorized=True,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=100.0,
            status_label="offline",
            error_message=f"TCP connection to {normalized_ip}:{port} timed out after {bounded_timeout:.1f}s.",
        )
    except OSError as exc:
        return CheckOutcome(
            target_ip=normalized_ip,
            check_type="tcp",
            target_port=int(port),
            authorized=True,
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=100.0,
            status_label="offline",
            error_message=f"TCP connection refused or unreachable ({exc.strerror or type(exc).__name__}).",
        )
    finally:
        sock.close()
