# Data Management Dashboard Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a two-page Data Management dashboard — a Composition List page and a Composition Detail page — both pulling live metrics from Grafana (0002 dev + 0003 perf), served by a local Python server with 10-minute auto-refresh.

**Architecture:** `compositions.json` holds the curated composition list (UUID, label, Grafana env). The List page (`data-management.html`) queries each composition's Grafana instance for stats and renders an IRIS-styled table matching the governance page. The Detail page (`data-management-detail.html`) reads a `?id=` URL param and shows full metrics with tabs, charts, and countdown refresh. The Python server roots at `C:\Users\AliKhan\` (the parent of `Data\`) so that cross-directory links to `Lookup Table\` and `Business audit\` resolve correctly.

**Tech Stack:** Vanilla HTML/CSS/JS, ECharts 5.4.3, IRIS design tokens, fds-icons font, Python 3 (http.server), Grafana HTTP API (Bearer token + `/api/ds/query`)

---

## File Map

| File | Action | Responsibility |
|------|--------|----------------|
| `Data/compositions.json` | Create | Curated composition list — UUID, label, Grafana env |
| `Data/serve_data.py` | Create | Python HTTP server on port 8098, serves from `C:\Users\AliKhan\` |
| `Data/data-management.html` | **Full rewrite** | Composition List page — new multi-comp table, aggregate stats |
| `Data/data-management-detail.html` | Create | Composition Detail page — preserves all existing chart/query logic |

> **Important:** The existing `data-management.html` is a single-composition Detail page. Its chart builders (`buildDayChart`, `buildMonthChart`, `buildLatencyChart`, `buildFailChart`), `grafanaQuery()`, `getChartColors()`, `switchTab()`, and theme/sidebar toggle logic all belong on the **Detail page**. The List page is a new document. Do not carry the existing charts or SLA tabs into the List page.

---

## Grafana Config (baked into both HTML files)

```javascript
var GRAFANA = {
  '0002': {
    base:  'https://grafana-gbobs-gbusw2-d-0002.us-1-dev.aws.ficosoftware.com',
    token: 'REDACTED_GRAFANA_TOKEN_DEV',
    prom:  'ff0k2565akagwf',
    label: 'Dev'
  },
  '0003': {
    base:  'https://grafana-gbobs-gbusw2-d-0003.us-1-dev.aws.ficosoftware.com',
    token: 'REDACTED_GRAFANA_TOKEN_PERF',
    prom:  'afcdgw0s4bnk0b',
    label: 'Perf'
  }
};
```

**New multi-env grafanaQuery signature** (replaces the single-env version in the existing file):
```javascript
// env = '0002' or '0003' (key into GRAFANA object)
function grafanaQuery(env, expr, from, to, stepMs, maxPts) {
  var g = GRAFANA[env];
  var body = JSON.stringify({
    queries: [{ refId:'A', expr:expr, range:true, instant:false,
      datasource:{type:'prometheus', uid:g.prom},
      intervalMs:stepMs, maxDataPoints:maxPts||60 }],
    from: from, to: to
  });
  return fetch(g.base + '/api/ds/query', {
    method: 'POST',
    headers: { 'Authorization': 'Bearer ' + g.token, 'Content-Type': 'application/json' },
    body: body
  }).then(function(r){ return r.json(); }).then(function(d){
    return ((d.results||{}).A||{}).frames || [];
  });
}
```

---

## Sidebar Link Table (used in both pages)

All hrefs are relative to `Data/` — served at `http://localhost:8098/Data/`.

| Nav item | href |
|---|---|
| FICO Platform logo | `/Data/data-management.html` |
| + Create button | `../Lookup Table/authoring-matching-strategy-v9.html` |
| My Work | `/Data/data-management.html` |
| Dashboard | `../Lookup Table/dashboard-landing-page.html` |
| List Insights | `../Lookup Table/list-insights.html` |
| List Management | `../Lookup Table/iris-tables-summary-v10.html` |
| Business Audit | `../Business audit/platform-governance-v4.html` |
| Data Management | `/Data/data-management.html` (active on both pages) |

