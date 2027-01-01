"""Manually configured logical network topology links."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class TopologyLink(Base):
    __tablename__ = "topology_links"
    __table_args__ = (
        UniqueConstraint("source_device_id", "target_device_id", name="uq_topology_link_pair"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_device_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    target_device_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    link_type: Mapped[str] = mapped_column(String(32), default="trunk", nullable=False)  # trunk|access|uplink|mgmt
    bandwidth: Mapped[str] = mapped_column(String(32), default="1 Gbps", nullable=False)
    vlan_tags: Mapped[str] = mapped_column(String(80), default="All", nullable=False)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_manual: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
