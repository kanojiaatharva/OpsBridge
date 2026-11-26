import { FormEvent, useEffect, useMemo, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import {
  Activity, AlertCircle, ArrowDownRight, ArrowRight, BadgeCheck,
  Boxes, Check, CheckCheck, ChevronDown, CircleHelp, ClipboardCheck, Clock3,
  FileSearch, FileText, Inbox, LayoutDashboard, LogOut, Menu, MessageSquareText,
  PackageSearch, RefreshCw, Search, ShieldCheck, Sparkles, Truck, X,
} from "lucide-react";
import { api, clearToken, getToken } from "./lib/api";
import type {
  ActionRecord, AuditRecord, ExceptionRecord, Evidence, Finding, Investigation, JsonRecord,
} from "./types";

const suggestedQuestion = "Which customer orders are at risk over the next 72 hours? Investigate the reasons and recommend what we should do.";
const navItems = [
  { to: "/overview", label: "Overview", icon: LayoutDashboard },
  { to: "/exceptions", label: "Exceptions", icon: Inbox },
  { to: "/investigate", label: "Investigate", icon: Sparkles },
  { to: "/actions", label: "Action center", icon: ClipboardCheck },
  { to: "/audit", label: "Audit trail", icon: Activity },
];

function unwrapItems<T>(value: unknown): T[] {
  if (Array.isArray(value)) return value as T[];
  if (value && typeof value === "object" && Array.isArray((value as { items?: unknown }).items)) {
    return (value as { items: T[] }).items;
  }
  return [];
}

function numberValue(value: unknown): number | undefined {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() && Number.isFinite(Number(value))) return Number(value);
  return undefined;
}

function readMetric(record: JsonRecord, ...keys: string[]): number | undefined {
  for (const key of keys) {
    const value = numberValue(record[key]);
    if (value !== undefined) return value;
  }
  return undefined;
}

function dateLabel(value?: string): string {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

function humanize(value?: string): string {
  return (value ?? "unknown").replace(/_/g, " ").toLowerCase().replace(/\b\w/g, (letter: string) => letter.toUpperCase());
}

function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return <div className="notice notice-error" role="alert">
    <AlertCircle size={17} /><div><strong>Could not load this view</strong><p>{error.message}</p></div>
    {onRetry && <button className="button button-secondary button-small" onClick={onRetry}><RefreshCw size={14} /> Retry</button>}
  </div>;
}

function Loading({ label = "Loading operational data…" }: { label?: string }) {
  return <div className="loading-state"><span className="spinner" />{label}</div>;
}

function Badge({ value }: { value?: string }) {
  const normalized = (value ?? "unknown").toLowerCase().replace(/_/g, "-");
  return <span className={`badge badge-${normalized}`}>{humanize(value)}</span>;
}

