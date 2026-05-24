# Governance Dashboard — Refresh Fix Implementation Plan

## Status: QA COMPLETE, READY TO IMPLEMENT

## What to change in `refresh_audit.py`

### `run_grpc_query()` — replace entirely with this approach:

**Per 1-hour slice, 3 queries in parallel:**

1. **Write discovery** (no data col — 100% reliable):
```sql
SELECT type, time, source FROM business_audit_event_type
WHERE year={y} AND month={m} AND day={d}
  AND time >= TIMESTAMP '{hour_start}' AND time < TIMESTAMP '{hour_end}'
  AND type IN (<WRITE_TYPES>)
  AND data LIKE '%userName%'
ORDER BY time DESC LIMIT 50
```

2. **Write enrichment** (with data col — best-effort, retry once on metadata-only):
```sql
SELECT type, time, source, data FROM business_audit_event_type
WHERE year={y} AND month={m} AND day={d}
  AND time >= TIMESTAMP '{hour_start}' AND time < TIMESTAMP '{hour_end}'
  AND type IN (<WRITE_TYPES>)
  AND data LIKE '%userName%'
ORDER BY time DESC LIMIT 50
```

3. **Read discovery** (no data col):
```sql
SELECT type, time, source FROM business_audit_event_type
WHERE year={y} AND month={m} AND day={d}
  AND time >= TIMESTAMP '{hour_start}' AND time < TIMESTAMP '{hour_end}'
  AND type IN (<READ_TYPES>)
  AND data LIKE '%userName%'
ORDER BY time DESC LIMIT 50
```

4. **Read enrichment** (with data col — best-effort):
Same as read discovery but with `data` in SELECT.

### WRITE_TYPES (governance-critical, no DeleteFeaturesByBts):
```
AddAggregationFeature, AddHotlistFeature, AddExpressionFeature,
UpdateAggregationFeature, UpdateHotlistFeature, UpdateExpressionFeature,
DeleteSelectedFeatures, ArchiveSelectedFeatures,
PublishSelectedFeatures, PublishFeatures,
publishFeatureSet, createFeatureSet, createFeatureSetVersion,
PutAggregationTimestamp,
createEntry, updateEntry, deleteEntry, deleteEntries, upload,
activateOrDeactivateEntry, bulkActivateOrDeactivateEntries, bulkUpdateEntries
```

### READ_TYPES:
```
GetAggregationFeature, GetAggregationFeatureList,
GetHotlistFeature, GetHotlistFeatureList,
GetExpressionFeatureList, GetPrimitiveFeatureList,
GetAggregationTimestamp, aggregationfeatures,
getEntryByKey, listEntries
```

### Merge logic:
1. Enriched rows (with data) go first, keyed by `time[:19]`
2. Discovery rows fill gaps where enrichment failed (metadata-only)
3. Discovery rows use `[type, time, source, '{}']` (empty data)

### What NOT to include:
- NO `DeleteFeaturesByBts` (500+/hour noise, overwhelms LIMIT)
- NO platform service events (`com.fico.platform.*`) — all internal, zero human users
- NO `ListDeploymentLifecycleStages` (excluded event type)
- NO `asset-store-service` user (excluded user)
- NO labels ending in "Operation" when data is present

### Auto-refresh: change from 60s to 180s (3 minutes) in governance-v2.js

### Past day queries (`query_past_day`):
Same write/read split with `type IN` lists. Cached in `audit_cache.json`.

## QA Results (verified)

| Test | Result |
|------|--------|
| Human write events captured | 17/17 = 100% |
| Discovery query reliability | 48/48 = 100% |
| Query consistency (3 runs) | Identical every time |
| Users found (4 days) | 8 unique users |
| Enrichment reliability | 71% first-try |

## Key Iceberg rules (from SKILL.md):
1. NEVER use computed columns (CAST, date_trunc)
2. NEVER filter by hour partition for today
3. ALWAYS include time > TIMESTAMP in narrow ranges
4. data column has variable Parquet commit delay
5. NEVER use LIMIT > 50 with data column
6. data LIKE '%userName%' bypasses stale cache
7. type IN (specific list) prevents noise from filling LIMIT
