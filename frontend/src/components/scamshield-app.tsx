"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  Activity, AlertTriangle, ArrowDownRight, ArrowRight, BarChart3,
  Check, CheckCircle2, ChevronRight, CircleHelp, Clock3,
  FileImage, FileSearch2, Fingerprint, Gauge, Globe2, LayoutDashboard,
  Link2, LockKeyhole, MessageSquareText, ScanLine, Shield, ShieldAlert,
  ShieldCheck, Sparkles, UploadCloud,
} from "lucide-react";

type Mode = "message" | "url" | "screenshot";
type ScanResult = {
  id: string;
  prediction: string;
  confidence: number | null;
  risk_score: number;
  risk_level: "low" | "medium" | "high" | "critical";
  indicators: { type: string; description: string; evidence?: string; severity?: string }[];
  recommendations: string[];
  explanation: string;
  model_version: string;
  extracted_text?: string;
  ocr_quality?: string;
};
type Overview = { total_scans: number; message_scans: number; url_scans: number; screenshot_scans: number; high_risk: number; risk_distribution: Record<string, number> };
type TrendData = { days: number; points: { date: string; total: number; high_risk: number }[] };
type HistoryItem = { id: string; scan_type: Mode; risk_score: number; risk_level: string; model_prediction: string; created_at: string };
type SessionUser = { id: string; name: string; email: string; role: string; scan_retention_days: number };
type Section = "overview" | "message" | "url" | "screenshot" | "history" | "analytics" | "settings";

const API = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const numberFormatter = new Intl.NumberFormat("en-US");
const navItems: { id: Section; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "message", label: "Message scan", icon: MessageSquareText },
  { id: "url", label: "URL scan", icon: Link2 },
  { id: "screenshot", label: "Screenshot scan", icon: ScanLine },
  { id: "history", label: "Scan history", icon: Clock3 },
  { id: "analytics", label: "Analytics", icon: BarChart3 },
  { id: "settings", label: "Settings", icon: Gauge },
];

const samples = [
  { label: "Urgent account", value: "Your account is locked. Send your OTP now to restore access." },
  { label: "Job offer", value: "Congratulations! You are hired for a remote role. Pay a small processing fee today to secure your position." },
  { label: "Prize message", value: "You have won a reward. Click the link to claim it now." },
];

