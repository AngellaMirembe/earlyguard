/* EarlyGuard — Clean Master-Prompt 7-Role Operations Application */
const API = "/api/v1";
let token = localStorage.getItem("eg_token") || "";
let currentUser = null;
let activePage = "";
let allowedPages = new Set();
let activeMap = null;
let activeMapGroup = null;
let activeMapResizeObs = null;
let mapFilters = new Set(["floods", "landslides", "crashes"]);
let activeCrashId = null;
let crashTimer = null;
let crashSec = 0;
let globalSearchQuery = "";

// ---- Country -> Common Languages (Uganda 10 common languages + East Africa + Global) ----
const COUNTRY_LANGS = {
  UG: [
    ["en", "English"], ["lg", "Luganda"], ["ttj", "Rutooro"], ["lhx", "Lhukonzo"],
    ["nyn", "Runyankore-Rukiga"], ["sw", "Kiswahili"], ["ach", "Acholi (Luo)"],
    ["teo", "Ateso"], ["xog", "Lusoga"], ["lgg", "Lugbara"],
  ],
  KE: [["en", "English"], ["sw", "Kiswahili"], ["ki", "Kikuyu"], ["luo", "Dholuo"]],
  RW: [["rw", "Kinyarwanda"], ["en", "English"], ["fr", "Français"], ["sw", "Kiswahili"]],
  TZ: [["sw", "Kiswahili"], ["en", "English"]],
  CD: [["fr", "Français"], ["sw", "Kiswahili"], ["ln", "Lingala"], ["en", "English"]],
  GLOBAL: [["en", "English"], ["fr", "Français"], ["es", "Español"], ["ar", "العربية"], ["zh", "中文"]],
};

const I18N = {
  en: { short_tagline: "Warn Early. Get Help Fast.", notifications: "Notifications", sync: "Sync", sign_out: "Sign Out" },
  lg: { short_tagline: "Labula Mangu. Funa Obuyambi.", notifications: "Okulabula", sync: "Ddamu", sign_out: "Fuluma" },
  ttj: { short_tagline: "Labura Bwangu. Tunga Obuyambi.", notifications: "Okulabura", sync: "Huliriza", sign_out: "Ruga Omu" },
  lhx: { short_tagline: "Lhabukya Lhuba. Bana Obuyambi.", notifications: "Erilhabukya", sync: "Thuma", sign_out: "Hulhuka" },
  nyn: { short_tagline: "Rabura Bwangu. Tunga Obuyambi.", notifications: "Okurabura", sync: "Garukamu", sign_out: "Ruga" },
  sw: { short_tagline: "Onya Mapema. Pata Msaada Haraka.", notifications: "Tahadhari", sync: "Sasisha", sign_out: "Toka" },
  ach: { short_tagline: "Cik Con. Nong Kony Oyot.", notifications: "Ciko", sync: "Nwo", sign_out: "Kat Woko" },
  teo: { short_tagline: "Kisirian Atipet. Kidum Akingarakin.", notifications: "Akisirianunet", sync: "Kinyogok", sign_out: "Koloma" },
  xog: { short_tagline: "Labula Mangu. Funa Obuyambi.", notifications: "Okulabula", sync: "Ddamu", sign_out: "Fuluma" },
  lgg: { short_tagline: "Ozi Rii. Eco Azakoma.", notifications: "Ozi", sync: "Eca", sign_out: "Fu" },
  rw: { short_tagline: "Burira Kare. Bona Ubufasha Vuba.", notifications: "Imiburo", sync: "Vugurura", sign_out: "Sohoka" },
  fr: { short_tagline: "Alerter Tôt. Secourir Vite.", notifications: "Alertes", sync: "Sync", sign_out: "Déconnexion" },
  es: { short_tagline: "Alerta Temprana. Ayuda Rápida.", notifications: "Alertas", sync: "Sync", sign_out: "Salir" },
};

function t(k) {
  const l = document.getElementById("lang-select")?.value || "en";
  return I18N[l]?.[k] || I18N.en[k] || k;
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

// ---- Real-World Metaphor SVG Icons ----
const ICONS = {
  flood: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#E4F3F0"/><path d="M18 6L7 15h3v7h16v-7h3L18 6z" fill="#0B1E38"/><rect x="15.5" y="15" width="5" height="5" rx="1" fill="#D99A38"/><path d="M4 24c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2 2.5-2 5-2 2.5 2 3 2" stroke="#11998E" stroke-width="2.6" stroke-linecap="round"/><path d="M4 29c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2 2.5-2 5-2 2.5 2 3 2" stroke="#123B62" stroke-width="2.6" stroke-linecap="round"/></svg>`,
  landslide: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#FEF3C7"/><path d="M4 30L14 10l7 11 5-6 6 15H4z" fill="#92400E"/><circle cx="24" cy="12" r="2.6" fill="#78350F"/><circle cx="28" cy="17" r="2.2" fill="#D99A38"/><circle cx="25" cy="21" r="1.8" fill="#D94D4D"/></svg>`,
  crash: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#FDE8E8"/><circle cx="10" cy="25" r="4.5" stroke="#0B1E38" stroke-width="2.4" fill="#fff"/><circle cx="26" cy="25" r="4.5" stroke="#0B1E38" stroke-width="2.4" fill="#fff"/><path d="M10 25l5-8h6l5 8M15 17l-2-4h-3M21 17l2-5h3" stroke="#D94D4D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  police: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#DBEAFE"/><path d="M18 5l11 4.5v8.5c0 6.5-4.7 11.4-11 13-6.3-1.6-11-6.5-11-13V9.5L18 5z" fill="#0B1E38"/><path d="M18 11l1.8 3.8 4.2.5-3.1 2.8.8 4.1-3.7-2-3.7 2 .8-4.1-3.1-2.8 4.2-.5L18 11z" fill="#D99A38"/></svg>`,
  hospital: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#FDE8E8"/><rect x="7" y="7" width="22" height="22" rx="4" fill="#fff" stroke="#D94D4D" stroke-width="2"/><path d="M18 11v14M11 18h14" stroke="#D94D4D" stroke-width="4" stroke-linecap="round"/></svg>`,
  shelter: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#DEF7EC"/><path d="M18 7L5 28h26L18 7z" fill="#269B70"/><path d="M18 17l-5 11h10l-5-11z" fill="#DEF7EC"/></svg>`,
  siren: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#FDE8E8"/><path d="M11 26v-7a7 7 0 0114 0v7H11z" fill="#D94D4D"/><rect x="8" y="26" width="20" height="4" rx="2" fill="#0B1E38"/><path d="M18 5v3M8 10l2.2 2.2M28 10l-2.2 2.2" stroke="#D99A38" stroke-width="2.2" stroke-linecap="round"/></svg>`,
  sos: `<svg viewBox="0 0 36 36" fill="none"><circle cx="18" cy="18" r="16" fill="#D94D4D"/><circle cx="18" cy="18" r="12" stroke="#fff" stroke-width="2" stroke-dasharray="4 3"/><text x="18" y="22.5" text-anchor="middle" fill="#fff" font-size="11.5" font-weight="900" font-family="sans-serif">SOS</text></svg>`,
  sensor: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#E4F3F0"/><path d="M18 15v14M13 29h10" stroke="#0B1E38" stroke-width="2.5" stroke-linecap="round"/><circle cx="18" cy="14" r="3" fill="#11998E"/><path d="M12.5 9.5a7.5 7.5 0 000 9M23.5 9.5a7.5 7.5 0 010 9" stroke="#11998E" stroke-width="2" stroke-linecap="round"/></svg>`,
  responder: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#FEF3C7"/><rect x="5" y="13" width="18" height="12" rx="2" fill="#fff" stroke="#0B1E38" stroke-width="2"/><path d="M23 16h5l3 4v5h-8v-9z" fill="#D99A38"/><circle cx="11" cy="26" r="3" fill="#0B1E38"/><circle cx="26" cy="26" r="3" fill="#0B1E38"/><path d="M14 16v6M11 19h6" stroke="#D94D4D" stroke-width="2.2" stroke-linecap="round"/></svg>`,
  map: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#E4F3F0"/><path d="M6 10l8-3 8 3 8-3v19l-8 3-8-3-8 3V10z" fill="#fff" stroke="#0B1E38" stroke-width="1.8"/><circle cx="13" cy="16" r="3" fill="#269B70"/><circle cx="20" cy="20" r="3" fill="#D99A38"/><circle cx="25" cy="13" r="3" fill="#D94D4D"/></svg>`,
  message: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#E4F3F0"/><path d="M7 9h22a2 2 0 012 2v12a2 2 0 01-2 2H14l-6 5v-5H7a2 2 0 01-2-2V11a2 2 0 012-2z" fill="#11998E"/></svg>`,
  admin: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#E2E8F0"/><path d="M8 12h20M8 18h20M8 24h20" stroke="#0B1E38" stroke-width="2.3" stroke-linecap="round"/><circle cx="14" cy="12" r="3" fill="#11998E"/><circle cx="23" cy="18" r="3" fill="#D99A38"/><circle cx="16" cy="24" r="3" fill="#D94D4D"/></svg>`,
  profile: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#E2E8F0"/><circle cx="18" cy="13" r="5" fill="#0B1E38"/><path d="M8 29c0-5.5 4.5-9 10-9s10 3.5 10 9" fill="#11998E"/></svg>`,
  home: `<svg viewBox="0 0 36 36" fill="none"><rect width="36" height="36" rx="8" fill="#E4F3F0"/><path d="M18 7L6 17h3v12h7v-7h4v7h7V17h3L18 7z" fill="#0B1E38"/></svg>`,
};
function ico(name, sz = 20) { return `<span class="ico" style="display:inline-flex;width:${sz}px;height:${sz}px;flex-shrink:0;">${ICONS[name] || ICONS.admin}</span>`; }

// Clean card helpers: status hero (check / warning / unknown) and tappable list rows
const HERO_SVG = {
  green: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M7.5 12.5l3 3 6-6.5"/></svg>`,
  amber: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l10 18H2L12 3z"/><path d="M12 10v5M12 18h.01"/></svg>`,
  red: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l10 18H2L12 3z"/><path d="M12 10v5M12 18h.01"/></svg>`,
  slate: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9.5 9a2.5 2.5 0 015 .5c0 1.7-2.5 2-2.5 3.5M12 17h.01"/></svg>`,
};
function statusHero(band, title, sub) {
  const b = HERO_SVG[band] ? band : "slate";
  return `<div class="status-hero hero-${b}"><span class="hero-ic">${HERO_SVG[b]}</span><strong>${esc(title)}</strong><span>${esc(sub)}</span></div>`;
}
function listRow(icon, title, sub, onclick = "", right = "") {
  return `<div class="list-row${onclick ? " tappable" : ""}" ${onclick ? `onclick="${onclick}"` : ""}>
    ${ico(icon, 34)}
    <div class="lr-text"><strong>${esc(title)}</strong><span>${esc(sub)}</span></div>
    ${right}${onclick ? `<span class="lr-chev">›</span>` : ""}
  </div>`;
}

function sevPill(sev) {
  const s = (sev || "unknown").toLowerCase();
  const c = (s === "critical" || s === "red") ? "pill-red" : ((s === "high" || s === "moderate" || s === "orange" || s === "amber") ? "pill-amber" : ((s === "low" || s === "green" || s === "normal" || s === "operational" || s === "available" || s === "verified" || s === "resolved" || s === "adequate") ? "pill-green" : "pill-slate"));
  return `<span class="pill ${c}">${esc(s.replace(/_/g, " "))}</span>`;
}
function bandKey(b) { return (b === "red" || b === "critical") ? "red" : ((b === "green" || b === "low") ? "green" : "amber"); }
function barRow(lbl, val, pct, band = "amber") {
  const col = band === "red" ? "#D94D4D" : (band === "green" ? "#269B70" : "#D99A38");
  return `<div class="bar-row"><div class="bar-head"><span class="muted">${esc(lbl)}</span><span>${esc(val)}</span></div><div class="bar-bg"><div class="bar-fill" style="width:${Math.max(5, Math.min(100, Math.round(pct || 10)))}%;background:${col};"></div></div></div>`;
}

// ---------------------------------------------------------------------------
// Reusable UI components (inline SVG only; offline-safe; no external libs)
// Use with existing risk colors. Always pair color with a text label.
// Missing API fields should be passed as null/undefined to render placeholders.
// ---------------------------------------------------------------------------
const RISK_UI = {
  red:    { key: "red",   label: "High",     color: "#D94D4D", soft: "#FDE8E8", text: "#B91C1C" },
  amber:  { key: "amber", label: "Moderate", color: "#D99A38", soft: "#FFF7CC", text: "#7A5B00" },
  green:  { key: "green", label: "Low",      color: "#269B70", soft: "#DEF7EC", text: "#166534" },
  slate:  { key: "slate", label: "Unknown",  color: "#8A9BAF", soft: "#EEF2F6", text: "#475569" },
};
function riskMeta(level) {
  const s = String(level || "").toLowerCase();
  if (!s || /unknown|na|n\/a|none|slate/.test(s)) return RISK_UI.slate;
  const k = bandKey(s);
  if (k === "red") return RISK_UI.red;
  if (k === "green") return RISK_UI.green;
  if (k === "amber") return RISK_UI.amber;
  return RISK_UI.slate;
}
function statusMeta(status) {
  const s = String(status || "").toLowerCase();
  if (/critical|danger|high|red|failed|offline|down|emergency|overdue/.test(s)) return { ...RISK_UI.red, label: labelize(status, "High") };
  if (/moderate|medium|amber|orange|warning|watch|degraded|pending|busy|limited|low stock|delayed|standby/.test(s)) return { ...RISK_UI.amber, label: labelize(status, "Moderate") };
  if (/low|green|ok|good|normal|operational|available|active|verified|resolved|adequate|online|open|safe|ready/.test(s)) return { ...RISK_UI.green, label: labelize(status, "Low") };
  return { ...RISK_UI.slate, label: labelize(status, "Unknown") };
}
function labelize(v, fallback) {
  const s = String(v || "").trim();
  if (!s) return fallback;
  return s.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
}
function fmtMaybe(v, fallback = "—") {
  if (v === null || v === undefined || v === "") return fallback;
  return String(v);
}
function highestRiskLevel(list = []) {
  const rank = { critical: 4, red: 4, high: 3, moderate: 2, amber: 2, medium: 2, low: 1, green: 1 };
  let best = null, bestRank = 0;
  (Array.isArray(list) ? list : []).forEach(item => {
    const raw = String(item?.risk_level || item?.severity || "").toLowerCase();
    const r = rank[raw] || 0;
    if (r > bestRank) { bestRank = r; best = raw; }
  });
  return best || "unknown";
}

function CountdownCard({ title, value, label, level = "unknown", note } = {}) {
  const m = riskMeta(level);
  const safeValue = esc(fmtMaybe(value, "--:--"));
  const safeLabel = esc(fmtMaybe(label, "No countdown data"));
  return `<div class="ui-risk-card ui-tone-${m.key} ui-countdown-card">
    <div class="ui-risk-top">
      <div class="ui-countdown-ring" aria-hidden="true">
        <svg viewBox="0 0 44 44" width="44" height="44">
          <circle cx="22" cy="22" r="18" fill="none" stroke="#E6EDF5" stroke-width="5"></circle>
          <circle cx="22" cy="22" r="18" fill="none" stroke="${m.color}" stroke-width="5" stroke-linecap="round" stroke-dasharray="113" stroke-dashoffset="42" transform="rotate(-90 22 22)"></circle>
          <circle cx="22" cy="22" r="3" fill="${m.color}"></circle>
        </svg>
      </div>
      <div class="ui-risk-head">
        <div class="ui-risk-title muted">${esc(fmtMaybe(title, "Countdown"))}</div>
        <div class="ui-risk-value">${safeValue}</div>
        <div class="ui-risk-sub">${safeLabel}</div>
      </div>
      ${StatusPill(m.label, { tone: m.key, label: m.label })}
    </div>
    <div class="ui-risk-meta muted">${esc(fmtMaybe(note, "Placeholder until forecast timing is provided by the API."))}</div>
  </div>`;
}

function StatusStepper({ steps = [], current = "", title = "Status" } = {}) {
  const norm = String(current || "").toLowerCase();
  const idx = Math.max(0, steps.findIndex(s => String(s.key || "").toLowerCase() === norm));
  return `<div class="ui-stepper">
    <div class="ui-six-head"><strong>${esc(fmtMaybe(title, "Status"))}</strong><span class="muted">Current: ${esc(labelize(current || "unknown", "Unknown"))}</span></div>
    <div class="ui-stepper-row">${steps.map((s, i) => {
      const done = i < idx;
      const active = i === idx && norm;
      const tone = active ? "amber" : (done ? "green" : "slate");
      const m = riskMeta(tone);
      const icon = done
        ? `<path d="M2 6.2 4.8 9 10 3.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>`
        : `<circle cx="6" cy="6" r="2.5" fill="currentColor"/>`;
      return `<div class="ui-step ${active ? "active" : ""} ${done ? "done" : ""}">
        <div class="ui-step-mark ui-tone-${tone}" style="color:${m.text};background:${m.soft};border-color:${m.color};">
          <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">${icon}</svg>
        </div>
        <div class="ui-step-label">${esc(fmtMaybe(s.label, s.key))}</div>
      </div>${i < steps.length - 1 ? `<div class="ui-step-line ${done ? "done" : ""}"></div>` : ""}`;
    }).join("")}</div>
  </div>`;
}

function ArrivalTimeline(items = [], opts = {}) {
  const list = Array.isArray(items) ? items : [];
  const title = esc(fmtMaybe(opts.title, "Arrival Timeline"));
  const notes = list.length ? list : [{ incident_code: "No arrivals", status: "unknown" }];
  return `<div class="ui-timeline">
    <div class="ui-six-head"><strong>${title}</strong><span class="muted">${list.length ? `${list.length} incoming` : "No arrival data"}</span></div>
    <div class="ui-timeline-list">${notes.map((c, i) => {
      const m = riskMeta(c.severity || c.status || "unknown");
      const code = esc(fmtMaybe(c.incident_code, "Case"));
      const hazard = esc(labelize(c.hazard_type, "Hazard"));
      const loc = esc(fmtMaybe(c.location_label, "Location not provided"));
      const when = fmtMaybe(c.created_at, "—");
      const time = when !== "—" && !Number.isNaN(Date.parse(when))
        ? new Date(when).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
        : "—";
      const eta = fmtMaybe(c.eta_minutes, "ETA not provided");
      const casualties = fmtMaybe(c.casualties_estimate, "—");
      const marker = m.key === "red"
        ? `<circle cx="11" cy="11" r="4.5" fill="currentColor"/>`
        : m.key === "amber"
          ? `<circle cx="11" cy="11" r="4" fill="currentColor"/>`
          : `<path d="M11 5.5 15.5 11 11 16.5 6.5 11 11 5.5Z" fill="currentColor"/>`;
      return `<div class="ui-timeline-item ui-tone-${m.key}">
        <div class="ui-timeline-mark" style="color:${m.color};">
          <svg viewBox="0 0 22 22" width="22" height="22" aria-hidden="true">
            ${i < notes.length - 1 ? `<line x1="11" y1="15" x2="11" y2="28" stroke="#DCE4EE" stroke-width="2"/>` : ""}
            ${marker}
          </svg>
        </div>
        <div class="ui-timeline-body">
          <div class="ui-timeline-top"><strong>${code}</strong>${StatusPill(labelize(c.severity || c.status, m.label), { tone: m.key, label: labelize(c.severity || c.status, m.label) })}</div>
          <div class="muted">${hazard} · ${loc} · Reported ${esc(time)}</div>
          <div class="ui-timeline-foot">${esc(casualties)} casualties · ${esc(eta)}</div>
        </div>
      </div>`;
    }).join("")}</div>
  </div>`;
}

function StatusPill(status, opts = {}) {
  const m = opts.tone ? riskMeta(opts.tone) : statusMeta(status);
  const label = esc(opts.label || m.label || labelize(status, "Unknown"));
  const icon = m.key === "red"
    ? `<svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><path d="M6 1.5 10.5 10H1.5L6 1.5Z" fill="currentColor"/></svg>`
    : m.key === "amber"
      ? `<svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><circle cx="6" cy="6" r="4.5" fill="currentColor"/></svg>`
      : m.key === "green"
        ? `<svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><path d="M2 6.2 4.8 9 10 3.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`
        : `<svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><circle cx="6" cy="6" r="4.2" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M6 3.6v2.8M6 7.8h.01" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>`;
  return `<span class="ui-status-pill ui-tone-${m.key}" title="${label}"><span class="ui-status-icon">${icon}</span><span>${label}</span></span>`;
}

function RiskCard({ title, value, level, sub, icon = "siren", meta, action, statusLabel } = {}) {
  const m = riskMeta(level);
  const label = fmtMaybe(statusLabel, labelize(level, m.label));
  const safeTitle = esc(fmtMaybe(title, "Risk"));
  const safeValue = esc(fmtMaybe(value, "—"));
  const safeSub = esc(fmtMaybe(sub, "No data available"));
  const metaHtml = meta ? `<div class="ui-risk-meta muted">${esc(meta)}</div>` : "";
  const actionHtml = action ? `<div class="ui-risk-action">${action}</div>` : "";
  return `<div class="ui-risk-card ui-tone-${m.key}" role="group" aria-label="${safeTitle} ${esc(label)}">
    <div class="ui-risk-top">
      <div class="ui-risk-icon">${ico(icon, 30)}</div>
      <div class="ui-risk-head">
        <div class="ui-risk-title muted">${safeTitle}</div>
        <div class="ui-risk-value">${safeValue}</div>
      </div>
      ${StatusPill(label, { tone: m.key, label })}
    </div>
    <div class="ui-risk-sub">${safeSub}</div>
    ${metaHtml}
    ${actionHtml}
  </div>`;
}

function StatusTile({ label, value, detail, level = "slate", icon = "siren", note, statusLabel } = {}) {
  const m = riskMeta(level);
  const pillLabel = fmtMaybe(statusLabel, m.label);
  const safeLabel = esc(fmtMaybe(label, "Status"));
  return `<div class="ui-status-tile ui-tone-${m.key}" role="group" aria-label="${safeLabel} ${esc(pillLabel)}">
    <div class="ui-status-tile-top">
      <div class="ui-status-tile-icon">${ico(icon, 26)}</div>
      ${StatusPill(pillLabel, { tone: m.key, label: pillLabel })}
    </div>
    <div class="ui-status-tile-label">${safeLabel}</div>
    <div class="ui-status-tile-value">${esc(fmtMaybe(value, "—"))}</div>
    <div class="ui-status-tile-detail">${esc(fmtMaybe(detail, "Not provided"))}</div>
    ${note ? `<div class="ui-status-tile-note">${esc(note)}</div>` : ""}
  </div>`;
}

function SixHourStrip(items = [], opts = {}) {
  const slots = Array.from({ length: 6 }, (_, i) => items[i] || null);
  const title = esc(fmtMaybe(opts.title, "Next 6 hours"));
  const note = esc(fmtMaybe(opts.note, "Forecast updates when available"));
  return `<div class="ui-six-strip">
    <div class="ui-six-head"><strong>${title}</strong><span class="muted">${note}</span></div>
    <div class="ui-six-grid">${slots.map((it, i) => {
      const raw = it || {};
      const m = riskMeta(raw.level || raw.band || raw.status || "");
      const hour = esc(fmtMaybe(raw.label || raw.hour || raw.time, `+${i + 1}h`));
      const val = esc(fmtMaybe(raw.value ?? raw.rainfall ?? raw.risk, "—"));
      const lbl = esc(labelize(raw.levelLabel || raw.level || raw.band || raw.status, raw.level ? m.label : "No data"));
      return `<div class="ui-six-cell ui-tone-${m.key}" title="${hour}: ${lbl}">
        <div class="ui-six-time">${hour}</div>
        <div class="ui-six-bar"><span style="height:${it ? 100 : 28}%;background:${m.color};"></span></div>
        <div class="ui-six-val">${val}</div>
        <div class="ui-six-lbl" style="color:${m.text};">${lbl}</div>
      </div>`;
    }).join("")}</div>
  </div>`;
}

