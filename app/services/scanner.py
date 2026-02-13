# app/services/scanner.py
from typing import List, Dict, Set
import os
import subprocess
import re
import socket
import time
from pathlib import Path

TCP_DEFAULT = [22, 23, 53, 80, 443, 554, 8000, 8008, 8080, 8443, 1883, 8883]
UDP_DEFAULT = [1900, 5353, 161]  # SSDP, mDNS, SNMP

# OUI / Vendor lookup
from app.utils.oui_lookup import load_oui_map, mac_to_vendor
try:
    OUI_PATH = Path(__file__).resolve().parents[2] / "oui.csv"
    OUI_MAP = load_oui_map(OUI_PATH)
except Exception as e:
    print("[specula] ⚠️ Could not load OUI map:", e)
    OUI_MAP = {}

# Manual vendor corrections (if CSV misses)
MANUAL_VENDOR = {
    "ac84c6": "TP-Link",
    "901057": "Xiaomi",
    "546ceb": "Samsung",
    "3003c8": "OnePlus",
}

# Optional Scapy ARP sweep (best-effort)
try:
    from scapy.all import arping, conf  # type: ignore
    _SCAPY_OK = True
except Exception:
    _SCAPY_OK = False

# Optional Zeroconf (mDNS)
try:
    from zeroconf import Zeroconf, ServiceBrowser, ServiceListener, IPVersion  # type: ignore
    _ZC_OK = True
except Exception:
    _ZC_OK = False


def autodetect_cidr() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        a, b, c, _ = local_ip.split(".")
        return f"{a}.{b}.{c}.0/24"
    except Exception:
        return "192.168.0.0/24"


def _win_arp_table() -> dict:
    try:
        out = subprocess.check_output(
            ["arp", "-a"],
            text=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        ip_mac = {}
        for line in out.splitlines():
            m = re.search(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-f]{2}(?:-[0-9a-f]{2}){5})", line, re.I)
            if m:
                ip, mac = m.group(1), m.group(2).replace("-", ":").lower()
                ip_mac[ip] = mac
        return ip_mac
    except Exception:
        return {}


