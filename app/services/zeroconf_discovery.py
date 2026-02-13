# app/services/zeroconf_discovery.py
from __future__ import annotations
from zeroconf import Zeroconf, ServiceBrowser, ServiceStateChange
import asyncio
from app.services.scanner import run_scan
from app.services.ml_model import load_or_train_model, device_to_features, predict_label
from app.db import crud
from app.utils.ws_manager import ws_manager

ZC = Zeroconf()

async def _handle(ip: str):
    """
    Scan a single IP quickly, score risk, upsert into DB, and push to clients via WS.
    """
    try:
        devices = run_scan(f"{ip}/32", "22,23,53,80,443,8080,8443,554,1883,8883")
        if not devices:
            return
        model = load_or_train_model()
        rows, payload = [], []
        for d in devices:
            feats = device_to_features(d)
            label = predict_label(model, feats)
            rows.append({**d, "risk": label})
            payload.append({**d, "risk": label})
        crud.bulk_upsert_devices(rows)
        await ws_manager.broadcast({"type": "device.new", "devices": payload})
    except Exception as e:
        print("[zeroconf] handle error:", e)

class _Listener:
    """
    Zeroconf service listener with add/update/remove handlers.
    Implementing update_service avoids FutureWarning in newer zeroconf versions.
    """

    def add_service(self, zc: Zeroconf, type_: str, name: str):
        try:
            info = zc.get_service_info(type_, name)
            if not info:
                return
            addrs = info.parsed_addresses()
            if not addrs:
                return
            ip = addrs[0]
            loop = asyncio.get_event_loop()
            asyncio.run_coroutine_threadsafe(_handle(ip), loop)
        except Exception as e:
            print("[zeroconf] add_service error:", e)

    def update_service(self, zc: Zeroconf, type_: str, name: str):
        """
        Called when a service’s details change. We can rescan the IP (lightweight).
        """
        try:
            info = zc.get_service_info(type_, name)
            if not info:
                return
            addrs = info.parsed_addresses()
            if not addrs:
                return
            ip = addrs[0]
            loop = asyncio.get_event_loop()
            asyncio.run_coroutine_threadsafe(_handle(ip), loop)
        except Exception as e:
            print("[zeroconf] update_service error:", e)

    def remove_service(self, zc: Zeroconf, type_: str, name: str):
        """
        We don’t delete from DB (keeps historical view), but you could mark last_seen here.
        """
        try:
            # If you want: mark device stale in DB or broadcast a 'device.offline' event.
            pass
        except Exception as e:
            print("[zeroconf] remove_service error:", e)

def start_zeroconf():
    """
    Start browsers for common mDNS service types.
    """
    try:
        for t in [
            "_http._tcp.local.",
            "_workstation._tcp.local.",
            "_hap._tcp.local.",
            "_ipp._tcp.local.",
        ]:
            ServiceBrowser(ZC, t, _Listener())
        print("[zeroconf] browsers started")
    except Exception as e:
        print("[zeroconf] start error:", e)

def stop_zeroconf():
    try:
        ZC.close()
        print("[zeroconf] closed")
    except Exception as e:
        print("[zeroconf] stop error:", e)
