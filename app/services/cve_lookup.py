import requests
import os
from app.core.config import settings

NVD_BASE = "https://services.nvd.nist.gov/rest/json/cves/2.0"

def search_cves(keyword: str, max_results: int = 5):
    params = {"keyword": keyword, "resultsPerPage": max_results}
    headers = {}
    if settings.NVD_API_KEY:
        headers["apiKey"] = settings.NVD_API_KEY
    try:
        r = requests.get(NVD_BASE, params=params, headers=headers, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        return {"error": f"Failed to query NVD: {e}", "vulnerabilities": []}

    out = []
    for item in data.get("vulnerabilities", []):
        cve = item.get("cve", {})
        cve_id = cve.get("id")
        descs = cve.get("descriptions", [])
        desc = descs[0]["value"] if descs else ""
        metrics = cve.get("metrics", {})
        cvss = None
        for key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
            if key in metrics and metrics[key]:
                cvss = metrics[key][0].get("cvssData", {}).get("baseScore")
                break
        out.append({"id": cve_id, "description": desc, "cvss_base": cvss})
    return out
