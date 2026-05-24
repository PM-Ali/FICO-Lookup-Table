# Live Tracker Tab — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan.

**Goal:** Add a "Live Tracker" third tab to platform-governance-v4.html showing a spatial platform map with actor avatars, heatmap zones, rewind timeline, and filmstrip session history.

**Architecture:** Single vanilla HTML file. All additions are append-only to CSS block, HTML tab strip, and JS script block — plus targeted edits to switchTab() and populateFilters(). Three parallel tracks produce staging files; a final assembly step merges them into the main HTML.

**Tech Stack:** Vanilla HTML/CSS/JS, FICO IRIS design tokens, existing fds-icons webfont, existing EVENTS array.

---

### Track A — CSS + HTML scaffold → `live-tracker-stage-A.txt`
Write new CSS rules and HTML (tab button + full panel with 15 zone boxes, summary bar, timeline, filmstrip panel).

### Track B — All Live Tracker JS → `live-tracker-stage-B.txt`
Write complete self-contained JS block: LT_PALETTE, stableHash, mapZone, fmtLtTime, initLiveTracker, renderLiveTracker, selectLtActor, renderLtFilmstrip, closeFilmstrip, scrub/drag/play controls.

### Track C — Demo data + wire-up diffs → `live-tracker-stage-C.txt`
Write: (1) 8 augmented EVENTS records with API-level eventType values, (2) exact diff strings for switchTab() and populateFilters() modifications.

### Track D — Assembly (after A+B+C complete)
Read all three staging files, make targeted edits to platform-governance-v4.html, open in browser and verify all 15 zones render, avatars appear, filmstrip opens on click, rewind works.