function nicePrediction(value: string) {
  return value.replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

function riskClass(value: string) {
  return value === "critical" || value === "high" ? "high" : value;
}

export default function ScamShieldApp() {
  const [section, setSection] = useState<Section>("overview");
  const [mode, setMode] = useState<Mode>("message");
  const [message, setMessage] = useState("");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [dragging, setDragging] = useState(false);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [error, setError] = useState("");
  const [scanning, setScanning] = useState(false);
  const [connected, setConnected] = useState<boolean | null>(null);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [trend, setTrend] = useState<TrendData | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [historyOffset, setHistoryOffset] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [user, setUser] = useState<SessionUser | null>(null);

  useEffect(() => {
    fetch(`${API}/api/v1/health`)
      .then((response) => setConnected(response.ok))
      .catch(() => setConnected(false));
    fetch(`${API}/api/v1/auth/me`, { credentials: "include" })
      .then((response) => response.ok ? response.json() : null)
      .then((data) => data && setUser(data))
      .catch(() => undefined);
    fetch(`${API}/api/v1/analytics/overview`, { credentials: "include" })
      .then((response) => response.ok ? response.json() : null)
      .then((data) => data && setOverview(data))
      .catch(() => undefined);
    fetch(`${API}/api/v1/analytics/trends?days=7`, { credentials: "include" })
      .then((response) => response.ok ? response.json() : null)
      .then((data) => data && setTrend(data))
      .catch(() => undefined);
  }, []);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const title = useMemo(() => navItems.find((item) => item.id === section)?.label ?? "Overview", [section]);
  const setScanner = (nextMode: Mode) => {
    setMode(nextMode);
    setSection(nextMode);
    setResult(null);
    setError("");
  };

  async function loadHistory(offset = historyOffset) {
    setHistoryLoading(true);
    try {
      const response = await fetch(`${API}/api/v1/scans?limit=8&offset=${offset}`, { credentials: "include" });
      setHistory(response.ok ? await response.json() : []);
      setHistoryOffset(offset);
    } catch { setHistory([]); }
    finally { setHistoryLoading(false); }
  }

  function chooseImage(next: File | null) {
    if (next && !["image/png", "image/jpeg", "image/webp"].includes(next.type)) { setError("Choose a PNG, JPG, or WebP image."); return; }
    if (next && next.size > 5 * 1024 * 1024) { setError("Image exceeds the 5 MB upload limit."); return; }
    setFile(next);
    setPreview(next ? URL.createObjectURL(next) : "");
    setError("");
  }

  async function analyze() {
    setError("");
    setResult(null);
    setScanning(true);
    try {
      let response: Response;
      if (mode === "screenshot") {
        if (!file) throw new Error("Choose a screenshot to analyze.");
        const data = new FormData();
        data.append("file", file);
        response = await fetch(`${API}/api/v1/scans/screenshot`, { method: "POST", credentials: "include", body: data });
      } else if (mode === "url") {
        if (!url.trim()) throw new Error("Enter a URL to analyze.");
        response = await fetch(`${API}/api/v1/scans/url`, {
          method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: url.trim() }),
        });
      } else {
        if (!message.trim()) throw new Error("Paste a message to analyze.");
        response = await fetch(`${API}/api/v1/scans/message`, {
          method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: message.trim() }),
        });
      }
      const payload = await response.json();
      if (!response.ok) throw new Error(response.status === 401 ? "Sign in to save and analyze a scan." : payload.detail || "The scan could not be completed.");
      setResult(payload as ScanResult);
      const summary = await fetch(`${API}/api/v1/analytics/overview`, { credentials: "include" }).then((r) => r.ok ? r.json() : null).catch(() => null);
      if (summary) setOverview(summary);
      const activity = await fetch(`${API}/api/v1/analytics/trends?days=7`, { credentials: "include" }).then((r) => r.ok ? r.json() : null).catch(() => null);
      if (activity) setTrend(activity);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Something went wrong while analyzing this content.");
    } finally {
      setScanning(false);
    }
  }

  async function signOut() {
    await fetch(`${API}/api/v1/auth/logout`, { method: "POST", credentials: "include" }).catch(() => undefined);
    setUser(null); setOverview(null); setHistory([]);
  }

  const pageTitle = section === "overview" ? "Security overview" : title;
  const isScanner = ["overview", "message", "url", "screenshot"].includes(section);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" href="/welcome" aria-label="ScamShield AI home">
          <div className="brand-mark"><ShieldCheck size={19} strokeWidth={2.2} /></div>
          <div><div className="brand-name">ScamShield <span className="brand-ai">AI</span></div><div className="brand-caption">Personal threat intelligence</div></div>
        </Link>
        <div className="nav-label">Workspace</div>
        <nav className="nav-list" aria-label="Main navigation">
          {navItems.map(({ id, label, icon: Icon }) => (
            <button key={id} className={`nav-item ${section === id ? "active" : ""}`} onClick={() => { if (id === "message" || id === "url" || id === "screenshot") setScanner(id); else { setSection(id); if (id === "history") void loadHistory(0); } }}>
              <Icon size={16} strokeWidth={1.8} /><span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-spacer" />
        <div className="privacy-card">
          <div className="privacy-card-top"><LockKeyhole size={14} /> Private by design</div>
          <p>Scan inputs are analyzed for results. Only a one-way hash and security findings are kept in local history.</p>
        </div>
        <div className="side-footer">ScamShield AI <span>·</span> Local workspace</div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>Workspace</span><ChevronRight size={13} /><strong>{pageTitle}</strong></div>
          <div className="topbar-actions">
            <div className={`connection ${connected ? "online" : ""}`}><i className="connection-dot" />{connected === null ? "Connecting" : connected ? "API connected" : "API unavailable"}</div>
            <div className="topbar-divider" /><button className="icon-button" aria-label="Help and privacy"><CircleHelp size={16} /></button>
            {user ? <div className="account-actions"><span>{user.name}</span><button onClick={signOut}>Sign out</button><div className="avatar" aria-label={`${user.name} profile`}>{user.name.slice(0, 2).toUpperCase()}</div></div> : <div className="auth-links"><Link className="sign-in-link" href="/login">Sign in</Link><Link className="create-account-link" href="/register">Create account</Link></div>}
          </div>
        </header>

        <main className="main-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> THREAT AWARENESS, MADE CLEAR</div>
              <h1>{section === "overview" ? "A clearer view of what’s suspicious." : pageTitle}</h1>
              <p>{section === "overview" ? "Scan a message, link, or screenshot. Get the signals behind the score and a practical next step." : "Review the signals carefully. A score is a triage aid, not a guarantee of safety or fraud."}</p>
            </div>
            <div className="date-chip"><Activity size={13} /> Personal scan workspace <ArrowDownRight size={13} /></div>
          </div>

          {(section === "overview" || section === "analytics") && <OverviewCards overview={overview} />}

          {isScanner && <div className="workspace-grid">
            <section className="panel scanner-panel">
              <div className="panel-header scanner-header">
                <div className="panel-title"><FileSearch2 size={16} /> New security scan</div>
                <div className="scanner-tabs" role="tablist" aria-label="Choose scanner">
                  <button role="tab" aria-selected={mode === "message"} className={`scanner-tab ${mode === "message" ? "active" : ""}`} onClick={() => setScanner("message")}><MessageSquareText size={14} />Message</button>
                  <button role="tab" aria-selected={mode === "url"} className={`scanner-tab ${mode === "url" ? "active" : ""}`} onClick={() => setScanner("url")}><Globe2 size={14} />URL</button>
                  <button role="tab" aria-selected={mode === "screenshot"} className={`scanner-tab ${mode === "screenshot" ? "active" : ""}`} onClick={() => setScanner("screenshot")}><FileImage size={14} />Image</button>
                </div>
              </div>
              <div className="scanner-body">
                {mode === "message" && <>
                  <label className="input-label" htmlFor="message-input"><span>Message content</span><span className="input-hint">{numberFormatter.format(message.length)} / 10,000 characters · SMS · Email · Job offer</span></label>
                  <textarea id="message-input" className="scan-input" maxLength={10000} value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Paste the suspicious message here. Include the full text for better context…" />
                  <div className="sample-row"><span className="sample-label">Try a sample</span>{samples.map((sample) => <button className="sample-button" key={sample.label} onClick={() => setMessage(sample.value)}>{sample.label}</button>)}</div>
                </>}
                {mode === "url" && <>
                  <label className="input-label" htmlFor="url-input"><span>Website address</span><span className="input-hint">We inspect URL text only</span></label>
                  <input id="url-input" className="scan-input url-input" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://example.com/verify-account" autoComplete="url" inputMode="url" />
                  <div className="url-safety-note"><Shield size={13} /> ScamShield never opens submitted links or connects to their destination.</div>
                  <div className="sample-row"><span className="sample-label">Try a sample</span><button className="sample-button" onClick={() => setUrl("http://192.0.2.10/account/verify?session=1")}>Raw IP address</button><button className="sample-button" onClick={() => setUrl("https://example.com/account")}>HTTPS link</button></div>
                </>}
                {mode === "screenshot" && <>
                  <div className="input-label"><span>Screenshot image</span><span className="input-hint">PNG · JPG · WebP · up to 5 MB</span></div>
                  <label className={`upload-zone ${dragging ? "dragging" : ""}`} htmlFor="image-upload" onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); chooseImage(event.dataTransfer.files?.[0] ?? null); }}>
                    <input id="image-upload" className="visually-hidden" type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => chooseImage(event.target.files?.[0] ?? null)} />
                    {preview ? <div><Image className="upload-preview" src={preview} alt="Screenshot selected for analysis" width={300} height={200} unoptimized /><strong>{file?.name}</strong><span>Click to choose a different image</span></div> : <div><UploadCloud size={23} /><strong>Drop a screenshot here or browse</strong><span>We extract readable text, then analyze it with the message scanner.</span></div>}
                  </label>
                </>}
                <div className="action-row">
                  <div className="privacy-inline"><Fingerprint size={13} /> Message content is not saved to scan history</div>
                  <button className="primary-button" onClick={analyze} disabled={scanning || (mode === "message" ? !message.trim() : mode === "url" ? !url.trim() : !file)}>
                    {scanning ? <><i className="spinner" />Analyzing</> : <><Sparkles size={14} />Analyze {mode === "url" ? "URL" : mode === "screenshot" ? "screenshot" : "message"}<ArrowRight size={14} /></>}
                  </button>
                </div>
                {error && <div className="error-banner" role="alert">{error}{error.includes("Sign in") && <Link className="error-link" href="/login">Sign in or create an account <ArrowRight size={12} /></Link>}{connected === false && <div className="error-hint">Start the API from the backend folder: <code>uvicorn app.main:app --reload</code></div>}</div>}
                {result && <ScanReport result={result} />}
              </div>
            </section>
            <div className="right-stack">
              <ThreatTrend overview={overview} trend={trend} />
              <RiskDistribution overview={overview} />
            </div>
          </div>}

          {section === "history" && <HistoryTable history={history} loading={historyLoading} offset={historyOffset} onRefresh={() => loadHistory(historyOffset)} onPage={loadHistory} />}
          {section === "analytics" && <div className="analytics-card"><div><BarChart3 size={18} /><h2>Personal scan analytics</h2><p>Counts and risk distribution from scans recorded in this local workspace.</p></div><RiskDistribution overview={overview} /></div>}
          {section === "settings" && <SettingsPanel user={user} onUpdated={setUser} onDeleted={() => { setUser(null); setOverview(null); setHistory([]); setSection("overview"); }} />}
          <footer className="page-footer"><span>ScamShield AI <span>·</span> Detection is probabilistic and can make mistakes.</span><span>Protect sensitive information. Never share OTPs or passwords.</span></footer>
        </main>
      </div>
    </div>
  );
}