function CapacityBar({ label, used, total, unit = "", level, showPercent = true } = {}) {
  const hasUsed = Number.isFinite(Number(used));
  const hasTotal = Number.isFinite(Number(total)) && Number(total) > 0;
  const hasNums = hasUsed && hasTotal;
  const pct = hasNums ? Math.max(0, Math.min(100, (Number(used) / Number(total)) * 100)) : null;
  const derived = pct == null ? "" : (pct >= 90 ? "red" : (pct >= 65 ? "amber" : "green"));
  const m = riskMeta(level || derived || "unknown");
  const pctLabel = pct == null ? "No data" : `${Math.round(pct)}%`;
  const valueLabel = hasNums
    ? `${fmtMaybe(used, "—")}/${fmtMaybe(total, "—")}${unit ? ` ${unit}` : ""}`
    : (hasUsed ? `${fmtMaybe(used, "—")}${unit ? ` ${unit}` : ""} · total not provided` : "Not available");
  return `<div class="ui-capacity">
    <div class="ui-capacity-head">
      <span class="ui-capacity-label">${esc(fmtMaybe(label, "Capacity"))}</span>
      <span class="ui-capacity-value">${esc(valueLabel)}${showPercent ? ` · ${esc(pctLabel)}` : ""}</span>
    </div>
    <div class="ui-capacity-track" aria-label="${esc(fmtMaybe(label, "Capacity"))} ${esc(pctLabel)} ${esc(m.label)}">
      <div class="ui-capacity-fill ui-tone-${m.key}" style="width:${pct == null ? 0 : pct}%;background:${m.color};"></div>
    </div>
    <div class="ui-capacity-foot">${StatusPill(m.label, { tone: m.key, label: m.label })}<span class="muted">${pct == null ? "Awaiting data" : "Colour paired with label"}</span></div>
  </div>`;
}

function SensorDots(sensors = [], opts = {}) {
  const list = Array.isArray(sensors) ? sensors : [];
  const title = esc(fmtMaybe(opts.title, "Sensors"));
  const note = esc(fmtMaybe(opts.note, list.length ? `${list.length} sensor${list.length === 1 ? "" : "s"}` : "No data available"));
  const items = list.length ? list : [{ label: "No sensors", status: "unknown" }];
  const summary = { red: 0, amber: 0, green: 0, slate: 0 };
  items.forEach(s => { summary[(statusMeta(s.status || s.level).key)]++; });
  return `<div class="ui-sensor-dots">
    <div class="ui-sensor-head">
      <strong>${title}</strong>
      <span class="muted">${note}</span>
    </div>
    <div class="ui-sensor-grid">${items.map(s => {
      const m = statusMeta(s.status || s.level || "unknown");
      const name = esc(fmtMaybe(s.label || s.name || s.id, "Sensor"));
      const st = esc(fmtMaybe(s.statusLabel || s.status || s.level, "Unknown"));
      return `<div class="ui-sensor-item" title="${name}: ${st}">
        <span class="ui-sensor-dot" style="background:${m.color};"></span>
        <span class="ui-sensor-name">${name}</span>
        <span class="ui-sensor-state" style="color:${m.text};">${st}</span>
      </div>`;
    }).join("")}</div>
    <div class="ui-sensor-legend">
      <span><i style="background:${RISK_UI.green.color}"></i>Low/OK (${summary.green})</span>
      <span><i style="background:${RISK_UI.amber.color}"></i>Moderate/Warning (${summary.amber})</span>
      <span><i style="background:${RISK_UI.red.color}"></i>High/Critical (${summary.red})</span>
      <span><i style="background:${RISK_UI.slate.color}"></i>Unknown (${summary.slate})</span>
    </div>
  </div>`;
}

function ForecastChart({ title, points = [], range = [], threshold, unit = "", labels = [], yLabel = "" } = {}) {
  const W = 640, H = 240, pad = { t: 18, r: 20, b: 34, l: 42 };
  const iw = W - pad.l - pad.r, ih = H - pad.t - pad.b;
  const vals = [];
  points.forEach(p => { const v = Number(p?.value ?? p?.y ?? p); if (Number.isFinite(v)) vals.push(v); });
  range.forEach(r => { const lo = Number(r?.low ?? r?.min); const hi = Number(r?.high ?? r?.max); if (Number.isFinite(lo)) vals.push(lo); if (Number.isFinite(hi)) vals.push(hi); });
  const th = Number(threshold);
  if (Number.isFinite(th)) vals.push(th);
  const hasData = vals.length > 0;
  const minV = hasData ? Math.min(...vals, 0) : 0;
  const maxV = hasData ? Math.max(...vals, 1) : 1;
  const span = (maxV - minV) || 1;
  const yMax = maxV + span * 0.15;
  const yMin = Math.min(0, minV - span * 0.05);
  const ySpan = (yMax - yMin) || 1;
  const xFor = (i, n) => pad.l + (n <= 1 ? iw / 2 : (i * iw / (n - 1)));
  const yFor = (v) => pad.t + ih - ((v - yMin) / ySpan) * ih;
  const n = Math.max(points.length, range.length, labels.length, 6);
  const pts = Array.from({ length: points.length || 0 }, (_, i) => {
    const v = Number(points[i]?.value ?? points[i]?.y ?? points[i]);
    return Number.isFinite(v) ? { x: xFor(i, Math.max(points.length, 2)), y: yFor(v), v, label: points[i]?.label || labels[i] || `T${i + 1}` } : null;
  }).filter(Boolean);
  const rng = Array.from({ length: range.length || 0 }, (_, i) => {
    const lo = Number(range[i]?.low ?? range[i]?.min); const hi = Number(range[i]?.high ?? range[i]?.max);
    if (!Number.isFinite(lo) || !Number.isFinite(hi)) return null;
    return { x: xFor(i, Math.max(range.length, 2)), lo: yFor(lo), hi: yFor(hi), label: range[i]?.label || labels[i] || `T${i + 1}` };
  }).filter(Boolean);
  const lineD = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");
  const areaD = rng.length > 1
    ? `M ${rng[0].x.toFixed(1)} ${rng[0].hi.toFixed(1)} ` + rng.slice(1).map(p => `L ${p.x.toFixed(1)} ${p.hi.toFixed(1)}`).join(" ") + ` L ${rng[rng.length - 1].x.toFixed(1)} ${rng[rng.length - 1].lo.toFixed(1)} ` + rng.slice(0, -1).reverse().map(p => `L ${p.x.toFixed(1)} ${p.lo.toFixed(1)}`).join(" ") + " Z"
    : "";
  const thY = Number.isFinite(th) ? yFor(th) : null;
  const gridVals = [0, 0.25, 0.5, 0.75, 1].map(t => yMin + ySpan * t);
  const axisLabels = (labels.length ? labels : Array.from({ length: n }, (_, i) => points[i]?.label || range[i]?.label || `+${i + 1}h`)).slice(0, n);
  const last = pts.length ? pts[pts.length - 1].v : null;
  const status = !hasData ? "unknown" : (Number.isFinite(th) && last != null ? (last >= th ? "red" : (last >= th * 0.7 ? "amber" : "green")) : "green");
  const m = riskMeta(status);
  return `<div class="ui-forecast-chart">
    <div class="ui-forecast-head">
      <div><strong>${esc(fmtMaybe(title, "Forecast"))}</strong><div class="muted">${hasData ? `Latest: ${esc(fmtMaybe(last, "—"))}${unit ? ` ${esc(unit)}` : ""}` : "No forecast data available"}</div></div>
      <div class="ui-forecast-badges">${StatusPill(m.label, { tone: m.key, label: m.label })}${Number.isFinite(th) ? `<span class="ui-threshold-badge"><svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><path d="M1 6h10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-dasharray="2 1.5"/></svg>Threshold ${esc(th)}${unit ? ` ${esc(unit)}` : ""}</span>` : ""}</div>
    </div>
    <div class="ui-forecast-svg-wrap">
      <svg class="ui-forecast-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(fmtMaybe(title, "Forecast chart"))}">
        <rect x="0" y="0" width="${W}" height="${H}" rx="10" fill="#FCFDFE"/>
        ${gridVals.map(gv => { const y = yFor(gv); return `<line x1="${pad.l}" y1="${y.toFixed(1)}" x2="${W - pad.r}" y2="${y.toFixed(1)}" stroke="#E6EDF5" stroke-width="1"/>`; }).join("")}
        ${gridVals.map(gv => { const y = yFor(gv); return `<text x="${pad.l - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10" fill="#7A8CA1">${esc((Math.round(gv * 10) / 10).toString())}</text>`; }).join("")}
        ${areaD ? `<path d="${areaD}" fill="#11998E" fill-opacity="0.16" stroke="none"></path>` : ""}
        ${areaD ? `<path d="${rng.map((p,i)=>`${i===0?"M":"L"} ${p.x.toFixed(1)} ${p.hi.toFixed(1)}`).join(" ")}" fill="none" stroke="#8BCFC8" stroke-width="1" stroke-dasharray="3 3"/>` : ""}
        ${areaD ? `<path d="${rng.map((p,i)=>`${i===0?"M":"L"} ${p.x.toFixed(1)} ${p.lo.toFixed(1)}`).join(" ")}" fill="none" stroke="#8BCFC8" stroke-width="1" stroke-dasharray="3 3"/>` : ""}
        ${thY != null ? `<line x1="${pad.l}" y1="${thY.toFixed(1)}" x2="${W - pad.r}" y2="${thY.toFixed(1)}" stroke="#D94D4D" stroke-width="1.6" stroke-dasharray="6 4"/>` : ""}
        ${thY != null ? `<text x="${W - pad.r}" y="${Math.max(pad.t + 10, thY - 6).toFixed(1)}" text-anchor="end" font-size="10" fill="#B91C1C">Threshold ${esc(th)}${unit ? ` ${esc(unit)}` : ""}</text>` : ""}
        ${lineD ? `<path d="${lineD}" fill="none" stroke="#123B62" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>` : ""}
        ${pts.map(p => `<g><circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="3.5" fill="#fff" stroke="#123B62" stroke-width="1.8"/><circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="1.2" fill="#123B62"/></g>`).join("")}
        ${axisLabels.map((lab, i) => { const x = xFor(i, Math.max(axisLabels.length, 2)); return `<text x="${x.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#7A8CA1">${esc(fmtMaybe(lab, ""))}</text>`; }).join("")}
        ${!hasData ? `<text x="${W / 2}" y="${H / 2}" text-anchor="middle" font-size="13" fill="#7A8CA1">No forecast data available</text>` : ""}
      </svg>
    </div>
    <div class="ui-forecast-legend">
      <span><i class="ui-legend-line" style="background:#123B62"></i>Forecast line</span>
      <span><i class="ui-legend-swatch" style="background:#11998E"></i>Range</span>
      <span><i class="ui-legend-dash" style="border-color:#D94D4D"></i>Threshold (labelled)</span>
      ${yLabel ? `<span class="muted">${esc(yLabel)}</span>` : ""}
    </div>
  </div>`;
}

function ModelBaselineChart({ groups = [], note = "" } = {}) {
  const list = Array.isArray(groups) && groups.length
    ? groups
    : [{ label: "No model data", metricLabel: "Model metric not provided", modelValue: null, baselineValue: null }];
  const W = 640, rowH = 62, pad = { t: 30, r: 18, b: 28, l: 160 };
  const H = pad.t + list.length * rowH + pad.b;
  const iw = W - pad.l - pad.r;
  const toPct = v => {
    if (v === null || v === undefined || v === "") return null;
    const n = Number(v);
    if (!Number.isFinite(n)) return null;
    return n <= 1 ? n * 100 : n;
  };
  const xFor = p => pad.l + (Math.max(0, Math.min(100, p)) / 100) * iw;
  return `<div class="ui-model-chart">
    <div class="ui-six-head"><strong>Model vs Baseline</strong><span class="muted">${esc(fmtMaybe(note, "Model metrics from API · baseline not provided"))}</span></div>
    <div class="ui-model-svg-wrap">
      <svg class="ui-model-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Model versus baseline bar chart">
        <rect x="0" y="0" width="${W}" height="${H}" rx="10" fill="#FCFDFE"/>
        ${[0, 25, 50, 75, 100].map(t => {
          const x = xFor(t);
          return `<line x1="${x.toFixed(1)}" y1="${pad.t - 6}" x2="${x.toFixed(1)}" y2="${H - pad.b + 4}" stroke="#E6EDF5" stroke-width="1"/>
            <text x="${x.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#7A8CA1">${t}%</text>`;
        }).join("")}
        ${list.map((g, i) => {
          const y = pad.t + i * rowH;
          const mv = toPct(g.modelValue);
          const bv = toPct(g.baselineValue);
          const modelBar = mv == null
            ? `<text x="${pad.l + 8}" y="${y + 24}" font-size="10" fill="#7A8CA1">Model metric not provided</text>`
            : `<rect x="${pad.l}" y="${y + 11}" width="${((mv / 100) * iw).toFixed(1)}" height="13" rx="4" fill="#123B62"/>
               <text x="${mv > 70 ? (xFor(mv) - 7).toFixed(1) : (xFor(mv) + 7).toFixed(1)}" y="${y + 22}" text-anchor="${mv > 70 ? "end" : "start"}" font-size="10" font-weight="700" fill="#123B62">${mv.toFixed(1)}%</text>`;
          const baseBar = bv == null
            ? `<rect x="${pad.l}" y="${y + 32}" width="${iw}" height="10" rx="4" fill="#EEF2F6" fill-opacity="0.65" stroke="#8A9BAF" stroke-dasharray="4 3"/>
               <text x="${W - pad.r - 5}" y="${y + 41}" text-anchor="end" font-size="9" fill="#7A8CA1">Baseline not provided</text>`
            : `<rect x="${pad.l}" y="${y + 32}" width="${((bv / 100) * iw).toFixed(1)}" height="10" rx="4" fill="#8A9BAF"/>
               <text x="${bv > 70 ? (xFor(bv) - 7).toFixed(1) : (xFor(bv) + 7).toFixed(1)}" y="${y + 41}" text-anchor="${bv > 70 ? "end" : "start"}" font-size="9" font-weight="700" fill="#475569">${bv.toFixed(1)}%</text>`;
          return `<text x="${pad.l - 10}" y="${y + 22}" text-anchor="end" font-size="11" font-weight="700" fill="#123B62">${esc(fmtMaybe(g.label, "Model"))}</text>
            <text x="${pad.l - 10}" y="${y + 40}" text-anchor="end" font-size="9" fill="#7A8CA1">${esc(fmtMaybe(g.metricLabel, "Metric not provided"))}</text>
            <rect x="${pad.l}" y="${y + 11}" width="${iw}" height="13" rx="4" fill="#EDF2F7"/>
            ${modelBar}
            ${baseBar}`;
        }).join("")}
      </svg>
    </div>
    <div class="ui-forecast-legend">
      <span><i class="ui-legend-swatch" style="background:#123B62"></i>Model (API metric)</span>
      <span><i class="ui-legend-swatch" style="background:#8A9BAF"></i>Baseline</span>
      <span><i class="ui-legend-dash" style="border-color:#8A9BAF"></i>Baseline not provided</span>
    </div>
  </div>`;
}

function roadStatusMeta(status) {
  const s = String(status || "").toLowerCase();
  if (/closed|blocked|impassable|high|danger/.test(s)) return { ...RISK_UI.red, label: labelize(status, "Closed") };
  if (/caution|warning|moderate|limited|watch/.test(s)) return { ...RISK_UI.amber, label: labelize(status, "Caution") };
  if (/open|clear|normal|low|safe|ready/.test(s)) return { ...RISK_UI.green, label: labelize(status, "Open") };
  return { ...RISK_UI.slate, label: labelize(status, "Not provided") };
}

function incidentHourBuckets(items = [], hours = 8) {
  const now = new Date();
  now.setMinutes(0, 0, 0);
  const buckets = Array.from({ length: hours }, (_, i) => {
    const start = new Date(now.getTime() - (hours - 1 - i) * 60 * 60 * 1000);
    return {
      startMs: start.getTime(),
      endMs: start.getTime() + 60 * 60 * 1000,
      label: start.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      count: 0,
    };
  });
  let withTimestamp = 0, withoutTimestamp = 0, outsideWindow = 0;
  (Array.isArray(items) ? items : []).forEach(item => {
    const ms = Date.parse(item?.created_at);
    if (!Number.isFinite(ms)) { withoutTimestamp++; return; }
    withTimestamp++;
    const b = buckets.find(x => ms >= x.startMs && ms < x.endMs);
    if (b) b.count++; else outsideWindow++;
  });
  return {
    buckets: withTimestamp ? buckets.map(({ label, count }) => ({ label, count })) : buckets.map(({ label }) => ({ label, count: null })),
    withTimestamp,
    withoutTimestamp,
    outsideWindow,
  };
}

function HourlyBars({ buckets = [], title = "Incidents by Hour", note = "" } = {}) {
  const list = Array.isArray(buckets) && buckets.length
    ? buckets
    : Array.from({ length: 6 }, (_, i) => ({ label: `−${5 - i}h`, count: null }));
  const W = 640, H = 250, pad = { t: 26, r: 18, b: 38, l: 40 };
  const iw = W - pad.l - pad.r, ih = H - pad.t - pad.b;
  const counts = list.map(b => Number(b?.count)).filter(Number.isFinite);
  const max = Math.max(1, ...counts);
  const slot = iw / list.length;
  const bw = Math.max(14, Math.min(46, slot * 0.55));
  const yFor = v => pad.t + ih - (v / max) * ih;
  return `<div class="ui-hourly-bars">
    <div class="ui-six-head"><strong>${esc(fmtMaybe(title, "Incidents by Hour"))}</strong><span class="muted">${esc(fmtMaybe(note, "Counts from incident timestamps"))}</span></div>
    <div class="ui-hourly-svg-wrap">
      <svg class="ui-hourly-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Incident counts by hour">
        <rect x="0" y="0" width="${W}" height="${H}" rx="10" fill="#FCFDFE"/>
        ${[0, Math.round(max / 2), max].map(v => {
          const y = yFor(v);
          return `<line x1="${pad.l}" y1="${y.toFixed(1)}" x2="${W - pad.r}" y2="${y.toFixed(1)}" stroke="#E6EDF5" stroke-width="1"/>
            <text x="${pad.l - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10" fill="#7A8CA1">${v}</text>`;
        }).join("")}
        ${list.map((b, i) => {
          const raw = b?.count;
          const has = raw !== null && raw !== undefined && raw !== "" && Number.isFinite(Number(raw));
          const v = has ? Number(raw) : 0;
          const x = pad.l + i * slot + (slot - bw) / 2;
          const y = yFor(v);
          const h = has ? Math.max(2, pad.t + ih - y) : ih;
          return `<rect x="${x.toFixed(1)}" y="${has ? y.toFixed(1) : pad.t}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="4"
              fill="${has ? "#123B62" : "#EEF2F6"}" ${has ? "" : 'stroke="#8A9BAF" stroke-dasharray="4 3"'} />
            <text x="${(x + bw / 2).toFixed(1)}" y="${(has ? y - 6 : pad.t + 18).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="700" fill="${has ? "#123B62" : "#7A8CA1"}">${has ? v : "No data"}</text>
            <text x="${(x + bw / 2).toFixed(1)}" y="${H - 12}" text-anchor="middle" font-size="10" fill="#7A8CA1">${esc(fmtMaybe(b?.label, `H${i + 1}`))}</text>`;
        }).join("")}
      </svg>
    </div>
    <div class="ui-forecast-legend">
      <span><i class="ui-legend-swatch" style="background:#123B62"></i>Incidents in hour</span>
      <span><i class="ui-legend-dash" style="border-color:#8A9BAF"></i>Timestamp not provided</span>
    </div>
  </div>`;
}

function toast(title, body, red = false) {
  const st = document.getElementById("toast-stack");
  if (!st) return;
  const el = document.createElement("div");
  el.className = `toast ${red ? "t-red" : ""}`;
  el.innerHTML = `<strong>${esc(title)}</strong><div style="opacity:0.9;margin-top:2px;">${esc(body)}</div>`;
  st.prepend(el);
  setTimeout(() => el.remove(), 5500);
  if (window.EarlyGuardAndroid?.showNotification) {
    try { window.EarlyGuardAndroid.showNotification(title, body, red ? "critical" : "high"); } catch {}
  }
}

async function api(path, opts = {}) {
  if (window.EARLYGUARD_OFFLINE_ENGINE && window.EARLYGUARD_USE_LOCAL) {
    return window.EARLYGUARD_OFFLINE_ENGINE.handle(path, opts, token);
  }
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  try {
    const res = await fetch(`${API}${path}`, { ...opts, headers });
    if (!res.ok) {
      let msg = `${res.status} ${res.statusText}`;
      try { const d = await res.json(); msg = typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail || d); } catch {}
      throw new Error(msg);
    }
    return res.json();
  } catch (err) {
    if (window.EARLYGUARD_OFFLINE_ENGINE && (err.name === "TypeError" || String(err.message).includes("Failed to fetch"))) {
      window.EARLYGUARD_USE_LOCAL = true;
      updateConn(false);
      return window.EARLYGUARD_OFFLINE_ENGINE.handle(path, opts, token);
    }
    throw err;
  }
}

// ---- Country & Language Switching ----
function populateLanguages(cc, preferred = null) {
  const langs = COUNTRY_LANGS[cc] || COUNTRY_LANGS.UG;
  const sel = document.getElementById("lang-select");
  if (!sel) return;
  const cur = preferred || sel.value;
  sel.innerHTML = langs.map(([c, n]) => `<option value="${c}">${esc(n)}</option>`).join("");
  sel.value = langs.some(([c]) => c === cur) ? cur : langs[0][0];
}

function applyI18n() {
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.getAttribute("data-i18n")); });
  const nb = document.getElementById("notif-btn"); if (nb) nb.textContent = t("notifications");
  const sb = document.getElementById("sync-btn"); if (sb) sb.textContent = t("sync");
  const lo = document.getElementById("logout-btn"); if (lo) lo.textContent = t("sign_out");
}

document.getElementById("country-select")?.addEventListener("change", async () => {
  const cc = document.getElementById("country-select").value;
  populateLanguages(cc);
  applyI18n();
  if (token && currentUser) {
    try { await api("/users/me/profile", { method: "PATCH", body: JSON.stringify({ country_code: cc, preferred_language: document.getElementById("lang-select").value }) }); } catch {}
  }
  renderActivePage();
});

document.getElementById("lang-select")?.addEventListener("change", async () => {
  applyI18n();
  const l = document.getElementById("lang-select").value;
  if (token && currentUser) {
    try { await api("/users/me/profile", { method: "PATCH", body: JSON.stringify({ preferred_language: l }) }); } catch {}
  }
  renderActivePage();
});

// ---- Role navigation (max 6–8 main items; rest under "More") ----
const ROLE_NAVS = {
  system_admin: [
    { id: "admin_home", label: "Overview", icon: "home" },
    { id: "incidents", label: "Incidents", icon: "siren" },
    { id: "alerts", label: "Alerts & Warnings", icon: "siren" },
    { id: "ai_intel", label: "AI Intelligence", icon: "sensor" },
    { id: "sensors", label: "Sensors & Gateways", icon: "sensor" },
    { id: "responders_mgmt", label: "Responders", icon: "responder" },
    { id: "simulator", label: "Simulator / Drills", icon: "admin" },
    { id: "reports", label: "Reports", icon: "admin" },
    { id: "users_roles", label: "Users & Roles", icon: "profile", more: true },
    { id: "audit", label: "Audit Logs", icon: "police", more: true },
    { id: "profile", label: "Profile", icon: "profile", more: true },
  ],
  community_member: [
    { id: "comm_home", label: "Home", icon: "home" },
    { id: "sos", label: "Emergency SOS", icon: "sos", cls: "nav-sos" },
    { id: "alerts", label: "Local Alerts", icon: "siren" },
    { id: "map", label: "Risk Map", icon: "map" },
    { id: "safe_locations", label: "Safe Places", icon: "shelter" },
    { id: "report_hazard", label: "Report Hazard", icon: "sensor" },
    { id: "help", label: "Help", icon: "message", more: true },
    { id: "profile", label: "Profile", icon: "profile", more: true },
  ],
  police_officer: [
    { id: "police_home", label: "Overview", icon: "home" },
    { id: "incidents", label: "Incidents", icon: "siren" },
    { id: "dispatch", label: "Dispatch", icon: "responder" },
    { id: "road_safety", label: "Accidents & Roads", icon: "crash" },
    { id: "police_units", label: "Unit Management", icon: "police" },
    { id: "map", label: "Police Map", icon: "map" },
    { id: "alerts", label: "Alerts", icon: "siren" },
    { id: "reports", label: "Reports", icon: "admin", more: true },
    { id: "messages", label: "Messages", icon: "message", more: true },
    { id: "profile", label: "Profile", icon: "profile", more: true },
  ],
  district_admin: [
    { id: "district_home", label: "Overview", icon: "home" },
    { id: "map", label: "District Risk Map", icon: "map" },
    { id: "incidents", label: "Active Incidents", icon: "siren" },
    { id: "communities", label: "Communities", icon: "shelter" },
    { id: "resources", label: "Resources", icon: "shelter" },
    { id: "safe_locations", label: "Shelters / Safe Places", icon: "hospital" },
    { id: "sensors", label: "Sensors & Gateways", icon: "sensor" },
    { id: "alerts", label: "Alerts", icon: "siren" },
    { id: "ai_intel", label: "Forecasts & Risk", icon: "sensor", more: true },
    { id: "simulator", label: "Simulator (Drill Mode)", icon: "admin", more: true },
    { id: "reports", label: "Reports", icon: "admin", more: true },
    { id: "messages", label: "Messages", icon: "message", more: true },
    { id: "profile", label: "Profile", icon: "profile", more: true },
  ],
  emergency_responder: [
    { id: "resp_home", label: "Home", icon: "home" },
    { id: "dispatch", label: "Assignments", icon: "responder" },
    { id: "map", label: "Emergency Map", icon: "map" },
    { id: "safe_locations", label: "Safe Places / Shelters", icon: "hospital" },
    { id: "messages", label: "Messages", icon: "message" },
    { id: "alerts", label: "Alerts", icon: "siren" },
    { id: "profile", label: "Profile", icon: "profile", more: true },
  ],
  healthcare_facility: [
    { id: "health_home", label: "Overview", icon: "home" },
    { id: "health_cases", label: "Incoming Casualties", icon: "sos" },
    { id: "health_readiness", label: "Readiness", icon: "hospital" },
    { id: "health_referrals", label: "Referrals", icon: "hospital" },
    { id: "alerts", label: "Alerts", icon: "siren" },
    { id: "messages", label: "Messages", icon: "message" },
    { id: "map", label: "Risk Map", icon: "map", more: true },
    { id: "reports", label: "Reports", icon: "admin", more: true },
    { id: "profile", label: "Profile", icon: "profile", more: true },
  ],
  boda_rider: [
    { id: "rider_home", label: "Home", icon: "home" },
    { id: "sos", label: "Emergency SOS", icon: "sos", cls: "nav-sos" },
    { id: "report_hazard", label: "Report Hazard", icon: "crash" },
    { id: "map", label: "Safe Routes Map", icon: "map" },
    { id: "alerts", label: "Nearby Alerts", icon: "siren" },
    { id: "rider_bike", label: "My Bike", icon: "crash" },
    { id: "safe_locations", label: "Safe Places", icon: "shelter", more: true },
    { id: "help", label: "Help", icon: "message", more: true },
    { id: "profile", label: "Profile", icon: "profile", more: true },
  ],
};

function buildNav(role) {
  const items = ROLE_NAVS[role] || ROLE_NAVS.community_member;
  allowedPages = new Set(items.map(i => i.id));
  const main = items.filter(i => !i.more);
  const more = items.filter(i => i.more);
  const navBtn = (i, extra = "") =>
    `<button data-page="${i.id}" class="${i.cls || ""} ${extra}" onclick="navigate('${i.id}')">${ico(i.icon, 18)}<span>${esc(i.label)}</span></button>`;
  const moreActive = more.some(i => i.id === activePage);
  const moreHtml = more.length ? `
    <div class="nav-more ${moreActive ? "open" : ""}" id="nav-more">
      <button class="nav-more-toggle" onclick="toggleMoreNav()" aria-expanded="${moreActive ? "true" : "false"}">
        ${ico("admin", 18)}<span>More</span><span class="nav-more-caret">${moreActive ? "▴" : "▾"}</span>
      </button>
      <div class="nav-more-items">${more.map(i => navBtn(i, "nav-sub")).join("")}</div>
    </div>` : "";
  document.getElementById("sidebar-nav").innerHTML = main.map(i => navBtn(i)).join("") + moreHtml;

  // Mobile bottom quick nav: prefer core main items, keep SOS visible for roles that have it.
  const mob = main.filter(i => i.id !== "profile").slice(0, 4);
  const sosItem = items.find(i => i.id === "sos");
  if (sosItem && !mob.some(m => m.id === "sos")) { mob.pop(); mob.push(sosItem); }
  document.getElementById("mob-bottom").innerHTML = mob.map(i =>
    `<button data-page="${i.id}" class="${i.id === "sos" ? "mb-sos" : ""}" onclick="navigate('${i.id}')">${ico(i.icon, 16)}<span>${esc(i.label.split(" ")[0])}</span></button>`
  ).join("");
  navigate(main[0]?.id || items[0].id);
}

window.toggleMoreNav = () => {
  const wrap = document.getElementById("nav-more");
  if (!wrap) return;
  const open = wrap.classList.toggle("open");
  const caret = wrap.querySelector(".nav-more-caret");
  const btn = wrap.querySelector(".nav-more-toggle");
  if (caret) caret.textContent = open ? "▴" : "▾";
  if (btn) btn.setAttribute("aria-expanded", open ? "true" : "false");
};

window.navigate = (page) => {
  closeMobileMenu();
  if (!allowedPages.has(page)) {
    const mapFallback = { overview: Array.from(allowedPages)[0], health_ops: "health_home", police_units: "police_units", district_ops: "resources", analytics: "reports", sensors: "sensors", incidents: "incidents", alerts: "alerts", map: "map", dispatch: "dispatch", facilities: "safe_locations", report: "report_hazard", road: "rider_bike", sos: "sos" };
    page = allowedPages.has(mapFallback[page]) ? mapFallback[page] : Array.from(allowedPages)[0];
  }
  activePage = page;
  document.querySelectorAll("#sidebar-nav button, #mob-bottom button").forEach(b => b.classList.toggle("active", b.dataset.page === page));
  const btn = document.querySelector(`#sidebar-nav button[data-page="${page}"]`);
  document.getElementById("page-title").textContent = btn ? (btn.querySelector("span")?.textContent || btn.textContent).trim() : "EarlyGuard";
  window.scrollTo({ top: 0, behavior: "instant" });
  renderActivePage();
};