def _ping(ip: str):
    try:
        subprocess.run(
            ["ping", "-n", "1", "-w", "400", ip],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=1.2,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        pass


def _scapy_arp_sweep(cidr: str) -> dict:
    if not _SCAPY_OK:
        return {}
    try:
        conf.verb = 0
        ans, _ = arping(cidr, timeout=3)
        result = {}
        for _, rcv in ans:
            result[rcv.psrc] = rcv.hwsrc.lower()
        return result
    except Exception:
        return {}


def _socket_probe(ip: str, ports: List[int], timeout=0.6) -> List[int]:
    open_ports = []
    for p in ports:
        try:
            with socket.create_connection((ip, p), timeout=timeout):
                open_ports.append(p)
        except Exception:
            pass
    return open_ports


def _reverse_dns(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except Exception:
        return ""


def _netbios_name_windows(ip: str) -> str:
    try:
        r = subprocess.run(
            ["nbtstat", "-A", ip],
            capture_output=True,
            text=True,
            timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode == 0:
            for line in r.stdout.splitlines():
                m = re.search(r"^\s*([^\s<]{1,63})\s+<\d{2}>\s+UNIQUE", line, re.I)
                if m:
                    return m.group(1).strip()
    except Exception:
        pass
    return ""


def _ping_a_name(ip: str) -> str:
    try:
        r = subprocess.run(
            ["ping", "-a", "-n", "1", "-w", "500", ip],
            capture_output=True,
            text=True,
            timeout=2,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        m = re.search(r"Pinging\s+([^\s\[]+)\s+\[{}\]".format(re.escape(ip)), r.stdout)
        if m:
            return m.group(1).strip()
    except Exception:
        pass
    return ""


# ---------- mDNS (Bonjour) discovery (improved) ----------
def _mdns_names(timeout_sec: float = 5.0) -> Dict[str, str]:
    if not _ZC_OK:
        return {}

    SRV_TYPES = [
        "_workstation._tcp.local.",
        "_http._tcp.local.",
        "_ssh._tcp.local.",
        "_airplay._tcp.local.",
        "_googlecast._tcp.local.",
        "_ipp._tcp.local.",
        "_printer._tcp.local.",
        "_device-info._tcp.local.",
        "_hap._tcp.local.",
        "_raop._tcp.local.",
        "_smb._tcp.local.",
        "_afpovertcp._tcp.local.",
        "_spotify-connect._tcp.local.",
        "_adb._tcp.local.",
    ]

    class _ZCListener(ServiceListener):
        def __init__(self):
            self.ip_to_names: Dict[str, Set[str]] = {}
            self.names: Set[str] = set()

        def _add(self, name: str, info) -> None:
            if not info:
                return
            server = (getattr(info, "server", "") or "").rstrip(".")
            inst = name.split("._", 1)[0].rstrip(".") if name else ""
            candidates: Set[str] = set(filter(None, [server, inst]))
            addrs = []
            try:
                addrs = list(getattr(info, "parsed_addresses", lambda: [])())
            except Exception:
                pass
            for ip in addrs:
                self.ip_to_names.setdefault(ip, set()).update(candidates)
            self.names.update(candidates)

        def add_service(self, zc, srvtype, name):
            try:
                info = zc.get_service_info(srvtype, name, 2000)
                self._add(name, info)
            except Exception:
                pass

        def update_service(self, zc, srvtype, name):
            try:
                info = zc.get_service_info(srvtype, name, 2000)
                self._add(name, info)
            except Exception:
                pass

        def remove_service(self, zc, srvtype, name):
            pass

    try:
        zc = Zeroconf(ip_version=IPVersion.All)
    except Exception:
        return {}

    listener = _ZCListener()
    browsers = []
    try:
        for t in SRV_TYPES:
            try:
                browsers.append(ServiceBrowser(zc, t, listener))
            except Exception:
                pass
        time.sleep(timeout_sec)
    finally:
        try:
            zc.close()
        except Exception:
            pass

    out: Dict[str, str] = {}

    def _pick_name(names: Set[str]) -> str:
        if not names:
            return ""
        return sorted(names, key=lambda n: (not n.endswith(".local"), len(n), n))[0]

    for ip, names in listener.ip_to_names.items():
        if ":" in ip:
            continue
        chosen = _pick_name(names)
        if chosen:
            out[ip] = chosen

    for nm in list(listener.names):
        base = nm.rstrip(".")
        candidates = [base, f"{base}.local"]
        for cand in candidates:
            try:
                ipv4 = socket.gethostbyname(cand)
                if ipv4 and ipv4.count(".") == 3:
                    out.setdefault(ipv4, base if base else cand)
                    break
            except Exception:
                continue

    return out
# ---------- end improved mDNS ----------


def _resolve_hostname(ip: str, nm=None, mdns_map: Dict[str, str] | None = None) -> str:
    try:
        if nm and ip in nm.all_hosts():
            name = nm[ip].hostname() or ""
            if name:
                return name
    except Exception:
        pass

    if mdns_map:
        name = mdns_map.get(ip, "")
        if name:
            return name

    name = _reverse_dns(ip)
    if name:
        return name

    name = _netbios_name_windows(ip)
    if name:
        return name

    return _ping_a_name(ip)


# ---------- MAIN SCAN ----------
def run_scan(target_range: str | None = None, ports: str | None = None) -> List[Dict]:
    print("\n[specula] run_scan → start")

    if not target_range or target_range == "auto":
        target_range = autodetect_cidr()

    if ports:
        tcp_ports = [int(x) for x in ports.split(",") if x.strip().isdigit()]
        tcp_ports = tcp_ports or TCP_DEFAULT
    else:
        tcp_ports = TCP_DEFAULT
    udp_ports = UDP_DEFAULT

    up_hosts: List[str] = []
    try:
        import nmap
        nm_disc = nmap.PortScanner()
        discover_args = "-sn -PR -n -T4 --send-eth"
        nm_disc.scan(hosts=target_range, arguments=discover_args)
        up_hosts = [h for h in nm_disc.all_hosts() if nm_disc[h].state() == "up"]
        print("[specula] hosts up:", up_hosts)
    except Exception as e:
        print("[specula] discovery exception:", e)

    if not up_hosts:
        arp_map_scapy = _scapy_arp_sweep(target_range)
        up_hosts = list(arp_map_scapy.keys())

    if not up_hosts:
        print("[specula] No hosts up → return []")
        return []

    for h in up_hosts:
        _ping(h)
    arp_map = _win_arp_table() or _scapy_arp_sweep(target_range)

    mdns_map = _mdns_names(timeout_sec=5.0)
    print(f"[specula] mDNS discovered: {len(mdns_map)} entries")

    devices: List[Dict] = []
    import nmap
    nm = nmap.PortScanner()

    for host in up_hosts:
        open_tcp, open_udp = [], []
        try:
            args_tcp = "-sT -Pn -n -T4 --max-retries 2 --host-timeout 25s"
            nm.scan(hosts=host, ports=",".join(map(str, tcp_ports)), arguments=args_tcp)
            tcp = nm[host].get("tcp") if host in nm.all_hosts() else {}
            open_tcp = [p for p, info in (tcp or {}).items() if info.get("state") == "open"]
        except Exception:
            pass

        if not open_tcp:
            open_tcp = _socket_probe(host, tcp_ports)

        try:
            args_udp = "-sU -Pn -n -T4 --max-retries 1 --host-timeout 25s"
            nm.scan(hosts=host, ports=",".join(map(str, udp_ports)), arguments=args_udp)
            udp = nm[host].get("udp") if host in nm.all_hosts() else {}
            open_udp = [p for p, info in (udp or {}).items() if info.get("state") == "open"]
        except Exception:
            pass

        mac = arp_map.get(host, "")
        vendor = mac_to_vendor(mac, OUI_MAP) if mac else ""
        if not vendor and mac:
            pref = mac.replace(":", "").replace("-", "").lower()[:6]
            vendor = MANUAL_VENDOR.get(pref, "")

        hostname = _resolve_hostname(host, nm, mdns_map)

        devices.append({
            "ip": host,
            "hostname": hostname,
            "mac": mac,
            "vendor": vendor,
            "open_tcp": sorted(set(open_tcp)),
            "open_udp": sorted(set(open_udp)),
        })

    print("[specula] devices (real) →", devices)
    return devices