function OverviewCards({ overview }: { overview: Overview | null }) {
  const cards = [
    { label: "Total scans", value: overview?.total_scans, caption: "In this workspace", icon: Activity },
    { label: "Message scans", value: overview?.message_scans, caption: "Text-based analysis", icon: MessageSquareText },
    { label: "URL scans", value: overview?.url_scans, caption: "Static URL checks", icon: Globe2 },
    { label: "High risk", value: overview?.high_risk, caption: "High or critical findings", icon: ShieldAlert },
  ];
  return <div className="overview-grid">{cards.map(({ label, value, caption, icon: Icon }) => <article className="metric-card" key={label}><div className="metric-head"><span>{label}</span><div className="metric-icon"><Icon size={15} /></div></div><div className="metric-value">{value === undefined ? "—" : numberFormatter.format(value)}</div><div className="metric-caption">{caption}</div></article>)}</div>;
}

function ScanReport({ result }: { result: ScanResult }) {
  const critical = result.risk_level === "high" || result.risk_level === "critical";
  return <section className="result-panel" aria-live="polite">
    <div className="result-top"><div className="result-status"><div className={`result-icon ${critical ? "risk-high" : "risk-safe"}`}>{critical ? <AlertTriangle size={14} /> : <ShieldCheck size={14} />}</div><div>{nicePrediction(result.prediction)}<div className="result-score">Risk score {result.risk_score}/100{result.confidence !== null && ` · Model confidence ${Math.round(result.confidence * 100)}%`}</div></div></div><span className={`risk-pill ${riskClass(result.risk_level)}`}>{result.risk_level} risk</span></div>
    <div className="result-body">
      <p className="result-explanation">{result.explanation}</p>
      {result.extracted_text && <div className="extracted-text"><div className="input-label">OCR extracted text <span className="input-hint">Quality: {result.ocr_quality}</span></div><p>{result.extracted_text}</p></div>}
      <div className="result-section-label">Signals found <span>{result.indicators.length}</span></div>
      {result.indicators.length ? <div className="indicator-list">{result.indicators.map((item, index) => <div className="indicator" key={`${item.type}-${index}`}><AlertTriangle size={12} /><span><strong>{nicePrediction(item.type)}:</strong> {item.description}{item.evidence && <em> “{item.evidence}”</em>}</span></div>)}</div> : <div className="no-indicators"><CheckCircle2 size={13} /> No configured indicators were found.</div>}
      <div className="recommendations"><div className="recommendation-title">Recommended next steps</div>{result.recommendations.map((item, index) => <div className="recommendation" key={index}><Check size={12} />{item}</div>)}</div>
      <div className="model-note">Model {result.model_version} <span>·</span> Scan ID {result.id.slice(0, 8)}</div>
    </div>
  </section>;
}

