from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, String, UniqueConstraint, Index
from app.db.database import Base

class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    ip: Mapped[str | None] = mapped_column(String, index=True)
    hostname: Mapped[str | None] = mapped_column(String)
    mac: Mapped[str | None] = mapped_column(String, index=True)
    vendor: Mapped[str | None] = mapped_column(String)

    open_tcp: Mapped[str | None] = mapped_column(String)  # "80,443"
    open_udp: Mapped[str | None] = mapped_column(String)  # "1900,5353"

    # optional legacy combined
    open_ports: Mapped[str | None] = mapped_column(String)

    risk: Mapped[str | None] = mapped_column(String)

    first_seen: Mapped[str | None] = mapped_column(String)  # epoch seconds
    last_seen:  Mapped[str | None] = mapped_column(String)  # epoch seconds

    __table_args__ = (
        UniqueConstraint("ip", "mac", name="uq_device_ip_mac"),
        Index("ix_devices_ip", "ip"),
        Index("ix_devices_mac", "mac"),
    )

class CVE(Base):
    __tablename__ = "cves"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(Integer)
    cve_id: Mapped[str | None] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(String)
    cvss_base: Mapped[str | None] = mapped_column(String)

class CVECache(Base):
    __tablename__ = "cve_cache"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    keyword: Mapped[str] = mapped_column(String, index=True)
    json: Mapped[str] = mapped_column(String)
    ts: Mapped[int] = mapped_column(Integer)
