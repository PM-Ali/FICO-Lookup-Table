# Live Tracker Tab — Design Spec
**Date:** 2026-05-02 (rev 2)
**Project:** Platform Governance (`platform-governance-v4.html`)
**Status:** Ready for implementation

---

## Overview

Add a third tab — **Live Tracker** — to the existing Platform Governance audit page. The tab gives admins and auditors a spatial, real-time view of all users and agents active on the FICO Platform, with full rewind capability.

The two existing tabs (Audit Events, Insights) are unchanged.

---

## Tab Integration

- Add a third `<button class="tab-btn" id="tab-live">` to the `.tab-strip` after "Insights"
- Add `<div class="tab-panel" id="panel-live">` after `#panel-insights`
- Guard variable: `let _liveInitialised = false;` — call `initLiveTracker()` on first tab switch, same lazy-init pattern as `initInsightsCharts()`
- `populateFilters()` call triggers `if(_liveInitialised) renderLiveTracker()` so the map refreshes on data reload

---

## State Variables

All Live Tracker state is module-scoped alongside existing state:

```js
let _ltCurrentT = null;     // Unix ms (integer). Initialised to Date of latest EVENTS entry on first render.
let _ltSelectedId = null;   // string actor id or null
let _ltPlaying = false;
let _ltPlayTimer = null;
```

`_ltCurrentT` is always a Unix timestamp integer (milliseconds). All comparisons use `new Date(event.time.replace(' ','T')+'Z').getTime()`.

---

## Summary Bar

Sits at the top of `#panel-live`, above the platform map. Four stat chips in a flex row, styled as IRIS `--sf-raised` cards.

| Chip | Value | Label |
|---|---|---|
| Users Online | Count of distinct `user` values with any event in the last 24h of `_ltCurrentT` | "actors" |
| Active Sections | Count of zone keys where ≥1 actor's last-event-at-or-before-`_ltCurrentT` maps to that zone | "sections active" |
| Last Event | Relative time of the event with the largest timestamp ≤ `_ltCurrentT` | "last event" |
| Viewing | `_ltCurrentT >= T_END ? "Live" : fmtLtTime(_ltCurrentT)` | "viewing" |

"Active Sections" when rewound = count of distinct zones where at least one actor's most recent event (at or before `_ltCurrentT`) resolves to that zone. This is the same computation as the avatar placement pass — a zone is "active" if it would receive at least one avatar.

---

## Platform Map

### Section Groups and Zone Boxes

Three groups rendered as labeled rows. Group label: `Inter 9px 700 uppercase letter-spacing .1em --tx-disabled`.

**Feature Authoring** (6 zones)
Ruleset · Expression · Aggregation · Scorecard · Decision Tree · Schema

**List Management** (4 zones)
Hotlist · Hotlist Management · Composition · Consortium Sharing

**Platform Operations** (5 zones)
Deployment · Task · Testing · User Management · API Access

Zone boxes use existing IRIS tokens: `background: var(--sf-container)`, `border: 1.5px solid var(--sk-primary)`, `border-radius: 8px`, `padding: 10px 12px`.

### Heatmap Intensity

Computed per-render. For each zone, count = number of EVENTS entries that map to that zone with timestamp ≤ `_ltCurrentT`. `maxCount` = highest count across all zones (minimum 1 to avoid division by zero).

| Ratio `count / maxCount` | CSS class | Inset teal glow |
|---|---|---|
| 0 | *(none)* | none |
| > 0 and ≤ 0.25 | `lt-hot1` | `inset 0 0 0 1000px rgba(46,196,187,.04)` |
| > 0.25 and ≤ 0.50 | `lt-hot2` | `inset 0 0 0 1000px rgba(46,196,187,.09)` + border teal 30% |
| > 0.50 and ≤ 0.75 | `lt-hot3` | `inset 0 0 0 1000px rgba(46,196,187,.16)` + border teal 50% |
| > 0.75 | `lt-hot4` | `inset 0 0 0 1000px rgba(46,196,187,.25)` + border teal 65% |

In light mode (`[data-theme=light]`) substitute `rgba(0,133,93,…)` (`--fl-success` light) for the teal rgba values at the same alpha levels.

---

## Zone Mapping

Maps each EVENTS entry to exactly one zone using a priority-order match on `eventType`. Mapping is a pure function: `mapZone(event) → zoneKey | null`.

### Priority lookup table (first match wins)