function ThreatTrend({ overview, trend }: { overview: Overview | null; trend: TrendData | null }) {
  return <section className="panel signal-card">
    <div className="signal-header"><div><div className="signal-heading">Scan activity</div><div className="signal-sub">Recent personal activity</div></div><Activity size={15} color="#8faeff" /></div>
    <div className="signal-chart">{trend?.points.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={trend.points} margin={{ top: 4, right: 2, left: -25, bottom: 0 }}><CartesianGrid stroke="rgba(148,163,184,.10)" vertical={false} /><XAxis dataKey="date" tickFormatter={(value: string) => value.slice(5)} tick={{ fill: "#718097", fontSize: 8 }} axisLine={false} tickLine={false} /><YAxis allowDecimals={false} tick={{ fill: "#718097", fontSize: 8 }} axisLine={false} tickLine={false} /><Tooltip contentStyle={{ background: "#111b2c", border: "1px solid rgba(148,163,184,.2)", borderRadius: 8, color: "#e8effb", fontSize: 10 }} /><Bar dataKey="total" name="Scans" fill="#6594f2" radius={[4, 4, 0, 0]} maxBarSize={24} /><Bar dataKey="high_risk" name="High risk" fill="#d87987" radius={[4, 4, 0, 0]} maxBarSize={24} /></BarChart></ResponsiveContainer> : <div className="empty-chart">{overview?.total_scans ? "No recent activity in the selected period" : "Your scan activity will appear here"}</div>}</div>
    <div className="signal-legend"><span><i className="legend-dot" /> Total scans</span><span><i className="legend-dot high-legend" /> High risk</span></div>
  </section>;
}

