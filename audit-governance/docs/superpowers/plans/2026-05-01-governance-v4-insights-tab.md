# Governance v4 — Insights Tab (Phase 1) Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create `platform-governance-v4.html` with an Insights tab containing two static ECharts visualisations — an Activity Heatmap and a Top Actors bar chart — both powered by the existing `EVENTS` array.

**Architecture:** Copy `platform-governance-v2.html` to v4 as the baseline. Add a two-tab strip (Audit Events | Insights) to the main content area. The Insights panel is hidden by default and shown when the user clicks the Insights tab; ECharts initialises lazily on first open to avoid blocking page load. All chart data is derived from the already-loaded `window.EVENTS` array — no new data source, no API call.

**Tech Stack:** Vanilla HTML / CSS / JS · Apache ECharts 5 (CDN) · existing IRIS dark-theme CSS variables · existing `audit_data.js` data

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `platform-governance-v4.html` | **Create** (copy of v2) | Full page — baseline is v2 unchanged |
| *(inline `<style>` block)* | **Modify** (inside v4) | Add tab strip + insights panel CSS |
| *(inline `<script>` block)* | **Modify** (inside v4) | Add ECharts CDN tag + `insights.js` module |

> Everything lives in the single HTML file, consistent with the existing project pattern. No new external files.

---

## Task 1: Create v4 baseline

**Files:**
- Create: `C:/Users/AliKhan/Business audit/platform-governance-v4.html` (copy of v2)

- [ ] **Step 1: Copy v2 to v4**

```bash
cp "C:/Users/AliKhan/Business audit/platform-governance-v2.html" \
   "C:/Users/AliKhan/Business audit/platform-governance-v4.html"
```

- [ ] **Step 2: Update the page title in v4**

Find in v4:
```html
<title>Platform Governance v2</title>
```
Replace with:
```html
<title>Platform Governance v4</title>
```

- [ ] **Step 3: Verify v4 opens without errors**

```bash
start chrome "file:///C:/Users/AliKhan/Business%20audit/platform-governance-v4.html"
```
Expected: Page looks identical to v2. No console errors.

- [ ] **Step 4: Commit baseline**

```bash
cd "C:/Users/AliKhan/Business audit"
git add platform-governance-v4.html
git commit -m "feat: add v4 baseline (copy of v2) for Insights tab work"
```

---

## Task 2: Add ECharts CDN

**Files:**
- Modify: `platform-governance-v4.html` — `<head>` section

- [ ] **Step 1: Add ECharts script tag**

Find the closing `</head>` tag in v4 and insert immediately before it:
```html
<!-- Apache ECharts 5 -->
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
```

- [ ] **Step 2: Verify ECharts loads**

Open browser console on v4 and run:
```js
echarts.version
```
Expected: a version string like `"5.x.x"`. If undefined, check network tab for CDN load failure.

- [ ] **Step 3: Commit**

```bash
git add platform-governance-v4.html
git commit -m "feat: add ECharts 5 CDN to v4"
```

---

## Task 3: Add tab strip HTML + CSS

**Files:**
- Modify: `platform-governance-v4.html` — inline `<style>` and HTML structure

The tab strip sits between the page `<header>` and the existing `.has-toolbar` audit table wrapper. Tab 1 = **Audit Events** (active by default), Tab 2 = **Insights**.

- [ ] **Step 1: Add tab CSS**

Locate the end of the `<style>` block in v4 (just before `</style>`). Append:

```css
/* ── Tab strip ─────────────────────────────────────────── */
.tab-strip {
  display: flex;
  gap: 0;
  border-bottom: 1px solid var(--sk-primary);
  background: var(--sf-container);
  padding: 0 16px;
  margin-bottom: 0;
}
.tab-btn {
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--tx-disabled);
  cursor: pointer;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 500;
  padding: 10px 16px;
  margin-bottom: -1px;
  transition: color .12s, border-color .12s;
}
.tab-btn:hover { color: var(--tx-primary); }
.tab-btn.active {
  color: var(--tx-link);
  border-bottom-color: var(--tx-link);
}

/* ── Tab panels ────────────────────────────────────────── */
.tab-panel { display: none; }
.tab-panel.active { display: block; }

/* ── Insights panel ────────────────────────────────────── */
.insights-panel {
  padding: 20px 24px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.insights-card {
  background: var(--sf-container);
  border: 1px solid var(--sk-primary);
  border-radius: 10px;
  padding: 18px 20px;
}
.insights-card.full-width { grid-column: 1 / -1; }
.insights-card-title {
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: .06em;
  text-transform: uppercase;
  color: var(--tx-disabled);
  margin-bottom: 14px;
}
```

- [ ] **Step 2: Wrap existing table in Audit Events tab panel**

Find the existing `.has-toolbar` div (the audit table container). It starts with:
```html
<div class="has-toolbar">
```

Wrap it so the final structure looks like this (add the tab-strip + both panels around it):

```html
<!-- Tab strip -->
<div class="tab-strip">
  <button class="tab-btn active" onclick="switchTab('audit')" id="tab-audit">Audit Events</button>
  <button class="tab-btn"        onclick="switchTab('insights')" id="tab-insights">Insights</button>
</div>

<!-- Audit Events panel -->
<div class="tab-panel active" id="panel-audit">
  <!-- EXISTING .has-toolbar div goes here, unchanged -->
</div>

<!-- Insights panel -->
<div class="tab-panel" id="panel-insights">
  <div class="insights-panel">
    <div class="insights-card full-width">
      <div class="insights-card-title">Activity Heatmap — Hour of Day vs Day of Week</div>
      <div id="chart-heatmap" style="height: 220px;"></div>
    </div>
    <div class="insights-card full-width">
      <div class="insights-card-title">Top Actors by Event Count</div>
      <div id="chart-users" style="height: 300px;"></div>
    </div>
  </div>
</div>
```

- [ ] **Step 3: Verify tab strip renders**

Open v4 in browser. You should see two tabs below the header. Clicking **Insights** hides the table and shows an empty panel. Clicking **Audit Events** brings the table back.

Expected: No layout breakage. Table still fully functional on Audit Events tab.

- [ ] **Step 4: Commit**

```bash
git add platform-governance-v4.html
git commit -m "feat: add tab strip and Insights panel skeleton to v4"
```

---

## Task 4: Add tab switching JS

**Files:**
- Modify: `platform-governance-v4.html` — inline `<script>` block

- [ ] **Step 1: Add switchTab function**

In the inline `<script>` block (before the closing `</script>`), append:

```js
// ── Tab switching ─────────────────────────────────────────
let _insightsInitialised = false;

function switchTab(name) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  document.getElementById('panel-' + name).classList.add('active');

  if (name === 'insights' && !_insightsInitialised) {
    _insightsInitialised = true;
    initInsightsCharts();
  }
}
```

- [ ] **Step 2: Verify switching works**

Open v4. Click Insights — `initInsightsCharts` will throw (not defined yet) — that is expected at this stage and will be resolved in Task 6. The tab switch itself should show/hide panels correctly. Check console: the only error should be `initInsightsCharts is not defined`. This error will disappear once Task 6 is complete.

- [ ] **Step 3: Commit**

```bash
git add platform-governance-v4.html
git commit -m "feat: implement tab switching with lazy chart init guard"
```

---

## Task 5: Implement chart data transforms

**Files:**
- Modify: `platform-governance-v4.html` — inline `<script>` block

These two pure functions transform `window.EVENTS` into ECharts-ready data. Add them before `initInsightsCharts`.

- [ ] **Step 1: Add heatmap data transform**