// ---- Shared Widgets: KPI Grid, Incidents Table, Live 3-Hazard Map ----
function renderKpiStrip(kpis) {
  const list = kpis || [];
  const colsCls = list.length === 6 ? " cols-6" : (list.length === 4 ? " cols-4" : (list.length === 3 ? " cols-3" : ""));
  return `<div class="kpi-grid${colsCls}">${list.map(k => {
    const sensorTile = k.id === "sensors";
    const sev = k.band === "red"
      ? (sensorTile ? "sev-amber" : "sev-red")
      : (k.band === "green" ? "sev-green" : "sev-amber");
    return `<div class="kpi-card ${sev}" onclick="navigate('${esc(k.tab || activePage)}')">
      <div class="kpi-lbl">${esc(k.label)}</div>
      <div class="kpi-num">${esc(k.value)}</div>
      <div class="kpi-sub">${esc(k.sub)}</div>
    </div>`;
  }).join("")}</div>`;
}

function renderIncidentsTable(rows, limit = 25) {
  const list = (rows || []).slice(0, limit);
  if (!list.length) return `<div class="muted">No active incidents found.</div>`;
  return `<div class="table-wrap"><table>
    <thead><tr><th>ID</th><th>Hazard</th><th>Location</th><th>Severity</th><th>Verification</th><th>Status</th><th>Assigned Unit</th><th></th></tr></thead>
    <tbody>${list.map(r => `<tr class="row-click" onclick="openIncidentDrawer('${r.record_kind}','${r.id}')">
      <td><code>${esc(r.code)}</code></td>
      <td><strong>${esc(String(r.hazard).replace(/_/g, " "))}</strong></td>
      <td>${esc(r.location)}</td>
      <td>${sevPill(r.severity)}</td>
      <td>${sevPill(r.verification_status)}</td>
      <td>${esc(String(r.response_status).replace(/_/g, " "))}</td>
      <td>${esc(r.assigned_unit)}</td>
      <td><button class="btn btn-sm" onclick="event.stopPropagation();openIncidentDrawer('${r.record_kind}','${r.id}')">Details</button></td>
    </tr>`).join("")}</tbody>
  </table></div>`;
}

const COUNTRY_FOCUS = {
  UG: { center: [1.3733, 32.2903], zoom: 7, name: "Uganda" },
  KE: { center: [0.0236, 37.9062], zoom: 6, name: "Kenya" },
  RW: { center: [-1.9403, 29.8739], zoom: 8, name: "Rwanda" },
  TZ: { center: [-6.3690, 34.8888], zoom: 6, name: "Tanzania" },
  CD: { center: [-4.0383, 21.7587], zoom: 5, name: "DR Congo" },
  GLOBAL: { center: [0.42, 30.15], zoom: 4, name: "Global" },
};

// Front-end reference points for each country. Live API points are merged too,
// but both are filtered by these bounds so selecting Kenya really shows Kenya.
const COUNTRY_POINTS = {
  UG: {
    bounds: [[-0.20, 29.55], [1.45, 31.25]],
    points: [
      { id: "ug-nyamwamba", hazard_type: "flood", title: "River Nyamwamba — Kilembe", lat: 0.1975, lng: 30.0420, severity: "high", metric_summary: "3.62 m river level" },
      { id: "ug-mpanga", hazard_type: "flood", title: "River Mpanga — Fort Portal", lat: 0.6688, lng: 30.2758, severity: "low", metric_summary: "1.24 m river level" },
      { id: "ug-bubukwanga", hazard_type: "landslide", title: "Bubukwanga Ridge — Kasese", lat: 0.7042, lng: 30.0495, severity: "moderate", metric_summary: "73% soil moisture" },
      { id: "ug-kasese-road", hazard_type: "road_crash", title: "Fort Portal–Kasese Road Black Spot", lat: 0.4210, lng: 30.1100, severity: "high", metric_summary: "Crash corridor" },
    ],
  },
  KE: {
    bounds: [[-5.10, 33.50], [5.50, 42.10]],
    points: [
      { id: "ke-nairobi-river", hazard_type: "flood", title: "Nairobi River — Nairobi", lat: -1.2868, lng: 36.8172, severity: "high", metric_summary: "Urban flood zone" },
      { id: "ke-thika-road", hazard_type: "road_crash", title: "Thika Road Black Spot — Nairobi", lat: -1.0490, lng: 36.9080, severity: "moderate", metric_summary: "Crash corridor" },
      { id: "ke-kiamunyi", hazard_type: "landslide", title: "Kiamunyi Slope — Nakuru", lat: -0.2490, lng: 36.0700, severity: "moderate", metric_summary: "Unstable slope" },
      { id: "ke-kisumu", hazard_type: "flood", title: "Kisumu Lakeshore — Lake Victoria", lat: -0.0917, lng: 34.7680, severity: "low", metric_summary: "Lakeshore monitoring" },
      { id: "ke-mombasa", hazard_type: "flood", title: "Mombasa Creek — Mombasa", lat: -4.0435, lng: 39.6682, severity: "low", metric_summary: "Tidal flood watch" },
    ],
  },
  RW: {
    bounds: [[-2.84, 28.86], [-1.05, 30.85]],
    points: [
      { id: "rw-nyabugogo", hazard_type: "flood", title: "Nyabugogo Flood Plain — Kigali", lat: -1.9441, lng: 30.0619, severity: "high", metric_summary: "River flood zone" },
      { id: "rw-sabyinyo", hazard_type: "landslide", title: "Mount Sabyinyo Slope — Ruhengeri", lat: -1.4070, lng: 29.6480, severity: "moderate", metric_summary: "Volcanic slope" },
      { id: "rw-rubavu-road", hazard_type: "road_crash", title: "Kigali–Rubavu Road Black Spot", lat: -1.7200, lng: 29.8000, severity: "low", metric_summary: "Crash corridor" },
    ],
  },
  TZ: {
    bounds: [[-11.75, 29.35], [-0.95, 40.45]],
    points: [
      { id: "tz-msimbazi", hazard_type: "flood", title: "Msimbazi Flood Plain — Dar es Salaam", lat: -6.7924, lng: 39.2083, severity: "high", metric_summary: "Urban flood zone" },
      { id: "tz-usambara", hazard_type: "landslide", title: "Usambara Slope — Tanga", lat: -4.7500, lng: 38.3200, severity: "moderate", metric_summary: "Unstable slope" },
      { id: "tz-morogoro-road", hazard_type: "road_crash", title: "Dar es Salaam–Morogoro Road Black Spot", lat: -6.8500, lng: 39.3000, severity: "moderate", metric_summary: "Crash corridor" },
    ],
  },
  CD: {
    bounds: [[-5.50, 12.00], [5.50, 31.50]],
    points: [
      { id: "cd-beni-river", hazard_type: "flood", title: "Beni River Floodplain", lat: 0.4970, lng: 29.4620, severity: "high", metric_summary: "River flood zone" },
      { id: "cd-virunga", hazard_type: "landslide", title: "Virunga Slope — Goma", lat: -1.6580, lng: 29.2200, severity: "moderate", metric_summary: "Volcanic slope" },
      { id: "cd-beni-buta", hazard_type: "road_crash", title: "Beni–Buta Road Black Spot", lat: 1.0500, lng: 29.4500, severity: "low", metric_summary: "Crash corridor" },
    ],
  },
};

function inFocusBounds(lat, lng, cc) {
  const cfg = COUNTRY_POINTS[cc];
  const la = Number(lat), lo = Number(lng);
  if (!cfg || !Number.isFinite(la) || !Number.isFinite(lo)) return !cfg; // no bounds = accept
  return la >= cfg.bounds[0][0] && la <= cfg.bounds[1][0] && lo >= cfg.bounds[0][1] && lo <= cfg.bounds[1][1];
}

let mapUserLoc = null;
let mapLocRequested = false;
let mapPlotted = [];
let mapSelectedId = null;
let mapLastContainer = null;
let mapLastGrid = null;

function hazardLabel(type) {
  return type === "flood" ? "Flood-prone area" : type === "landslide" ? "Landslide-prone area" : "Road crash hotspot";
}
function hazardIcon(type) { return type === "flood" ? "flood" : type === "landslide" ? "landslide" : "crash"; }
function riskLabel(band) {
  const b = String(band || "").toLowerCase();
  if (/critical|\bhigh\b|\bred\b/.test(b)) return "High";
  if (/moderate|\bmedium\b|\borange\b|\bamber\b|\byellow\b|\bwatch\b/.test(b)) return "Moderate";
  return "Low";
}
function riskBandKey(band) {
  const b = String(band || "").toLowerCase();
  if (/critical|\bhigh\b|\bred\b/.test(b)) return "red";
  if (/moderate|\bmedium\b|\borange\b|\bamber\b|\byellow\b|\bwatch\b/.test(b)) return "amber";
  return "green";
}
function distKm(aLat, aLng, bLat, bLng) {
  const R = 6371, toRad = d => d * Math.PI / 180;
  const dLat = toRad(bLat - aLat), dLng = toRad(bLng - aLng);
  const s = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(aLat)) * Math.cos(toRad(bLat)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(s)));
}
function fmtDist(km) { return km < 1 ? `${Math.round(km * 1000)} m away` : `${km.toFixed(1)} km away`; }

function renderMapLocationList(gridId) {
  const g = document.getElementById(gridId);
  if (!g) return;
  const sel = mapPlotted.find(p => p.id === mapSelectedId);
  const cc = document.getElementById("country-select")?.value || "UG";
  const cName = (COUNTRY_FOCUS[cc] || COUNTRY_FOCUS.UG).name;
  const locNote = mapUserLoc
    ? `Your location: ${mapUserLoc.lat.toFixed(4)}°, ${mapUserLoc.lng.toFixed(4)}°`
    : `<button class="btn btn-sm" onclick="requestMapUserLocation()">Use my location</button> <span class="muted">to see distance from you</span>`;

  const detail = sel ? (() => {
    const risk = riskLabel(sel.b);
    const rk = riskBandKey(sel.b);
    const away = mapUserLoc ? fmtDist(distKm(mapUserLoc.lat, mapUserLoc.lng, sel.lat, sel.lng)) : "Allow location to see distance";
    return `<div class="map-detail sev-${rk}">
      <div class="map-detail-head">
        <div style="display:flex;align-items:center;gap:10px;">
          ${ico(hazardIcon(sel.type), 30)}
          <div>
            <strong style="font-size:14px;display:block;">${esc(sel.place)}</strong>
            <span class="muted" style="font-size:11px;">${esc(sel.exact)}</span>
          </div>
        </div>
        <button class="btn btn-sm" onclick="selectMapPoint(null)">Close</button>
      </div>
      <div class="map-detail-grid">
        <div class="map-detail-item"><span class="muted">Disaster</span><strong>${esc(hazardLabel(sel.type))}</strong></div>
        <div class="map-detail-item"><span class="muted">Risk level</span><span class="risk-pill risk-${rk}"><i></i>${risk}</span></div>
        <div class="map-detail-item"><span class="muted">From your location</span><strong>${esc(away)}</strong></div>
        <div class="map-detail-item"><span class="muted">Coordinates</span><strong>${Number(sel.lat).toFixed(4)}°, ${Number(sel.lng).toFixed(4)}°</strong></div>
        ${sel.metric_summary ? `<div class="map-detail-item"><span class="muted">Measurement</span><strong>${esc(sel.metric_summary)}</strong></div>` : ""}
      </div>
    </div>`;
  })() : `<div class="muted" style="padding:4px 2px;">Tap a location on the map or in the list to see its disaster and risk.</div>`;

  const list = mapPlotted.length ? mapPlotted.map(p => {
    const rk = riskBandKey(p.b);
    const active = p.id === mapSelectedId ? "active" : "";
    const away = mapUserLoc ? ` · ${fmtDist(distKm(mapUserLoc.lat, mapUserLoc.lng, p.lat, p.lng))}` : "";
    return `<div class="mini-card map-loc-item sev-${rk} ${active}" onclick="selectMapPoint('${esc(p.id)}')">
      <div class="mini-top"><strong>${esc(p.place)}</strong><span class="risk-pill risk-${rk}"><i></i>${riskLabel(p.b)}</span></div>
      <div class="muted" style="font-size:11px;">${esc(hazardLabel(p.type))}${esc(away)}</div>
    </div>`;
  }).join("") : `<div class="muted">No mapped locations for ${esc(cName)} with the current filter.</div>`;

  g.innerHTML = `
    <div class="map-detail-wrap">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <div class="muted" style="font-size:11.5px;">${locNote}</div>
        <div class="muted" style="font-size:11.5px;">Country: <strong style="color:var(--text);">${esc(cName)}</strong></div>
      </div>
      ${detail}
      <div class="sub-grid" style="margin-top:10px;">${list}</div>
    </div>`;
}

window.selectMapPoint = (id) => {
  mapSelectedId = id;
  const p = mapPlotted.find(x => x.id === id);
  if (p && activeMap) {
    activeMap.flyTo([p.lat, p.lng], Math.max(activeMap.getZoom(), 12), { duration: 0.6 });
    if (p._marker) p._marker.openPopup();
  }
  if (mapLastGrid) renderMapLocationList(mapLastGrid);
};

function showViewerMarker() {
  if (!mapUserLoc || !activeMap) return;
  L.circleMarker([mapUserLoc.lat, mapUserLoc.lng], { radius: 7, color: "#fff", weight: 2, fillColor: "#123B62", fillOpacity: 1 })
    .bindTooltip("You are here", { direction: "top", offset: [0, -6] }).addTo(activeMapGroup || activeMap);
}
function autoMapUserLocation() {
  if (mapLocRequested || mapUserLoc || !navigator.geolocation) return;
  mapLocRequested = true;
  navigator.geolocation.getCurrentPosition(
    pos => {
      mapUserLoc = { lat: pos.coords.latitude, lng: pos.coords.longitude };
      showViewerMarker();
      if (mapLastGrid) renderMapLocationList(mapLastGrid);
    },
    () => { /* silent: the list still offers a manual "Use my location" button */ },
    { enableHighAccuracy: false, timeout: 5000, maximumAge: 300000 },
  );
}
window.requestMapUserLocation = () => {
  if (!navigator.geolocation) { alert("Location is not available on this device."); return; }
  navigator.geolocation.getCurrentPosition((pos) => {
    mapUserLoc = { lat: pos.coords.latitude, lng: pos.coords.longitude };
    mapLocRequested = true;
    showViewerMarker();
    if (mapLastGrid) renderMapLocationList(mapLastGrid);
  }, () => alert("Could not get your location. Please allow location access."), { enableHighAccuracy: true, timeout: 8000 });
};