function RiskDistribution({ overview }: { overview: Overview | null }) {
  const total = overview?.total_scans ?? 0;
  const distribution = overview?.risk_distribution ?? {};
  const chartData = ["low", "medium", "high", "critical"].map((name) => ({ name, value: distribution[name] ?? 0 }));
  const chartColors: Record<string, string> = { low: "#426bb5", medium: "#638bd7", high: "#8773dc", critical: "#d86f7c" };
  return <section className="panel signal-card">
    <div className="signal-header"><div><div className="signal-heading">Risk distribution</div><div className="signal-sub">Across your saved scans</div></div><Shield size={15} color="#8faeff" /></div>
    <div className="donut-wrap"><div className="donut-chart"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={chartData} dataKey="value" nameKey="name" innerRadius={35} outerRadius={47} paddingAngle={total ? 2 : 0} stroke="none">{chartData.map((entry) => <Cell key={entry.name} fill={chartColors[entry.name]} />)}</Pie></PieChart></ResponsiveContainer><div className="donut-center">{total}<span>scans</span></div></div><div className="legend-list">{chartData.map((entry) => <div className="legend-row" key={entry.name}><i className={`dot-${entry.name}`} />{nicePrediction(entry.name)}<strong>{entry.value}</strong></div>)}</div></div>
    <div className="method-note"><strong>About these results.</strong> These are workspace-level scan totals, not global threat intelligence.</div>
  </section>;
}

