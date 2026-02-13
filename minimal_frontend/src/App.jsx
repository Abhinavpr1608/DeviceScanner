import React, { useEffect, useState, useRef } from "react";
import { BrowserRouter as Router, Routes, Route, Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";

/*
  Compatibility shim:
  - Some clients / older code call /api/scan_with_ml which your backend doesn't expose.
  - This small fetch wrapper rewrites such requests to /api/scan so they succeed.
  - It's safe and local to the frontend; remove it later if you permanently migrate clients.
*/
(function installFetchShim() {
  if (typeof window === "undefined" || !window.fetch) return;
  try {
    const _origFetch = window.fetch.bind(window);
    window.fetch = async function (input, init) {
      try {
        // handle string URL and Request objects
        if (typeof input === "string") {
          if (input.includes("/api/scan_with_ml")) {
            input = input.replace("/api/scan_with_ml", "/api/scan");
          }
        } else if (input && input.url && typeof input.url === "string") {
          if (input.url.includes("/api/scan_with_ml")) {
            const newUrl = input.url.replace("/api/scan_with_ml", "/api/scan");
            // create a new Request preserving method/headers/body
            input = new Request(newUrl, {
              method: input.method,
              headers: input.headers,
              body: input.body,
              mode: input.mode,
              credentials: input.credentials,
              cache: input.cache,
              redirect: input.redirect,
              referrer: input.referrer,
              integrity: input.integrity,
            });
          }
        }
      } catch (e) {
        // unexpected shim error — fallback to original input unchanged
      }
      return _origFetch(input, init);
    };
    console.debug("[specula] fetch shim installed (scan_with_ml -> scan)");
  } catch (e) {
    // don't break app if shim fails
    console.warn("[specula] fetch shim failed to install", e);
  }
})();

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

function Header() {
  return (
    <header className="bg-gradient-to-r from-sky-700 via-indigo-600 to-purple-700 text-white shadow-md">
      <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-lg bg-white/10 flex items-center justify-center">
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" className="w-8 h-8 text-white opacity-90">
              <path fill="currentColor" d="M12 2L3 7v6c0 5 3.8 9.7 9 11 5.2-1.3 9-6 9-11V7l-9-5z" />
            </svg>
          </div>
          <div>
            <h1 className="text-xl font-semibold">Specula</h1>
            <div className="text-xs text-white/80">IoT Vulnerability Mapper</div>
          </div>
        </div>

        <nav className="flex items-center gap-4">
          <Link to="/" className="hover:underline">Home</Link>
          <Link to="/scan" className="hover:underline">Scan</Link>
          <a href="#" className="bg-white/10 px-3 py-1 rounded-md text-sm hover:bg-white/20">Docs</a>
        </nav>
      </div>
    </header>
  );
}

function Hero() {
  const navigate = useNavigate();
  return (
    <section className="relative overflow-hidden">
      <div className="max-w-6xl mx-auto px-6 py-20 grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
        <motion.div initial={{ x: -40, opacity: 0 }} animate={{ x: 0, opacity: 1 }} transition={{ duration: 0.6 }}>
          <h2 className="text-4xl font-extrabold text-slate-900">Discover & secure devices on your LAN</h2>
          <p className="mt-4 text-lg text-slate-700">
            Specula scans your local Wi-Fi or LAN, identifies devices, finds open ports and evaluates risk.
          </p>

          <div className="mt-6 flex gap-3">
            <button onClick={() => navigate('/scan')} className="px-5 py-3 rounded-lg bg-indigo-600 text-white font-medium shadow hover:bg-indigo-700">
              Run a Scan
            </button>
            <a href="#features" className="px-5 py-3 rounded-lg border border-slate-200 text-slate-700">Learn more</a>
          </div>

          <div className="mt-8 grid grid-cols-2 gap-4">
            <StatCard title="Local-first" subtitle="No cloud required" />
            <StatCard title="WebSocket" subtitle="Live scan updates" />
            <StatCard title="Extensible" subtitle="Plugin-friendly" />
            <StatCard title="Lightweight" subtitle="Fast on any device" />
          </div>
        </motion.div>

        <motion.div initial={{ scale: 0.95, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ duration: 0.6 }}>
          <div className="rounded-2xl p-6 bg-gradient-to-tr from-white to-slate-50 shadow-xl">
            <MockDeviceGraphic />
          </div>
        </motion.div>
      </div>

      <div id="features" className="max-w-6xl mx-auto px-6 pb-16">
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Feature title="Network Scanning" desc="Nmap + socket fallbacks reliably discover hosts and ports." />
          <Feature title="Vendor Detection" desc="OUI lookup maps MAC prefixes to vendor names." />
          <Feature title="Risk Assessment" desc="Simple rule-based model labels devices as Low/Medium/High." />
        </motion.div>
      </div>
    </section>
  );
}

function StatCard({ title, subtitle }) {
  return (
    <div className="bg-white p-4 rounded-xl shadow-sm border">
      <div className="text-sm text-slate-500">{title}</div>
      <div className="font-semibold mt-1">{subtitle}</div>
    </div>
  );
}

function Feature({ title, desc }) {
  return (
    <div className="bg-white/80 rounded-xl p-6 shadow">
      <div className="text-xl font-semibold">{title}</div>
      <p className="mt-2 text-slate-600">{desc}</p>
    </div>
  );
}

function MockDeviceGraphic() {
  return (
    <div className="flex items-center justify-center h-72">
      <svg viewBox="0 0 600 400" className="w-full h-full">
        <defs>
          <linearGradient id="g1" x1="0" x2="1">
            <stop offset="0%" stopColor="#7c3aed" />
            <stop offset="100%" stopColor="#06b6d4" />
          </linearGradient>
        </defs>
        <rect rx="20" width="100%" height="100%" fill="url(#g1)" opacity="0.12" />
      </svg>
    </div>
  );
}

// ---------------------------
// Scan Page
// ---------------------------
function ScanPage() {
  const [scanning, setScanning] = useState(false);
  const [devices, setDevices] = useState([]);
  const [progressText, setProgressText] = useState('');
  const wsRef = useRef(null);

  useEffect(() => {
    try {
      const wsUrl = import.meta.env.VITE_WS_URL
        ? import.meta.env.VITE_WS_URL
        : window.location.origin.replace('http', 'ws') + '/api/ws/updates';

      const ws = new WebSocket(wsUrl);
      ws.onopen = () => console.log('websocket open');
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === 'device_found') {
            setDevices(prev => {
              const idx = prev.findIndex(d => d.ip === msg.device.ip);
              if (idx >= 0) {
                const updated = [...prev];
                updated[idx] = msg.device;
                return updated;
              }
              return [...prev, msg.device];
            });
          }
        } catch {}
      };
      wsRef.current = ws;
      return () => ws.close();
    } catch {}
  }, []);

  async function startScan() {
    setScanning(true);
    setDevices([]);
    setProgressText("Starting scan...");

    try {
      const url = `${API_BASE}/scan?target_range=auto`;
      const resp = await fetch(url);

      if (!resp.ok) {
        const t = await resp.text();
        setProgressText(`Scan failed: ${resp.status}\n\n${t}`);
        return;
      }

      const data = await resp.json();
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        setDevices(data.devices || []);
      }

      setProgressText(`Finished: ${data.count} devices`);
    } catch (err) {
      console.error(err);
      setProgressText("Scan failed — check console.");
    } finally {
      setScanning(false);
    }
  }

  return (
    <div className="max-w-6xl mx-auto px-6 py-12">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-white rounded-2xl shadow p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold">Run Network Scan</h2>
            <p className="text-slate-600">Scan your network and detect vulnerable devices.</p>
          </div>

          <button
            onClick={startScan}
            disabled={scanning}
            className="px-4 py-2 rounded-md bg-indigo-600 text-white shadow hover:bg-indigo-700 disabled:opacity-50"
          >
            {scanning ? "Scanning..." : "Start Scan"}
          </button>
        </div>

        <div className="mt-4 text-sm text-slate-500 whitespace-pre-wrap">{progressText}</div>

        <div className="mt-6">
          <DeviceTable devices={devices} />
        </div>
      </motion.div>
    </div>
  );
}

