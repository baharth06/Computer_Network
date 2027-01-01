"""Persisted runtime configuration for monitoring and rule-based thresholds."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    authorized_cidrs: Mapped[str] = mapped_column(Text, nullable=False)
    monitor_interval_seconds: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    monitor_timeout_seconds: Mapped[float] = mapped_column(Float, default=1.5, nullable=False)
    monitor_ping_count: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    background_monitor_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    latency_warning_ms: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    latency_critical_ms: Mapped[float] = mapped_column(Float, default=120.0, nullable=False)
    packet_loss_warning_pct: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    packet_loss_critical_pct: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
