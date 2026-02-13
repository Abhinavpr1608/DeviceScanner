# Specula — IoT Device Vulnerability Mapper (Backend-first, VS Code)

This is a **backend-first** implementation using **FastAPI** with a **minimal frontend** (one HTML page)
so you can replace/upgrade the UI later (React, Next.js, etc.) without touching the backend.

## Quick start (VS Code)
1) Make sure **Python 3.10+** is installed.
2) (Windows) Install Nmap (https://nmap.org/download.html). On Linux/macOS: `sudo apt install nmap` or `brew install nmap`.
3) In VS Code:
   - Open folder `specula-backend`
   - Create a virtual env and install deps:
     ```bash
     python -m venv .venv
     # Activate:
     #   Windows PowerShell: .venv\Scripts\Activate.ps1
     #   macOS/Linux: source .venv/bin/activate
     pip install -r requirements.txt
     ```
   - Copy `.env.example` to `.env` and adjust values if needed.
   - Press **F5** (there's a launch config) or run:
     ```bash
     uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
     ```

4) Open the minimal UI at `http://localhost:8000` (served from `minimal_frontend/index.html`).
5) API docs: `http://localhost:8000/docs`

> Tip: If nmap isn't installed, the scanner falls back to a **mock scan** so you can still demo the flow.

## Key endpoints
- `POST /api/scan` -> run a network scan (range, ports) and store devices
- `GET /api/devices` -> list discovered devices
- `GET /api/devices/{device_id}` -> device details
- `POST /api/cves/search` -> search NVD by keyword (vendor/model)
- `POST /api/predict` -> risk prediction from features
- `POST /api/pipeline` -> scan -> label risk -> optional CVE lookup

## Replace the UI later
Keep the API stable and you can swap the UI at any time (React/Next.js/Tailwind etc.).