> **Note:** `fds-icons.woff2` lives in `Business audit\`. The `@font-face` path from `Data\` is `url("../Business audit/fds-icons.woff2")` — correct and unchanged.

---

## UUID v1 Decode Formula

Given `id = "dply-383f8a6f-437b-11f1-bc07-026fa10c9870"`:

```javascript
function decodeDeployedAge(id) {
  // Strip 'dply-' prefix, split UUID into parts
  var parts = id.replace('dply-','').split('-');
  // UUID v1 layout: time_low-time_mid-time_hi_ver-clock-node
  var timeLow  = parseInt(parts[0], 16);          // 32 bits
  var timeMid  = parseInt(parts[1], 16);          // 16 bits
  var timeHiVer= parseInt(parts[2], 16) & 0x0FFF; // 12 bits (strip version nibble 0x1)
  // Combine into 60-bit UUID timestamp (100-ns intervals since Oct 15, 1582)
  var uuidTs = (timeHiVer * Math.pow(2,48)) + (timeMid * Math.pow(2,32)) + timeLow;
  // Convert to Unix ms: subtract epoch offset, divide by 10000
  var EPOCH_OFFSET = 122192928000000000;
  var unixMs = (uuidTs - EPOCH_OFFSET) / 10000;
  var deployedDate = new Date(unixMs);
  // Return relative age string
  var diffMs   = Date.now() - unixMs;
  var diffDays = Math.floor(diffMs / 86400000);
  if (diffDays === 0) return 'today';
  if (diffDays === 1) return '1 day ago';
  return diffDays + ' days ago';
}
```

Verified: `383f8a6f-437b-11f1` → Apr 29 2026, `a59578e2-48d2-11f1` → May 5 2026.

---

## Task 1: compositions.json

**Files:**
- Create: `C:\Users\AliKhan\Data\compositions.json`

- [ ] **Step 1.1 — Create compositions.json**

```json
[
  {
    "id":      "dply-383f8a6f-437b-11f1-bc07-026fa10c9870",
    "label":   "FeaturePerfEP",
    "grafana": "0002"
  },
  {
    "id":      "dply-a59578e2-48d2-11f1-8963-66a890974380",
    "label":   "BankH",
    "grafana": "0003"
  }
]
```

---

## Task 2: serve_data.py

**Files:**
- Create: `C:\Users\AliKhan\Data\serve_data.py`

> Server roots at `C:\Users\AliKhan\` (parent of `Data\`) so that `../Lookup Table/` and `../Business audit/` paths resolve correctly over HTTP. Pages are accessed at `http://localhost:8098/Data/data-management.html`.

- [ ] **Step 2.1 — Create serve_data.py**

```python
#!/usr/bin/env python3
"""
serve_data.py — Local HTTP server for Data Management dashboard
Usage:  python serve_data.py
Opens:  http://localhost:8098/Data/data-management.html
Serves: C:\\Users\\AliKhan\\  (parent dir — cross-links to Lookup Table and Business audit work)
"""
import http.server, socketserver, os, webbrowser, threading, time

PORT    = 8098
# Serve from parent directory so ../Lookup Table/ and ../Business audit/ resolve
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT    = os.path.dirname(SCRIPT_DIR)   # C:\Users\AliKhan\
TARGET  = f'http://localhost:{PORT}/Data/data-management.html'

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)
    def log_message(self, fmt, *args):
        pass  # silence request noise

def open_browser():
    time.sleep(0.8)
    webbrowser.open(TARGET)

print(f'[serve_data] Serving {ROOT}')
print(f'[serve_data] {TARGET}')
print(f'[serve_data] Ctrl+C to stop')

threading.Thread(target=open_browser, daemon=True).start()
with socketserver.TCPServer(('', PORT), Handler) as httpd:
    httpd.serve_forever()
```

- [ ] **Step 2.2 — Verify server starts**

```bash
cd "C:/Users/AliKhan/Data"
python serve_data.py
# Expected: browser opens at http://localhost:8098/Data/data-management.html
# Ctrl+C to stop
```

---

## Task 3: data-management.html (Composition List page — full rewrite)

**Files:**
- Rewrite: `C:\Users\AliKhan\Data\data-management.html`

> This is a full rewrite. The existing file is a single-composition Detail page — do NOT carry its tab panels, chart divs, or ECharts logic here. Those belong in Task 4 (detail page). Only the sidebar CSS/HTML, IRIS tokens, theme toggle, and sidebar collapse logic are reused here.