| Match on `eventType` (case-insensitive contains) | Zone key |
|---|---|
| `"List Aggregations"`, `"Create Aggregation"`, `"Update Aggregation"`, `"View Aggregation"`, `"Set Aggregation Cutoff"` | `aggregation` |
| `"List Expressions"`, `"Create Expression"`, `"Update Expression"`, `"View Expression"` | `expression` |
| `"List Primitives"`, `"View Protocol"` | `schema` |
| `"Add Hotlist Entry"`, `"Update Hotlist Entry"`, `"Delete Hotlist Entry"`, `"Toggle Hotlist Entry"`, `"View Hotlist Entry"`, `"List Hotlist Entries"`, `"Bulk Update Hotlist Entries"`, `"Bulk Delete Hotlist Entries"`, `"Bulk Toggle Hotlist Entries"`, `"listHotlists"` | `hotlist-mgmt` |
| `"List Hotlist Features"`, `"Create Hotlist Feature"`, `"Update Hotlist Feature"`, `"View Hotlist Feature"`, `"View Hotlist Features"` | `hotlist` |
| `"Create Feature Set"`, `"Create Feature Set Version"`, `"Publish Feature Set"` | `composition` |
| `"Publish Features"`, `"Archive Features"`, `"Delete Features"` | `composition` |
| `"Publish Features (Batch)"`, `"Delete Features by BTS"`, `"Check BTS Update"` | `deployment` |
| `"SearchMfe"`, `"SearchTags"` | `testing` |
| contains `"Scorecard"` | `scorecard` |
| contains `"Decision"` | `decision-tree` |
| contains `"Schema"` or `"Ruleset"` | `ruleset` |
| contains `"Task"` | `task` |
| contains `"User"` or `"Permission"` or `"Role"` | `user-mgmt` |
| contains `"API"` or `"Key"` or `"Access"` | `api-access` |
| **Fallback by `channel`**: `"System"` | `deployment` |
| **Fallback by `channel`**: `"API"` | `composition` |
| **Fallback**: `"UI"` | `hotlist` |

Events that map to `null` (unresolvable) are excluded from the map but still appear in the audit table.

**Note on demo data:** The fallback EVENTS array in the HTML uses short `eventType` values (`"Publish"`, `"Update"`, `"Create"`, `"Delete"`, `"Bulk Update"`) which skip all named rows and fall through to the channel fallbacks — so only `deployment`, `composition`, and `hotlist` zones will populate during dev. This is expected. For acceptance testing, augment the inline EVENTS array with 6–8 records using API-level `eventType` values: `"Create Aggregation"`, `"List Expressions"`, `"List Hotlist Features"`, `"Publish Feature Set"`, `"Add Hotlist Entry"`, `"List Primitives"`, `"Publish Features (Batch)"`, `"Create Feature Set"`.

---

## Avatar Appearance

28×28px circle with initials, placed inside the zone box of their most recent event at or before `_ltCurrentT`.

### Color palette

Fixed 8-color palette. Actor background color = `PALETTE[stableHash(actor.user) % 8]` where `stableHash` = sum of char codes mod 1000.

```js
const LT_PALETTE = [
  '#0a3a7a', // deep blue
  '#3a1a6a', // deep purple
  '#4a2010', // burnt orange
  '#0f3020', // dark green
  '#5a1030', // deep rose
  '#1a3a4a', // slate teal
  '#4a3010', // dark amber
  '#1a1a4a', // midnight blue
];
```

### Ring color (border) — last operation type

