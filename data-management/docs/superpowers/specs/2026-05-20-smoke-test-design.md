# Smoke Test Feature — Design Spec

**Date:** 2026-05-20
**Status:** Approved for implementation
**File:** `data-management-v1.html`

---

## Purpose

Allow users to send a single dry-run transaction to any composition directly from the Data Management dashboard. This validates that the composition endpoint is reachable, the pipeline processes end-to-end (Ingress → Features → Rules → Egress), and returns a response — without persisting data to features, models, hotlists, or downstream systems.

## Mechanism

- **Dry-run header:** Each smoke test request includes `X-Dry-Run: true` in the HTTP headers. The NSA platform processes the transaction through all composition steps but skips persistence.
- **Fabricated payload:** The payload uses clearly synthetic identifiers (`SMOKE-TEST-0001`, `SMOKE-CUST-00000`, `transactionType: "SMOKE_TEST"`, `$1.00` amount) so even without dry-run enforcement, no real financial data is introduced.
- **No corruption guarantee:** The combination of dry-run header + synthetic payload ensures features, models, and hotlists are unaffected. This is a connectivity and health check only.

## UI Design

### Overview Table — New Columns

Add two columns to the existing composition table in the Overview tab:

| Column | Content |
|--------|---------|
| **Smoke Test** | A "Test" button per row that triggers the smoke test for that composition |
| **Latest Test** | Inline result: status dot (green/red) + HTTP code + latency + time ago |

**Layout:** These appear as the second-to-last and last columns (before Status, or replacing the current Status column position — TBD during implementation based on space).

### Smoke Test Panel (expanded)

When "Test" is clicked, an expandable panel appears below the composition row (or as a modal). It shows:

1. **Header row:** "Send Smoke Test" title + `Dry-Run · Non-Persisting` badge
2. **Endpoint field:** Auto-generated from composition config: `POST https://dev-exusw2-d-nspf-0001.us-1-dev.aws.ficosoftware.com/{deployment-id-without-dply}/v1/{endpoint-name}`
3. **Headers field:** Shows Authorization (masked), Content-Type, and highlighted `X-Dry-Run: true`
4. **Payload field:** Auto-generated JSON with synthetic SMOKE-TEST identifiers, current date/time, unique reference number
5. **Actions:** "Send Smoke Test" button (primary) + "Copy as cURL" button (ghost)
6. **Info banner:** Disclaimer text explaining that no features, models, hotlists, or downstream systems are modified
7. **Result section:** After sending — shows HTTP status, latency, and step-by-step flow confirmation (Ingress → Features → Rules → Egress)

### Info Banner Text

> This is a **dry-run transaction** (X-Dry-Run: true). It validates that the composition endpoint is reachable and the request flows through all processing steps. **No features, models, hotlists, or downstream systems are modified.** The transaction is synthetic and does not represent a real financial event.

## Data Flow

```
User clicks "Test"
    ↓
Dashboard generates:
  - URL from COMPOSITIONS[i].id (strip "dply-" prefix)
  - Payload with SMOKE-* identifiers + current timestamp
  - Headers: Authorization (user's token), Content-Type, X-Dry-Run: true
    ↓
POST request sent from browser (via proxy at /nsa-proxy/<env>/*)
    ↓
Response received:
  - 200 → PASS (show green dot, latency, step breakdown)
  - 401 → Token expired (prompt user to refresh)
  - 4xx/5xx → FAIL (show red dot, error message)
  - Timeout → FAIL (show red dot, "endpoint unreachable")
    ↓
Result stored in localStorage per composition (last test result)
```

## Composition Config Extension

Each composition in the `COMPOSITIONS` array needs an `endpoint` field for the URL path suffix:

```javascript
var COMPOSITIONS = [
  {id:"dply-383f8a6f-...", label:"FeaturePerfEP-0006", grafana:"0002", endpoint:"FeaturePerfEP"},
  {id:"dply-3a33dc92-...", label:"Bank-0001", grafana:"0003", endpoint:"Bank"},
  {id:"dply-96d0ca92-...", label:"New-Bank-0001", grafana:"0003", endpoint:"Bank"},
  {id:"dply-3b10c4bc-...", label:"m0perf", grafana:"0003", endpoint:"m0perf"}
];
```

The full URL is constructed as:
```
https://dev-exusw2-d-nspf-0001.us-1-dev.aws.ficosoftware.com/{id-without-dply}/v1/{endpoint}
```

## Payload Generation

The payload is generated client-side with:
- All identifiers prefixed with `SMOKE-` or `SMOKE-TEST`
- `transactionType: "SMOKE_TEST"`
- `accessChannel: "SMOKE_TEST"`
- `processingType: "TEST"`
- `transactionAmount: 1.00`
- `transactionReferenceNumber: "SMOKE-{YYYYMMDD}-{random8hex}"`
- Current date/time populated dynamically
- `sessionId` and `deviceId` use `SMOKE-` prefixed UUIDs

This ensures the payload is obviously synthetic even at a glance.

## Authentication

The user must provide a Bearer token. Options:
1. **Prompt on first use:** Show a token input field in the panel. Store in sessionStorage (not localStorage — expires with tab).
2. **Pre-configured:** If a token management feature exists in the dashboard, reuse it.

For v1 implementation: prompt the user with a token input field in the smoke test panel.

## Proxy Requirement

The browser cannot POST directly to `dev-exusw2-d-nspf-0001.us-1-dev.aws.ficosoftware.com` due to CORS. Add a proxy route to `serve_data.py`:

```
POST /nsa-proxy/{deployment-id}/v1/{endpoint}
  → Proxies to https://dev-exusw2-d-nspf-0001.us-1-dev.aws.ficosoftware.com/{deployment-id}/v1/{endpoint}
  → Forwards Authorization header and X-Dry-Run header
```

## State Persistence

- **Last test result per composition:** Stored in `localStorage` keyed by composition ID
- **Format:** `{status: 200, latency: 142, timestamp: 1716216600000, ref: "SMOKE-20260520-a1b2c3d4"}`
- **Displayed in:** The "Latest Test" column on page load

## Error Handling

| Scenario | UI Response |
|----------|-------------|
| 200 OK | Green dot, latency, step chips |
| 401 Unauthorized | Yellow warning: "Token expired — paste a fresh token" |
| 4xx (other) | Red dot, show error message from response body |
| 5xx | Red dot, "Server error — composition may be unhealthy" |
| Network timeout | Red dot, "Endpoint unreachable" |
| No token provided | Disable send button, show "Bearer token required" |

## Scope

**In scope:**
- Smoke test button per composition in Overview table
- Expandable panel with endpoint, headers, payload, send button
- Info banner / disclaimer
- Latest test result display (inline in table)
- Copy as cURL functionality
- Token input field
- Proxy route in serve_data.py
- localStorage persistence of last result

**Out of scope (future):**
- Scheduled / automated smoke tests (cron)
- Smoke test history beyond last result
- Platform-side enforcement of X-Dry-Run (engineering task for NSA team)
- Custom payload editing by user
- Integration with alerting systems

## Files Modified

1. `data-management-v1.html` — UI + JavaScript for smoke test panel, table columns, send logic
2. `serve_data.py` — Add NSA proxy route for composition endpoints
3. `compositions.json` — Add `endpoint` field per composition

## Mockup Reference

Working mockup: `http://localhost:8098/Data/mockup-smoke-test.html`

## Validated

- Smoke test sent successfully to New-Bank-0001 on 2026-05-20
- Response: 200 OK, 414ms, feature values returned
- Endpoint: `POST .../96d0ca92-.../v1/Bank` with `X-Dry-Run: true`
- Payload accepted with SMOKE-TEST identifiers