**What this page does:**
1. On load: `fetch('/Data/compositions.json')` from server; fall back to embedded `COMPOSITIONS` array if fetch fails
2. For each composition: fire Grafana query to its `grafana` env instance for 30-day stats
3. Render IRIS-styled list table (matching governance page exactly)
4. Auto-refresh every 10 min; show "Updated X min ago" timestamp in header

**Grafana queries per composition (all in parallel via Promise.all):**
```javascript
// For each comp = { id, label, grafana }:
var NS = comp.id;
var env = comp.grafana;
Promise.all([
  // [0] Total tx 30d
  grafanaQuery(env, 'sum(increase(nsa_comp_transactions{k8s_namespace_name=~"'+NS+'"}[30d]))',
    'now-30d','now', 86400000, 31),
  // [1] Total failures 30d
  grafanaQuery(env, 'sum(increase(nsa_comp_transactions_failed{k8s_namespace_name=~"'+NS+'"}[30d]))',
    'now-30d','now', 86400000, 31),
  // [2] 7-day daily sparkline
  grafanaQuery(env, 'increase(nsa_comp_transactions{k8s_namespace_name=~"'+NS+'"}[1d])',
    'now-7d','now', 86400000, 8)
])
```

**Derived fields:**
- `totalTx` = sum of last value from query[0]
- `totalFail` = sum of last value from query[1]
- `successRate` = totalTx > 0 ? ((totalTx - totalFail) / totalTx * 100).toFixed(1) + '%' : '—'
- `sparkValues` = daily values from query[2] (7 bars, CSS div-based — NOT ECharts)
- `status` = any sparkValue > 0 ? 'active' : 'idle'
- `latestTx` = last non-zero sparkValue
- `peakDay` = day with max sparkValue (format as "May 3")
- `deployedAge` = `decodeDeployedAge(comp.id)`

**CSS sparkline (div-based, not ECharts):**
```javascript
function buildSparkline(values) {
  var max = Math.max.apply(null, values.filter(function(v){return v>0;})) || 1;
  return values.map(function(v) {
    var h = v > 0 ? Math.max(2, Math.round((v / max) * 16)) : 2;
    var cls = (v === max && v > 0) ? 'spark-bar hi' : 'spark-bar';
    var op  = (v === 0) ? 'opacity:.18;' : '';
    return '<div class="'+cls+'" style="height:'+h+'px;'+op+'"></div>';
  }).join('');
}
```

**Table structure:** Uses `list-table` class matching governance. Columns:
`expand-toggle | Composition ID (link to detail) | Total Tx | Latest | Peak | Success Rate | Trend (7d) | Deployed | Status`

**Expand row content:** Full UUID (monospace), Grafana env badge (Dev/Perf), "→ Open detail view" link.

**Detail link:** `href="/Data/data-management-detail.html?id=COMP_ID"`

**Aggregate stat pills** (computed after all compositions load):
- Compositions: count, "X active"
- Total Transactions: sum, "↑/↓ X% vs prev" (compare 30d vs 60-30d period)
- Avg Success Rate
- Total Failures

**Collapsible nav groups:** "Your Work" and "Compositions" start collapsed. Add `data-collapsed="true"` to their group divs; clicking the label calls `toggleGroup(el)` which toggles visibility of sibling `.nav-item` elements and rotates a `▾/▸` indicator in the label.

**Auto-refresh:** `setInterval(doRefresh, 10*60*1000)`. Update "Updated X ago" label every 30s via a separate `setInterval`.

- [ ] **Step 3.1 — Write data-management.html**

Full page implementing everything above. Sidebar HTML from the link table above. Use governance CSS tokens verbatim.

- [ ] **Step 3.2 — Start server and verify in browser**

```bash
python serve_data.py
```

Open `http://localhost:8098/Data/data-management.html` and check:
- Both compositions appear
- Stats populate from Grafana (may show `—` if network unreachable)
- Sidebar icons render with fds-icons
- "Your Work" and "Compositions" nav groups are collapsed by default
- Filter pills (All/Active/Idle) filter the table
- Expand row shows full UUID, env badge, detail link
- Theme toggle switches light/dark
- Sidebar collapses to icon-only mode

---

## Task 4: data-management-detail.html (Composition Detail page)

**Files:**
- Create: `C:\Users\AliKhan\Data\data-management-detail.html`