async function mountMap(containerId, showLocationGridId = null, onData = null) {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (activeMapResizeObs) { try { activeMapResizeObs.disconnect(); } catch {} activeMapResizeObs = null; }
  if (activeMap) { try { activeMap.remove(); } catch {} activeMap = null; }
  const cc = document.getElementById("country-select")?.value || "UG";
  const focus = COUNTRY_FOCUS[cc] || COUNTRY_FOCUS.UG;
  activeMap = L.map(containerId, { zoomControl: true, scrollWheelZoom: true, touchZoom: true, dragging: true }).setView(focus.center, focus.zoom);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap" }).addTo(activeMap);
  activeMapGroup = L.layerGroup().addTo(activeMap);
  mapLastContainer = containerId;
  mapLastGrid = showLocationGridId;
  // Keep Leaflet sized correctly (mobile layout/resize can otherwise make tiles "shrink"/gap).
  const invalidate = () => { try { activeMap && activeMap.invalidateSize(); } catch {} };
  if (window.ResizeObserver) {
    activeMapResizeObs = new ResizeObserver(() => invalidate());
    activeMapResizeObs.observe(el);
  }
  setTimeout(invalidate, 60);
  setTimeout(invalidate, 260);
  autoMapUserLocation();

  const req = Array.from(mapFilters).join(",") || "floods,landslides,crashes";
  try {
    const data = await api(`/hazards/map?layers=${req}&country_code=${encodeURIComponent(cc)}`);
    const Lyr = data.layers || {};
    const bounds = [];
    const plotted = [];
    const seen = [];
    const seenKeys = new Set();
    const shortPlace = s => String(s || "Location").replace(/\s*\(.*?\)\s*/g, "").split("—")[0].split("&")[0].trim().slice(0, 20);

    const addDot = (it, type, radM) => {
      const la = Number(it.lat), lo = Number(it.lng);
      if (!inFocusBounds(la, lo, cc)) return;
      const place = it.title || it.name || "Location";
      const dedupeKey = `${type}-${place.toLowerCase().replace(/[^a-z0-9]/g, "")}-${la.toFixed(2)}-${lo.toFixed(2)}`;
      if (seenKeys.has(dedupeKey)) return;
      seenKeys.add(dedupeKey);

      const b = it.color_band === "red" ? "red" : (it.color_band === "green" ? "green" : "orange");
      const col = b === "red" ? "#D94D4D" : (b === "green" ? "#269B70" : "#F5C518");
      const exact = it.exact_location || `${place} · ${la.toFixed(4)}°, ${lo.toFixed(4)}°`;
      const pre = type === "flood" ? "FLOOD" : (type === "landslide" ? "SLOPE" : "CRASH");
      const risk = riskLabel(it.disaster_tag || b);
      const pop = `<strong>${esc(place)}</strong><br/><span style="font-size:11px;">${esc(hazardLabel(type))}</span><br/>Risk: <strong>${esc(risk)}</strong><br/>${it.metric_summary ? `<span style="font-size:11px;">${esc(it.metric_summary)}</span><br/>` : ""}<span style="font-size:11px;color:#5C6F84;">${esc(exact)}</span><br/><button class="btn btn-sm btn-teal" style="margin-top:6px;" onclick="selectMapPoint('${esc(String(type+'-'+(it.id||place)+'-'+la+'-'+lo))}')">View details</button>`;
      L.circle([la, lo], { radius: radM, color: col, fillColor: col, fillOpacity: 0.18, weight: 2 }).addTo(activeMapGroup);
      const tooClose = seen.some(p => Math.abs(p[0] - la) < 0.13 && Math.abs(p[1] - lo) < 0.16);
      if (!tooClose) seen.push([la, lo]);
      const mk = L.circleMarker([la, lo], { radius: 9, color: "#fff", weight: 2.5, fillColor: col, fillOpacity: 1 }).bindPopup(pop).addTo(activeMapGroup);
      mk.bindTooltip(`${pre} · ${shortPlace(place)}`, { permanent: !tooClose, direction: "top", offset: [0, -8], className: `map-tag map-tag-${b}` });
      const id = `${type}-${it.id || place}-${la}-${lo}`;
      const point = { id, type, b: it.disaster_tag || b, place, exact, lat: la, lng: lo, metric_summary: it.metric_summary, _marker: mk };
      mk.on("click", () => { mapSelectedId = id; if (mapLastGrid) renderMapLocationList(mapLastGrid); });
      bounds.push([la, lo]);
      plotted.push(point);
    };

    if (mapFilters.has("floods")) (Lyr.floods || []).forEach(z => addDot(z, "flood", Math.max(1100, (z.radius_km || 2) * 1000)));
    if (mapFilters.has("landslides")) (Lyr.landslides || []).forEach(z => addDot(z, "landslide", Math.max(1100, (z.radius_km || 2) * 1000)));
    if (mapFilters.has("crashes")) (Lyr.crashes || []).forEach(c => addDot(c, "crash", c.color_band === "red" ? 1050 : 650));

    // Reference points make the selected country useful even before live sensors are deployed there.
    (COUNTRY_POINTS[cc]?.points || []).forEach(p => {
      const type = p.hazard_type === "road_crash" ? "crash" : p.hazard_type;
      const layer = type === "crash" ? "crashes" : `${type}s`;
      if (!mapFilters.has(layer)) return;
      const band = p.severity === "high" ? "red" : (p.severity === "moderate" ? "orange" : "green");
      const radius = band === "red" ? 3.8 : (band === "orange" ? 2.4 : 1.3);
      addDot({
        id: p.id,
        title: p.title,
        exact_location: `${p.title} · ${Number(p.lat).toFixed(4)}°, ${Number(p.lng).toFixed(4)}°`,
        lat: p.lat,
        lng: p.lng,
        color_band: band,
        disaster_tag: `${hazardLabel(type).toUpperCase()} · ${riskLabel(band).toUpperCase()}`,
        radius_km: radius,
        metric_summary: p.metric_summary,
      }, type, type === "crash" ? (band === "red" ? 1050 : 650) : Math.max(1100, radius * 1000));
    });

    mapPlotted = plotted;
    if (typeof onData === "function") onData(data);
    if (plotted.length) {
      activeMap.fitBounds(L.latLngBounds(bounds), { padding: [36, 36], maxZoom: 11 });
    } else {
      activeMap.setView(focus.center, focus.zoom);
    }
    showViewerMarker();
    setTimeout(() => { try { activeMap && activeMap.invalidateSize(); } catch {} }, 180);

    if (showLocationGridId) renderMapLocationList(showLocationGridId);
  } catch {
    if (showLocationGridId) {
      const g = document.getElementById(showLocationGridId);
      if (g) g.innerHTML = `<div class="muted">Map data could not be loaded for ${esc(focus.name)}. Check connection and try again.</div>`;
    }
  }
}

window.toggleMapFilter = (layer) => {
  if (mapFilters.has(layer)) mapFilters.delete(layer); else mapFilters.add(layer);
  renderActivePage();
};

function mapControlsHtml() {
  const btn = (id, lbl) => `<button class="btn btn-sm ${mapFilters.has(id) ? "btn-teal" : ""}" onclick="toggleMapFilter('${id}')">${lbl}</button>`;
  const cc = document.getElementById("country-select")?.value || "UG";
  const cName = (COUNTRY_FOCUS[cc] || COUNTRY_FOCUS.UG).name;
  return `<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
    <span class="country-chip">${esc(cName)}</span>
    ${btn("floods", "Floods")}${btn("landslides", "Landslides")}${btn("crashes", "Road Crashes")}
  </div>`;
}
function mapLegendHtml() {
  return `<div class="map-legend">
    <span><span class="dot" style="background:#269B70;"></span> Low</span>
    <span><span class="dot" style="background:#F5C518;"></span> Moderate</span>
    <span><span class="dot" style="background:#D94D4D;"></span> High</span>
    <span class="muted">· Floods, landslides &amp; road crashes</span>
  </div>`;
}

function riderRoadRows(data) {
  const candidates = [
    ...(data?.layers?.black_spots || []),
    ...(data?.layers?.crashes || []),
  ];
  const seen = new Map();
  candidates.forEach(row => {
    if (!row || row.road_status == null || row.road_status === "") return;
    const key = String(row.id || row.name || row.title || `${row.lat}-${row.lng}`);
    if (!seen.has(key)) seen.set(key, row);
  });
  return Array.from(seen.values()).slice(0, 4);
}

function renderRiderRoadStatus(data) {
  const rows = riderRoadRows(data);
  const summary = document.getElementById("rider-road-summary");
  const grid = document.getElementById("rider-road-status");
  const rank = { red: 4, amber: 3, green: 2, slate: 1 };
  const metas = rows.map(r => roadStatusMeta(r.road_status));
  const worst = metas.reduce((best, m) => (rank[m.key] > rank[best.key] ? m : best), RISK_UI.slate);

  if (summary) {
    summary.innerHTML = rows.length
      ? RiskCard({
          title: "Road Status Now",
          value: worst.label,
          statusLabel: worst.label,
          level: worst.key,
          icon: "crash",
          sub: `${rows.length} road corridor${rows.length === 1 ? "" : "s"} reported in the current map feed`,
          meta: "Road status from existing map data · colour paired with label",
          action: `<div class="ui-risk-actions">${StatusPill(worst.label, { tone: worst.key, label: worst.label })}<span class="muted">${esc(rows[0].is_simulated ? "Simulated road data" : "Road data not marked simulated")}</span></div>`,
        })
      : RiskCard({
          title: "Road Status Now",
          value: "Not provided",
          statusLabel: "Not provided",
          level: "unknown",
          icon: "crash",
          sub: "No road status field in the current map feed",
          meta: "Awaiting road status from the existing map call",
          action: `<div class="ui-risk-placeholder muted">Road status placeholder — no value provided</div>`,
        });
  }

  if (grid) {
    grid.innerHTML = rows.length
      ? rows.map((r, i) => {
          const m = metas[i];
          const factors = Array.isArray(r.hazard_factors)
            ? r.hazard_factors.join(", ")
            : fmtMaybe(r.hazard_factors, "Hazard factors not provided");
          return RiskCard({
            title: fmtMaybe(r.name || r.title, "Road corridor"),
            value: m.label,
            statusLabel: m.label,
            level: m.key,
            icon: "crash",
            sub: `${fmtMaybe(r.corridor, "Corridor not provided")} · ${factors}`,
            meta: `Recent incidents: ${fmtMaybe(r.recent_incidents_count, "Not provided")}${r.is_simulated ? " · Simulated" : ""}`,
            action: `<div class="ui-risk-actions">${StatusPill(m.label, { tone: m.key, label: m.label })}<span class="muted">Colour paired with label</span></div>`,
          });
        }).join("")
      : `<div class="ui-risk-placeholder muted">Road status not provided by the current API call.</div>`;
  }
}