function PageTitle({ eyebrow, title, description, action }: {
  eyebrow: string; title: string; description: string; action?: React.ReactNode;
}) {
  return <div className="page-title"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function Login({ onLogin }: { onLogin: (token: string, role: string) => void }) {
  const [username, setUsername] = useState("operator");
  const [password, setPassword] = useState("operator");
  const [error, setError] = useState("");
  const mutation = useMutation({
    mutationFn: () => api.login(username, password),
    onSuccess: (result) => {
      const token = result.access_token ?? result.token;
      if (!token) {
        setError("The API did not return a session token.");
        return;
      }
      localStorage.setItem("opsbridge_access_token", token);
      const role = String(result.user?.role ?? "viewer");
      localStorage.setItem("opsbridge_role", role);
      localStorage.setItem("opsbridge_actor", String(result.user?.actor_id ?? username));
      onLogin(token, role);
    },
    onError: (reason) => setError(reason instanceof Error ? reason.message : "Sign-in failed."),
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    setError("");
    mutation.mutate();
  };
  return <main className="login-page">
    <div className="login-card">
      <div className="brand-mark brand-mark-large"><Activity size={25} /></div>
      <div className="eyebrow">NORTHSTAR COMPONENTS · DEMO TENANT</div>
      <h1>Welcome to OpsBridge</h1>
      <p className="muted">Sign in to review operational findings and controlled actions.</p>
      {error && <div className="notice notice-error"><AlertCircle size={16} /><span>{error}</span></div>}
      <form className="login-form" onSubmit={submit}>
        <label>Username<input autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
        <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
        <button className="button button-primary button-full" disabled={mutation.isPending}>
          {mutation.isPending ? <><span className="spinner spinner-light" /> Signing in…</> : <>Sign in <ArrowRight size={16} /></>}
        </button>
      </form>
      <div className="login-help"><ShieldCheck size={15} /> Demo credentials: <code>operator / operator</code> (operator controls)</div>
      <p className="login-foot">Synthetic business data · Simulated ERP connector</p>
    </div>
  </main>;
}

function App() {
  const [token, setToken] = useState(getToken());
  const [role, setRole] = useState(localStorage.getItem("opsbridge_role") ?? "viewer");
  const [actor, setActor] = useState(localStorage.getItem("opsbridge_actor") ?? "viewer");
  const [mobileNav, setMobileNav] = useState(false);
  const queryClient = useQueryClient();
  useEffect(() => {
    const unauthorized = () => setToken(null);
    window.addEventListener("opsbridge:unauthorized", unauthorized);
    return () => window.removeEventListener("opsbridge:unauthorized", unauthorized);
  }, []);
  function signOut() {
    clearToken();
    localStorage.removeItem("opsbridge_role");
    localStorage.removeItem("opsbridge_actor");
    setToken(null);
    setRole("viewer");
    setActor("viewer");
    queryClient.clear();
  }
  if (!token) return <Login onLogin={(nextToken, nextRole) => {
    setToken(nextToken);
    setRole(nextRole);
    setActor(localStorage.getItem("opsbridge_actor") ?? "viewer");
  }} />;
  return <div className="app-shell">
    <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
      <div className="sidebar-brand">
        <div className="brand-mark"><Activity size={21} /></div>
        <div><strong>opsbridge</strong><span>OPERATIONS INTELLIGENCE</span></div>
        <button className="icon-button mobile-close" onClick={() => setMobileNav(false)} aria-label="Close navigation"><X size={18} /></button>
      </div>
      <div className="tenant-switch"><div className="tenant-avatar">N</div><div><strong>Northstar Components</strong><span>Demo workspace</span></div><ChevronDown size={15} /></div>
      <div className="nav-section-label">WORKSPACE</div>
      <nav className="main-nav" aria-label="Main navigation">
        {navItems.map(({ to, label, icon: Icon }) =>
          <NavLink key={to} to={to} className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`} onClick={() => setMobileNav(false)}>
            <Icon size={17} strokeWidth={1.8} /><span>{label}</span>
            {label === "Exceptions" && <span className="nav-dot" />}
          </NavLink>,
        )}
      </nav>
      <div className="sidebar-spacer" />
      <div className="connector-box">
        <div className="connector-heading"><span className="status-dot" /> SIMULATED CONNECTOR</div>
        <p>Local sample data · Last refresh from seed</p>
        <span className="connector-link"><Boxes size={14} /> ERP data source</span>
      </div>
      <div className="profile-row"><div className="profile-avatar">{actor.slice(0, 2).toUpperCase()}</div><div className="profile-info"><strong>{actor}</strong><span>Operations · {humanize(role)}</span></div><button className="icon-button" onClick={signOut} title="Sign out" aria-label="Sign out"><LogOut size={17} /></button></div>
    </aside>
    {mobileNav && <button className="mobile-backdrop" onClick={() => setMobileNav(false)} aria-label="Close menu" />}
    <main className="main-column">
      <header className="topbar">
        <button className="icon-button mobile-menu" onClick={() => setMobileNav(true)} aria-label="Open navigation"><Menu size={19} /></button>
        <div className="breadcrumb"><span>Workspace</span><span className="crumb-slash">/</span><strong>Northstar Components</strong></div>
        <div className="topbar-right"><span className="environment-tag"><span className="status-dot" /> DEMO ENVIRONMENT</span><span className="topbar-divider" /><div className="topbar-user">{actor.slice(0, 1).toUpperCase()}</div></div>
      </header>
      <div className="page-content">
        <Routes>
          <Route path="/" element={<Navigate to="/overview" replace />} />
          <Route path="/overview" element={<Overview />} />
          <Route path="/exceptions" element={<Exceptions />} />
          <Route path="/exceptions/:id" element={<ExceptionDetail />} />
          <Route path="/investigate" element={<InvestigationWorkspace />} />
          <Route path="/actions" element={<ActionCenter role={role} />} />
          <Route path="/audit" element={<AuditTrail />} />
          <Route path="*" element={<Navigate to="/overview" replace />} />
        </Routes>
        <footer className="app-footer"><span>OpsBridge MVP · Synthetic Northstar Components records</span><span>All integrations are simulated</span></footer>
      </div>
    </main>
  </div>;
}

function Overview() {
  const queryClient = useQueryClient();
  const [importNotice, setImportNotice] = useState("");
  const overview = useQuery({ queryKey: ["overview"], queryFn: api.overview });
  const exceptions = useQuery({ queryKey: ["exceptions", "overview"], queryFn: () => api.exceptions(new URLSearchParams({ limit: "50" })) });
  const recentAudit = useQuery({ queryKey: ["audit", "overview"], queryFn: api.auditLogs });
  const importMutation = useMutation({
    mutationFn: api.importSample,
    onSuccess: (result) => {
      const created = numberValue(result.exceptions_created);
      setImportNotice(`Sample dataset imported${created === undefined ? "" : ` · ${created} exceptions detected`}.`);
      queryClient.invalidateQueries();
    },
    onError: (reason) => setImportNotice(reason instanceof Error ? reason.message : "Sample data import failed."),
  });
  if (overview.isPending) return <Loading />;
  if (overview.error) return <ErrorState error={overview.error} onRetry={() => queryClient.invalidateQueries({ queryKey: ["overview"] })} />;
  const data = overview.data;
  const exceptionItems = exceptions.data?.items ?? [];
  const totals = (data.counts && typeof data.counts === "object" ? data.counts : data) as JsonRecord;
  const openExceptions = readMetric(totals, "open_exceptions", "open_exception_count", "exceptions_open") ?? exceptionItems.filter((item) => item.status === "open").length;
  const atRisk = readMetric(totals, "at_risk_orders", "at_risk_order_count");
  const delayed = readMetric(totals, "delayed_purchase_orders", "delayed_pos", "delayed_po_count") ??
    exceptionItems.filter((item) => (item.exception_type ?? item.type ?? "").toLowerCase().includes("delay")).length;
  const mismatches = readMetric(totals, "invoice_discrepancies", "invoice_mismatches", "invoice_discrepancy_count") ??
    exceptionItems.filter((item) => (item.exception_type ?? item.type ?? "").toLowerCase().includes("invoice")).length;
  const shortages = readMetric(totals, "inventory_shortages", "stock_shortages") ??
    exceptionItems.filter((item) => (item.exception_type ?? item.type ?? "").toLowerCase().includes("stock")).length;
  const recordedActivity = unwrapItems<JsonRecord>(data.recent_activity ?? data.activity ?? recentAudit.data);
  const activityItems: JsonRecord[] = recordedActivity.length ? recordedActivity : exceptionItems.map((item) => ({
    event_type: "exception_detected",
    entity_id: item.exception_id,
    summary: item.summary,
    created_at: item.created_at,
  }));
  const severitySource = data.severity_distribution ?? data.by_severity;
  const severity = severitySource && typeof severitySource === "object"
    ? severitySource as JsonRecord
    : exceptionItems.reduce<JsonRecord>((acc, item) => {
      const level = item.severity?.toLowerCase() ?? "other";
      acc[level] = numberValue(acc[level]) ? Number(acc[level]) + 1 : 1;
      return acc;
    }, {});
  const severityEntries = Object.entries(severity).filter(([, value]) => numberValue(value) !== undefined);
  const totalSeverity = severityEntries.reduce((sum, [, value]) => sum + (numberValue(value) ?? 0), 0);
  const severityChart = severityEntries.map(([name, value]) => ({
    name: humanize(name),
    value: numberValue(value) ?? 0,
    color: ["high", "critical"].includes(name.toLowerCase()) ? "#d3656c" : name.toLowerCase() === "medium" ? "#dba74f" : name.toLowerCase() === "low" ? "#57a989" : "#557ada",
  }));
  const supplierRows = unwrapItems<JsonRecord>(data.supplier_performance ?? data.suppliers);
  const delayedRows: JsonRecord[] = supplierRows.length ? supplierRows : exceptionItems
    .filter((item) => (item.exception_type ?? item.type ?? "").toLowerCase().includes("delay"))
    .map((item) => ({
      supplier_id: String(item.calculation?.po_id ?? item.exception_id),
      name: String(item.calculation?.po_id ?? item.exception_id),
      open_pos: item.calculation?.delay_days === undefined ? "—" : `${String(item.calculation.delay_days)} days late`,
      status: item.status,
    }));

  return <>
    <PageTitle eyebrow="NORTHSTAR COMPONENTS · DEMO OPERATIONS" title="Operations overview" description="A live view of supply, fulfilment and procurement exceptions." action={<div className="title-actions">{!data.last_refresh && <button className="button button-primary" disabled={importMutation.isPending} onClick={() => importMutation.mutate()}>{importMutation.isPending ? <><span className="spinner spinner-light" /> Importing…</> : <><Boxes size={15} /> Import sample data</>}</button>}<button className="button button-secondary" onClick={() => { queryClient.invalidateQueries(); }}><RefreshCw size={15} /> Refresh data</button></div>} />
    <div className="info-strip"><span className="status-dot" /> {data.last_refresh ? `Seed data refreshed ${dateLabel(String(data.last_refresh))}` : "Demo dataset not loaded"} <span className="info-divider" /> Simulated ERP connector <span className="info-divider" /> Deterministic exception rules</div>
    {importNotice && <div className={importMutation.isError ? "inline-error import-notice" : "inline-success import-notice"}>{importMutation.isError ? <AlertCircle size={15} /> : <Check size={15} />}{importNotice}</div>}
    {exceptions.error && <ErrorState error={exceptions.error} onRetry={() => exceptions.refetch()} />}
    <section className="metric-grid" aria-label="Operations metrics">
      <MetricCard label="Open exceptions" value={openExceptions} note="Across all exception types" icon={<Inbox size={18} />} tone="blue" />
      <MetricCard label="At-risk orders" value={atRisk} note="Open customer demand" icon={<PackageSearch size={18} />} tone="amber" />
      <MetricCard label="Delayed POs" value={delayed} note="Supplier ETA revised" icon={<Truck size={18} />} tone="violet" />
      <MetricCard label="Invoice discrepancies" value={mismatches} note="PO price or quantity variance" icon={<FileText size={18} />} tone="rose" />
    </section>
    <div className="dashboard-grid">
      <section className="panel severity-panel">
        <div className="panel-heading"><div><h2>Exception severity</h2><p>Distribution of current detected issues</p></div><Link to="/exceptions" className="text-link">View inbox <ArrowRight size={14} /></Link></div>
        {exceptions.isError ? <ErrorState error={exceptions.error} /> :
          totalSeverity > 0 ? <div className="severity-layout"><div className="severity-chart"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={severityChart} dataKey="value" nameKey="name" innerRadius={30} outerRadius={41} paddingAngle={2} stroke="none">{severityChart.map((entry) => <Cell key={entry.name} fill={entry.color} />)}</Pie><Tooltip formatter={(value: number | string) => [value, "Exceptions"]} /></PieChart></ResponsiveContainer><div className="severity-chart-center"><strong>{totalSeverity}</strong><span>total</span></div></div><div className="severity-bars">
            {severityEntries.map(([level, value]) => { const count = numberValue(value) ?? 0; return <div className="severity-row" key={level}><span>{humanize(level)}</span><div className="bar-track"><div className={`bar-fill bar-${level}`} style={{ width: `${count === 0 ? 0 : Math.max(4, (count / totalSeverity) * 100)}%` }} /></div><strong>{String(value)}</strong></div>; })}
          </div></div> : <EmptyState icon={<Inbox size={19} />} title="No open exceptions" text="The system has not detected any issues in the current data." />}
      </section>
      <section className="panel activity-panel">
        <div className="panel-heading"><div><h2>Recent activity</h2><p>Latest exception detections and recorded actions</p></div><Link to="/audit" className="text-link">Audit trail <ArrowRight size={14} /></Link></div>
        {recentAudit.isError ? <ErrorState error={recentAudit.error} /> : activityItems.length ? <div className="activity-list">{activityItems.slice(0, 5).map((item, index) =>
          <div className="activity-item" key={String(item.audit_id ?? item.id ?? index)}><span className="activity-icon"><Activity size={15} /></span><div className="activity-copy"><strong>{String(item.event_type ?? item.action ?? "Operational event").replace(/_/g, " ")}</strong><span>{String(item.summary ?? item.entity_id ?? "System event")}</span></div><time>{dateLabel(String(item.created_at ?? ""))}</time></div>,
        )}</div> : <EmptyState icon={<Activity size={19} />} title="No recent activity" text="Recorded actions and investigations will appear here." />}
      </section>
    </div>
    <div className="dashboard-grid dashboard-grid-bottom">
      <section className="panel inventory-panel"><div className="panel-heading"><div><h2>Inventory signals</h2><p>Items requiring attention</p></div><Boxes size={17} className="panel-muted-icon" /></div>
        <div className="inventory-signal"><div className="signal-icon signal-warning"><ArrowDownRight size={17} /></div><div className="signal-copy"><strong>Stock shortages</strong><span>Detected from available stock vs open demand</span></div><span className="signal-count">{shortages}</span></div>
        {exceptionItems.filter((item) => (item.exception_type ?? item.type ?? "").toLowerCase().includes("stock")).slice(0, 2).map((item) => <Link className="signal-record" key={item.exception_id} to={`/exceptions/${encodeURIComponent(item.exception_id)}`}><span>{item.summary}</span><ArrowRight size={14} /></Link>)}
        <Link to="/exceptions" className="subtle-link">Review all exceptions <ArrowRight size={14} /></Link>
      </section>
      <section className="panel suppliers-panel"><div className="panel-heading"><div><h2>Supplier performance overview</h2><p>Delivery signals from imported supplier communications</p></div><Truck size={17} className="panel-muted-icon" /></div>
        {delayedRows.length ? <><div className="table-wrap"><table><thead><tr><th>SUPPLIER</th><th>DELIVERY SIGNAL</th><th>STATUS</th></tr></thead><tbody>{delayedRows.slice(0, 4).map((supplier, index) => <tr key={String(supplier.supplier_id ?? index)}><td><strong>{String(supplier.name ?? supplier.supplier_id ?? "Supplier")}</strong><span className="table-subtext">{String(supplier.supplier_id ?? "")}</span></td><td>{String(supplier.delivery_signal ?? supplier.open_pos ?? supplier.open_purchase_orders ?? "—")}</td><td><Badge value={String(supplier.status ?? supplier.performance_status ?? "active")} /></td></tr>)}</tbody></table></div><p className="supplier-footnote">The sample contains supplier delivery signals, not enough history for a performance score.</p></> :
          <div className="supplier-placeholder"><span className="supplier-icon"><Truck size={17} /></span><div><strong>No delayed delivery signals</strong><span>No supplier delays were detected in the current imported data.</span></div></div>}
      </section>
    </div>
  </>;
}

function MetricCard({ label, value, note, icon, tone }: { label: string; value?: number; note: string; icon: React.ReactNode; tone: string }) {
  return <article className="metric-card"><div className={`metric-icon metric-${tone}`}>{icon}</div><div className="metric-label">{label}</div><div className="metric-value">{value === undefined ? "—" : value}</div><div className="metric-note">{note}</div></article>;
}

function EmptyState({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) {
  return <div className="empty-state"><span className="empty-icon">{icon}</span><strong>{title}</strong><p>{text}</p></div>;
}

function Exceptions() {
  const [type, setType] = useState("");
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const params = useMemo(() => {
    const values = new URLSearchParams({ limit: "100" });
    if (type) values.set("type", type);
    if (severity) values.set("severity", severity);
    if (status) values.set("status", status);
    return values;
  }, [type, severity, status]);
  const query = useQuery({ queryKey: ["exceptions", params.toString()], queryFn: () => api.exceptions(params) });
  const rows = query.data?.items ?? [];
  const searchTerm = search.trim().toLowerCase();
  const visibleRows = searchTerm ? rows.filter((item) => {
    const refs = Array.isArray(item.entity_refs) ? item.entity_refs : Object.values(item.entity_refs ?? {});
    return `${item.exception_id} ${item.summary} ${refs.join(" ")} ${JSON.stringify(item.calculation ?? {})}`
      .toLowerCase().includes(searchTerm);
  }) : rows;
  return <>
    <PageTitle eyebrow="OPERATIONS MONITORING" title="Exceptions inbox" description="Investigate detected operational issues and inspect their evidence." />
    <section className="panel filter-panel">
      <div className="filter-search"><Search size={16} /><input placeholder="Search SKU, PO, or order ID" aria-label="Search exceptions" value={search} onChange={(event) => setSearch(event.target.value)} /></div>
      <select aria-label="Filter by type" value={type} onChange={(event) => setType(event.target.value)}><option value="">All exception types</option><option value="STOCK_SHORTAGE">Stock shortage</option><option value="SUPPLIER_DELAY">Supplier delay</option><option value="INVOICE_MISMATCH">Invoice mismatch</option></select>
      <select aria-label="Filter by severity" value={severity} onChange={(event) => setSeverity(event.target.value)}><option value="">All severities</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select>
      <select aria-label="Filter by status" value={status} onChange={(event) => setStatus(event.target.value)}><option value="">All statuses</option><option value="open">Open</option><option value="resolved">Resolved</option></select>
    </section>
    {query.isPending ? <Loading /> : query.error ? <ErrorState error={query.error} onRetry={() => query.refetch()} /> :
      <section className="panel exception-table-panel"><div className="table-toolbar"><div><strong>{visibleRows.length} exceptions</strong><span> · Sorted by severity and recency</span></div><span className="connector-tag"><span className="status-dot" /> LIVE BACKEND DATA</span></div>
        {visibleRows.length ? <div className="table-wrap"><table className="exception-table"><thead><tr><th>EXCEPTION</th><th>TYPE</th><th>SEVERITY</th><th>STATUS</th><th>DETECTED</th><th></th></tr></thead><tbody>{visibleRows.map((item) => <ExceptionRow key={item.exception_id} item={item} />)}</tbody></table></div> :
          <EmptyState icon={<Inbox size={20} />} title="No matching exceptions" text="Try changing the filters or check the current imported dataset." />}
      </section>}
  </>;
}

function ExceptionRow({ item }: { item: ExceptionRecord }) {
  const refs = Array.isArray(item.entity_refs) ? item.entity_refs : Object.values(item.entity_refs ?? {});
  return <tr>
    <td><Link className="exception-title" to={`/exceptions/${encodeURIComponent(item.exception_id)}`}>{item.summary}</Link><span className="table-subtext">{String(refs.slice(0, 3).join(" · ") || item.exception_id)}</span></td>
    <td><span className="type-cell">{humanize(item.exception_type ?? item.type)}</span></td>
    <td><Badge value={item.severity} /></td><td><Badge value={item.status} /></td><td className="muted-cell">{dateLabel(item.created_at)}</td>
    <td><Link to={`/exceptions/${encodeURIComponent(item.exception_id)}`} aria-label={`View ${item.exception_id}`} className="row-arrow"><ArrowRight size={16} /></Link></td>
  </tr>;
}

function ExceptionDetail() {
  const { id = "" } = useParams();
  const query = useQuery({ queryKey: ["exception", id], queryFn: () => api.exception(id) });
  if (query.isPending) return <Loading label="Loading exception evidence…" />;
  if (query.error) return <><Link to="/exceptions" className="back-link">← Back to exceptions</Link><ErrorState error={query.error} onRetry={() => query.refetch()} /></>;
  const item = query.data;
  const refs = Array.isArray(item.entity_refs) ? item.entity_refs : Object.entries(item.entity_refs ?? {}).map(([key, value]) => `${key}: ${String(value)}`);
  const evidence = item.evidence ?? [];
  return <>
    <Link to="/exceptions" className="back-link">← Back to exceptions</Link>
    <PageTitle eyebrow={`EXCEPTION · ${item.exception_id}`} title={humanize(item.exception_type ?? item.type)} description={item.summary} action={<div className="title-badges"><Badge value={item.severity} /><Badge value={item.status} /></div>} />
    <div className="detail-grid">
      <section className="panel detail-main"><div className="panel-heading"><div><h2>Investigation context</h2><p>Deterministic rule output linked to the source records</p></div><FileSearch size={18} className="panel-muted-icon" /></div>
        <div className="detail-field"><span>Rule identifier</span><strong>{item.rule_id ?? "Not supplied by API"}</strong></div>
        <div className="detail-field"><span>Affected records</span><div className="entity-tags">{refs.length ? refs.map((ref) => <span className="entity-tag" key={String(ref)}>{String(ref)}</span>) : <span className="muted">No entity references provided.</span>}</div></div>
        <div className="detail-field"><span>Calculation inputs</span><pre className="json-block">{JSON.stringify(item.calculation ?? {}, null, 2)}</pre></div>
        <div className="detail-field"><span>Detected · Last updated</span><strong>{dateLabel(item.created_at)} · {dateLabel(item.updated_at)}</strong></div>
      </section>
      <EvidencePanel evidence={evidence} evidenceIds={item.evidence_ids} />
    </div>
  </>;
}

function EvidencePanel({ evidence, evidenceIds }: { evidence: Evidence[]; evidenceIds?: string[] }) {
  const entries: Evidence[] = evidence.length ? evidence : (evidenceIds ?? []).map((evidence_id) => ({ evidence_id }));
  return <section className="panel evidence-panel"><div className="panel-heading"><div><h2>Source evidence</h2><p>{entries.length} linked source{entries.length === 1 ? "" : "s"}</p></div><ShieldCheck size={18} className="panel-muted-icon" /></div>
    {entries.length ? <div className="evidence-list">{entries.map((source) => <div className="evidence-card" key={source.evidence_id}>
      <div className="evidence-heading"><span className="evidence-symbol"><FileText size={15} /></span><strong>{source.source_type ? humanize(source.source_type) : "Evidence record"}</strong><code>{source.evidence_id}</code></div>
      <div className="evidence-meta"><span>Source record</span><strong>{source.source_id ?? "—"}</strong></div>
      {source.excerpt && <blockquote>{source.excerpt}</blockquote>}
      {source.metadata && Object.keys(source.metadata).length > 0 && <details><summary>Inspect metadata</summary><pre className="json-block">{JSON.stringify(source.metadata, null, 2)}</pre></details>}
    </div>)}</div> : <EmptyState icon={<FileSearch size={19} />} title="No evidence attached" text="The backend did not return evidence for this record." />}
  </section>;
}

function InvestigationWorkspace() {
  const queryClient = useQueryClient();
  const [question, setQuestion] = useState(suggestedQuestion);
  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [actionMessage, setActionMessage] = useState("");
  const mutation = useMutation({
    mutationFn: () => api.investigate(question, 72),
    onSuccess: (data) => {
      setInvestigation(data);
      setActionMessage("");
      queryClient.invalidateQueries({ queryKey: ["audit"] });
    },
  });
  const actionMutation = useMutation({
    mutationFn: (body: JsonRecord) => api.createAction(body),
    onSuccess: () => {
      setActionMessage("Supplier follow-up saved as a pending proposal. It has not been sent.");
      queryClient.invalidateQueries({ queryKey: ["actions"] });
      queryClient.invalidateQueries({ queryKey: ["audit"] });
    },
  });
  function proposeAction() {
    if (!investigation) return;
    const evidence = investigation.evidence ?? [];
    const text = [
      investigation.summary,
      ...investigation.findings.map((finding) => finding.claim),
      ...evidence.map((entry) => `${entry.source_id ?? ""} ${entry.excerpt ?? ""}`),
    ].join(" ");
    const poId = text.match(/\bPO-[A-Z0-9-]+\b/i)?.[0];
    if (!poId) {
      setActionMessage("No purchase order reference was returned in this investigation; no proposal was created.");
      return;
    }
    actionMutation.mutate({
      investigation_id: investigation.investigation_id,
      action_type: "DRAFT_SUPPLIER_EMAIL",
      target_ref: poId,
      payload: {
        subject: `Follow-up requested for ${poId}`,
        body: `Hello,\n\nCould you please confirm the latest dispatch and arrival plan for ${poId}, and whether a partial shipment is possible? Please share any updated details for our operations review.\n\nThank you,\nNorthstar Components`,
      },
    });
  }
  return <>
    <PageTitle eyebrow="OPSBRIDGE INTELLIGENCE" title="Investigation workspace" description="Ask a question. The agent retrieves business evidence and returns a traceable analysis." action={<span className="mode-pill"><Sparkles size={14} /> Deterministic mock mode</span>} />
    <div className="investigation-layout">
      <section className="investigation-query panel">
        <div className="agent-heading"><div className="agent-avatar"><Sparkles size={18} /></div><div><strong>Operations Intelligence Agent</strong><span><span className="status-dot" /> Ready · Evidence-first analysis</span></div><button className="help-button" title="The mock provider uses backend-calculated records and does not invent data." aria-label="Agent mode information"><CircleHelp size={17} /></button></div>
        <div className="agent-notice"><ShieldCheck size={16} /><span>Findings use backend rules and retrieved records. Supplier messages are treated as untrusted source data.</span></div>
        <label className="question-label" htmlFor="question">What would you like to investigate?</label>
        <textarea id="question" value={question} onChange={(event) => setQuestion(event.target.value)} rows={5} placeholder="Ask about an order, SKU, supplier, purchase order, or invoice…" />
        <div className="query-footer"><span>Planning window <strong>72 hours</strong></span><button className="button button-primary" disabled={mutation.isPending || !question.trim()} onClick={() => mutation.mutate()}>{mutation.isPending ? <><span className="spinner spinner-light" /> Investigating…</> : <><Sparkles size={15} /> Investigate</>}</button></div>
        <div className="suggestion-row"><span>Suggested</span><button onClick={() => setQuestion(suggestedQuestion)}>72-hour customer order risk</button></div>
        {mutation.error && <ErrorState error={mutation.error} onRetry={() => mutation.mutate()} />}
      </section>
      <section className="investigation-status panel"><div className="panel-heading"><div><h2>Investigation run</h2><p>Status and source summary</p></div><Clock3 size={17} className="panel-muted-icon" /></div>
        {investigation ? <><div className="run-status"><Badge value={investigation.status} /><span>{investigation.provider ?? investigation.agent_mode ?? "Mock provider"}</span></div><div className="run-stat"><span>Investigation ID</span><code>{investigation.investigation_id}</code></div><div className="run-stat"><span>Evidence sources</span><strong>{investigation.evidence?.length ?? new Set(investigation.findings.flatMap((f) => f.evidence_ids ?? [])).size}</strong></div><div className="run-stat"><span>Findings</span><strong>{investigation.findings.length}</strong></div></> :
          <div className="run-empty"><span className="run-empty-icon"><FileSearch size={19} /></span><strong>Ready to investigate</strong><p>Submit a question to retrieve source records, calculate the risk and generate a structured summary.</p></div>}
      </section>
    </div>
    {investigation && <InvestigationResults investigation={investigation} onPropose={proposeAction} proposing={actionMutation.isPending} actionMessage={actionMessage} actionError={actionMutation.error instanceof Error ? actionMutation.error.message : ""} />}
  </>;
}

function InvestigationResults({ investigation, onPropose, proposing, actionMessage, actionError }: {
  investigation: Investigation; onPropose: () => void; proposing: boolean; actionMessage: string; actionError: string;
}) {
  const exceptionQuery = useQuery({ queryKey: ["exceptions", "investigation-evidence"], queryFn: () => api.exceptions(new URLSearchParams({ limit: "100" })) });
  const evidence = investigation.evidence ?? exceptionQuery.data?.items.flatMap((exception) => exception.evidence ?? []) ?? [];
  const evidenceById = new Map(evidence.map((item) => [item.evidence_id, item]));
  const recommendation = investigation.recommended_actions?.[0];
  return <div className="results-section">
    <div className="results-title"><div><div className="eyebrow">INVESTIGATION RESULT</div><h2>Evidence-backed findings</h2></div><span className={`mode-pill ${(investigation.agent_mode ?? investigation.provider ?? "").toLowerCase().includes("mock") ? "mode-mock" : ""}`}><Sparkles size={14} /> {investigation.agent_mode ?? investigation.provider ?? "Mock agent"}</span></div>
    <section className="panel summary-panel"><div className="summary-icon"><MessageSquareText size={18} /></div><div><div className="summary-label">Agent summary</div><p>{investigation.summary}</p></div></section>
    <div className="finding-list">{investigation.findings.map((finding, index) => <FindingCard key={finding.finding_id ?? index} finding={finding} evidenceById={evidenceById} />)}</div>
    <div className="results-bottom">
      <section className="panel limitations-panel"><div className="panel-heading"><div><h2>Limitations</h2><p>Important context for this result</p></div><CircleHelp size={17} className="panel-muted-icon" /></div>
        {investigation.limitations?.length ? <ul>{investigation.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul> : <p className="muted">No additional limitations were reported.</p>}
      </section>
      <section className="panel recommendation-panel"><div className="panel-heading"><div><h2>Recommended next step</h2><p>Draft only · Human approval required</p></div><ShieldCheck size={17} className="panel-muted-icon" /></div>
        <p>{typeof recommendation === "string" ? recommendation : recommendation?.reason ?? recommendation?.description ?? "Review the evidence, then prepare a supplier follow-up if appropriate."}</p>
        <button className="button button-primary" onClick={onPropose} disabled={proposing}><FileText size={15} /> {proposing ? "Creating proposal…" : "Create supplier follow-up"}</button>
        {actionMessage && <div className="inline-success"><Check size={15} />{actionMessage}</div>}
        {actionError && <div className="inline-error"><AlertCircle size={15} />{actionError}</div>}
      </section>
    </div>
    {exceptionQuery.error && <ErrorState error={exceptionQuery.error} onRetry={() => exceptionQuery.refetch()} />}
    {evidence.length ? <EvidencePanel evidence={evidence} /> : <section className="panel"><div className="panel-heading"><div><h2>Evidence references</h2><p>Open each cited source by its reference ID</p></div></div><div className="entity-tags">{[...evidenceById.keys()].map((id) => <span key={id} className="entity-tag">{id}</span>)}</div></section>}
  </div>;
}

function FindingCard({ finding, evidenceById }: { finding: Finding; evidenceById: Map<string, Evidence> }) {
  const calculation = finding.calculations ?? finding.calculation;
  return <article className="panel finding-card">
    <div className="finding-top"><div className="finding-type"><span className="finding-number">{finding.finding_id ?? "FINDING"}</span><Badge value={finding.finding_type} /></div><span className="confidence"><span className="confidence-dot" /> {humanize(finding.confidence ?? "medium")} confidence</span></div>
    <h3>{finding.claim}</h3>
    {finding.interpretation && <p className="finding-interpretation">{finding.interpretation}</p>}
    {calculation && Object.keys(calculation).length > 0 && <div className="calculation-box"><div className="calculation-label">DETERMINISTIC CALCULATION</div><div className="calculation-values">{Object.entries(calculation).map(([key, value]) => <div key={key}><span>{humanize(key)}</span><strong>{typeof value === "object" ? JSON.stringify(value) : String(value)}</strong></div>)}</div></div>}
    <div className="finding-evidence"><span>Evidence</span>{(finding.evidence_ids ?? []).length ? (finding.evidence_ids ?? []).map((id) => {
      const source = evidenceById.get(id);
      return <details className="evidence-ref" key={id}><summary><FileText size={13} /> {id} <ChevronDown size={13} /></summary><div><strong>{source?.source_type ? humanize(source.source_type) : "Source record"}</strong><p>{source?.excerpt ?? source?.source_id ?? "Evidence ID returned by the backend."}</p></div></details>;
    }) : <span className="muted">No evidence ID returned</span>}</div>
  </article>;
}

function ActionCenter({ role }: { role: string }) {
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: ["actions"], queryFn: api.actions });
  const decideMutation = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: "approve" | "reject" }) => api.decideAction(id, decision, "Reviewed by demo operator."),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["actions"] }); queryClient.invalidateQueries({ queryKey: ["audit"] }); },
  });
  const executeMutation = useMutation({
    mutationFn: api.executeAction,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["actions"] }); queryClient.invalidateQueries({ queryKey: ["audit"] }); },
  });
  const actions = query.data?.items ?? [];
  return <>
    <PageTitle eyebrow="HUMAN-CONTROLLED AUTOMATION" title="Action center" description="Review proposed supplier follow-ups. No external messages are sent." action={<span className="sandbox-tag"><ShieldCheck size={14} /> SANDBOX ONLY</span>} />
    <div className="approval-banner"><span className="approval-icon"><ShieldCheck size={18} /></span><div><strong>Approval gate is enforced by the API</strong><p>Only an authenticated operator can approve or execute. Rejected actions cannot be reopened.</p></div></div>
    {query.isPending ? <Loading /> : query.error ? <ErrorState error={query.error} onRetry={() => query.refetch()} /> : actions.length === 0 ?
      <section className="panel"><EmptyState icon={<ClipboardCheck size={19} />} title="No action proposals yet" text="Investigate an exception and create a supplier follow-up draft. It will appear here for review." /><div className="empty-action"><Link to="/investigate" className="button button-primary"><Sparkles size={15} /> Start an investigation</Link></div></section> :
      <div className="action-list">{actions.map((action) => <ActionCard key={action.action_id} action={action} canDecide={role === "operator"} onDecision={(decision) => decideMutation.mutate({ id: action.action_id, decision })} onExecute={() => executeMutation.mutate(action.action_id)} busy={decideMutation.isPending || executeMutation.isPending} />)}</div>}
    {(decideMutation.error || executeMutation.error) && <ErrorState error={(decideMutation.error ?? executeMutation.error) as Error} />}
  </>;
}

function ActionCard({ action, canDecide, onDecision, onExecute, busy }: {
  action: ActionRecord; canDecide: boolean; onDecision: (decision: "approve" | "reject") => void; onExecute: () => void; busy: boolean;
}) {
  const payload = action.payload ?? {};
  const subject = String(payload.subject ?? payload.title ?? humanize(action.action_type));
  const body = String(payload.body ?? payload.description ?? "No draft content was returned.");
  const status = action.status.toLowerCase();
  return <article className="panel action-card">
    <div className="action-card-header"><div className="action-type-icon"><MessageSquareText size={18} /></div><div className="action-title"><div><span className="eyebrow">{humanize(action.action_type)}</span><Badge value={action.status} /></div><h2>{subject}</h2><span className="action-target">Target · <strong>{action.target_ref ?? "—"}</strong> · Created {dateLabel(action.created_at)}</span></div><span className="action-id">{action.action_id}</span></div>
    <div className="draft-box"><div className="draft-label"><FileText size={14} /> DRAFT MESSAGE <span>NOT SENT</span></div><pre>{body}</pre></div>
    {action.execution_result && <div className="execution-result"><BadgeCheck size={16} /><div><strong>Sandbox execution result</strong><pre>{JSON.stringify(action.execution_result, null, 2)}</pre></div></div>}
    <div className="action-card-footer"><div className="actor-meta"><span>Created by</span><strong>{action.created_by ?? "System"}</strong>{action.approved_by && <><span>Approved by</span><strong>{action.approved_by}</strong></>}</div>
      <div className="action-controls">
        {status === "pending" && canDecide && <><button className="button button-danger-ghost" onClick={() => onDecision("reject")} disabled={busy}><X size={15} /> Reject</button><button className="button button-primary" onClick={() => onDecision("approve")} disabled={busy}><Check size={15} /> Approve</button></>}
        {status === "pending" && !canDecide && <span className="blocked-note"><ShieldCheck size={14} /> Operator approval required</span>}
        {status === "approved" && canDecide && <button className="button button-primary" onClick={onExecute} disabled={busy}><CheckCheck size={15} /> Execute in sandbox</button>}
        {status === "approved" && !canDecide && <span className="blocked-note"><ShieldCheck size={14} /> Operator execution required</span>}
        {status === "rejected" && <span className="blocked-note"><ShieldCheck size={14} /> Execution blocked · Rejected</span>}
        {status === "executed" && <span className="completed-note"><BadgeCheck size={15} /> Sandbox action complete</span>}
        {["failed"].includes(status) && <span className="blocked-note"><AlertCircle size={14} /> Execution failed</span>}
      </div>
    </div>
    {action.decided_at && <div className="action-timestamp">Decision recorded {dateLabel(action.decided_at)}{action.executed_at ? ` · Executed ${dateLabel(action.executed_at)}` : ""}</div>}
  </article>;
}

function AuditTrail() {
  const query = useQuery({ queryKey: ["audit"], queryFn: api.auditLogs });
  const logs = query.data?.items ?? [];
  return <>
    <PageTitle eyebrow="TRACEABILITY" title="Audit trail" description="A chronological record of investigations, decisions and sandbox execution." action={<span className="audit-immutable"><ShieldCheck size={14} /> SERVER-RECORDED EVENTS</span>} />
    {query.isPending ? <Loading /> : query.error ? <ErrorState error={query.error} onRetry={() => query.refetch()} /> :
      <section className="panel audit-panel"><div className="table-toolbar"><div><strong>{query.data.total} events</strong><span> · Latest first</span></div><span className="connector-tag"><span className="status-dot" /> AUDIT LOG</span></div>
        {logs.length ? <div className="table-wrap"><table className="audit-table"><thead><tr><th>EVENT</th><th>ACTOR</th><th>ENTITY</th><th>STATE CHANGE</th><th>TIMESTAMP</th></tr></thead><tbody>{logs.map((entry) => <AuditRow key={String(entry.audit_id)} item={entry} />)}</tbody></table></div> :
          <EmptyState icon={<Activity size={19} />} title="No audit events yet" text="Action proposals, approvals, rejections and execution outcomes are recorded here." />}
      </section>}
    <div className="audit-footnote"><ShieldCheck size={15} /><span>Audit records are read from the backend. Identity and role are derived from the validated session, not client-supplied actor fields.</span></div>
  </>;
}

function AuditRow({ item }: { item: AuditRecord }) {
  return <tr><td><span className="audit-event-icon"><Activity size={14} /></span><strong>{humanize(item.event_type)}</strong></td><td>{item.actor_id}</td><td><span className="entity-type">{humanize(item.entity_type)}</span><code>{item.entity_id}</code></td><td>{item.previous_state || item.new_state ? <span className="state-change">{item.previous_state ? humanize(item.previous_state) : "—"} <ArrowRight size={13} /> {item.new_state ? humanize(item.new_state) : "—"}</span> : "—"}</td><td className="muted-cell">{dateLabel(item.created_at)}</td></tr>;
}

export default App;