> Base this on the **existing** `data-management.html` (before the Task 3 rewrite). That file contains all the chart builders, Grafana query logic, tab switching, SLA, Unprocessed, and theme/sidebar toggle needed here. The key changes are: (1) multi-env `grafanaQuery`, (2) read composition from URL param + `compositions.json`, (3) countdown timer, (4) back link in header.

**On load:**
```javascript
var params = new URLSearchParams(window.location.search);
var compId = params.get('id'); // e.g. "dply-383f8a6f-..."

// Try server, fall back to embedded
fetch('/Data/compositions.json')
  .then(function(r){ return r.json(); })
  .catch(function(){ return COMPOSITIONS; })
  .then(function(comps) {
    var comp = comps.find(function(c){ return c.id === compId; }) || comps[0];
    NS  = comp.id;
    ENV = comp.grafana;
    document.getElementById('pageLabel').textContent = comp.label;
    doRefresh();
    startAutoRefresh();
  });
```

**Header changes vs existing:**
- Breadcrumb: `Govern / Data Management / <label>` where label is set via `id="pageLabel"`
- Back link: `← Data Management` linking to `/Data/data-management.html`
- Right side (header-actions): "Updated X ago" (id=`refreshAgo`) + "Next in M:SS" teal (id=`refreshNext`) + date dropdown + Refresh button

**Countdown logic:**
```javascript
var REFRESH_MS = 10 * 60 * 1000;
var _lastRefresh = Date.now();

function startAutoRefresh() {
  setInterval(function() {
    var elapsed   = Date.now() - _lastRefresh;
    var remaining = REFRESH_MS - elapsed;
    if (remaining <= 0) { doRefresh(); return; }
    var m = Math.floor(remaining / 60000);
    var s = Math.floor((remaining % 60000) / 1000);
    document.getElementById('refreshNext').textContent =
      'Next in ' + m + ':' + (s < 10 ? '0' : '') + s;
    var agoSec = Math.floor(elapsed / 1000);
    document.getElementById('refreshAgo').textContent =
      'Updated ' + (agoSec < 60 ? agoSec + 's' : Math.floor(agoSec/60) + ' min') + ' ago';
  }, 1000);
}

// In doRefresh(), after data loads successfully:
_lastRefresh = Date.now();
```

**Stat pill improvements:** Add change indicator below each pill value:
- Compare current period value vs same-length previous period
- Show `↑ 12% vs prev` (green) or `↓ 3% vs prev` (red) in `.stat-pill-change`

**Everything else** (tabs, charts, SLA, Unprocessed) is identical to the existing `data-management.html` logic — just swap in the new multi-env `grafanaQuery(env, ...)` signature throughout.

- [ ] **Step 4.1 — Write data-management-detail.html**

Adapting existing `data-management.html` as base. Add: multi-env grafanaQuery, URL param read, compositions.json fetch, countdown, back link, breadcrumb label, stat pill change indicators.

- [ ] **Step 4.2 — Verify navigation flow**

1. On list page, click a composition ID link
2. Detail page loads: breadcrumb shows label, back link present
3. Charts render, countdown ticks (Next in 9:59, 9:58…)
4. Refresh button resets countdown to 10:00
5. Back link returns to list
6. Works for both compositions (0002 + 0003)

---

## Task 5: Final verification

- [ ] **Step 5.1 — End-to-end smoke test**

```
python Data/serve_data.py
```

| Check | Expected |
|---|---|
| List page loads | ✓ both compositions visible |
| Grafana queries fire | ✓ network tab shows POST to grafana-gbobs-* |
| Stats populate | ✓ real numbers or `—` if offline |
| Filter pills | ✓ Active/Idle filter works |
| Expand row | ✓ UUID, env (Dev/Perf), detail link |
| Click composition ID | ✓ navigates to detail page |
| Detail breadcrumb | ✓ shows label (FeaturePerfEP / BankH) |
| Countdown | ✓ ticks every second |
| Manual Refresh | ✓ countdown resets, data reloads |
| Back link | ✓ returns to list |
| Theme toggle | ✓ both pages switch light/dark |
| Sidebar collapse | ✓ both pages collapse to icon-only |
| Cross-links | ✓ Business Audit + Lookup Table links resolve (served from parent dir) |

- [ ] **Step 5.2 — Done**

Both files saved. Server runs on port 8098. User launches with `python Data/serve_data.py`.