// =========================================================================
// MAIN PAGE RENDERER — 7 CLEAN MASTER-PROMPT WORKSPACES
// =========================================================================
async function renderActivePage() {
  if (!token || !currentUser) return;
  const ws = document.getElementById("workspace");
  const lang = document.getElementById("lang-select")?.value || "en";
  ws.innerHTML = `<div class="panel"><div class="muted">Loading workspace…</div></div>`;

  try {
    // 1. ADMINISTRATOR HOME (Section 3A)
    if (activePage === "admin_home") {
      const [sum, incs, alerts, health, audits] = await Promise.all([
        api("/ops/role-summary"), api("/ops/incidents"), api(`/alerts?lang=${lang}`),
        api("/admin/health"), api("/admin/audit-logs?limit=8"),
      ]);
      const activeAlerts = alerts || [];
      const critA = activeAlerts.filter(a => a.risk_level === "critical").length;
      const highA = activeAlerts.filter(a => a.risk_level === "high").length;
      const modA = activeAlerts.filter(a => a.risk_level === "moderate").length;
      const healthy = health.status === "healthy";
      const healthLevel = healthy ? "green" : (health.status ? "amber" : "slate");
      const healthLabel = healthy ? "Operational" : labelize(fmtMaybe(health.status, "Unknown"), "Unknown");
      const healthDetail = healthy
        ? "API, database and sensor network responding"
        : "Some services need attention";
      ws.innerHTML = `
        <div class="section-label">Command Status</div>
        <div class="grid-3">
          ${StatusTile({
            label: "Critical Alerts",
            value: critA,
            detail: "Immediate attention required",
            level: "red",
            statusLabel: "Critical",
            icon: "siren",
            note: "From active alert feed",
          })}
          ${StatusTile({
            label: "High / Moderate Alerts",
            value: highA + modA,
            detail: "Elevated warning levels",
            level: "amber",
            statusLabel: "Moderate",
            icon: "siren",
            note: "High and moderate combined",
          })}
          ${StatusTile({
            label: "System Health",
            value: healthLabel,
            detail: healthDetail,
            level: healthLevel,
            statusLabel: healthLabel,
            icon: "sensor",
            note: `${fmtMaybe(health.database_dialect, "Database not provided")} · ${fmtMaybe(health.metrics?.sensor_stations, "—")} stations`,
          })}
        </div>

        <div class="section-label" style="margin-top:12px;">Role KPIs</div>
        ${renderKpiStrip(sum.kpis)}

        <div class="grid-12" style="margin-top:12px;">
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("map")} Live Emergency Map</h2>${mapControlsHtml()}</div>
            ${mapLegendHtml()}
            <div id="embed-map" class="map-box"></div>
          </div>
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("sensor")} System Health Detail</h2><button class="btn btn-sm" onclick="navigate('sensors')">Sensors</button></div>
            <div class="list-stack">
              ${listRow("admin", "API & Database", fmtMaybe(health.database_dialect, "Not provided"), "", sevPill(healthy ? "operational" : "degraded"))}
              ${listRow("sensor", "Sensor Stations", `${fmtMaybe(health.metrics?.sensor_stations, "—")} registered`, "navigate('sensors')")}
              ${listRow("profile", "Accounts", `${fmtMaybe(health.metrics?.users, "—")} users`, "navigate('users_roles')")}
              ${listRow("map", "Huawei Cloud", "Standby adapters", "", sevPill("standby"))}
            </div>
          </div>
        </div>
        <div class="grid-12">
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("siren")} Active Incidents</h2><button class="btn btn-sm btn-teal" onclick="navigate('incidents')">All Incidents</button></div>
            ${renderIncidentsTable(incs, 6)}
          </div>
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("police")} System Activity</h2><button class="btn btn-sm" onclick="navigate('audit')">Audit Trail</button></div>
            ${audits.map(a => `<div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border);font-size:12px;">
              <span><code>${esc(a.action)}</code> · <span class="muted">${esc(a.actor_role)}</span></span>
              <span class="muted">${new Date(a.created_at).toLocaleTimeString()}</span>
            </div>`).join("") || "<div class='muted'>No activity yet.</div>"}
          </div>
        </div>`;
      setTimeout(() => mountMap("embed-map"), 40);
      return;
    }

    // 2. COMMUNITY HOME (Section 4A — Mobile-First)
    if (activePage === "comm_home") {
      const [sum, alerts] = await Promise.all([
        api("/ops/role-summary"), api(`/alerts?lang=${lang}`),
      ]);
      const activeAlerts = (alerts || []).filter(a => {
        const st = String(a.status || "active").toLowerCase();
        return !a.acknowledged && !["expired", "resolved", "cancelled", "inactive", "draft"].includes(st);
      });
      const topRisk = highestRiskLevel(activeAlerts);
      const riskValue = activeAlerts.length ? labelize(topRisk, "Unknown") : "No active alerts";
      const updated = sum?.generated_at
        ? `Updated ${esc(new Date(sum.generated_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }))}`
        : "Update time unavailable";
      ws.innerHTML = `
        ${RiskCard({
          title: "Local Risk Now",
          value: riskValue,
          level: topRisk,
          icon: "siren",
          sub: `${activeAlerts.length} active local alert${activeAlerts.length === 1 ? "" : "s"} · ${activeAlerts.length ? "Follow official guidance" : "Stay prepared"}`,
          meta: updated,
          action: `<div class="comm-action">Move to a safe place, follow official guidance and report hazards. Use SOS only for immediate danger.</div>
            <div class="ui-risk-actions">
              <button class="btn btn-lg comm-sos" onclick="openSosModal()">${ico("sos", 20)} ACTIVATE SOS</button>
              <button class="btn btn-sm" onclick="navigate('alerts')">View Alerts</button>
            </div>`
        })}
        ${SixHourStrip([], { title: "Next 6 Hours", note: "Forecast data not provided — awaiting feed" })}
        <div class="section-label">Quick Actions</div>
        <div class="quick-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));">
          <button class="quick-btn" onclick="navigate('report_hazard')">${ico("sensor", 28)}<span>Report Hazard</span></button>
          <button class="quick-btn" onclick="navigate('safe_locations')">${ico("shelter", 28)}<span>Safe Places</span></button>
          <button class="quick-btn" onclick="navigate('map')">${ico("map", 28)}<span>Risk Map</span></button>
        </div>`;
      return;
    }

    // 3. POLICE OVERVIEW (Section 5A — map first, with incident pattern)
    if (activePage === "police_home") {
      const [sum, incs, units] = await Promise.all([api("/ops/role-summary"), api("/ops/incidents"), api("/ops/police/units")]);
      const incList = Array.isArray(incs) ? incs : [];
      const unitList = Array.isArray(units) ? units : [];
      const critical = incList.filter(i => String(i.severity || "").toLowerCase() === "critical").length;
      const roadIncidents = incList.filter(i => i.hazard === "road_crash");
      const roadCritical = roadIncidents.filter(i => String(i.severity || "").toLowerCase() === "critical").length;
      const pending = incList.filter(i => ["awaiting_review", "pending"].includes(String(i.verification_status || i.response_status || "").toLowerCase())).length;
      const availableUnits = unitList.filter(u => ["available", "standby"].includes(String(u.availability_status || "").toLowerCase())).length;
      const deployedUnits = unitList.filter(u => String(u.availability_status || "").toLowerCase() === "deployed").length;
      const topIncident = highestRiskLevel(incList);
      const incidentLabel = incList.length ? labelize(topIncident, "Unknown") : "No live incidents";
      const readinessLevel = unitList.length ? (availableUnits ? "green" : (deployedUnits ? "amber" : "slate")) : "slate";
      const readinessLabel = unitList.length
        ? (availableUnits ? "Ready" : (deployedUnits ? "Deployed" : "Unavailable"))
        : "Not provided";
      const roadLevel = roadCritical ? "red" : (roadIncidents.length ? "amber" : "green");
      const roadLabel = riskMeta(roadLevel).label;
      const hourly = incidentHourBuckets(incList, 8);
      const hourNote = hourly.withTimestamp
        ? `${hourly.withTimestamp} timed${hourly.withoutTimestamp ? ` · ${hourly.withoutTimestamp} no timestamp` : ""}${hourly.outsideWindow ? ` · ${hourly.outsideWindow} outside window` : ""}`
        : "No timestamps provided — placeholders shown";
      ws.innerHTML = `
        <div class="section-label">Police Command Snapshot</div>
        <div class="grid-3">
          ${RiskCard({
            title: "Police Risk Now",
            value: incidentLabel,
            statusLabel: incList.length ? labelize(topIncident, "Unknown") : "Unknown",
            level: topIncident,
            icon: "siren",
            sub: `${incList.length} live incident${incList.length === 1 ? "" : "s"} · ${critical} critical`,
            meta: `Updated ${esc(fmtMaybe(sum?.generated_at, "Update time not provided"))}`,
            action: `<div class="ui-risk-actions">${StatusPill(incList.length ? labelize(topIncident, "Unknown") : "Unknown", { tone: riskMeta(topIncident).key, label: incList.length ? labelize(topIncident, "Unknown") : "Unknown" })}<span class="muted">Colour paired with label</span></div>`,
          })}
          ${RiskCard({
            title: "Unit Readiness",
            value: unitList.length ? `${availableUnits}/${unitList.length}` : "Not provided",
            statusLabel: readinessLabel,
            level: readinessLevel,
            icon: "police",
            sub: `${deployedUnits} deployed · ${fmtMaybe(unitList.length, "Not provided")} units in feed`,
            meta: "From /ops/police/units — field details unchanged",
            action: `<div class="ui-risk-actions"><button class="btn btn-sm" onclick="navigate('police_units')">Manage Units</button></div>`,
          })}
          ${RiskCard({
            title: "Road Emergencies",
            value: roadIncidents.length,
            statusLabel: roadLabel,
            level: roadLevel,
            icon: "crash",
            sub: `${pending} report${pending === 1 ? "" : "s"} awaiting review`,
            meta: `${fmtMaybe(roadCritical, "—")} critical road case(s) in current feed`,
            action: `<div class="ui-risk-actions">${StatusPill(roadLabel, { tone: roadLevel, label: roadLabel })}<span class="muted">Colour paired with label</span></div>`,
          })}
        </div>

        <div class="section-label" style="margin-top:12px;">Live Police &amp; Accident Map</div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("map")} Incident Map</h2>${mapControlsHtml()}</div>
          ${mapLegendHtml()}
          <div id="embed-map" class="map-box"></div>
        </div>

        <div class="section-label" style="margin-top:12px;">Pattern &amp; Deployment</div>
        <div class="grid-2">
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("siren")} Incidents by Hour</h2><span class="muted">Last 8 hours</span></div>
            ${HourlyBars({ buckets: hourly.buckets, title: "Incident Count by Hour", note: hourNote })}
          </div>
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("police")} Police Units</h2><button class="btn btn-sm" onclick="navigate('police_units')">Manage Units</button></div>
            <div class="sub-grid" style="grid-template-columns:1fr;">
              ${unitList.map(u => {
                const m = statusMeta(u.availability_status);
                const stLabel = labelize(u.availability_status, "Unknown");
                return `<div class="mini-card sev-${m.key}">
                  <div class="mini-top"><strong>${esc(fmtMaybe(u.unit_code, "Police unit"))}</strong>${StatusPill(stLabel, { tone: m.key, label: stLabel })}</div>
                  <div class="muted">${esc(fmtMaybe(u.officers_count, "—"))} officers · ${esc(fmtMaybe(u.shift_notes || u.unit_type, "Details not provided"))}</div>
                </div>`;
              }).join("") || `<div class="muted">No police unit data provided.</div>`}
            </div>
          </div>
        </div>

        <div class="section-label" style="margin-top:12px;">Role KPIs</div>
        ${renderKpiStrip(sum.kpis)}
        <div class="panel" style="margin-top:12px;">
          <div class="panel-head"><h2 class="panel-title">${ico("siren")} Police Incident Queue</h2><button class="btn btn-sm btn-teal" onclick="navigate('incidents')">Full Table</button></div>
          ${renderIncidentsTable(incs, 8)}
        </div>`;
      setTimeout(() => mountMap("embed-map"), 40);
      return;
    }

    // 4. DISTRICT OVERVIEW (Section 6A)
    if (activePage === "district_home") {
      const [sumRes, incsRes, distRes] = await Promise.allSettled([
        api("/ops/role-summary"), api("/ops/incidents"), api("/ops/district/overview")
      ]);
      const sum = sumRes.status === "fulfilled" ? sumRes.value : { kpis: [] };
      const incs = incsRes.status === "fulfilled" ? incsRes.value : [];
      const dist = distRes.status === "fulfilled" ? distRes.value : {};
      const distNote = distRes.status === "fulfilled"
        ? ""
        : "District overview data not provided by the API — showing labelled placeholders.";
      const refPoints = COUNTRY_POINTS.UG?.points || [];
      const apiCommunities = dist.communities || [];
      const communities = apiCommunities.length ? apiCommunities : refPoints.map(p => ({
        name: p.title, lat: p.lat, lng: p.lng,
        hazard_profile: hazardLabel(p.hazard_type),
        population_estimate: null, preferred_language: null, placeholder: true,
      }));
      const communitySource = apiCommunities.length
        ? "Reference map points · Uganda"
        : "Reference locations · community API data unavailable";
      const riskRank = { red: 3, amber: 2, green: 1, slate: 0 };
      const communityRisk = communities.map(c => {
        const lat = Number(c.lat), lng = Number(c.lng);
        const nearest = refPoints
          .map(p => ({ ...p, km: Number.isFinite(lat) && Number.isFinite(lng) ? distKm(lat, lng, Number(p.lat), Number(p.lng)) : Infinity }))
          .sort((a, b) => a.km - b.km)[0] || null;
        const hasRef = !!nearest && Number.isFinite(nearest.km) && nearest.km <= 50;
        const rk = hasRef ? riskBandKey(nearest.severity || nearest.b) : "slate";
        return { ...c, rk, m: riskMeta(rk), nearest, hasRef };
      }).sort((a, b) => (riskRank[b.rk] || 0) - (riskRank[a.rk] || 0) || ((a.nearest?.km ?? Infinity) - (b.nearest?.km ?? Infinity)));

      const pending = incs.filter(i => {
        const v = String(i.verification_status || "").toLowerCase();
        const r = String(i.response_status || "").toLowerCase();
        return v === "pending" || r === "awaiting_review";
      });
      const warningKpi = (sum.kpis || []).find(k => k.id === "dist_warn");
      const activeWarnings = fmtMaybe(warningKpi?.value, "Not provided");
      const warningSub = fmtMaybe(warningKpi?.sub, "Active warning count not provided by the API");
      const sensorFaults = incs.filter(i => i.hazard === "sensor_fault").slice(0, 8).map(i => {
        const verified = String(i.verification_status || "").toLowerCase() === "verified";
        return {
          label: fmtMaybe(i.location || i.code, "Sensor report"),
          level: verified ? "amber" : "slate",
          statusLabel: verified ? "Fault confirmed · maintenance" : "Awaiting review",
        };
      });

      ws.innerHTML = `
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("sensor")} District Forecast Overview</h2><span class="pill pill-slate">PLACEHOLDER SERIES</span></div>
          ${ForecastChart({
            title: "Risk forecast — next 6 hours",
            points: [],
            range: [],
            labels: ["+1h", "+2h", "+3h", "+4h", "+5h", "+6h"],
            yLabel: "No forecast values, range or threshold in current API calls"
          })}
          <div class="muted" style="font-size:11px;margin-top:8px;">Forecast fields are not provided by the district API calls. Showing a labelled placeholder until a feed is available.</div>
          ${distNote ? `<div class="muted" style="font-size:11px;margin-top:4px;">${esc(distNote)}</div>` : ""}
        </div>

        <div class="section-label" style="margin-top:12px;">Community &amp; Approval Focus</div>
        <div class="grid-2">
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("shelter")} Risk by Community</h2><span class="muted">${esc(communitySource)}</span></div>
            <div class="sub-grid" style="grid-template-columns:1fr;">
              ${communityRisk.map((c, i) => `<div class="mini-card sev-${c.rk}">
                <div class="mini-top"><strong>${i + 1}. ${esc(fmtMaybe(c.name, "Community"))}</strong>${StatusPill(c.m.label, { tone: c.rk, label: c.m.label })}</div>
                <div class="muted">${esc(fmtMaybe(c.hazard_profile, "Hazard profile not provided"))} · Pop ${esc(fmtMaybe(c.population_estimate, "not provided"))} · ${esc(fmtMaybe(c.preferred_language, "Language not provided"))}</div>
                <div class="muted" style="font-size:11px;">${c.placeholder
                  ? "Reference location placeholder · population &amp; language not provided"
                  : (c.hasRef
                    ? `Reference point: ${esc(fmtMaybe(c.nearest.title, "Location"))} · ${esc(fmtDist(c.nearest.km))}`
                    : "Risk level not provided by the API")}</div>
              </div>`).join("") || `<div class="muted">No community data provided.</div>`}
            </div>
          </div>
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("siren")} Approval Queue</h2><button class="btn btn-sm" onclick="navigate('alerts')">Warning Desk</button></div>
            ${RiskCard({
              title: "Alert / Report Approval",
              value: `${pending.length} pending`,
              level: pending.length ? "amber" : "green",
              icon: "siren",
              sub: pending.length
                ? `${fmtMaybe(pending[0].code, "Case")} · ${labelize(pending[0].hazard, "Hazard")} · ${fmtMaybe(pending[0].location, "Location not provided")}`
                : "No pending approvals in the current incident feed.",
              meta: `Active warnings: ${activeWarnings} · ${warningSub}`,
              action: `<div class="ui-risk-actions">
                <button class="btn btn-sm btn-teal" onclick="navigate('incidents')">Review Queue</button>
                <button class="btn btn-sm" onclick="navigate('alerts')">Open Alerts</button>
              </div>`
            })}
          </div>
        </div>

        <div class="section-label" style="margin-top:12px;">Sensor Health</div>
        ${SensorDots(sensorFaults, {
          title: "Sensor Health Reports",
          note: sensorFaults.length
            ? `${sensorFaults.length} sensor-fault report(s) · maintenance signal, not emergency severity`
            : "No sensor-health field in current API calls"
        })}

        <div class="section-label" style="margin-top:12px;">Operational Snapshot</div>
        ${renderKpiStrip(sum.kpis)}

        <div class="section-label" style="margin-top:12px;">District Operations</div>
        <div class="grid-12">
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("map")} District Risk Map</h2>${mapControlsHtml()}</div>
            ${mapLegendHtml()}
            <div id="embed-map" class="map-box"></div>
          </div>
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("shelter")} Resource Readiness</h2><button class="btn btn-sm" onclick="navigate('resources')">Allocate</button></div>
            <div class="sub-grid" style="grid-template-columns:1fr;">
              ${(dist.resources || []).slice(0, 4).map(r => `<div class="mini-card sev-${r.available_qty > 5 ? "green" : "amber"}">
                <div class="mini-top"><strong>${esc(fmtMaybe(r.name, "Resource"))}</strong>${sevPill(`${fmtMaybe(r.available_qty, "—")} ${fmtMaybe(r.unit, "")}`.trim())}</div>
                <div class="muted">${esc(fmtMaybe(r.location, "Location not provided"))} · Allocated: ${esc(fmtMaybe(r.allocated_qty, "Not provided"))}</div>
              </div>`).join("") || `<div class="muted">No resource data provided.</div>`}
            </div>
          </div>
        </div>
        <div class="panel" style="margin-top:12px;">
          <div class="panel-head"><h2 class="panel-title">${ico("siren")} Active District Incidents</h2><button class="btn btn-sm btn-teal" onclick="navigate('incidents')">View All</button></div>
          ${renderIncidentsTable(incs, 8)}
        </div>`;
      setTimeout(() => mountMap("embed-map"), 40);
      return;
    }

    // 5. RESPONDER HOME (Section 7A — Mobile-First)
    if (activePage === "resp_home") {
      const [sum, assigns] = await Promise.all([api("/ops/role-summary"), api("/responders/assignments")]);
      const cur = assigns.find(a => !["resolved", "rejected"].includes(a.status));
      const cc = document.getElementById("country-select")?.value || "UG";
      const riskRank = { red: 3, amber: 2, green: 1, slate: 0 };
      const countryPts = (COUNTRY_POINTS[cc]?.points || COUNTRY_POINTS.UG?.points || []);
      const villages = countryPts
        .map(p => ({ ...p, rk: riskBandKey(p.severity || p.b) }))
        .sort((a, b) => (riskRank[b.rk] || 0) - (riskRank[a.rk] || 0));
      const topRisk = villages[0]?.rk || "unknown";
      const topRiskLabel = labelize(topRisk === "unknown" ? "unknown" : topRisk, "Unknown");
      const etaMin = cur?.eta_minutes ?? null;
      const countdownValue = etaMin != null ? `${etaMin} min` : "—";
      const countdownLabel = etaMin != null
        ? `ETA to current assignment (${fmtMaybe(cur?.incident?.incident_code, "assignment")})`
        : `No ETA available — highest local risk: ${topRiskLabel}`;
      const countdownLevel = cur?.incident?.severity || topRisk;
      const steps = [
        { key: "assigned", label: "Assigned" },
        { key: "acknowledged", label: "Accepted" },
        { key: "en_route", label: "En Route" },
        { key: "on_scene", label: "On Scene" },
        { key: "resolved", label: "Resolved" },
      ];

      ws.innerHTML = `
        <div class="status-strip">
          <div style="display:flex;align-items:center;gap:10px;">${ico("responder", 28)}<strong>Field Duty Status</strong></div>
          <div class="toggle-group">
            ${["available", "on_assignment", "en_route", "on_scene", "unavailable"].map(s => `<button class="toggle-pill" onclick="setResponderDuty('${s}')">${s.replace(/_/g, " ").toUpperCase()}</button>`).join("")}
          </div>
        </div>

        <div class="grid-2">
          ${CountdownCard({
            title: "Countdown to High Level / ETA",
            value: countdownValue,
            label: countdownLabel,
            level: countdownLevel,
            note: etaMin != null ? "ETA from current assignment." : "Forecast countdown not provided by the API. Showing risk-level placeholder."
          })}
          ${SixHourStrip([], { title: "Next 6 Hours", note: "Forecast data not provided — awaiting feed" })}
        </div>

        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("map")} Villages at Risk (in order)</h2><span class="muted">Reference locations · ${esc((COUNTRY_FOCUS[cc] || COUNTRY_FOCUS.UG).name)}</span></div>
          <div class="sub-grid">${villages.map((v, i) => {
            const m = riskMeta(v.rk);
            const name = v.title || v.name || "Location";
            const detail = v.metric_summary || v.detail || "Details not provided";
            return `<div class="mini-card sev-${v.rk}">
              <div class="mini-top">
                <strong>${i + 1}. ${esc(name)}</strong>
                ${StatusPill(m.label, { tone: m.key, label: m.label })}
              </div>
              <div class="muted">${esc(hazardLabel(v.hazard_type || v.type))} · ${esc(fmtMaybe(detail, "Details not provided"))}</div>
            </div>`;
          }).join("") || `<div class="muted">No village risk data available.</div>`}</div>
        </div>

        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("responder")} Current Assignment</h2>${cur ? sevPill(cur.status) : sevPill("available")}</div>
          ${cur ? `
            ${StatusStepper({ title: "Assignment Progress", current: cur.status, steps })}
            <div class="ui-risk-card ui-tone-${riskBandKey(cur.incident?.severity || "amber")}" style="margin-top:10px;">
              <div class="ui-risk-top">
                <div class="ui-risk-icon">${ico("sos", 30)}</div>
                <div class="ui-risk-head">
                  <div class="ui-risk-title muted">${esc(fmtMaybe(cur.incident?.incident_code, "Incident"))}</div>
                  <div class="ui-risk-value" style="font-size:16px;">${esc(String(cur.incident?.incident_type || "Assignment").replace(/_/g, " ").toUpperCase())}</div>
                  <div class="ui-risk-sub">${esc(fmtMaybe(cur.incident?.location_label, "Location not provided"))} · ETA ${esc(fmtMaybe(cur.eta_minutes, "—"))} min</div>
                </div>
                ${StatusPill(cur.incident?.severity || "unknown", { tone: riskBandKey(cur.incident?.severity || "unknown"), label: labelize(cur.incident?.severity, "Unknown") })}
              </div>
              <div class="ui-risk-meta muted">Victim: ${esc(fmtMaybe(cur.incident?.victim_name, "Unknown"))} (${esc(fmtMaybe(cur.incident?.victim_phone, "Not provided"))})</div>
              <div class="ui-risk-sub">${esc(fmtMaybe(cur.incident?.description, "No description provided."))}</div>
              <div class="ui-risk-actions" style="margin-top:8px;">
                <button class="btn btn-sm btn-teal" onclick="setAssignStatus('${cur.id}','acknowledged')">Accept</button>
                <button class="btn btn-sm btn-navy" onclick="setAssignStatus('${cur.id}','en_route')">En Route</button>
                <button class="btn btn-sm btn-blue" onclick="setAssignStatus('${cur.id}','on_scene')">Arrived On Scene</button>
                <button class="btn btn-sm btn-teal" onclick="setAssignStatus('${cur.id}','resolved')">Complete Mission</button>
                <button class="btn btn-sm btn-red" onclick="setAssignStatus('${cur.id}','rejected')">Reject</button>
                <a class="btn btn-sm" target="_blank" href="https://www.openstreetmap.org/?mlat=${cur.incident?.lat}&mlon=${cur.incident?.lng}#map=15/${cur.incident?.lat}/${cur.incident?.lng}" style="text-decoration:none;">Navigate</a>
              </div>
            </div>
          ` : `
            ${StatusStepper({ title: "Assignment Progress", current: "", steps })}
            <div class="muted" style="margin-top:10px;">No active mission assigned. Unit ready for automatic dispatch.</div>
          `}
        </div>`;
      return;
    }

    // 6. HEALTH OVERVIEW (Section 8A — STRICTLY FLOOD, LANDSLIDE & MOTORCYCLE CRASH ONLY!)
    if (activePage === "health_home" || activePage.startsWith("health_")) {
      const [sum, h] = await Promise.all([api("/ops/role-summary"), api("/ops/health/workspace")]);
      const scopeStrip = `<div class="status-strip">
        <div style="display:flex;align-items:center;gap:10px;">${ico("hospital", 28)}<div><strong>3-Hazard Emergency Health Scope</strong><div class="muted">Responsible strictly for Flood, Landslide &amp; Motorcycle Crash casualties only.</div></div></div>
        <span class="pill pill-green">Flood · Landslide · Moto Crash</span>
      </div>`;

      if (activePage === "health_home") {
        const cases = h.incoming_cases || [];
        const hospitals = h.hospitals || [];
        const ambulances = h.ambulances || [];
        const supplies = h.supplies || [];
        const sevRank = { critical: 4, high: 3, moderate: 2, low: 1 };
        const topPre = [...cases].sort((a, b) => (sevRank[String(b.severity || "").toLowerCase()] || 0) - (sevRank[String(a.severity || "").toLowerCase()] || 0))[0];
        const preTone = riskBandKey(topPre?.severity || "unknown");
        const preMeta = riskMeta(preTone);
        const beds = hospitals.reduce((n, f) => n + (Number(f.emergency_beds_available) || 0), 0);
        const ambAvail = ambulances.filter(a => a.availability_status === "available").length;
        const supAdeq = supplies.filter(s => s.status === "adequate").length;
        const ratioLevel = (used, total) => {
          if (!total) return "unknown";
          const r = used / total;
          return r >= 0.6 ? "green" : (r >= 0.3 ? "amber" : "red");
        };
        const preTime = topPre?.created_at && !Number.isNaN(Date.parse(topPre.created_at))
          ? new Date(topPre.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
          : "—";

        ws.innerHTML = `${scopeStrip}
          <div class="health-prealert ui-tone-${preTone}" role="status">
            <div class="health-prealert-icon">${ico("siren", 30)}</div>
            <div class="health-prealert-body">
              <div class="health-prealert-title">
                <strong>${topPre ? "PRE-ALERT RECEIVED" : "NO ACTIVE PRE-ALERTS"}</strong>
                ${StatusPill(preMeta.label, { tone: preTone, label: preMeta.label })}
              </div>
              <div class="health-prealert-text">${topPre
                ? `${esc(fmtMaybe(topPre.incident_code, "Case"))} · ${esc(labelize(topPre.hazard_type, "Hazard"))} near ${esc(fmtMaybe(topPre.location_label, "Location not provided"))} · ${esc(fmtMaybe(topPre.casualties_estimate, "—"))} expected casualties · Reported ${esc(preTime)}`
                : "Monitoring flood, landslide and motorcycle crash channels. Arrival time not provided by the API."}</div>
            </div>
            <button class="btn btn-sm" onclick="navigate('health_cases')">All Cases</button>
          </div>

          <div class="section-label">Response Capacity</div>
          <div class="grid-3">
            ${CapacityBar({ label: `ER beds · ${beds} available`, used: beds, total: null, unit: " beds" })}
            ${CapacityBar({ label: "Ambulances available", used: ambAvail, total: ambulances.length, unit: " units", level: ratioLevel(ambAvail, ambulances.length) })}
            ${CapacityBar({ label: "Medical supplies adequate", used: supAdeq, total: supplies.length, unit: " items", level: ratioLevel(supAdeq, supplies.length) })}
          </div>

          <div class="section-label" style="margin-top:12px;">Casualty Arrivals</div>
          <div class="grid-2">
            <div class="panel">
              <div class="panel-head"><h2 class="panel-title">${ico("sos")} Arrival Timeline</h2><button class="btn btn-sm" onclick="navigate('health_referrals')">Referrals</button></div>
              ${ArrivalTimeline(cases.slice(0, 6), { title: "Incoming 3-Hazard Cases" })}
            </div>
            <div class="panel">
              <div class="panel-head"><h2 class="panel-title">${ico("hospital")} Next Steps</h2></div>
              <div class="sub-grid" style="grid-template-columns:1fr;">
                <button class="quick-btn" onclick="navigate('health_readiness')">${ico("hospital", 28)}<span>Readiness, Ambulances &amp; Supplies</span></button>
                <button class="quick-btn" onclick="navigate('health_referrals')">${ico("message", 28)}<span>Manage Referrals</span></button>
              </div>
            </div>
          </div>`;
        return;
      }
      if (activePage === "health_cases") {
        ws.innerHTML = `${scopeStrip}<div class="panel"><div class="panel-head"><h2 class="panel-title">${ico("sos")} Incoming 3-Hazard Casualties</h2></div>${renderHealthCasesTable(h.incoming_cases)}</div>`;
        return;
      }
      if (activePage === "health_readiness") {
        ws.innerHTML = `${scopeStrip}
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("hospital")} Hospital Readiness &amp; ER Bed Management</h2></div>
            <div class="sub-grid">${(h.hospitals || []).map(f => `<div class="mini-card sev-green">
              <div class="mini-top"><strong>${esc(fmtMaybe(f.name, "Facility"))}</strong>${sevPill(f.availability_status)}</div>
              <div class="muted">Available ER Beds: <strong>${esc(fmtMaybe(f.emergency_beds_available, "Not provided"))}</strong></div>
              <div style="display:flex;gap:6px;margin-top:4px;">
                <input id="beds-${f.id}" type="number" min="0" value="${f.emergency_beds_available ?? 10}" style="width:80px;margin:0;padding:4px 6px;" />
                <select id="hst-${f.id}" style="width:auto;margin:0;padding:4px 6px;"><option value="operational">Operational</option><option value="limited">Limited</option><option value="full">Full</option></select>
                <button class="btn btn-sm btn-teal" onclick="saveHospitalBeds('${f.id}')">Update</button>
              </div>
            </div>`).join("") || `<div class="muted">No hospital readiness data provided.</div>`}</div>
          </div>

          <div class="panel" style="margin-top:12px;">
            <div class="panel-head"><h2 class="panel-title">${ico("responder")} Ambulance Fleet</h2><span class="muted">Merged from Ambulances</span></div>
            <div class="sub-grid">${(h.ambulances || []).map(a => `<div class="mini-card sev-${a.availability_status === "available" ? "green" : "red"}">
              <div class="mini-top"><strong>${esc(fmtMaybe(a.vehicle_reg, "Ambulance"))}</strong>${sevPill(a.availability_status)}</div>
              <div class="muted">${esc(fmtMaybe(a.facility_name, "Facility not provided"))} · ${esc(fmtMaybe(a.crew_lead, "Crew not provided"))}</div>
              <div class="muted" style="font-size:11px;">${a.current_hazard_type ? `Assigned: ${esc(a.current_hazard_type.toUpperCase())}` : esc(fmtMaybe(a.equipment_status, "Equipment status not provided"))}</div>
              <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:4px;">
                <button class="btn btn-sm" onclick="updateAmbulance('${a.id}','available',null)">Available</button>
                <button class="btn btn-sm btn-red" onclick="updateAmbulance('${a.id}','en_route','road_crash')">Crash</button>
                <button class="btn btn-sm btn-teal" onclick="updateAmbulance('${a.id}','en_route','flood')">Flood</button>
                <button class="btn btn-sm btn-navy" onclick="updateAmbulance('${a.id}','en_route','landslide')">Landslide</button>
              </div>
            </div>`).join("") || `<div class="muted">No ambulance data provided.</div>`}</div>
          </div>

          <div class="panel" style="margin-top:12px;">
            <div class="panel-head"><h2 class="panel-title">${ico("hospital")} Medical Supplies</h2><span class="muted">Merged from Medical Supplies</span></div>
            <div class="sub-grid">${(h.supplies || []).map(s => `<div class="mini-card sev-${s.status === "adequate" ? "green" : "amber"}">
              <div class="mini-top"><strong>${esc(fmtMaybe(s.item_name, "Supply item"))}</strong>${sevPill(`${fmtMaybe(s.quantity, "—")} ${fmtMaybe(s.unit, "")}`.trim())}</div>
              <div class="muted">Hazard Scope: <strong>${esc(labelize(s.supported_hazard, "Not provided").toUpperCase())}</strong> · Exp: ${esc(fmtMaybe(s.expiry_date, "—"))}</div>
            </div>`).join("") || `<div class="muted">No supply data provided.</div>`}</div>
          </div>`;
        return;
      }
      if (activePage === "health_ambulances") {
        ws.innerHTML = `${scopeStrip}<div class="panel"><div class="panel-head"><h2 class="panel-title">${ico("responder")} 3-Hazard Ambulance Fleet</h2></div>
          <div class="sub-grid">${(h.ambulances || []).map(a => `<div class="mini-card sev-${a.availability_status === "available" ? "green" : "red"}">
            <div class="mini-top"><strong>${esc(a.vehicle_reg)}</strong>${sevPill(a.availability_status)}</div>
            <div class="muted">${esc(a.facility_name)} · ${esc(a.crew_lead)}</div>
            <div class="muted" style="font-size:11px;">${a.current_hazard_type ? `Assigned: ${esc(a.current_hazard_type.toUpperCase())}` : esc(a.equipment_status)}</div>
            <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:4px;">
              <button class="btn btn-sm" onclick="updateAmbulance('${a.id}','available',null)">Available</button>
              <button class="btn btn-sm btn-red" onclick="updateAmbulance('${a.id}','en_route','road_crash')">Crash</button>
              <button class="btn btn-sm btn-teal" onclick="updateAmbulance('${a.id}','en_route','flood')">Flood</button>
              <button class="btn btn-sm btn-navy" onclick="updateAmbulance('${a.id}','en_route','landslide')">Landslide</button>
            </div>
          </div>`).join("")}</div></div>`;
        return;
      }
      if (activePage === "health_supplies") {
        ws.innerHTML = `${scopeStrip}<div class="panel"><div class="panel-head"><h2 class="panel-title">${ico("hospital")} 3-Hazard Emergency Medical Supplies</h2></div>
          <div class="sub-grid">${(h.supplies || []).map(s => `<div class="mini-card sev-${s.status === "adequate" ? "green" : "amber"}">
            <div class="mini-top"><strong>${esc(s.item_name)}</strong>${sevPill(`${s.quantity} ${s.unit}`)}</div>
            <div class="muted">Hazard Scope: <strong>${esc(s.supported_hazard.replace(/_/g, " ").toUpperCase())}</strong> · Exp: ${esc(s.expiry_date || "—")}</div>
          </div>`).join("")}</div></div>`;
        return;
      }
      if (activePage === "health_referrals") {
        ws.innerHTML = `${scopeStrip}<div class="grid-2">
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("hospital")} New 3-Hazard Referral</h2></div>
            <form onsubmit="submitReferral(event)">
              <label>Patient Privacy Code</label><input id="ref-pat" required placeholder="PT-RWIMI-88A" />
              <label>Emergency Hazard (Flood, Landslide, or Moto Crash ONLY)</label>
              <select id="ref-haz"><option value="road_crash">Motorcycle / Road Crash</option><option value="flood">Flood Casualty</option><option value="landslide">Landslide Casualty</option></select>
              <div class="grid-2" style="gap:8px;">
                <div><label>Referring Facility</label><input id="ref-from" required value="Rwimi Health Centre III" /></div>
                <div><label>Receiving Facility</label><input id="ref-to" required value="Fort Portal Regional Referral ER" /></div>
              </div>
              <label>Medical Requirement</label><input id="ref-req" required placeholder="Trauma / Orthopedic / Near-drowning care" />
              <button class="btn btn-teal" type="submit" style="width:100%;">Create 3-Hazard Referral</button>
            </form>
          </div>
          <div class="panel">
            <div class="panel-head"><h2 class="panel-title">${ico("hospital")} Active Referrals</h2></div>
            <div class="sub-grid" style="grid-template-columns:1fr;">${(h.referrals || []).map(r => `<div class="mini-card sev-${r.priority === "critical" ? "red" : "amber"}">
              <div class="mini-top"><strong>${esc(r.referral_code)} · ${esc(r.patient_ref)}</strong>${sevPill(r.hazard_type)}</div>
              <div class="muted">${esc(r.referring_facility)} → ${esc(r.receiving_facility)}</div>
              <div style="font-size:12px;">${esc(r.medical_requirement)} · <strong>${esc(r.status)}</strong></div>
            </div>`).join("") || "<div class='muted'>No referrals logged.</div>"}</div>
          </div>
        </div>`;
        return;
      }
    }

    // 7. MOTORCYCLE RIDER HOME (Section 9A — Mobile-First, map first)
    if (activePage === "rider_home") {
      const [sum, alerts] = await Promise.all([api("/ops/role-summary"), api(`/alerts?lang=${lang}`)]);
      const st = localStorage.getItem("eg_rider_status") || "online";
      const alertList = Array.isArray(alerts) ? alerts : [];
      const activeAlerts = alertList.filter(a => {
        const state = String(a.status || "active").toLowerCase();
        return !a.acknowledged && !["expired", "resolved", "cancelled", "inactive", "draft"].includes(state);
      });
      const alertLevel = highestRiskLevel(activeAlerts);
      const alertLabel = activeAlerts.length ? labelize(alertLevel, "Unknown") : "No active warnings";
      const networkLevel = ["online", "available"].includes(st) ? "green" : (st === "offline" ? "red" : "amber");
      const networkLabel = labelize(st, "Not provided");
      ws.innerHTML = `
        <div class="status-strip">
          <div style="display:flex;align-items:center;gap:10px;">${ico("crash", 28)}<strong>Rider Network Status</strong></div>
          <div class="toggle-group">
            ${["online", "available", "unavailable", "offline"].map(s => `<button class="toggle-pill ${st === s ? "active" : ""}" onclick="localStorage.setItem('eg_rider_status','${s}');renderActivePage()">${s.toUpperCase()}</button>`).join("")}
          </div>
        </div>

        <div class="section-label">Rider Status</div>
        <div class="grid-3">
          <div id="rider-road-summary">${RiskCard({
            title: "Road Status Now",
            value: "Not provided",
            statusLabel: "Not provided",
            level: "unknown",
            icon: "crash",
            sub: "Awaiting road status from the existing map feed",
            meta: "Road status placeholder until map data is available",
            action: `<div class="ui-risk-placeholder muted">No road status field provided yet</div>`,
          })}</div>
          ${RiskCard({
            title: "Nearby Warnings",
            value: alertLabel,
            statusLabel: activeAlerts.length ? labelize(alertLevel, "Unknown") : "Unknown",
            level: alertLevel,
            icon: "siren",
            sub: `${activeAlerts.length} active warning${activeAlerts.length === 1 ? "" : "s"} · ${alertList.length} in feed`,
            meta: `Updated ${esc(fmtMaybe(sum?.generated_at, "Update time not provided"))}`,
            action: `<div class="ui-risk-actions">${StatusPill(activeAlerts.length ? labelize(alertLevel, "Unknown") : "Unknown", { tone: riskMeta(alertLevel).key, label: activeAlerts.length ? labelize(alertLevel, "Unknown") : "Unknown" })}<span class="muted">Colour paired with label</span></div>`,
          })}
          ${RiskCard({
            title: "Rider Network",
            value: networkLabel,
            statusLabel: networkLabel,
            level: networkLevel,
            icon: "responder",
            sub: "Local rider state — stored on this device",
            meta: "Not a server availability API field",
            action: `<div class="ui-risk-actions">${StatusPill(networkLabel, { tone: networkLevel, label: networkLabel })}<span class="muted">Colour paired with label</span></div>`,
          })}
        </div>

        <div class="section-label" style="margin-top:12px;">Safe Routes Map</div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("map")} Road &amp; Hazard Map</h2>${mapControlsHtml()}</div>
          ${mapLegendHtml()}
          <div id="embed-map" class="map-box"></div>
        </div>

        <div class="section-label" style="margin-top:12px;">Quick Actions</div>
        <div class="quick-grid">
          <button class="quick-btn" onclick="quickReport('road_accident')">${ico("crash", 30)}<span>Crash</span></button>
          <button class="quick-btn" onclick="quickReport('flooding')">${ico("flood", 30)}<span>Flood</span></button>
          <button class="quick-btn" onclick="quickReport('landslide_signs')">${ico("landslide", 30)}<span>Landslide</span></button>
          <button class="quick-btn" onclick="quickReport('sensor_fault')">${ico("sensor", 30)}<span>Sensor Fault</span></button>
          <button class="quick-btn qb-red" onclick="openSosModal()">${ico("sos", 30)}<span>SOS</span></button>
        </div>

        <div class="section-label" style="margin-top:12px;">Role KPIs</div>
        ${renderKpiStrip(sum.kpis)}

        <div class="panel" style="margin-top:12px;">
          <div class="panel-head"><h2 class="panel-title">${ico("crash")} Road Corridor Status</h2><span class="muted">From existing map feed</span></div>
          <div id="rider-road-status" class="sub-grid" style="grid-template-columns:repeat(auto-fit,minmax(220px,1fr));">
            <div class="ui-risk-placeholder muted">Road status not provided by the current API call.</div>
          </div>
        </div>

        <div class="panel" style="margin-top:12px;">
          <div class="panel-head"><h2 class="panel-title">${ico("siren")} Nearby Road &amp; Hazard Alerts</h2><button class="btn btn-sm" onclick="navigate('map')">Safe Routes Map</button></div>
          <div class="sub-grid">${alertList.slice(0, 4).map(a => RiskCard({
            title: fmtMaybe(a.title, "Untitled alert"),
            value: riskMeta(a.risk_level).label,
            statusLabel: riskMeta(a.risk_level).label,
            level: a.risk_level || "unknown",
            icon: "siren",
            sub: fmtMaybe(a.message, "No message provided."),
            meta: `${labelize(a.category, "Category")} · ${labelize(a.status, "Status")} · Issued ${fmtMaybe(a.issued_at, "—")}`,
            action: `<div class="ui-risk-action-text"><strong>Action:</strong> ${esc(fmtMaybe(a.instructions, "Not provided by the API"))}</div>
              <div class="ui-risk-actions">
                ${a.acknowledged ? StatusPill("Acknowledged", { tone: "green", label: "Acknowledged" }) : `<button class="btn btn-sm" onclick="ackAlert('${a.id}')">Acknowledge</button>`}
              </div>`,
          })).join("") || `<div class="muted">No nearby alerts.</div>`}</div>
        </div>`;
      setTimeout(() => mountMap("embed-map", null, renderRiderRoadStatus), 40);
      return;
    }

    // ---- SHARED SPECIALIZED MODULES ----
    if (activePage === "incidents") {
      const q = encodeURIComponent(globalSearchQuery || "");
      const incs = await api(`/ops/incidents?q=${q}`);
      ws.innerHTML = `<div class="panel">
        <div class="panel-head">
          <h2 class="panel-title">${ico("siren")} Incident Management</h2>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <select id="f-haz" class="top-select" onchange="filterIncidents()"><option value="">All Hazards</option><option value="flood">Flood</option><option value="landslide">Landslide</option><option value="road_crash">Road Crash</option><option value="sensor_fault">Sensor Fault</option></select>
            <select id="f-sev" class="top-select" onchange="filterIncidents()"><option value="">All Severities</option><option value="critical">Critical</option><option value="high">High</option><option value="moderate">Moderate</option><option value="low">Low</option></select>
          </div>
        </div>
        <div id="inc-table-box">${renderIncidentsTable(incs, 40)}</div>
      </div>`;
      return;
    }

    if (activePage === "alerts") {
      const alerts = await api(`/alerts?lang=${lang}`);
      const canPub = ["police_officer", "district_admin", "system_admin"].includes(currentUser.role);
      ws.innerHTML = `<div class="${canPub ? "grid-12" : ""}">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("siren")} Active Warnings &amp; Alerts</h2><span class="pill pill-green">Auto-Broadcast Active</span></div>
          <div class="sub-grid">${alerts.map(a => RiskCard({
            title: fmtMaybe(a.title, "Untitled alert"),
            value: labelize(a.risk_level, "Unknown"),
            level: a.risk_level || "unknown",
            icon: "siren",
            sub: fmtMaybe(a.message, "No message provided."),
            meta: `${labelize(a.category, "Category")} · ${labelize(a.status, "Status")} · Issued ${fmtMaybe(a.issued_at, "—")}`,
            action: `<div class="ui-risk-action-text"><strong>Action:</strong> ${esc(fmtMaybe(a.instructions, "Not provided by the API"))}</div>
              <div class="ui-risk-actions">
                ${a.acknowledged ? StatusPill("Acknowledged", { tone: "green", label: "Acknowledged" }) : `<button class="btn btn-sm btn-teal" onclick="ackAlert('${a.id}')">Acknowledge</button>`}
                ${canPub && a.status === "active" ? `<button class="btn btn-sm" onclick="expireAlert('${a.id}')">Expire</button>` : ""}
              </div>`
          })).join("") || "<div class='muted'>No active alerts.</div>"}</div>
        </div>
        ${canPub ? `<div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("siren")} Authorized Warning Override</h2></div>
          <form onsubmit="publishAlert(event)">
            <div class="grid-2" style="gap:8px;">
              <div><label>Hazard</label><select id="pa-cat"><option value="flood">Flood</option><option value="landslide">Landslide</option><option value="road_safety">Road Safety</option></select></div>
              <div><label>Risk</label><select id="pa-risk"><option value="critical">Critical</option><option value="high" selected>High</option><option value="moderate">Moderate</option></select></div>
            </div>
            <label>Title</label><input id="pa-title" required />
            <label>Message</label><textarea id="pa-msg" rows="2" required></textarea>
            <label>Approved Instructions</label><textarea id="pa-inst" rows="2" required></textarea>
            <button class="btn btn-red" type="submit" style="width:100%;">Authorize &amp; Broadcast Warning</button>
          </form>
        </div>` : ""}
      </div>`;
      return;
    }

    if (activePage === "map") {
      ws.innerHTML = `<div class="panel">
        <div class="panel-head"><h2 class="panel-title">${ico("map")} Interactive 3-Hazard Risk Map</h2>${mapControlsHtml()}</div>
        ${mapLegendHtml()}
        <div id="full-map" class="map-box map-box-tall"></div>
        <div id="map-loc-cards" class="sub-grid" style="margin-top:12px;"></div>
      </div>`;
      setTimeout(() => mountMap("full-map", "map-loc-cards"), 40);
      return;
    }

    if (activePage === "ai_intel") {
      const [aiSt, flPreds, lsPreds] = await Promise.all([api("/hazards/ai-status"), api("/floods/predictions"), api("/landslides/predictions")]);
      const m = aiSt.models || {};
      const validated = !!aiSt.is_scientifically_validated;
      const modeLabel = validated ? "LIVE" : "SIMULATED";
      const modeTone = validated ? "green" : "amber";
      const valLabel = validated ? "Validated" : "Not Validated";
      const valTone = validated ? "green" : "amber";
      const pctVal = v => {
        const n = Number(v);
        if (!Number.isFinite(n)) return "Not provided";
        return `${((n <= 1 ? n * 100 : n)).toFixed(1)}%`;
      };
      const metricOf = info => {
        if (info?.val_color_band_accuracy != null) return { label: "Val band accuracy", value: info.val_color_band_accuracy };
        if (info?.val_accuracy != null) return { label: "Val accuracy", value: info.val_accuracy };
        return { label: "Metric not provided", value: null };
      };
      const baselineOf = info => {
        const v = info?.baseline_accuracy ?? info?.baseline_score ?? info?.baseline ?? info?.physics_baseline_accuracy;
        return Number.isFinite(Number(v)) ? Number(v) : null;
      };
      const modelDefs = [
        { key: "flood", label: "Flood Peak AI", icon: "flood" },
        { key: "landslide", label: "Landslide Slope AI", icon: "landslide" },
        { key: "motorcycle_crash", label: "Boda Crash 2-Stage AI", icon: "crash" },
      ];
      const groups = modelDefs.map(d => {
        const info = m[d.key] || {};
        const met = metricOf(info);
        return { label: d.label, metricLabel: met.label, modelValue: met.value, baselineValue: baselineOf(info) };
      });
      ws.innerHTML = `
        <div class="panel">
          <div class="panel-head">
            <h2 class="panel-title">${ico("sensor")} AI Model Provenance</h2>
            <div class="chip-row">
              ${StatusPill(modeLabel, { tone: modeTone, label: modeLabel })}
              ${StatusPill(valLabel, { tone: valTone, label: valLabel })}
            </div>
          </div>
          <div class="muted">Bundle ${esc(fmtMaybe(aiSt.version, "Not provided"))} · Trained ${esc(fmtMaybe(aiSt.trained_at, "Not provided"))} · ${esc(fmtMaybe(aiSt.dataset_provenance, "Provenance not provided"))}</div>
          <div class="grid-3" style="margin-top:10px;">
            ${modelDefs.map(d => {
              const info = m[d.key] || {};
              const met = metricOf(info);
              const base = baselineOf(info);
              return `<div class="mini-card sev-${valTone}">
                <div class="mini-top"><strong>${esc(d.label)}</strong>${StatusPill(valLabel, { tone: valTone, label: valLabel })}</div>
                <div class="muted">${esc(met.label)}: <strong>${esc(pctVal(met.value))}</strong></div>
                <div class="muted">Baseline: <strong>${base == null ? "Not provided" : esc(pctVal(base))}</strong></div>
                <div class="muted" style="font-size:11px;">${esc(fmtMaybe(info.val_mae_m != null ? `Val MAE ${info.val_mae_m} m` : (info.val_f1 != null ? `Val F1 ${pctVal(info.val_f1)}` : "No secondary metric provided")))}</div>
              </div>`;
            }).join("")}
          </div>
        </div>

        <div class="panel" style="margin-top:12px;">
          <div class="panel-head"><h2 class="panel-title">${ico("admin")} Model vs Baseline</h2><span class="muted">Validation metrics from API</span></div>
          ${ModelBaselineChart({ groups, note: "Baseline values not provided by current API calls" })}
        </div>

        <div class="panel" style="margin-top:12px;">
          <div class="panel-head"><h2 class="panel-title">${ico("sensor")} Prediction Records (Distinguished from Confirmed Incidents)</h2><span class="muted">${esc(fmtMaybe((aiSt.active_hazards || []).join(", "), "Active hazards not provided"))}</span></div>
          <div class="table-wrap"><table>
            <thead><tr><th>Hazard</th><th>Location</th><th>Predicted Risk</th><th>Peak / Metric</th><th>Confidence</th><th>Horizon</th><th>Freshness</th></tr></thead>
            <tbody>${(flPreds || []).concat(lsPreds || []).slice(0, 12).map(p => `<tr>
              <td><strong>${esc(fmtMaybe(p.hazard_type, "Not provided"))}</strong></td>
              <td>${esc(fmtMaybe(p.location_name, "Not provided"))}</td>
              <td>${sevPill(p.risk_level)}</td>
              <td>${esc(fmtMaybe(p.predicted_peak_value, "—"))} ${esc(fmtMaybe(p.predicted_peak_unit, ""))}</td>
              <td>${p.confidence_interval ? `${Math.round(p.confidence_interval[0] * 100)}–${Math.round(p.confidence_interval[1] * 100)}%` : "—"}</td>
              <td>${esc(fmtMaybe(p.forecast_horizon_hours, "—"))}h</td>
              <td>${sevPill(p.data_status)}</td>
            </tr>`).join("") || `<tr><td colspan="7" class="muted">No prediction records provided.</td></tr>`}</tbody>
          </table></div>
        </div>`;
      return;
    }

    if (activePage === "sensors") {
      const s = await api("/sensors/stations");
      ws.innerHTML = `<div class="panel">
        <div class="panel-head"><h2 class="panel-title">${ico("sensor")} Edge Gateways</h2></div>
        <div class="sub-grid">${(s.gateways || []).map(g => `<div class="mini-card sev-green">
          <div class="mini-top"><strong><code>${esc(g.code)}</code></strong>${sevPill(g.status)}</div>
          <div class="muted">${esc(g.hardware_model)} · Edge AI: ${g.local_inference_active ? "Active" : "Off"} · Siren: ${g.siren_connected ? "Ready" : "Off"}</div>
        </div>`).join("")}</div>
      </div>
      <div class="panel">
        <div class="panel-head"><h2 class="panel-title">${ico("sensor")} Sensor Registry</h2></div>
        <div class="table-wrap"><table>
          <thead><tr><th>Station</th><th>Type</th><th>Location GPS</th><th>Latest Readings</th><th>Health</th><th>Data Status</th></tr></thead>
          <tbody>${(s.stations || []).map(st => {
            const rd = Object.entries(st.latest_metrics || {}).map(([k, v]) => `${k}: <strong>${v.value}${v.unit}</strong>`).join(" · ");
            return `<tr><td><strong>${esc(st.name)}</strong></td><td>${esc(st.station_type)}</td><td>${Number(st.lat).toFixed(4)}°N, ${Number(st.lng).toFixed(4)}°E</td><td>${rd || "UNAVAILABLE"}</td><td>${sevPill(st.connection_status)}</td><td>${sevPill(st.data_status)}</td></tr>`;
          }).join("")}</tbody>
        </table></div>
      </div>`;
      return;
    }

    if (activePage === "responders_mgmt" || activePage === "dispatch") {
      const assigns = await api("/responders/assignments");
      ws.innerHTML = `<div class="panel">
        <div class="panel-head"><h2 class="panel-title">${ico("responder")} Responder Dispatch &amp; Assignments</h2></div>
        <div class="sub-grid">${assigns.map(a => `<div class="mini-card sev-${a.status === "resolved" ? "green" : "red"}">
          <div class="mini-top"><strong>${esc(a.incident?.incident_code)} · ${esc(a.responder?.call_sign)}</strong>${sevPill(a.status)}</div>
          <div class="muted">${esc(a.incident?.location_label || "GPS")} · ETA ${a.eta_minutes || 10}m</div>
          <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:4px;">
            <button class="btn btn-sm" onclick="setAssignStatus('${a.id}','acknowledged')">Accept</button>
            <button class="btn btn-sm" onclick="setAssignStatus('${a.id}','en_route')">En Route</button>
            <button class="btn btn-sm" onclick="setAssignStatus('${a.id}','on_scene')">On Scene</button>
            <button class="btn btn-sm btn-teal" onclick="setAssignStatus('${a.id}','resolved')">Resolve</button>
          </div>
        </div>`).join("") || "<div class='muted'>No active assignments.</div>"}</div>
      </div>`;
      return;
    }

    if (activePage === "police_units" || activePage === "road_safety") {
      const [units, spots] = await Promise.all([api("/ops/police/units"), api("/crashes/black-spots")]);
      ws.innerHTML = `<div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("police")} Police Units</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${units.map(u => `<div class="mini-card sev-${u.availability_status === "available" ? "green" : "amber"}">
            <div class="mini-top"><strong>${esc(u.unit_code)}</strong>${sevPill(u.availability_status)}</div>
            <div class="muted">${u.officers_count} officers · ${esc(u.equipment || "")}</div>
            <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:4px;">${["available", "standby", "deployed", "offline"].map(s => `<button class="btn btn-sm ${u.availability_status === s ? "btn-teal" : ""}" onclick="setPoliceStatus('${u.id}','${s}')">${s}</button>`).join("")}</div>
          </div>`).join("")}</div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("crash")} Road Accident Hotspots</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${spots.map(b => `<div class="mini-card sev-${bandKey(b.risk_level)}">
            <div class="mini-top"><strong>${esc(b.name)}</strong>${sevPill(b.risk_level)}</div>
            <div class="muted">${esc(b.corridor)} · ${(b.hazard_factors || []).join(", ")}</div>
          </div>`).join("")}</div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "communities" || activePage === "resources") {
      const d = await api("/ops/district/overview");
      ws.innerHTML = `<div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("shelter")} Emergency Resource Inventory</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${(d.resources || []).map(r => `<div class="mini-card sev-${r.available_qty > 5 ? "green" : "amber"}">
            <div class="mini-top"><strong>${esc(r.name)}</strong>${sevPill(`${r.available_qty} ${r.unit}`)}</div>
            <div class="muted">Allocated: ${r.allocated_qty} · ${esc(r.location)}</div>
            <div style="display:flex;gap:6px;margin-top:4px;"><button class="btn btn-sm btn-teal" onclick="allocRes('${r.id}',1)">Allocate +1</button><button class="btn btn-sm" onclick="allocRes('${r.id}',-1)">Return -1</button></div>
          </div>`).join("")}</div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("shelter")} Monitored Communities</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${(d.communities || []).map(c => `<div class="mini-card sev-amber">
            <div class="mini-top"><strong>${esc(c.name)}</strong>${sevPill(`${(c.population_estimate || 0).toLocaleString()} ppl`)}</div>
            <div class="muted">Language: ${esc((c.preferred_language || "en").toUpperCase())} · ${Number(c.lat).toFixed(4)}°N, ${Number(c.lng).toFixed(4)}°E</div>
          </div>`).join("")}</div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "simulator") {
      const saved = await api("/ops/simulations");
      ws.innerHTML = `<div class="drill-banner" role="status">
        <div class="drill-icon">${ico("siren", 28)}</div>
        <div class="drill-body">
          <div class="drill-title"><strong>DRILL MODE — SIMULATED ONLY</strong>${StatusPill("Simulated", { tone: "amber", label: "Simulated" })}</div>
          <div class="muted">Exercise data is for training and comparison only. No live warning is broadcast from this page.</div>
        </div>
      </div>
      <div class="grid-12">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("admin")} Parameterized Disaster Simulator</h2><span class="pill pill-slate">SIMULATED ONLY</span></div>
          <form onsubmit="runParamSim(event)">
            <div class="grid-2" style="gap:8px;">
              <div><label>Scenario Name</label><input id="sim-title" required value="River Nyamwamba Storm Surge Test" /></div>
              <div><label>Hazard Type</label><select id="sim-haz" onchange="updateSimFields()"><option value="flood">Flood</option><option value="landslide">Landslide</option><option value="road_crash">Road / Boda Crash</option><option value="severe_weather">Severe Weather</option></select></div>
            </div>
            <div class="grid-2" style="gap:8px;">
              <div><label>Location</label><input id="sim-loc" value="Kilembe Valley, Kasese" /></div>
              <div><label>Population Exposure</label><input id="sim-pop" type="number" value="3200" /></div>
            </div>
            <div id="sim-f-flood" class="grid-3" style="gap:8px;">
              <div><label>Water Level (m)</label><input id="sim-lvl" type="number" step="0.1" value="3.3" /></div>
              <div><label>Rainfall (mm/h)</label><input id="sim-rain" type="number" value="52" /></div>
              <div><label>Soil Moisture (%)</label><input id="sim-soil" type="number" value="78" /></div>
            </div>
            <div id="sim-f-ls" class="grid-3 hidden" style="gap:8px;">
              <div><label>Soil Moisture (%)</label><input id="sim-ls-sm" type="number" value="84" /></div>
              <div><label>Ground Tilt (°)</label><input id="sim-ls-tilt" type="number" step="0.1" value="5.1" /></div>
              <div><label>Rainfall (mm/h)</label><input id="sim-ls-rain" type="number" value="44" /></div>
            </div>
            <div id="sim-f-cr" class="grid-3 hidden" style="gap:8px;">
              <div><label>Impact Force (G)</label><input id="sim-cr-g" type="number" step="0.1" value="6.8" /></div>
              <div><label>Bike Tilt (°)</label><input id="sim-cr-tilt" type="number" value="76" /></div>
              <div><label>Speed Drop (km/h)</label><input id="sim-cr-spd" type="number" value="42" /></div>
            </div>
            <button class="btn btn-teal" type="submit" style="width:100%;">Run &amp; Save Simulation</button>
          </form>
          <div id="sim-result" style="margin-top:10px;"></div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("admin")} Saved Simulations (Compare)</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${saved.map(s => `<div class="mini-card sev-${bandKey(s.results?.color_band)}">
            <div class="mini-top"><strong>${esc(s.title)}</strong>${sevPill(s.results?.warning_level || "SIM")}</div>
            <div class="muted">${esc(s.location_name)} · ${esc(s.hazard_type)}</div>
            <div style="font-size:12px;">${esc(s.results?.predicted_impact || "")}</div>
          </div>`).join("") || "<div class='muted'>No saved simulations yet.</div>"}</div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "reports") {
      const a = await api("/ops/reports/analytics");
      const hd = a.hazard_distribution || {};
      const mx = Math.max(1, ...Object.values(hd));
      ws.innerHTML = `<div class="panel">
        <div class="panel-head">
          <h2 class="panel-title">${ico("admin")} Operations Reports &amp; Analytics</h2>
          <div style="display:flex;gap:8px;"><button class="btn btn-sm btn-teal" onclick="exportCsv()">Export CSV / Excel</button><button class="btn btn-sm btn-navy" onclick="window.print()">Print / Save PDF</button></div>
        </div>
        <div class="kpi-grid">
          <div class="kpi-card sev-amber"><div class="kpi-lbl">Total Emergencies</div><div class="kpi-num">${a.incident_frequency.total_emergencies}</div><div class="kpi-sub">${a.incident_frequency.resolved_emergencies} resolved</div></div>
          <div class="kpi-card sev-green"><div class="kpi-lbl">Reports Logged</div><div class="kpi-num">${a.incident_frequency.total_reports}</div><div class="kpi-sub">Auto + Community</div></div>
          <div class="kpi-card sev-red"><div class="kpi-lbl">Active Alerts</div><div class="kpi-num">${a.alert_metrics.active_alerts}</div><div class="kpi-sub">${a.alert_metrics.critical_alerts} critical</div></div>
          <div class="kpi-card sev-green"><div class="kpi-lbl">Sensor Uptime</div><div class="kpi-num">${a.sensor_uptime_pct}%</div><div class="kpi-sub">Online stations</div></div>
          <div class="kpi-card sev-green"><div class="kpi-lbl">ER Beds Available</div><div class="kpi-num">${a.hospital_readiness.total_er_beds_available}</div><div class="kpi-sub">${a.hospital_readiness.facilities} facilities</div></div>
        </div>
        <div class="grid-2">
          <div class="mini-card"><strong>Hazard Distribution</strong>
            ${barRow("Floods", hd.flood || 0, ((hd.flood || 0) / mx) * 100, "amber")}
            ${barRow("Landslides", hd.landslide || 0, ((hd.landslide || 0) / mx) * 100, "amber")}
            ${barRow("Road / Boda Crashes", hd.road_crash || 0, ((hd.road_crash || 0) / mx) * 100, "red")}
            ${barRow("Sensor Faults", hd.sensor_fault || 0, ((hd.sensor_fault || 0) / mx) * 100, "green")}
          </div>
          <div class="mini-card"><strong>Readiness Indicators</strong>
            ${barRow("IoT Sensor Uptime", `${a.sensor_uptime_pct}%`, a.sensor_uptime_pct, "green")}
            ${barRow("Hospital ER Capacity", `${a.hospital_readiness.total_er_beds_available} beds`, Math.min(100, a.hospital_readiness.total_er_beds_available * 3), "green")}
          </div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "users_roles") {
      const users = await api("/admin/users");
      const roles = ["community_member", "boda_rider", "emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin"];
      ws.innerHTML = `<div class="panel">
        <div class="panel-head"><h2 class="panel-title">${ico("profile")} User &amp; Role Management</h2></div>
        <form onsubmit="createStaff(event)" style="background:var(--bg);padding:10px;border-radius:9px;margin-bottom:12px;">
          <div class="grid-3" style="gap:8px;">
            <div><label>Full Name</label><input id="cs-name" required /></div>
            <div><label>Username</label><input id="cs-user" required placeholder="officer2@earlyguard" /></div>
            <div><label>Role</label><select id="cs-role">${roles.map(r => `<option value="${r}">${r}</option>`).join("")}</select></div>
          </div>
          <div class="grid-3" style="gap:8px;">
            <div><label>Email</label><input id="cs-email" type="email" required /></div>
            <div><label>Phone</label><input id="cs-phone" required placeholder="+256700..." /></div>
            <div><label>Password</label><input id="cs-pw" type="password" minlength="8" required /></div>
          </div>
          <button class="btn btn-sm btn-teal" type="submit">Create Account</button>
        </form>
        <div class="table-wrap"><table>
          <thead><tr><th>Name</th><th>Username</th><th>Role</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>${users.map(u => `<tr>
            <td>${esc(u.full_name)}</td><td><code>${esc(u.username || u.email)}</code></td>
            <td><select style="margin:0;padding:4px 6px;" onchange="changeRole('${u.id}',this.value,${u.is_active})">${roles.map(r => `<option value="${r}" ${r === u.role ? "selected" : ""}>${r}</option>`).join("")}</select></td>
            <td>${sevPill(u.is_active ? "active" : "suspended")}</td>
            <td><button class="btn btn-sm" onclick="changeRole('${u.id}','${u.role}',${!u.is_active})">${u.is_active ? "Suspend" : "Activate"}</button></td>
          </tr>`).join("")}</tbody>
        </table></div>
      </div>`;
      return;
    }

    if (activePage === "audit") {
      const logs = await api("/admin/audit-logs?limit=40");
      ws.innerHTML = `<div class="panel">
        <div class="panel-head"><h2 class="panel-title">${ico("police")} Protected Audit Logs</h2></div>
        <div class="table-wrap"><table>
          <thead><tr><th>Action</th><th>Role</th><th>Entity</th><th>Timestamp</th></tr></thead>
          <tbody>${logs.map(l => `<tr><td><code>${esc(l.action)}</code></td><td>${esc(l.actor_role)}</td><td>${esc(l.entity_type)}</td><td>${new Date(l.created_at).toLocaleString()}</td></tr>`).join("")}</tbody>
        </table></div>
      </div>`;
      return;
    }

    if (activePage === "sos") {
      const list = await api("/incidents/sos");
      ws.innerHTML = `<div class="grid-2">
        <div class="panel" style="border-color:var(--red);">
          <div class="panel-head"><h2 class="panel-title" style="color:var(--red);">${ico("sos")} Emergency SOS</h2><button class="btn btn-sm" onclick="lockGps('s-lat','s-lng')">Use GPS</button></div>
          <form onsubmit="submitSos(event)">
            <label>Emergency Type</label>
            <select id="s-type"><option value="sos_flood">Flood Emergency</option><option value="sos_landslide">Landslide Emergency</option><option value="sos_road_crash">Motorcycle / Road Crash</option></select>
            <div class="grid-2" style="gap:8px;"><div><label>Latitude</label><input id="s-lat" type="number" step="0.0001" value="0.1833" required /></div><div><label>Longitude</label><input id="s-lng" type="number" step="0.0001" value="30.0833" required /></div></div>
            <label>Landmark</label><input id="s-loc" placeholder="Nyamwamba Bridge, Kasese" />
            <label>Notes</label><textarea id="s-desc" rows="2" placeholder="People affected / urgent details"></textarea>
            <button class="btn btn-red btn-lg" type="submit" style="width:100%;">SEND EMERGENCY SOS</button>
          </form>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("responder")} My SOS Requests</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${list.map(i => `<div class="mini-card sev-${i.status === "resolved" ? "green" : "red"}">
            <div class="mini-top"><strong>${esc(i.incident_code)}</strong>${sevPill(i.status)}</div>
            <div class="muted">${esc(i.location_label || "")} · ${new Date(i.created_at).toLocaleTimeString()}</div>
            ${!["resolved", "cancelled"].includes(i.status) ? `<button class="btn btn-sm" onclick="cancelSos('${i.id}')">Cancel SOS</button>` : ""}
          </div>`).join("") || "<div class='muted'>No SOS requests submitted.</div>"}</div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "report_hazard") {
      const [prox, reps] = await Promise.all([api("/hazards/proximity?lat=0.1833&lng=30.0833"), api("/incidents/reports")]);
      const preset = window._presetReportCat || "sensor_fault";
      window._presetReportCat = null;
      ws.innerHTML = `<div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("sensor")} Report Sensor Fault or Hazard</h2><button class="btn btn-sm" onclick="lockGps('r-lat','r-lng')">Use GPS</button></div>
          <div class="grid-2" style="gap:8px;margin-bottom:8px;">
            <div class="mini-card"><strong>${esc(prox.nearest_police?.name || "Police")}</strong><span class="muted">${prox.nearest_police?.distance_km ?? "—"} km</span></div>
            <div class="mini-card"><strong>${esc(prox.nearest_health_centre?.name || "Health Centre")}</strong><span class="muted">${prox.nearest_health_centre?.distance_km ?? "—"} km</span></div>
          </div>
          <form onsubmit="submitReport(event)">
            <div class="grid-2" style="gap:8px;">
              <div><label>Category</label><select id="r-cat">
                <option value="sensor_fault" ${preset === "sensor_fault" ? "selected" : ""}>Sensor Crashed / Offline</option>
                <option value="flooding" ${preset === "flooding" ? "selected" : ""}>Flood</option>
                <option value="landslide_signs" ${preset === "landslide_signs" ? "selected" : ""}>Landslide</option>
                <option value="road_accident" ${preset === "road_accident" ? "selected" : ""}>Motorcycle / Road Crash</option>
              </select></div>
              <div><label>Severity</label><select id="r-sev"><option value="low">Normal / Minor</option><option value="moderate" selected>Moderate</option><option value="critical">Critical</option></select></div>
            </div>
            <label>Title</label><input id="r-title" required minlength="4" placeholder="Short hazard or sensor description" />
            <label>Exact Location</label><input id="r-loc" required placeholder="e.g. Nyamwamba Gauge or Rwimi Bend" />
            <label>Details</label><textarea id="r-desc" rows="2" required minlength="5"></textarea>
            <div class="grid-2" style="gap:8px;"><div><label>Lat</label><input id="r-lat" type="number" step="0.0001" value="0.2055" required /></div><div><label>Lng</label><input id="r-lng" type="number" step="0.0001" value="30.0135" required /></div></div>
            <button class="btn btn-teal" type="submit" style="width:100%;">Submit &amp; Auto-Notify Authorities</button>
          </form>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("siren")} Recent Reports</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${reps.slice(0, 8).map(r => `<div class="mini-card sev-${bandKey(r.severity)}">
            <div class="mini-top"><strong>${esc(r.title)}</strong>${sevPill(r.moderation_status)}</div>
            <div class="muted">${esc(r.location_label || "")} · ${new Date(r.created_at).toLocaleTimeString()}</div>
          </div>`).join("") || "<div class='muted'>No reports yet.</div>"}</div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "my_requests") {
      const [sos, reps] = await Promise.all([api("/incidents/sos"), api("/incidents/reports")]);
      ws.innerHTML = `<div class="grid-2">
        <div class="panel"><div class="panel-head"><h2 class="panel-title">${ico("sos")} My Emergency SOS</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${sos.map(s => `<div class="mini-card sev-${s.status === "resolved" ? "green" : "red"}"><div class="mini-top"><strong>${esc(s.incident_code)}</strong>${sevPill(s.status)}</div><div class="muted">${esc(s.location_label || "")}</div></div>`).join("") || "<div class='muted'>No SOS requests.</div>"}</div>
        </div>
        <div class="panel"><div class="panel-head"><h2 class="panel-title">${ico("sensor")} Submitted Reports</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${reps.slice(0, 8).map(r => `<div class="mini-card sev-${bandKey(r.severity)}"><div class="mini-top"><strong>${esc(r.title)}</strong>${sevPill(r.moderation_status)}</div><div class="muted">${esc(r.location_label || "")}</div></div>`).join("") || "<div class='muted'>No reports yet.</div>"}</div>
        </div>
      </div>`;
      return;
    }

    // Community/Rider: combined Help (My Requests + Help Messages)
    if (activePage === "help") {
      const [sos, reps, msgs] = await Promise.all([api("/incidents/sos"), api("/incidents/reports"), api("/messages")]);
      ws.innerHTML = `<div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("sos")} My Requests</h2></div>
          <div class="muted" style="margin-bottom:8px;">Your SOS requests and hazard reports.</div>
          <div class="sub-grid" style="grid-template-columns:1fr;">
            ${sos.map(s => `<div class="mini-card sev-${s.status === "resolved" ? "green" : "red"}"><div class="mini-top"><strong>${esc(s.incident_code)}</strong>${sevPill(s.status)}</div><div class="muted">SOS · ${esc(s.location_label || "")}</div></div>`).join("") || ""}
            ${reps.slice(0, 6).map(r => `<div class="mini-card sev-${bandKey(r.severity)}"><div class="mini-top"><strong>${esc(r.title)}</strong>${sevPill(r.moderation_status)}</div><div class="muted">Report · ${esc(r.location_label || "")}</div></div>`).join("") || ""}
            ${(!sos.length && !reps.length) ? "<div class='muted'>No requests yet.</div>" : ""}
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("message")} Help Messages</h2></div>
          <form onsubmit="sendMsg(event)" style="margin-bottom:10px;">
            <div class="grid-3" style="gap:8px;">
              <div><label>Recipient</label><select id="m-to"><option value="all_authorities">All Authorities</option><option value="responders">Responders</option><option value="police">Police</option><option value="hospital">Hospital</option></select></div>
              <div><label>Hazard</label><select id="m-haz"><option value="flood">Flood</option><option value="landslide">Landslide</option><option value="motorcycle_crash">Road Crash</option></select></div>
              <div><label>Urgency</label><select id="m-urg"><option value="emergency">Emergency</option><option value="urgent" selected>Urgent</option><option value="normal">Normal</option></select></div>
            </div>
            <label>Message</label><textarea id="m-txt" rows="3" required minlength="3" placeholder="Describe what help you need"></textarea>
            <button class="btn btn-teal" type="submit" style="width:100%;">Send Message</button>
          </form>
          <div class="sub-grid" style="grid-template-columns:1fr;">${msgs.slice(0, 10).map(m => `<div class="mini-card sev-${m.urgency === "emergency" ? "red" : "amber"}">
            <div class="mini-top"><strong>${esc(m.sender_name || "System")}</strong>${sevPill(m.status)}</div>
            <div style="font-size:12px;margin:4px 0;">${esc(m.message_text)}</div>
            <div class="muted">${esc(m.hazard_type || "")} · ${esc(m.urgency || "")}</div>
          </div>`).join("") || "<div class='muted'>No messages yet.</div>"}</div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "safe_locations") {
      const facs = await api("/facilities");
      ws.innerHTML = `<div class="panel">
        <div class="panel-head"><h2 class="panel-title">${ico("shelter")} Safe Locations — Hospitals, Shelters &amp; Police</h2></div>
        <div class="sub-grid">${facs.map(f => {
          const isShelter = f.facility_type === "evacuation_centre";
          const hasCapacity = isShelter && Number.isFinite(Number(f.capacity)) && Number(f.capacity) > 0;
          const bedNote = !isShelter && f.emergency_beds_available != null ? `${f.emergency_beds_available} ER beds available` : "";
          const detail = [labelize(f.facility_type, "Facility"), bedNote || fmtMaybe(f.address, "Address not provided"), f.distance_km != null ? `${f.distance_km} km away` : ""].filter(Boolean).join(" · ");
          return RiskCard({
            title: fmtMaybe(f.name, "Safe location"),
            value: labelize(f.availability_status, "Status unavailable"),
            level: f.availability_status || "unknown",
            icon: isShelter ? "shelter" : "hospital",
            sub: detail,
            meta: `Contact: ${fmtMaybe(f.contact_phone, "Not provided")}`,
            action: hasCapacity
              ? CapacityBar({ label: "Shelter capacity", used: f.current_occupancy, total: f.capacity, level: statusMeta(f.availability_status).key })
              : `<div class="ui-risk-placeholder muted">Capacity data not provided by the API</div>`
          });
        }).join("") || "<div class='muted'>No safe locations available.</div>"}</div>
      </div>`;
      return;
    }

    if (activePage === "rider_bike") {
      const m = currentUser.motorcycle;
      ws.innerHTML = `
        <div id="crash-box" class="countdown-box hidden">
          <strong>SUSPECTED MOTORCYCLE CRASH</strong>
          <div class="countdown-num" id="crash-sec">30s</div>
          <div style="display:flex;gap:8px;justify-content:center;margin-top:8px;">
            <button class="btn" style="background:#fff;color:#B91C1C;" onclick="cancelCrash()">I AM SAFE — CANCEL</button>
            <button class="btn btn-navy" onclick="confirmCrash()">Send Help Now</button>
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("crash")} Motorcycle &amp; 30s IMU Crash Protection</h2></div>
          <form onsubmit="saveBike(event)">
            <div class="grid-2" style="gap:8px;">
              <div><label>Plate Number</label><input id="bk-plate" required value="${esc(m?.plate_number || "")}" placeholder="UFD 418K" /></div>
              <div><label>Make &amp; Model</label><input id="bk-model" required value="${esc(m?.make_model || "")}" placeholder="Bajaj Boxer BM150" /></div>
            </div>
            <div class="grid-3" style="gap:8px;">
              <div><label>Stage</label><input id="bk-stage" value="${esc(m?.sacco_stage || "")}" /></div>
              <div><label>IMU Device ID</label><input id="bk-dev" value="${esc(m?.crash_device_id || "EG-IMU-01")}" /></div>
              <div><label>Cancel Window (sec)</label><input id="bk-win" type="number" min="10" max="120" value="${m?.cancel_window_seconds || 30}" /></div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button class="btn btn-teal" type="submit">Save Bike Profile</button>
              <button class="btn btn-red" type="button" onclick="triggerCrashTest()">Test 30s Crash Workflow</button>
            </div>
          </form>
        </div>`;
      return;
    }

    if (activePage === "messages") {
      const msgs = await api("/messages");
      const canReply = ["emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin"].includes(currentUser.role);
      ws.innerHTML = `<div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("message")} Send Emergency / Help Message</h2></div>
          <form onsubmit="sendMsg(event)">
            <div class="grid-3" style="gap:8px;">
              <div><label>Recipient</label><select id="m-to"><option value="all_authorities">All Authorities</option><option value="responders">Responders</option><option value="police">Police</option><option value="hospital">Hospital</option></select></div>
              <div><label>Hazard</label><select id="m-haz"><option value="flood">Flood</option><option value="landslide">Landslide</option><option value="motorcycle_crash">Road Crash</option></select></div>
              <div><label>Urgency</label><select id="m-urg"><option value="emergency">Emergency</option><option value="urgent" selected>Urgent</option><option value="normal">Normal</option></select></div>
            </div>
            <label>Message</label><textarea id="m-txt" rows="3" required minlength="3"></textarea>
            <button class="btn btn-teal" type="submit" style="width:100%;">Send Message</button>
          </form>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("message")} Messages &amp; Replies</h2></div>
          <div class="sub-grid" style="grid-template-columns:1fr;">${msgs.map(m => `<div class="mini-card sev-${m.urgency === "emergency" ? "red" : "amber"}">
            <div class="mini-top"><strong>${esc(m.sender_name)}</strong>${sevPill(m.urgency)}</div>
            <div>${esc(m.message)}</div>
            ${m.reply_text ? `<div class="muted"><strong>Reply (${esc(m.replied_by_name || "Authority")}):</strong> ${esc(m.reply_text)}</div>` : ""}
            ${canReply ? `<div style="display:flex;gap:5px;"><input id="rep-${m.id}" style="margin:0;" placeholder="Reply…" /><button class="btn btn-sm btn-teal" onclick="replyMsg('${m.id}')">Send</button></div>` : ""}
          </div>`).join("") || "<div class='muted'>No messages yet.</div>"}</div>
        </div>
      </div>`;
      return;
    }

    if (activePage === "profile") {
      const contacts = await api("/users/me/emergency-contacts");
      const cc = document.getElementById("country-select")?.value || "UG";
      const langs = COUNTRY_LANGS[cc] || COUNTRY_LANGS.UG;
      ws.innerHTML = `<div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("profile")} Profile &amp; Language</h2></div>
          <form onsubmit="saveProfile(event)">
            <label>Full Name</label><input id="p-name" required value="${esc(currentUser.profile?.full_name || "")}" />
            <label>Community / Area</label><input id="p-comm" value="${esc(currentUser.profile?.community_name || "")}" />
            <label>Preferred Language</label>
            <select id="p-lang">${langs.map(([c, n]) => `<option value="${c}" ${c === currentUser.profile?.preferred_language ? "selected" : ""}>${esc(n)}</option>`).join("")}</select>
            <button class="btn btn-teal" type="submit">Save Profile</button>
          </form>
        </div>
        <div class="panel">
          <div class="panel-head"><h2 class="panel-title">${ico("sos")} Family &amp; Emergency Contacts</h2></div>
          <form onsubmit="addContact(event)">
            <div class="grid-3" style="gap:6px;">
              <div><label>Name</label><input id="c-name" required /></div>
              <div><label>Relation</label><input id="c-rel" required placeholder="Family" /></div>
              <div><label>Phone</label><input id="c-phone" required placeholder="+2567..." /></div>
            </div>
            <button class="btn btn-sm btn-teal" type="submit">Add Contact</button>
          </form>
          <div class="sub-grid" style="grid-template-columns:1fr;margin-top:10px;">${contacts.map(c => `<div class="mini-card">
            <div class="mini-top"><strong>${esc(c.name)} (${esc(c.relationship_label)})</strong><button class="btn btn-sm" onclick="delContact('${c.id}')">Remove</button></div>
            <div class="muted">${esc(c.phone_number)}</div>
          </div>`).join("") || "<div class='muted'>No contacts added yet.</div>"}</div>
        </div>
      </div>`;
      return;
    }
  } catch (err) {
    ws.innerHTML = `<div class="panel"><strong style="color:var(--red);">Error loading view:</strong> ${esc(err.message)}</div>`;
  }
}

function renderHealthCasesTable(cases) {
  if (!cases || !cases.length) return `<div class="muted">No active Flood, Landslide, or Road Crash casualties right now.</div>`;
  return `<div class="table-wrap"><table>
    <thead><tr><th>Case ID</th><th>Hazard</th><th>Casualties</th><th>Location</th><th>Severity</th><th>Status</th></tr></thead>
    <tbody>${cases.map(c => `<tr>
      <td><code>${esc(c.incident_code)}</code></td>
      <td><strong>${esc(c.hazard_type.replace(/_/g, " ").toUpperCase())}</strong></td>
      <td>${c.casualties_estimate}</td>
      <td>${esc(c.location_label || "GPS")}</td>
      <td>${sevPill(c.severity)}</td>
      <td>${esc(c.status)}</td>
    </tr>`).join("")}</tbody>
  </table></div>`;
}

// ---- Slide-Over Incident Detail Drawer & Real Actions ----
window.openIncidentDrawer = async (kind, id) => {
  document.getElementById("detail-drawer").classList.remove("hidden");
  document.getElementById("drawer-backdrop").classList.remove("hidden");
  const body = document.getElementById("drawer-body");
  body.innerHTML = "<div class='muted'>Loading details…</div>";
  try {
    const d = await api(`/ops/incidents/${kind}/${id}`);
    document.getElementById("drawer-title").textContent = `${d.code} · ${d.title}`;
    document.getElementById("drawer-sub").textContent = `${d.location || "GPS"} · ${new Date(d.created_at).toLocaleString()}`;
    const canAct = ["system_admin", "district_admin", "police_officer", "emergency_responder"].includes(currentUser.role);
    body.innerHTML = `
      <div class="drawer-sec">
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px;">${sevPill(d.severity)} ${sevPill(d.status)} <span class="pill pill-teal">${esc(String(d.hazard).replace(/_/g, " "))}</span></div>
        <div>${esc(d.description || "No description provided.")}</div>
      </div>
      <div class="drawer-sec">
        <strong>Location &amp; Response</strong>
        <div class="muted" style="margin-top:4px;">GPS: ${Number(d.lat).toFixed(4)}°N, ${Number(d.lng).toFixed(4)}°E · Unit: <strong>${esc(d.assigned_unit)}</strong> · Hospital: <strong>${esc(d.receiving_hospital)}</strong></div>
      </div>
      ${canAct ? `<div class="drawer-sec">
        <strong>Actions</strong>
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;">
          ${kind === "report" ? `<button class="btn btn-sm btn-teal" onclick="doIncAction('${kind}','${id}','verify')">Verify</button><button class="btn btn-sm" onclick="doIncAction('${kind}','${id}','reject')">Reject</button>` : ""}
          <button class="btn btn-sm btn-red" onclick="doIncAction('${kind}','${id}','escalate')">Escalate</button>
          ${kind === "emergency" ? `<button class="btn btn-sm btn-navy" onclick="doIncAction('${kind}','${id}','dispatch')">Dispatch</button>` : ""}
          <button class="btn btn-sm btn-teal" onclick="doIncAction('${kind}','${id}','resolve')">Resolve</button>
        </div>
      </div>` : ""}
      <div class="drawer-sec">
        <strong>Timeline</strong>
        ${(d.timeline || []).map(x => `<div class="muted" style="font-size:11.5px;">• ${esc(x.status)} — ${x.at ? new Date(x.at).toLocaleTimeString() : ""}</div>`).join("") || "<div class='muted'>Initial record.</div>"}
      </div>
      <div class="drawer-sec">
        <strong>Audit Trail</strong>
        ${(d.audit_history || []).map(x => `<div class="muted" style="font-size:11px;"><code>${esc(x.action)}</code> (${esc(x.actor_role)}) · ${new Date(x.at).toLocaleTimeString()}</div>`).join("") || "<div class='muted'>Creation logged.</div>"}
      </div>`;
  } catch (err) { body.innerHTML = `<div style="color:var(--red);">${esc(err.message)}</div>`; }
};
window.closeDetailDrawer = () => {
  document.getElementById("detail-drawer").classList.add("hidden");
  document.getElementById("drawer-backdrop").classList.add("hidden");
};
window.doIncAction = async (kind, id, action) => {
  try {
    await api(`/ops/incidents/${kind}/${id}/action`, { method: "POST", body: JSON.stringify({ action }) });
    toast("Incident Updated", `Action '${action}' recorded.`);
    await openIncidentDrawer(kind, id);
    await renderActivePage();
  } catch (err) { alert(err.message); }
};

// ---- All Interactive Action Handlers ----
window.runGlobalSearch = () => {
  globalSearchQuery = document.getElementById("global-search")?.value?.trim() || "";
  if (allowedPages.has("incidents")) navigate("incidents"); else navigate(Array.from(allowedPages)[0]);
};
window.filterIncidents = async () => {
  const haz = encodeURIComponent(document.getElementById("f-haz")?.value || "");
  const sev = encodeURIComponent(document.getElementById("f-sev")?.value || "");
  const q = encodeURIComponent(globalSearchQuery || "");
  const rows = await api(`/ops/incidents?q=${q}&hazard=${haz}&severity=${sev}`);
  const box = document.getElementById("inc-table-box");
  if (box) box.innerHTML = renderIncidentsTable(rows, 40);
};
window.quickReport = (cat) => { window._presetReportCat = cat; navigate("report_hazard"); };
window.captureSosGps = () => {
  const status = document.getElementById("modal-sos-gps");
  if (!navigator.geolocation) {
    if (status) status.textContent = "GPS unavailable on this device — enter coordinates manually.";
    return;
  }
  if (status) status.textContent = "Locating your GPS…";
  navigator.geolocation.getCurrentPosition(
    p => {
      const lat = document.getElementById("modal-sos-lat");
      const lng = document.getElementById("modal-sos-lng");
      if (lat) lat.value = p.coords.latitude.toFixed(5);
      if (lng) lng.value = p.coords.longitude.toFixed(5);
      if (status) status.textContent = `GPS locked ±${Math.round(p.coords.accuracy)}m — sent with your SOS`;
    },
    () => { if (status) status.textContent = "GPS unavailable — check permissions and enter coordinates manually."; },
    { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 },
  );
};
window.openSosModal = () => {
  document.getElementById("sos-modal").classList.remove("hidden");
  document.getElementById("sos-backdrop").classList.remove("hidden");
  window.captureSosGps();
};
window.closeSosModal = () => { document.getElementById("sos-modal").classList.add("hidden"); document.getElementById("sos-backdrop").classList.add("hidden"); };
window.confirmSosModal = async () => {
  try {
    const r = await api("/incidents/sos", { method: "POST", body: JSON.stringify({
      incident_type: document.getElementById("modal-sos-type").value, severity: "critical",
      lat: parseFloat(document.getElementById("modal-sos-lat").value), lng: parseFloat(document.getElementById("modal-sos-lng").value),
      location_label: document.getElementById("modal-sos-loc").value.trim() || "GPS Emergency",
    }) });
    closeSosModal();
    toast("SOS Submitted", `Tracking ID: ${r.incident_code} (${r.status.toUpperCase()})`, true);
    renderActivePage();
  } catch (err) { alert(err.message); }
};
window.submitSos = async (e) => {
  e.preventDefault();
  try {
    const r = await api("/incidents/sos", { method: "POST", body: JSON.stringify({
      incident_type: document.getElementById("s-type").value, severity: "critical",
      lat: parseFloat(document.getElementById("s-lat").value), lng: parseFloat(document.getElementById("s-lng").value),
      location_label: document.getElementById("s-loc").value.trim() || undefined,
      description: document.getElementById("s-desc").value.trim() || undefined,
    }) });
    toast("SOS Submitted", `Reference: ${r.incident_code}`, true);
    renderActivePage();
  } catch (err) { alert(err.message); }
};
window.cancelSos = async (id) => { await api(`/incidents/sos/${id}/cancel`, { method: "POST" }); toast("SOS Cancelled", "Emergency cancelled."); renderActivePage(); };
window.submitReport = async (e) => {
  e.preventDefault();
  try {
    await api("/incidents/reports", { method: "POST", body: JSON.stringify({
      category: document.getElementById("r-cat").value, severity: document.getElementById("r-sev").value,
      title: document.getElementById("r-title").value.trim(), description: document.getElementById("r-desc").value.trim(),
      location_label: document.getElementById("r-loc").value.trim(),
      lat: parseFloat(document.getElementById("r-lat").value), lng: parseFloat(document.getElementById("r-lng").value),
    }) });
    toast("Report Submitted", "Authorities notified automatically.");
    renderActivePage();
  } catch (err) { alert(err.message); }
};
window.ackAlert = async (id) => { await api(`/alerts/${id}/acknowledge`, { method: "POST", body: JSON.stringify({ status: "safe" }) }); toast("Acknowledged", "Marked safe."); renderActivePage(); };
window.expireAlert = async (id) => { await api(`/admin/alerts/${id}/status`, { method: "PATCH", body: JSON.stringify({ status: "expired" }) }); renderActivePage(); };
window.publishAlert = async (e) => {
  e.preventDefault();
  try {
    await api("/alerts/publish", { method: "POST", body: JSON.stringify({
      category: document.getElementById("pa-cat").value, risk_level: document.getElementById("pa-risk").value,
      title: document.getElementById("pa-title").value.trim(), message: document.getElementById("pa-msg").value.trim(),
      instructions: document.getElementById("pa-inst").value.trim(), affected_locations: ["Rwenzori Region"], channels: ["push", "in_app", "siren"],
    }) });
    toast("Warning Broadcast", "Delivered to active accounts.");
    renderActivePage();
  } catch (err) { alert(err.message); }
};
window.setResponderDuty = async (st) => {
  try { const r = await api("/ops/responders/me/availability", { method: "PATCH", body: JSON.stringify({ availability_status: st }) }); toast("Duty Status", `${r.call_sign}: ${st.toUpperCase()}`); renderActivePage(); }
  catch (err) { alert(err.message); }
};
window.setAssignStatus = async (id, st) => { await api(`/responders/assignments/${id}/status`, { method: "PATCH", body: JSON.stringify({ status: st }) }); toast("Mission Updated", `Status: ${st}`); renderActivePage(); };
window.setPoliceStatus = async (id, st) => { await api(`/ops/police/units/${id}`, { method: "PATCH", body: JSON.stringify({ availability_status: st }) }); renderActivePage(); };
window.allocRes = async (id, delta) => { try { await api(`/ops/district/resources/${id}/allocate`, { method: "PATCH", body: JSON.stringify({ allocate_delta: delta }) }); renderActivePage(); } catch (e) { alert(e.message); } };
window.saveHospitalBeds = async (id) => {
  await api(`/facilities/${id}/availability`, { method: "PATCH", body: JSON.stringify({
    availability_status: document.getElementById(`hst-${id}`).value,
    emergency_beds_available: parseInt(document.getElementById(`beds-${id}`).value, 10) || 0, ambulance_available: true,
  }) });
  toast("ER Capacity Updated", "Hospital bed status synced.");
  renderActivePage();
};
window.updateAmbulance = async (id, st, haz) => {
  try { await api(`/ops/health/ambulances/${id}`, { method: "PATCH", body: JSON.stringify({ availability_status: st, current_hazard_type: haz }) }); renderActivePage(); }
  catch (err) { alert(err.message); }
};
window.submitReferral = async (e) => {
  e.preventDefault();
  try {
    const r = await api("/ops/health/referrals", { method: "POST", body: JSON.stringify({
      patient_ref: document.getElementById("ref-pat").value.trim(), hazard_type: document.getElementById("ref-haz").value,
      referring_facility: document.getElementById("ref-from").value.trim(), receiving_facility: document.getElementById("ref-to").value.trim(),
      medical_requirement: document.getElementById("ref-req").value.trim(), priority: "critical",
    }) });
    toast("Referral Created", `${r.referral_code} (${r.hazard_type})`);
    renderActivePage();
  } catch (err) { alert(err.message); }
};
window.updateSimFields = () => {
  const h = document.getElementById("sim-haz")?.value || "flood";
  document.getElementById("sim-f-flood")?.classList.toggle("hidden", !["flood", "severe_weather"].includes(h));
  document.getElementById("sim-f-ls")?.classList.toggle("hidden", h !== "landslide");
  document.getElementById("sim-f-cr")?.classList.toggle("hidden", h !== "road_crash");
};
window.runParamSim = async (e) => {
  e.preventDefault();
  try {
    const res = await api("/ops/simulations/run", { method: "POST", body: JSON.stringify({
      title: document.getElementById("sim-title").value.trim(), hazard_type: document.getElementById("sim-haz").value,
      location_name: document.getElementById("sim-loc").value.trim(), population_exposure: parseInt(document.getElementById("sim-pop").value, 10) || 1000,
      river_level_m: parseFloat(document.getElementById("sim-lvl").value), rainfall_mm_h: parseFloat(document.getElementById("sim-rain").value),
      soil_moisture_pct: parseFloat(document.getElementById("sim-ls-sm").value || document.getElementById("sim-soil").value),
      ground_tilt_deg: parseFloat(document.getElementById("sim-ls-tilt").value), peak_g_force: parseFloat(document.getElementById("sim-cr-g").value),
      tilt_angle_deg: parseFloat(document.getElementById("sim-cr-tilt").value), speed_drop_kmh: parseFloat(document.getElementById("sim-cr-spd").value),
      save_simulation: true,
    }) });
    const r = res.results;
    document.getElementById("sim-result").innerHTML = `<div class="mini-card sev-${bandKey(r.color_band)}">
      <div class="mini-top"><strong>${esc(res.title)}</strong>${sevPill(r.warning_level)}</div>
      <div>${esc(r.predicted_impact)}</div>
      <div class="muted">Resources: ${(r.required_resources || []).join(" · ")}</div>
    </div>`;
    toast("Simulation Saved", res.title);
  } catch (err) { alert(err.message); }
};
window.exportCsv = async () => {
  try {
    const res = await fetch(`${API}/ops/reports/export.csv`, { headers: { Authorization: `Bearer ${token}` } });
    if (!res.ok) throw new Error("Export failed");
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement("a"); a.href = url; a.download = "earlyguard_report.csv"; a.click(); URL.revokeObjectURL(url);
    toast("Export Complete", "earlyguard_report.csv downloaded.");
  } catch (err) { alert(err.message); }
};
window.createStaff = async (e) => {
  e.preventDefault();
  try {
    await api("/admin/users/create-staff", { method: "POST", body: JSON.stringify({
      full_name: document.getElementById("cs-name").value.trim(), username: document.getElementById("cs-user").value.trim(),
      role_name: document.getElementById("cs-role").value, email: document.getElementById("cs-email").value.trim(),
      phone_number: document.getElementById("cs-phone").value.trim(), password: document.getElementById("cs-pw").value,
    }) });
    toast("Account Created", "Staff user provisioned.");
    renderActivePage();
  } catch (err) { alert(err.message); }
};
window.changeRole = async (id, role_name, is_active) => { await api(`/admin/users/${id}/role`, { method: "PATCH", body: JSON.stringify({ role_name, is_active }) }); renderActivePage(); };
window.saveBike = async (e) => {
  e.preventDefault();
  try {
    currentUser.motorcycle = await api("/users/me/motorcycle", { method: "PUT", body: JSON.stringify({
      plate_number: document.getElementById("bk-plate").value.trim(), make_model: document.getElementById("bk-model").value.trim(),
      sacco_stage: document.getElementById("bk-stage").value.trim() || undefined, crash_device_id: document.getElementById("bk-dev").value.trim() || undefined,
      cancel_window_seconds: parseInt(document.getElementById("bk-win").value, 10) || 30,
    }) });
    toast("Bike Saved", "IMU crash protection configured.");
  } catch (err) { alert(err.message); }
};
window.triggerCrashTest = async () => {
  try {
    const r = await api("/crashes/events/suspect", { method: "POST", body: JSON.stringify({
      source_type: "simulated_crash", lat: 0.391, lng: 30.205, peak_g_force: 6.4, tilt_angle_deg: 76, speed_drop_kmh: 40, cancel_window_seconds: 30, is_simulated: true,
    }) });
    if (!r.event) return toast("Not a Crash", "Below threshold.");
    activeCrashId = r.event.id; crashSec = r.event.cancel_window_seconds || 30;
    document.getElementById("crash-box")?.classList.remove("hidden");
    clearInterval(crashTimer);
    crashTimer = setInterval(() => {
      crashSec--;
      const el = document.getElementById("crash-sec"); if (el) el.textContent = `${crashSec}s`;
      if (crashSec <= 0) { clearInterval(crashTimer); confirmCrash(); }
    }, 1000);
  } catch (err) { alert(err.message); }
};
window.cancelCrash = async () => { clearInterval(crashTimer); if (activeCrashId) await api(`/crashes/events/${activeCrashId}/cancel`, { method: "POST" }); activeCrashId = null; document.getElementById("crash-box")?.classList.add("hidden"); toast("Alarm Cancelled", "Rider confirmed safe."); };
window.confirmCrash = async () => { clearInterval(crashTimer); if (!activeCrashId) return; const r = await api(`/crashes/events/${activeCrashId}/confirm`, { method: "POST" }); activeCrashId = null; document.getElementById("crash-box")?.classList.add("hidden"); toast("Crash Escalated", `Incident ${r.incident_code} dispatched.`, true); };
window.sendMsg = async (e) => {
  e.preventDefault();
  await api("/messages", { method: "POST", body: JSON.stringify({ recipient_group: document.getElementById("m-to").value, hazard_type: document.getElementById("m-haz").value, urgency: document.getElementById("m-urg").value, message: document.getElementById("m-txt").value.trim() }) });
  toast("Message Sent", "Authorities notified.");
  renderActivePage();
};
window.replyMsg = async (id) => { const txt = document.getElementById(`rep-${id}`)?.value?.trim(); if (!txt) return; await api(`/messages/${id}/reply`, { method: "POST", body: JSON.stringify({ reply_text: txt }) }); renderActivePage(); };
window.saveProfile = async (e) => {
  e.preventDefault();
  currentUser = await api("/users/me/profile", { method: "PATCH", body: JSON.stringify({ full_name: document.getElementById("p-name").value.trim(), community_name: document.getElementById("p-comm").value.trim(), preferred_language: document.getElementById("p-lang").value }) });
  document.getElementById("lang-select").value = currentUser.profile.preferred_language;
  applyI18n();
  toast("Profile Saved", "Preferences updated.");
};
window.addContact = async (e) => { e.preventDefault(); await api("/users/me/emergency-contacts", { method: "POST", body: JSON.stringify({ name: document.getElementById("c-name").value.trim(), relationship_label: document.getElementById("c-rel").value.trim(), phone_number: document.getElementById("c-phone").value.trim() }) }); renderActivePage(); };
window.delContact = async (id) => { await api(`/users/me/emergency-contacts/${id}`, { method: "DELETE" }); renderActivePage(); };
window.lockGps = (latId, lngId) => {
  if (!navigator.geolocation) return;
  navigator.geolocation.getCurrentPosition(p => { document.getElementById(latId).value = p.coords.latitude.toFixed(5); document.getElementById(lngId).value = p.coords.longitude.toFixed(5); toast("GPS Locked", `±${Math.round(p.coords.accuracy)}m`); });
};

// ---- Notifications, Auth, Shell & WebSocket ----
window.toggleNotifDrawer = () => { const d = document.getElementById("notif-drawer"); d.classList.toggle("hidden"); if (!d.classList.contains("hidden")) loadNotifs(); };
async function loadNotifs() {
  if (!token) return;
  try {
    const d = await api("/notifications");
    const b = document.getElementById("notif-badge");
    if (d.unread_count > 0) { b.textContent = d.unread_count > 99 ? "99+" : d.unread_count; b.classList.remove("hidden"); } else b.classList.add("hidden");
    document.getElementById("notif-list").innerHTML = (d.items || []).slice(0, 20).map(n => `<div style="padding:7px 0;border-bottom:1px solid var(--border);">
      <strong>${esc(n.title)}</strong><div class="muted" style="font-size:11.5px;">${esc(n.body)}</div>
    </div>`).join("") || "<div class='muted'>No notifications.</div>";
  } catch {}
}
window.markAllRead = async () => { await api("/notifications/read-all", { method: "POST" }); loadNotifs(); };
window.toggleMobileMenu = () => { document.getElementById("sidebar").classList.toggle("open"); document.getElementById("drawer-mob-bg").classList.toggle("open"); };
window.closeMobileMenu = () => { document.getElementById("sidebar").classList.remove("open"); document.getElementById("drawer-mob-bg").classList.remove("open"); };
window.switchAuthTab = (tab) => { ["login", "register", "recover"].forEach(k => { document.getElementById(`${k}-form`).classList.toggle("hidden", k !== tab); document.getElementById(`tab-btn-${k}`).classList.toggle("active", k === tab); }); };
window.requestRecoveryOtp = async () => {
  try {
    const r = await api("/auth/password/forgot", { method: "POST", body: JSON.stringify({ identifier: document.getElementById("rec-ident").value.trim() }) });
    document.getElementById("rec-otp-info").textContent = r.dev_reset_code ? `Code: ${r.dev_reset_code}` : "Verification code sent.";
    if (r.phone_number) document.getElementById("rec-phone").value = r.phone_number;
    if (r.dev_reset_code) document.getElementById("rec-code").value = r.dev_reset_code;
  } catch (e) { document.getElementById("rec-otp-info").textContent = e.message; }
};

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  document.getElementById("login-error").textContent = "";
  try {
    const d = await api("/auth/login", { method: "POST", body: JSON.stringify({ identifier: document.getElementById("login-id").value.trim(), password: document.getElementById("login-pw").value }) });
    token = d.access_token; localStorage.setItem("eg_token", token); currentUser = d.user;
    await onAuth();
  } catch (err) { document.getElementById("login-error").textContent = err.message; }
});
document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  document.getElementById("reg-error").textContent = "";
  try {
    const d = await api("/auth/register", { method: "POST", body: JSON.stringify({
      full_name: document.getElementById("reg-name").value.trim(), username: document.getElementById("reg-username").value.trim() || undefined,
      role: document.getElementById("reg-role").value, email: document.getElementById("reg-email").value.trim(),
      phone_number: document.getElementById("reg-phone").value.trim(), district_code: document.getElementById("reg-district").value,
      preferred_language: document.getElementById("reg-lang").value, password: document.getElementById("reg-pw").value,
      privacy_accepted: document.getElementById("reg-privacy").checked, location_consent: document.getElementById("reg-loc").checked,
    }) });
    token = d.access_token; localStorage.setItem("eg_token", token); currentUser = d.user;
    await onAuth();
  } catch (err) { document.getElementById("reg-error").textContent = err.message; }
});
document.getElementById("recover-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api("/auth/password/reset", { method: "POST", body: JSON.stringify({ phone_number: document.getElementById("rec-phone").value.trim(), code: document.getElementById("rec-code").value.trim(), new_password: document.getElementById("rec-newpw").value }) });
    document.getElementById("rec-msg").textContent = "Password reset complete. Sign in now.";
  } catch (err) { document.getElementById("rec-msg").textContent = err.message; }
});
document.getElementById("logout-btn").addEventListener("click", () => { token = ""; currentUser = null; localStorage.removeItem("eg_token"); document.getElementById("auth-modal").classList.remove("hidden"); });
document.getElementById("theme-btn").addEventListener("click", () => document.body.classList.toggle("dark"));
document.getElementById("sync-btn").addEventListener("click", () => { loadNotifs(); renderActivePage(); });

function updateConn(on) {
  document.getElementById("conn-dot").className = `dot ${on ? "dot-ok" : "dot-off"}`;
  document.getElementById("conn-text").textContent = window.EARLYGUARD_USE_LOCAL ? "Offline Ready" : (on ? "Online" : "Offline");
}
window.addEventListener("online", () => { updateConn(true); renderActivePage(); });
window.addEventListener("offline", () => updateConn(false));

function connectWS() {
  if (window.EARLYGUARD_USE_LOCAL || location.protocol === "file:") return;
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/events`);
  ws.onmessage = (ev) => {
    try {
      const m = JSON.parse(ev.data);
      if (m.event === "notification.broadcast") toast(m.data?.title || "EarlyGuard Alert", m.data?.message || "System warning issued.", m.data?.risk_level === "critical");
      if (m.event !== "connected") loadNotifs();
    } catch {}
  };
  ws.onclose = () => setTimeout(connectWS, 4000);
}

async function onAuth() {
  document.getElementById("auth-modal").classList.add("hidden");
  document.getElementById("user-name").textContent = currentUser.profile?.full_name || currentUser.username || currentUser.email;
  document.getElementById("user-role-tag").textContent = currentUser.role_display || currentUser.role;
  const cc = currentUser.profile?.country_code || "UG";
  document.getElementById("country-select").value = COUNTRY_LANGS[cc] ? cc : "UG";
  populateLanguages(document.getElementById("country-select").value, currentUser.profile?.preferred_language || "en");
  applyI18n();
  buildNav(currentUser.role);
  await loadNotifs();
}

(async function init() {
  populateLanguages("UG", "en");
  updateConn(navigator.onLine);
  const tick = () => { const el = document.getElementById("live-clock"); if (el) el.textContent = new Date().toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }); };
  tick(); setInterval(tick, 15000);
  connectWS();
  if (token) {
    try { currentUser = await api("/auth/me"); await onAuth(); }
    catch { token = ""; localStorage.removeItem("eg_token"); }
  }
})();
