from functools import lru_cache

def device_to_features(device: dict):
    # accept split ports or legacy combined
    open_tcp = device.get("open_tcp") or device.get("open_ports") or []
    if isinstance(open_tcp, str):
        open_tcp = [int(p) for p in open_tcp.split(",") if p and not p.startswith("U")]
    open_udp = device.get("open_udp") or []
    if isinstance(open_udp, str):
        open_udp = [int(p) for p in open_udp.split(",") if p]

    num_open_ports = len(open_tcp) + len(open_udp)
    has_public_ip = 0
    vendor_patch_freq = 1
    device_age_months = 24
    known_vendor = 1 if device.get("vendor") else 0
    return {
        "num_open_ports": num_open_ports,
        "vendor_patch_freq": vendor_patch_freq,
        "has_public_ip": has_public_ip,
        "device_age_months": device_age_months,
        "known_vendor": known_vendor
    }

@lru_cache(maxsize=1)
def load_or_train_model():
    # simple heuristic model stub; replace with real model if desired
    return "heuristic"

def predict_label(model, feats: dict) -> str:
    score = feats["num_open_ports"] + (0 if feats["known_vendor"] else 1)
    if score >= 4: return "High"
    if score >= 2: return "Medium"
    return "Low"
