# Platform Governance & Audit Dashboard

Real-time audit trail for the FICO North Star Platform. Tracks who authored what, when, and through which channel (UI, API, System).

## What This Does

- Monitors all feature authoring events (create, update, delete, publish, archive)
- Tracks hotlist entry management operations
- Identifies users, channels (UI vs API vs System), and timestamps
- Provides asset exploration and lineage visualization

## Files

### Core Dashboard
| File | Purpose |
|------|---------|
| `platform-governance.html` | Main governance dashboard (open in browser) |
| `governance-v2.css` | Dashboard styles (dark/light theme) |
| `governance-v2.js` | Table logic, fuzzy search, sort, filter, auto-refresh |
| `audit_data.js` | Generated data file (refreshed by Python backend) |
| `refresh_audit.py` | Backend: token, gRPC queries, parse, dedup, cache |

### Asset Tools
| File | Purpose |
|------|---------|
| `asset-explorer.html` | Browse asset store interactively |
| `asset-explorer-live.html` | Live asset store explorer with real-time queries |
| `asset-lineage.html` | Visualize asset version lineage |
| `feature-similarity.html` | Find similar/duplicate features |

### Utility Scripts
| File | Purpose |
|------|---------|
| `build_dedup_data.py` | Build deduplicated audit data |
| `get_event.py` | Fetch specific audit events by ID |
| `list_deploy_stages.py` | List deployment lifecycle stages |
| `probe_nsds.py` | Probe North Star Data Store health |
| `validate_nsds.py` | Validate NSDS connectivity and schemas |

### Supporting
| File | Purpose |
|------|---------|
| `echarts.min.js` | ECharts library (visualization) |
| `fds-icons.woff2` | FICO Design System icon font |
| `audit_data_embed.js` | Embedded audit data for offline use |

## Usage

```bash
# Start the dashboard with auto-refresh (port 8099)
python refresh_audit.py --serve

# Open in browser
# http://localhost:8099/platform-governance.html
```

## Data Sources

- **Raw Data Store** (Contextual Cell) — feature authoring events
- **Raw Data Store** (Execution Cell) — hotlist management events
- **ADS** (Analytical Data Store) — hotlist events (primary since May 2026)
