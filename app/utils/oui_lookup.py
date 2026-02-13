# app/utils/oui_lookup.py
import re
from pathlib import Path
from typing import Dict, Tuple

def _norm_prefix(s: str) -> str:
    """
    Normalize an OUI prefix to 6 hex chars, lowercase, no separators.
    Accepts forms like 'ac-84-c6', 'AC:84:C6', 'ac84c6'.
    """
    if not isinstance(s, str):
        return ""
    s = s.replace("\ufeff", "")  # strip UTF-8 BOM if present
    return re.sub(r"[^0-9a-fA-F]", "", s).lower()[:6]

def _read_text_with_debug(path: Path) -> Tuple[str, Path]:
    """
    Read text from `path`; if not found, fall back to project root /oui.csv.
    Print a small debug preview so you can see what was loaded.
    """
    p = Path(path)
    if not p.exists():
        p = Path(__file__).resolve().parents[2] / "oui.csv"
    try:
        text = p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        text = p.read_bytes().decode("utf-8", "ignore")
    preview = text[:120].replace("\n", "\\n")
    print(f"[specula] OUI path: {p}  size={len(text)} bytes  preview='{preview}'")
    return text, p

def load_oui_map(csv_path: Path) -> Dict[str, str]:
    """
    Load an OUI map from oui.csv.

    Supported formats:
      1) Standard CSV, one per line:
            ac84c6,TP-Link
            901057,Xiaomi
            ...
      2) Compact single-line:
            ac84c6,TP-Link 901057,Xiaomi 546ceb,Samsung

    Returns: dict like {'ac84c6': 'TP-Link', ...}
    """
    mapping: Dict[str, str] = {}
    try:
        text, used_path = _read_text_with_debug(Path(csv_path))

        # Pass 1: normal CSV (line-based)
        for line in text.splitlines():
            line = line.strip()
            if not line or "," not in line:
                continue
            prefix, vendor = line.split(",", 1)
            p = _norm_prefix(prefix)
            v = vendor.strip()
            if len(p) == 6 and v:
                mapping[p] = v

        # Pass 2: compact single-line fallback
        if not mapping:
            # Matches "001122,Vendor" allowing ":" or "-" in prefix
            pairs = re.findall(r"([0-9A-Fa-f:\-]{6,})\s*,\s*([^\s,][^ \r\n]*)", text)
            for prefix, vendor in pairs:
                p = _norm_prefix(prefix)
                v = vendor.strip()
                if len(p) == 6 and v:
                    mapping[p] = v

        print(f"[specula] ✅ Loaded {len(mapping)} OUI entries from {used_path}")
        if mapping:
            sample = list(mapping.items())[:4]
            print(f"[specula] OUI sample: {sample}")
    except Exception as e:
        print(f"[specula] ⚠️ load_oui_map error: {e}")
    return mapping

def mac_to_vendor(mac: str, oui_map: Dict[str, str]) -> str:
    """
    Return vendor name for a given MAC using the provided OUI map.
    """
    if not mac:
        return ""
    return oui_map.get(_norm_prefix(mac), "")