```js
// ── Chart data transforms ─────────────────────────────────
function buildHeatmapData() {
  // Returns array of [hourIndex, dayIndex, count]
  // dayIndex: 0=Mon … 6=Sun  hourIndex: 0–23
  const counts = {};
  (window.EVENTS || []).forEach(e => {
    try {
      const dt = new Date(e.time.replace(' ', 'T') + ':00Z');
      const day  = (dt.getUTCDay() + 6) % 7; // convert Sun=0 → Mon=0
      const hour = dt.getUTCHours();
      const key  = day + ',' + hour;
      counts[key] = (counts[key] || 0) + 1;
    } catch(_) {}
  });
  return Object.entries(counts).map(([k, v]) => {
    const [d, h] = k.split(',').map(Number);
    return [h, d, v];
  });
}
```

- [ ] **Step 2: Add top-users data transform**

```js
function buildTopUsersData(limit) {
  limit = limit || 10;
  const counts = {};
  (window.EVENTS || []).forEach(e => {
    const u = e.user || 'unknown';
    counts[u] = (counts[u] || 0) + 1;
  });
  const sorted = Object.entries(counts)
    .sort((a, b) => a[1] - b[1])   // ascending for horizontal bar (bottom = highest)
    .slice(-limit);
  return {
    names:  sorted.map(([u]) => u.length > 30 ? u.slice(0, 28) + '…' : u),
    values: sorted.map(([, v]) => v)
  };
}
```

- [ ] **Step 3: Verify transforms in console**

Open v4 browser console and run:
```js
buildHeatmapData().length   // expect > 0
buildTopUsersData().names   // expect array of 10 usernames
```

- [ ] **Step 4: Commit**

```bash
git add platform-governance-v4.html
git commit -m "feat: add heatmap and top-users data transform functions"
```

---

## Task 6: Implement initInsightsCharts

**Files:**
- Modify: `platform-governance-v4.html` — inline `<script>` block

- [ ] **Step 1: Add initInsightsCharts function**

```js
// ── Chart initialisation ──────────────────────────────────
function initInsightsCharts() {
  const DAYS  = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
  const HOURS = Array.from({length:24}, (_,i) => String(i).padStart(2,'0') + ':00');
  const TEAL  = '#2EC4BB';
  const PEACH = '#F4956A';
  const AXIS_COLOR  = '#64748b';
  const SPLIT_COLOR = '#1e2d40';

  // ── Heatmap ──────────────────────────────────────────────
  const heatData = buildHeatmapData();
  const maxVal   = heatData.reduce((m, r) => Math.max(m, r[2]), 0);

  echarts.init(document.getElementById('chart-heatmap')).setOption({
    tooltip: {
      formatter: p =>
        DAYS[p.data[1]] + ' ' + HOURS[p.data[0]] + ' — <b>' + p.data[2] + ' events</b>'
    },
    grid: { top: 10, bottom: 36, left: 48, right: 20 },
    xAxis: {
      type: 'category', data: HOURS,
      axisLabel: { color: AXIS_COLOR, fontSize: 10, interval: 3 },
      axisLine: { lineStyle: { color: SPLIT_COLOR } },
      splitArea: { show: true }
    },
    yAxis: {
      type: 'category', data: DAYS,
      axisLabel: { color: '#94a3b8', fontSize: 11 },
      axisLine: { lineStyle: { color: SPLIT_COLOR } },
      splitArea: { show: true }
    },
    visualMap: {
      min: 0, max: maxVal, show: false,
      inRange: { color: ['#0f1923', '#1d3a4a', TEAL, PEACH] }
    },
    series: [{
      type: 'heatmap', data: heatData,
      emphasis: { itemStyle: { shadowBlur: 8, shadowColor: 'rgba(46,196,187,0.4)' } }
    }]
  });

  // ── Top Users bar ────────────────────────────────────────
  const users   = buildTopUsersData(10);
  // Color top 20% of actors in peach, rest in teal
  const maxCount  = Math.max(...users.values);
  const threshold = maxCount * 0.8;
  const barColors = users.values.map(v => v >= threshold ? PEACH : TEAL);

  echarts.init(document.getElementById('chart-users')).setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { top: 10, bottom: 20, left: 220, right: 50 },
    xAxis: {
      type: 'value',
      axisLabel: { color: AXIS_COLOR, fontSize: 10 },
      axisLine: { lineStyle: { color: SPLIT_COLOR } },
      splitLine: { lineStyle: { color: SPLIT_COLOR } }
    },
    yAxis: {
      type: 'category', data: users.names,
      axisLabel: { color: '#94a3b8', fontSize: 11 },
      axisLine: { lineStyle: { color: SPLIT_COLOR } }
    },
    series: [{
      type: 'bar',
      data: users.values.map((v, i) => ({
        value: v,
        itemStyle: { color: barColors[i], borderRadius: [0, 3, 3, 0] }
      })),
      label: { show: true, position: 'right', color: '#94a3b8', fontSize: 10 }
    }]
  });

  // NOTE: Known Phase 1 limitation — charts are built from EVENTS at init time.
  // If the user clicks the Refresh button (which reloads audit_data.js), the
  // Insights charts will show stale data until the page is reloaded.
  // Connecting charts to the refresh cycle is Phase 2 scope.

  // Resize on window resize
  window.addEventListener('resize', () => {
    ['chart-heatmap','chart-users'].forEach(id => {
      const inst = echarts.getInstanceByDom(document.getElementById(id));
      if (inst) inst.resize();
    });
  });
}
```

