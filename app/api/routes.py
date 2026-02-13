from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from app.services.scanner import run_scan
from app.services.ml_model import load_or_train_model, device_to_features, predict_label
from app.db import crud, database, models
from app.utils.ws_manager import ws_manager
import threading, time

# ==============================================================
#   GLOBALS
# ==============================================================
_scan_lock = threading.Lock()
_last_scan_ts = 0.0
_MIN_SCAN_INTERVAL = 3.0  # seconds

# ==============================================================
#   ROUTER SETUP
# ==============================================================
api_router = APIRouter(prefix="/api")

# ==============================================================
#   REQUEST MODEL
# ==============================================================
class ScanRequest(BaseModel):
    target_range: str | None = None
    ports: str | None = None


# ==============================================================
#   POST /api/scan → MAIN SCAN ENDPOINT
# ==============================================================
@api_router.post("/scan")
def scan_network(req: ScanRequest):
    """Perform a network scan and run the ML model to classify risks."""

    global _last_scan_ts
    with _scan_lock:
        now = time.time()
        if now - _last_scan_ts < _MIN_SCAN_INTERVAL:
            raise HTTPException(status_code=429, detail="Scan already in progress. Try again later.")
        _last_scan_ts = now

    devices = run_scan(req.target_range, req.ports)
    model = load_or_train_model()

    rows, resp = [], []
    for d in devices:
        label = predict_label(model, device_to_features(d))
        rows.append({**d, "risk": label})
        resp.append({**d, "risk": label})

    crud.bulk_upsert_devices(rows)
    return {"count": len(resp), "devices": resp}


# ==============================================================
#   GET /api/scan → BROWSER-FRIENDLY ALIAS
# ==============================================================
@api_router.get("/scan")
def scan_network_get(
    target_range: str = "auto",
    ports: str = "22,23,53,80,443,554,8080,8443,8000,8008,1883,8883,5353,1900,161",
):
    """Trigger scan from browser using query parameters."""
    req = ScanRequest(target_range=target_range, ports=ports)
    return scan_network(req)


# ==============================================================
#   GET /api/devices → LIST STORED DEVICES
# ==============================================================
@api_router.get("/devices")
def list_devices(limit: int = 100, offset: int = 0):
    """Fetch recent scanned devices from the database."""
    with database.session_scope() as s:
        q = (
            s.query(models.Device)
            .order_by(models.Device.last_seen.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        out = []
        for d in q:
            out.append({
                "id": d.id,
                "ip": d.ip,
                "hostname": d.hostname,
                "mac": d.mac,
                "vendor": d.vendor,
                "open_tcp": [int(x) for x in (d.open_tcp or "").split(",") if x],
                "open_udp": [int(x) for x in (d.open_udp or "").split(",") if x],
                "risk": d.risk,
                "first_seen": d.first_seen,
                "last_seen": d.last_seen
            })
        return {"count": len(out), "devices": out}


# ==============================================================
#   GET /api/scan/host/{ip}/sv → SERVICE DETECTION
# ==============================================================
@api_router.get("/scan/host/{ip}/sv")
def scan_host_service_detection(ip: str, ports: str = "22,23,53,80,443,554,8080,8443"):
    """Run nmap service detection (-sV) for a specific host."""
    try:
        import nmap, os
        nmap_path = os.getenv("NMAP_PATH")
        nm = nmap.PortScanner(nmap_search_path=(nmap_path,)) if nmap_path else nmap.PortScanner()
        args = "-sT -Pn -n -sV -T4 --max-retries 2 --host-timeout 45s"
        nm.scan(hosts=ip, ports=ports, arguments=args)

        tcp = nm[ip].get("tcp") if ip in nm.all_hosts() else {}
        services = []
        for p, info in (tcp or {}).items():
            if info.get("state") == "open":
                services.append({
                    "port": p,
                    "name": info.get("name"),
                    "product": info.get("product"),
                    "version": info.get("version")
                })
        return {"ip": ip, "services": services}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==============================================================
#   WEBSOCKET /api/ws/updates → LIVE UPDATES
# ==============================================================
@api_router.websocket("/ws/updates")
async def ws_updates(ws: WebSocket):
    """Live updates via WebSocket."""
    await ws_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(ws)


# ==============================================================
#   DEBUG: SHOW ALL ROUTES
# ==============================================================
@api_router.get("/_debug/routes")
def debug_routes():
    """List all active FastAPI routes."""
    from fastapi.routing import APIRoute
    from app.main import app
    return [
        {"path": r.path, "methods": sorted(list(r.methods))}
        for r in app.router.routes if isinstance(r, APIRoute)
    ]
