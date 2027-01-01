"""Network device model."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.monitoring import MonitoringRecord
    from app.models.vlan import VLAN


class Device(Base):
    __tablename__ = "devices"
    __table_args__ = (
        Index("ix_devices_dept_status", "department", "monitoring_status"),
        Index("ix_devices_vlan_layer", "vlan_id", "hierarchy_layer"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), unique=True, index=True, nullable=False)
    mac_address: Mapped[str] = mapped_column(String(17), unique=True, index=True, nullable=False)
    device_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    hierarchy_layer: Mapped[str] = mapped_column(String(32), default="endpoint", index=True, nullable=False)
    department: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    vlan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vlans.vlan_id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    monitoring_status: Mapped[str] = mapped_column(String(24), default="unknown", index=True, nullable=False)
    status_source: Mapped[str] = mapped_column(String(16), default="demo", nullable=False)
    tcp_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    vlan: Mapped["VLAN"] = relationship(
        "VLAN",
        back_populates="devices",
        primaryjoin="Device.vlan_id == VLAN.vlan_id",
        foreign_keys=[vlan_id],
    )
    monitoring_records: Mapped[List["MonitoringRecord"]] = relationship(
        "MonitoringRecord",
        back_populates="device",
        cascade="all, delete-orphan",
    )
    alerts: Mapped[List["Alert"]] = relationship(
        "Alert",
        back_populates="device",
        cascade="all, delete-orphan",
    )
