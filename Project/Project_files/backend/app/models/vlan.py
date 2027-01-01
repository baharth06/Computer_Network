"""VLAN model."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.device import Device


class VLAN(Base):
    __tablename__ = "vlans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    vlan_id: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    department: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    network_address: Mapped[str] = mapped_column(String(45), unique=True, nullable=False)
    subnet_mask: Mapped[str] = mapped_column(String(45), default="255.255.255.0", nullable=False)
    default_gateway: Mapped[str] = mapped_column(String(45), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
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

    devices: Mapped[List["Device"]] = relationship(
        "Device",
        back_populates="vlan",
        primaryjoin="VLAN.vlan_id == Device.vlan_id",
        foreign_keys="Device.vlan_id",
    )
