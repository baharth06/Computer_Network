"""Rule-based network health scoring and anomaly detection."""
from __future__ import annotations

from typing import List

from app.models.device import Device
from app.models.settings import SystemSetting
from app.schemas.analytics import HealthFinding, HealthSummaryOut


def evaluate_network_health(devices: List[Device], config: SystemSetting) -> HealthSummaryOut:
    """Compute a transparent rule-based health score (0-100) with explicit reasons.

    NOTE: This uses deterministic threshold rules only — NOT machine learning.
    """
    findings: List[HealthFinding] = []
    penalty = 0.0

    total = len(devices)
    if total == 0:
        return HealthSummaryOut(
            score=100,
            status="Healthy",
            methodology="Rule-based threshold evaluation (non-ML). No registered devices to evaluate.",
            active_thresholds={
                "latency_warning_ms": config.latency_warning_ms,
                "latency_critical_ms": config.latency_critical_ms,
                "packet_loss_warning_pct": config.packet_loss_warning_pct,
                "packet_loss_critical_pct": config.packet_loss_critical_pct,
            },
            findings=[],
        )

    offline_devices = [d for d in devices if d.monitoring_status == "offline"]
    availability_pct = ((total - len(offline_devices)) / total) * 100.0

    for dev in devices:
        src_tag = "demo" if dev.status_source == "demo" else "live"
        if dev.monitoring_status == "offline":
            ded = 15.0 if dev.hierarchy_layer in ("core", "distribution") else 8.0
            penalty += ded
            findings.append(
                HealthFinding(
                    rule_name="device_unreachable",
                    severity="critical" if dev.hierarchy_layer in ("core", "distribution") else "high",
                    summary=f"{dev.name} is offline ({src_tag})",
                    reason=(
                        f"Device {dev.name} ({dev.ip_address}) on VLAN {dev.vlan_id} "
                        f"is unreachable ({src_tag} status)."
                    ),
                    device_name=dev.name,
                    metric_value=100.0,
                    threshold_value=config.packet_loss_critical_pct,
                    penalty=ded,
                )
            )
            continue

        if dev.last_latency_ms is not None:
            if dev.last_latency_ms >= config.latency_critical_ms:
                ded = 7.0
                penalty += ded
                findings.append(
                    HealthFinding(
                        rule_name="latency_critical",
                        severity="high",
                        summary=f"Critical latency on {dev.name} ({src_tag})",
                        reason=(
                            f"Observed latency {dev.last_latency_ms:.1f} ms >= critical threshold "
                            f"{config.latency_critical_ms:.1f} ms ({src_tag})."
                        ),
                        device_name=dev.name,
                        metric_value=round(dev.last_latency_ms, 2),
                        threshold_value=config.latency_critical_ms,
                        penalty=ded,
                    )
                )
            elif dev.last_latency_ms >= config.latency_warning_ms:
                ded = 3.5
                penalty += ded
                findings.append(
                    HealthFinding(
                        rule_name="latency_warning",
                        severity="medium",
                        summary=f"Elevated latency on {dev.name} ({src_tag})",
                        reason=(
                            f"Observed latency {dev.last_latency_ms:.1f} ms >= warning threshold "
                            f"{config.latency_warning_ms:.1f} ms ({src_tag})."
                        ),
                        device_name=dev.name,
                        metric_value=round(dev.last_latency_ms, 2),
                        threshold_value=config.latency_warning_ms,
                        penalty=ded,
                    )
                )

        if dev.last_packet_loss_pct is not None:
            if dev.last_packet_loss_pct >= config.packet_loss_critical_pct:
                ded = 8.0
                penalty += ded
                findings.append(
                    HealthFinding(
                        rule_name="packet_loss_critical",
                        severity="high",
                        summary=f"Critical packet loss on {dev.name} ({src_tag})",
                        reason=(
                            f"Observed packet loss {dev.last_packet_loss_pct:.1f}% >= critical threshold "
                            f"{config.packet_loss_critical_pct:.1f}% ({src_tag})."
                        ),
                        device_name=dev.name,
                        metric_value=round(dev.last_packet_loss_pct, 2),
                        threshold_value=config.packet_loss_critical_pct,
                        penalty=ded,
                    )
                )
            elif dev.last_packet_loss_pct >= config.packet_loss_warning_pct:
                ded = 3.0
                penalty += ded
                findings.append(
                    HealthFinding(
                        rule_name="packet_loss_warning",
                        severity="medium",
                        summary=f"Elevated packet loss on {dev.name} ({src_tag})",
                        reason=(
                            f"Observed packet loss {dev.last_packet_loss_pct:.1f}% >= warning threshold "
                            f"{config.packet_loss_warning_pct:.1f}% ({src_tag})."
                        ),
                        device_name=dev.name,
                        metric_value=round(dev.last_packet_loss_pct, 2),
                        threshold_value=config.packet_loss_warning_pct,
                        penalty=ded,
                    )
                )

    if availability_pct < 90.0:
        ded = 10.0
        penalty += ded
        findings.append(
            HealthFinding(
                rule_name="campus_availability_low",
                severity="critical",
                summary="Campus availability below 90%",
                reason=(
                    f"Overall device availability is {availability_pct:.1f}%, "
                    f"below the 90.0% operational target."
                ),
                metric_value=round(availability_pct, 1),
                threshold_value=90.0,
                penalty=ded,
            )
        )

    score = max(0, min(100, int(round(100.0 - penalty))))
    if score >= 85:
        health_status = "Healthy"
    elif score >= 65:
        health_status = "Degraded"
    else:
        health_status = "Critical"

    # Sort findings by severity then penalty descending
    severity_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda f: (severity_rank.get(f.severity, 9), -f.penalty))

    return HealthSummaryOut(
        score=score,
        status=health_status,
        methodology="Deterministic rule-based threshold evaluation (not machine learning).",
        active_thresholds={
            "latency_warning_ms": config.latency_warning_ms,
            "latency_critical_ms": config.latency_critical_ms,
            "packet_loss_warning_pct": config.packet_loss_warning_pct,
            "packet_loss_critical_pct": config.packet_loss_critical_pct,
        },
        findings=findings,
    )