function HistoryTable({ history, loading, offset, onRefresh, onPage }: { history: HistoryItem[]; loading: boolean; offset: number; onRefresh: () => Promise<void>; onPage: (offset: number) => Promise<void> }) {
  const [query, setQuery] = useState("");
  const [type, setType] = useState("all");
  const [risk, setRisk] = useState("all");
  const [after, setAfter] = useState("");
  const [error, setError] = useState("");
  const filtered = history.filter((item) => (!query || item.model_prediction.toLowerCase().includes(query.toLowerCase())) && (type === "all" || item.scan_type === type) && (risk === "all" || item.risk_level === risk) && (!after || item.created_at.slice(0, 10) >= after));
  async function remove(id: string) {
    setError("");
    try {
      const response = await fetch(`${API}/api/v1/scans/${id}`, { method: "DELETE", credentials: "include" });
      if (!response.ok) throw new Error("This scan could not be deleted.");
      await onRefresh();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "This scan could not be deleted."); }
  }
  return <section className="panel history-panel"><div className="panel-header"><div className="panel-title"><Clock3 size={16} /> Recent scans</div><div className="panel-meta">Page {Math.floor(offset / 8) + 1} · 8 per page</div></div><div className="history-filters"><input aria-label="Search scan finding" placeholder="Search findings" value={query} onChange={(event) => setQuery(event.target.value)} /><select aria-label="Filter by scanner" value={type} onChange={(event) => setType(event.target.value)}><option value="all">All scanners</option><option value="message">Message</option><option value="url">URL</option><option value="screenshot">Screenshot</option></select><select aria-label="Filter by risk" value={risk} onChange={(event) => setRisk(event.target.value)}><option value="all">All risk levels</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select><input aria-label="Show scans from date" type="date" value={after} onChange={(event) => setAfter(event.target.value)} /></div>{error && <div className="error-banner">{error}</div>}{loading ? <div className="empty-state">Loading scan history…</div> : filtered.length ? <div className="table-scroll"><table><thead><tr><th>Type</th><th>Finding</th><th>Risk</th><th>Score</th><th>Scanned</th><th /></tr></thead><tbody>{filtered.map((item) => <tr key={item.id}><td><span className="history-type">{item.scan_type === "url" ? <Link2 size={13} /> : item.scan_type === "screenshot" ? <FileImage size={13} /> : <MessageSquareText size={13} />}{item.scan_type}</span></td><td>{nicePrediction(item.model_prediction)}</td><td><span className={`risk-pill ${riskClass(item.risk_level)}`}>{item.risk_level}</span></td><td>{item.risk_score}</td><td>{new Date(item.created_at).toLocaleString()}</td><td><button className="table-action" onClick={() => void remove(item.id)}>Delete</button></td></tr>)}</tbody></table><div className="history-pagination"><button disabled={offset === 0 || loading} onClick={() => void onPage(Math.max(0, offset - 8))}>Previous</button><button disabled={history.length < 8 || loading} onClick={() => void onPage(offset + 8)}>Next</button></div></div> : <div className="empty-state"><FileSearch2 size={22} /><strong>No matching scans</strong><span>Adjust the filters or run a new scan.</span></div>}</section>;
}

