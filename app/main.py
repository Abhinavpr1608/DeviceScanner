from pathlib import Path
from dotenv import load_dotenv
import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db.database import init_db
from app.api.routes import api_router


# --- Setup paths and environment ---
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

app = FastAPI(title="Specula — IoT Vulnerability Mapper", version="0.2.0")

# --- Register all API routes before serving frontend ---
app.include_router(api_router)

# --- Serve minimal frontend (after API) ---
frontend_dir = ROOT / "minimal_frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="static")
else:
    print("[specula] ⚠️ Warning: minimal_frontend folder not found at", frontend_dir)


# --- Startup hooks ---
@app.on_event("startup")
def on_startup():
    print("[specula] 🚀 Starting up Specula server...")
    init_db()

    try:
        import threading
        from app.services.zeroconf_discovery import start_zeroconf
        threading.Thread(target=start_zeroconf, daemon=True).start()
        print("[specula] ✅ Zeroconf discovery started.")
    except Exception as e:
        print("[specula] ⚠️ Zeroconf start error:", e)


# --- Shutdown hooks ---
@app.on_event("shutdown")
def on_shutdown():
    print("[specula] 🧹 Shutting down Zeroconf...")
    try:
        from app.services.zeroconf_discovery import stop_zeroconf
        stop_zeroconf()
    except Exception:
        pass
