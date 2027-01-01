"""Monitoring check history and performance metric models."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.device import Device


class MonitoringRecord(Base):
    __tablename__ = "monitoring_records"
    __table_args__ = (
        Index("ix_monitoring_device_checked", "device_id", "checked_at"),
        Index("ix_monitoring_source_checked", "data_source", "checked_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    target_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    check_type: Mapped[str] = mapped_column(String(16), nullable=False)  # icmp | tcp | demo
    data_source: Mapped[str] = mapped_column(String(16), default="live", index=True, nullable=False)  # live | demo
    target_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_reachable: Mapped[bool] = mapped_column(Boolean, nullable=False)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    status_label: Mapped[str] = mapped_column(String(24), nullable=False)  # online | offline | degraded | blocked
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
        nullable=False,
    )

    device: Mapped["Device"] = relationship("Device", back_populates="monitoring_records")


class PerformanceMetric(Base):
    __tablename__ = "performance_metrics"
    __table_args__ = (Index("ix_perf_source_recorded", "data_source", "recorded_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    data_source: Mapped[str] = mapped_column(String(16), default="demo", index=True, nullable=False)  # live | demo
    avg_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    availability_pct: Mapped[float] = mapped_column(Float, nullable=False)
    throughput_mbps: Mapped[float | None] = mapped_column(Float, nullable=True)
    online_devices: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_devices: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
        nullable=False,
    )