function SettingsPanel({ user, onUpdated, onDeleted }: { user: SessionUser | null; onUpdated: (user: SessionUser) => void; onDeleted: () => void }) {
  const [name, setName] = useState(user?.name ?? "");
  const [retention, setRetention] = useState(String(user?.scan_retention_days ?? 90));
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [deletePassword, setDeletePassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function send(url: string, method: string, body?: object) {
    setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch(`${API}${url}`, { method, credentials: "include", headers: body ? { "Content-Type": "application/json" } : undefined, body: body ? JSON.stringify(body) : undefined });
      if (!response.ok) { const result = await response.json(); throw new Error(result.detail || "The requested change could not be saved."); }
      if (response.status === 204) return null;
      return await response.json();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The requested change could not be saved."); return undefined; }
    finally { setBusy(false); }
  }
  async function saveProfile() {
    const updated = await send("/api/v1/auth/me", "PUT", { name, scan_retention_days: Number(retention) });
    if (updated) { onUpdated(updated); setMessage("Profile and retention preferences saved."); }
  }
  async function savePassword() {
    const updated = await send("/api/v1/auth/password", "PUT", { current_password: currentPassword, new_password: newPassword });
    if (updated === null) { setCurrentPassword(""); setNewPassword(""); setMessage("Password changed. Sign in again with your new password."); }
  }
  async function deleteAccount() {
    if (!window.confirm("Permanently delete your account and all saved scan records?")) return;
    const deleted = await send("/api/v1/auth/me", "DELETE", { password: deletePassword });
    if (deleted === null) onDeleted();
  }
  return <section className="panel settings-panel"><div className="panel-header"><div className="panel-title"><Gauge size={16} /> Privacy and account settings</div></div>{!user ? <div className="settings-unauth"><span>Sign in to manage your profile and retention settings.</span><Link href="/login">Sign in <ArrowRight size={12} /></Link></div> : <>
    <div className="settings-row"><div className="settings-fields"><strong>Profile and scan retention</strong><input aria-label="Profile name" value={name} onChange={(event) => setName(event.target.value)} /><select aria-label="Scan retention period" value={retention} onChange={(event) => setRetention(event.target.value)}><option value="7">7 days</option><option value="30">30 days</option><option value="90">90 days</option><option value="365">365 days</option></select></div><button className="primary-button" disabled={busy} onClick={() => void saveProfile()}>Save preferences</button></div>
    <div className="settings-row"><div className="settings-fields"><strong>Change password</strong><input aria-label="Current password" type="password" placeholder="Current password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} /><input aria-label="New password" type="password" placeholder="New password (12+ characters)" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} /></div><button className="secondary-button" disabled={busy || !currentPassword || newPassword.length < 12} onClick={() => void savePassword()}>Update password</button></div>
    <div className="settings-row danger-row"><div className="settings-fields"><strong>Delete account and scan history</strong><span>This permanently removes your account and associated scan records.</span><input aria-label="Confirm password to delete account" type="password" placeholder="Confirm your password" value={deletePassword} onChange={(event) => setDeletePassword(event.target.value)} /></div><button className="danger-button" disabled={busy || !deletePassword} onClick={() => void deleteAccount()}>Delete account</button></div>
  </>}
  {error && <div className="error-banner settings-message">{error}</div>}{message && <div className="success-banner settings-message">{message}</div>}
  <div className="settings-row"><div><strong>Message retention</strong><span>Only a one-way SHA-256 hash and scan findings are stored. Raw messages and screenshots are discarded after processing.</span></div><span className="settings-state"><ShieldCheck size={13} /> Hash only</span></div><div className="settings-row"><div><strong>URL handling</strong><span>Submitted URLs are parsed as text. The scanner never follows, resolves, or requests them.</span></div><span className="settings-state"><CheckCircle2 size={13} /> Static only</span></div><div className="settings-row"><div><strong>External threat intelligence</strong><span>No provider is configured. Missing reputation data is not treated as evidence of safety.</span></div><span className="settings-state muted-state">Not connected</span></div></section>;
}