- [ ] **Step 2: Open v4, click Insights tab**

Expected:
- Heatmap renders with colour gradient (dark → teal → peach for high-density hours)
- Top users bar renders with 10 horizontal bars
- No console errors

- [ ] **Step 3: Verify lazy init — switch tabs multiple times**

Click Audit Events → Insights → Audit Events → Insights.
Expected: Charts render correctly each time. Console shows `initInsightsCharts` called only once (add a `console.log('insights init')` temporarily to verify, remove after).

- [ ] **Step 4: Commit**

```bash
git add platform-governance-v4.html
git commit -m "feat: implement heatmap and top-users ECharts in Insights tab"
```

---

## Task 7: Polish and final verification

**Files:**
- Modify: `platform-governance-v4.html`

- [ ] **Step 1: Verify on localhost:8099**

> The project runs a static file server on port 8099. If it is not already running, start it first:
> ```bash
> cd "C:/Users/AliKhan/Business audit" && python -m http.server 8099
> ```

```bash
start chrome "http://localhost:8099/platform-governance-v4.html"
```

Check:
- [ ] Audit Events tab is active on load
- [ ] Table renders and all existing features work (search, filters, pivots, CSV export, refresh)
- [ ] Clicking Insights shows heatmap + top users, no layout overflow
- [ ] Clicking back to Audit Events shows table correctly
- [ ] No console errors

- [ ] **Step 2: Verify sidebar link (optional — add nav entry)**

In the sidebar nav in v4, find the `List Management` nav group and add a link:
```html
<a class="nav-item" href="platform-governance-v4.html">
  <i class="fi-pie_chart fico-icon"></i>Platform Governance
</a>
```

- [ ] **Step 3: Final commit**

```bash
cd "C:/Users/AliKhan/Business audit"
git add platform-governance-v4.html
git commit -m "feat: platform-governance-v4 — Insights tab with heatmap and top actors charts"
```

---

## Definition of Done

- [ ] `platform-governance-v4.html` exists and opens without errors
- [ ] Two tabs render: **Audit Events** (default) and **Insights**
- [ ] All existing v2 table functionality works unchanged on Audit Events tab
- [ ] Insights tab shows Activity Heatmap (hour × day, colour-graded)
- [ ] Insights tab shows Top Actors bar chart (top 10, horizontal)
- [ ] Charts use IRIS dark theme CSS variables and match existing page palette
- [ ] Charts initialise lazily (only on first Insights tab open)
- [ ] Window resize redraws charts correctly
- [ ] No console errors on either tab
- [ ] Changes committed to git on `master` branch (this repo has no `dev` branch; master is the working branch)
