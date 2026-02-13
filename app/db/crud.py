import time
from sqlalchemy import select
from app.db import database, models

def bulk_upsert_devices(device_rows: list[dict]):
    """
    device_rows keys: ip, hostname, mac, vendor, open_tcp (list[int]),
                      open_udp (list[int]), risk (str)
    """
    now = str(int(time.time()))
    with database.session_scope() as s:
        for d in device_rows:
            ip, mac = d.get("ip"), d.get("mac")
            existing = s.execute(
                select(models.Device).where(models.Device.ip == ip, models.Device.mac == mac)
            ).scalar_one_or_none()

            open_tcp = ",".join(map(str, d.get("open_tcp", []))) if d.get("open_tcp") else ""
            open_udp = ",".join(map(str, d.get("open_udp", []))) if d.get("open_udp") else ""
            combined = ",".join([p for p in [open_tcp, f"U:{open_udp}" if open_udp else ""] if p]).strip(",")

            if existing:
                existing.hostname = d.get("hostname") or existing.hostname
                existing.vendor   = d.get("vendor") or existing.vendor
                existing.open_tcp = open_tcp
                existing.open_udp = open_udp
                existing.open_ports = combined
                existing.risk     = d.get("risk") or existing.risk
                existing.last_seen = now
            else:
                s.add(models.Device(
                    ip=ip, hostname=d.get("hostname"), mac=mac, vendor=d.get("vendor"),
                    open_tcp=open_tcp, open_udp=open_udp, open_ports=combined,
                    risk=d.get("risk") or "Low", first_seen=now, last_seen=now
                ))