| `operation` value (exact, case-insensitive) | Ring color | CSS class |
|---|---|---|
| Create, Create (FAILED), Archive | `#66e5c5` (`--fl-success`) | `lt-op-create` |
| Update, Update (FAILED) | `#ffde33` (`--fl-caution`) | `lt-op-update` |
| Publish, Publish (FAILED) | `#2EC4BB` with `box-shadow: 0 0 6px rgba(46,196,187,.4)` | `lt-op-publish` |
| Delete, Delete (FAILED) | `#ffa5a9` (`--fl-danger`) | `lt-op-delete` |
| Toggle, Toggle (FAILED) | `#ffde33` | `lt-op-update` |
| **Read** | `var(--sk-primary)` (#5e707a) dim ring | `lt-op-read` |
| Read (FAILED) | `#ffa5a9` | `lt-op-delete` |
| Archive (FAILED) | `#ffa5a9` | `lt-op-delete` |

### Step number badge (actor selected only)

Positioned `top: 7px; right: 8px` inside the zone box. Shows the **last** step number for this zone in the actor's journey up to `_ltCurrentT`. If the actor visited the same zone multiple times, show the highest step index + a small count chip: e.g., `③ ×2`. The count chip (`×N`) is only shown when N > 1 — single-visit zones show the step number alone. Current zone (last event overall) glows teal: `background: #2EC4BB; box-shadow: 0 0 8px rgba(46,196,187,.6)`.

---

## Timeline Scrubber

Full-width bar below the platform map. Reuses `.dp-btn` / `.dp-popup` visual language from the existing IRIS date-range picker already in the file.

- `T_START` = timestamp of the earliest event in `EVENTS`
- `T_END` = timestamp of the latest event in `EVENTS`
- Track: `--sf-raised` background, teal fill from left to thumb
- Thumb: 18px white circle, `border: 3px solid var(--tx-link)`, draggable via `mousedown/mousemove/mouseup`
- Event pips: 4×10px ticks on a secondary row below the track, color = ring color of that event's operation. Click to jump.
- Date labels above track at equal intervals (7 labels for a 7-day window) — `JetBrains Mono 9px --tx-disabled`

### Play animation

`setInterval` at 80ms. Each tick advances `_ltCurrentT` by `(T_END - T_START) / 150`. This plays the full dataset in approximately 12 seconds. Stops and resets the button label when `_ltCurrentT >= T_END`.

### Controls (top-right of Live Tracker header row)

- **▶ Play / ⏸ Pause** — `btn-ghost` class, uses `fi-play_circle` icon from existing `fds-icons` (falls back to ▶ text)
- **⏮ Start** — `btn-ghost`, uses `fi-keyboard_arrow_left` glyph (or text "Start"), jumps to `T_START`
- **● Now** — `btn btn-primary` class, jumps to `T_END`, re-enables LIVE badge pulse

---

## LIVE Badge

Uses existing `.live-badge` pattern from the Audit Events toolbar. When `_ltCurrentT >= T_END`: red pulse dot active. When rewound (`_ltCurrentT < T_END`): replace with a static amber "REWOUND" badge (`--fl-caution` color, no animation).

---

## User Journey Filmstrip

Panel `id="lt-filmstrip-panel"` appended inside `#panel-live` after the timeline. `display: none` by default; `display: block` when `_ltSelectedId` is set.

Z-index: 50 (below sidebar at 100, below all popups).

### Header

Actor avatar (32px) + actor name (`Inter 13px 600`) + meta line: `"Session: {startDate} → {endLabel} · {n} stops"` (`Inter 11px --tx-secondary`). Close button `✕` right-aligned.

### Strip

Horizontal scrollable `div` with `overflow-x: auto; display: flex`. One `.lt-fs-stop` per event in actor's history up to `_ltCurrentT`.

Each stop:
- Number circle (26px, border color = operation ring color)
- Zone label (`Inter 9px --tx-secondary`)
- UTC timestamp (`JetBrains Mono 8px --tx-disabled`)
- Time gap to next stop (`JetBrains Mono 8px`) as: `< 1h → "Xm"`, `< 48h → "Xh"`, else `"Xd"`
- Last stop gets "NOW" chip (`--fl-success` background/color if live; `--fl-caution` if rewound)
- Connector line between stops: `linear-gradient(90deg, rgba(10,109,230,.6), rgba(46,196,187,.4))`

Auto-scroll to rightmost stop on open and on each render update.

If the actor has no events at or before `_ltCurrentT`, the filmstrip strip is empty and shows a `--tx-disabled` placeholder: `"No activity at this point in time — drag the timeline forward."`

Click any stop → set `_ltCurrentT` to that event's timestamp, call `renderLiveTracker()`.

---

## Helper: `fmtLtTime(ms)`

New helper alongside existing `formatTime` and `relativeTime`. Takes a Unix timestamp integer, returns a display string.

```js
function fmtLtTime(ms) {
  const d = new Date(ms);
  const mo = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.getUTCMonth()];
  return mo + ' ' + d.getUTCDate() + ', ' + String(d.getUTCHours()).padStart(2,'0') + ':' + String(d.getUTCMinutes()).padStart(2,'0') + ' UTC';
}
```

Output example: `"Apr 28, 09:41 UTC"`.

---

## Render Cycle

`renderLiveTracker()` is the single render function. Called on:
- Tab switch (first time — also calls `initLiveTracker()`)
- Timeline scrub / drag
- Play tick
- Filmstrip stop click
- `populateFilters()` refresh hook

The function:
1. Computes zone counts and actor positions at `_ltCurrentT`
2. Clears and re-renders all zone boxes (avatars + heat classes)
3. If `_ltSelectedId` set: applies dim/visited classes, renders step badges, re-renders filmstrip
4. Updates summary bar chips
5. Updates timeline thumb position and label

Row expand state and filter state from the Audit Events tab are not affected.

---

## Design System Compliance

All layout uses existing FICO IRIS tokens. No new external dependencies.

| Token | Usage |
|---|---|
| `--sf-primary` | Tab panel background |
| `--sf-container` | Zone box background |
| `--sf-raised` | Timeline track, summary chips |
| `--tx-primary` / `--tx-secondary` | Labels |
| `--sk-primary` | Zone borders, dividers, Read ring |
| `--fl-success` (`#66e5c5` dark / `#00855d` light) | Create/Archive ring, active counts |
| `--fl-caution` (`#ffde33` dark / `#8a7300` light) | Update ring, REWOUND badge |
| `--fl-danger` (`#ffa5a9` dark / `#c94a51` light) | Delete ring |
| `--tx-link` (`#79a7ff` dark / `#0a6de6` light) | Timeline thumb border |
| `#2EC4BB` (teal, theme-invariant brand color) | Publish ring, timeline fill, active glow |

Typography: `Inter` (labels, meta), `JetBrains Mono` (timestamps, counts, pips). Icons from existing `fds-icons` webfont.

---

## Out of Scope

- Real-time WebSocket/SSE data stream (uses existing poll-based refresh)
- Per-section drill-down panel (future phase)
- Side-by-side actor comparison (future phase)
- Mobile layout (existing breakpoint at 768px hides sidebar; Live Tracker panel scrolls naturally)
