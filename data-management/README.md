# Data Management Dashboard

Monitors NSA composition data processing — quality metrics, SLA compliance, failure tracking, and smoke test results.

## What This Does

- Displays composition processing metrics (volume, latency, errors)
- Tracks data quality drift and anomalies
- Monitors SLA compliance per composition
- Runs QA reconciliation checks between sources
- Visualizes unprocessed data queues

## Files

### Core Dashboard
| File | Purpose |
|------|---------|
| `data-management.html` | Main dashboard (open in browser) |
| `compositions.json` | Composition configuration and metadata |
| `serve_data.py` | HTTP server for live data refresh |

### QA Tools
| File | Purpose |
|------|---------|
| `qa_check.py` | Run quality checks on composition data |
| `qa_reconciliation.py` | Reconcile data between RDS and ADS |

### Mockups (`mockups/`)
Design explorations for dashboard features:
- `mockup-data-quality-*` — Data quality visualizations
- `mockup-sla-*` — SLA monitoring layouts
- `mockup-failures-tab.html` — Failure tracking designs
- `mockup-smoke-test.html` — Smoke test results display
- `mockup-unprocessed.html` — Unprocessed queue monitoring
- `mockup-overview-charts.html` — Overview chart layouts
- `mockup-donut-*` — Chart type explorations
- `mockup-range-selector.html` — Time range picker
- `mockup-bar-grouping.html` — Grouped bar chart options

## Usage

```bash
# Start the data server
python serve_data.py

# Open data-management.html in browser

# Run QA checks
python qa_check.py
python qa_reconciliation.py
```

## Data Sources

- **Grafana** — Composition TPS, latency, error rates
- **Asset Store** — Composition definitions and metadata
- **Raw Data Store** — Processing event logs