function RiskPill({ risk }) {
  const klass =
    risk === "High"
      ? "bg-red-100 text-red-800"
      : risk === "Medium"
      ? "bg-yellow-100 text-yellow-800"
      : "bg-green-100 text-green-800";

  return (
    <span className={`px-2 py-1 rounded-full text-sm font-medium ${klass}`}>
      {risk}
    </span>
  );
}

function DeviceTable({ devices }) {
  return (
    <div className="overflow-x-auto mt-4">
      <table className="w-full text-left table-auto border-collapse">
        <thead>
          <tr className="text-xs text-slate-500 border-b">
            <th className="py-2">IP</th>
            <th>Hostname</th>
            <th>Vendor</th>
            <th>Open TCP</th>
            <th>Open UDP</th>
            <th>Risk</th>
          </tr>
        </thead>

        <tbody>
          {devices.map((d, i) => (
            <tr key={d.ip || i} className="border-b hover:bg-slate-50 transition">
              <td className="py-3 text-sm">{d.ip}</td>
              <td className="text-sm">{d.hostname || "-"}</td>
              <td className="text-sm">{d.vendor || "-"}</td>
              <td className="text-sm">{Array.isArray(d.open_tcp) ? d.open_tcp.join(", ") : d.open_tcp}</td>
              <td className="text-sm">{Array.isArray(d.open_udp) ? d.open_udp.join(", ") : d.open_udp}</td>
              <td className="text-sm">
                <RiskPill risk={d.risk || "Unknown"} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white">
        <Header />
        <Routes>
          <Route path="/" element={<HomeView />} />
          <Route path="/scan" element={<ScanPage />} />
        </Routes>

        <footer className="mt-12 py-8 text-center text-sm text-slate-500">
          © {new Date().getFullYear()} Specula — built with ❤️
        </footer>
      </div>
    </Router>
  );
}

function HomeView() {
  return (
    <main>
      <Hero />
      <div className="max-w-6xl mx-auto px-6 py-12">
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="grid grid-cols-1 md:grid-cols-3 gap-6"
        >
          <DetailCard title="Privacy-first" body="Everything runs locally on your network." />
          <DetailCard title="Easy UI" body="Simple dashboard with risk badges." />
          <DetailCard title="Fast detection" body="Optimized scanning pipeline with fallbacks." />
        </motion.div>
      </div>
    </main>
  );
}

function DetailCard({ title, body }) {
  return (
    <div className="bg-white p-6 rounded-xl shadow">
      <h3 className="font-semibold text-lg">{title}</h3>
      <p className="mt-2 text-slate-600">{body}</p>
    </div>
  );
}
