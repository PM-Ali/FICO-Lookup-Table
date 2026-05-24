#!/usr/bin/env python3
"""
refresh_audit.py  --  Fetch business audit events from Raw Data Store,
deduplicate, and write audit_data.js for the governance dashboard.

Usage:
    "/c/Program Files/Python314/python" -X utf8 "C:/Users/AliKhan/Business audit/refresh_audit.py"
"""

import json
import os
import re
import ssl
import subprocess
import sys
import urllib.request
from collections import OrderedDict
from datetime import datetime, timedelta, timezone

# ── Paths ──────────────────────────────────────────────────────────────
BASE_DIR = r'C:\Users\AliKhan\Business audit'
STATE_FILE = os.path.join(BASE_DIR, '.last_fetch')
JS_FILE = os.path.join(BASE_DIR, 'audit_data.js')
CACHE_FILE = os.path.join(BASE_DIR, 'audit_cache.json')
HOUR_CACHE_FILE = os.path.join(BASE_DIR, '.today_hours.json')
GRPCURL = r'C:\Users\AliKhan\bin\grpcurl.exe'
PAST_DAYS = 7  # number of past days to include (matches 7-day cache retention)
HOUR_CACHE_TTL_MIN = 60   # re-query a completed hour for this long after it closes
HOUR_STALE_ZERO_MIN = 120 # re-query zero-row cached hours up to this many min after close

# ── ForgeRock OAuth2 ───────────────────────────────────────────────────
TOKEN_URL = (
    'https://openam-fico-usw2-staging.id.forgerock.io:443'
    '/am/oauth2/alpha/access_token'
)
AUTH_HEADER = 'Basic ZmVhdHVyZS1hdXRob3Jpbmctc2VydmljZS1hY2NvdW50OlUwaExvTUpreExvT3d0Q0tRYllNQjdXMjV5eElFUkxZNk11QnRCeGlzc01JYnBtTVRPcTVvUEVXR0cydERUcDU='

# ── Raw Data Store (gRPC) ──────────────────────────────────────────────
GRPC_HOST = (
    'cs-raw-data-store-data-api-csp-csusw2-d-nsci-0006'
    '.us-1-dev.aws.ficosoftware.com:443'
)
GRPC_SERVICE = (
    'fico.platform.rawdatastore.v1beta1.RawDataStoreService/ExecuteQuery'
)
DATABASE = 'databases/csusw2-d-nsci-0006-b9f92c614a'

# ── Analytical Data Store (ADS / Apache Pinot) ─────────────────────────
# EX node: hotlist audit events (near real-time, fills RDS execution cell gap)
ADS_EX_HOST = (
    'ex-analytical-data-store-api-exp-exusw2-d-nsci-0004'
    '.us-1-dev.aws.ficosoftware.com:443'
)
# CS node: feature-authoring metering events (near real-time)
ADS_CS_HOST = (
    'cs-analytical-data-store-api-csp-csusw2-d-nsci-0006'
    '.us-1-dev.aws.ficosoftware.com:443'
)
ADS_SVC = (
    'fico.platform.analyticaldatastore.v1beta1'
    '.AnalyticalDatastoreService/ExecuteQuery'
)
ADS_HOTLIST_TABLE   = 'DB_b9f92c614a.business_audit_event_type'
ADS_METERING_TABLE  = 'DB_b9f92c614a.business_metering'

# Metering event type → dashboard label
ADS_METERING_LABEL = {
    'MeteringEventType : feature.published': 'Publish Features',
    'MeteringEventType : feature.created':   'Create Feature',
    'MeteringEventType : feature.archived':  'Archive Features',
    'MeteringEventType : feature.deleted':   'Delete Features',
    'MeteringEventType : entry.created':     'Add Hotlist Entry',
    'MeteringEventType : entry.updated':     'Update Hotlist Entry',
    'MeteringEventType : entry.deleted':     'Delete Hotlist Entry',
}
ADS_METERING_OP = {
    'feature.published': 'Publish',
    'feature.created':   'Create',
    'feature.archived':  'Archive',
    'feature.deleted':   'Delete',
    'entry.created':     'Create',
    'entry.updated':     'Update',
    'entry.deleted':     'Delete',
}

# ── Label map ──────────────────────────────────────────────────────────
LABEL_MAP = {
    # Feature CRUD — Aggregation
    'AddAggregationFeature': 'Create Aggregation',
    'GetAggregationFeature': 'View Aggregation',
    'GetAggregationFeatureList': 'List Aggregations',
    'UpdateAggregationFeature': 'Update Aggregation',
    'aggregationfeatures': 'View Aggregations',
    'PutAggregationTimestamp': 'Set Aggregation Cutoff',
    'GetAggregationTimestamp': 'View Aggregation Cutoff',
    # Feature CRUD — Hotlist
    'AddHotlistFeature': 'Create Hotlist Feature',
    'GetHotlistFeature': 'View Hotlist Feature',
    'GetHotlistFeatureList': 'List Hotlist Features',
    'UpdateHotlistFeature': 'Update Hotlist Feature',
    'hotlistfeatures': 'View Hotlist Features',
    # Feature CRUD — Expression
    'AddExpressionFeature': 'Create Expression',
    'GetExpressionFeature': 'View Expression',
    'GetExpressionFeatureList': 'List Expressions',
    'UpdateExpressionFeature': 'Update Expression',
    'expressionfeatures:list': 'List Expressions',
    'GetPrimitiveFeatureList': 'List Primitives',
    # Feature Set Lifecycle
    'createFeatureSet': 'Create Feature Set',
    'createFeatureSetVersion': 'Create Feature Set Version',
    'publishFeatureSet': 'Publish Feature Set',
    'PublishSelectedFeatures': 'Publish Features',
    'PublishFeatures': 'Publish Features (Batch)',
    'ArchiveSelectedFeatures': 'Archive Features',
    'DeleteSelectedFeatures': 'Delete Features',
    'DeleteFeaturesByBts': 'Delete Features by BTS',
    # Hotlist Management
    'createEntry': 'Add Hotlist Entry',
    'updateEntry': 'Update Hotlist Entry',
    'deleteEntry': 'Delete Hotlist Entry',
    'deleteEntries': 'Bulk Delete Hotlist Entries',
    'getEntryByKey': 'View Hotlist Entry',
    'listEntries': 'List Hotlist Entries',
    'upload': 'Upload Hotlist File',
    'activateOrDeactivateEntry': 'Toggle Hotlist Entry',
    'bulkActivateOrDeactivateEntries': 'Bulk Toggle Hotlist Entries',
    'bulkUpdateEntries': 'Bulk Update Hotlist Entries',
    # Deployment & Protocol
    'GetProtocol': 'View Protocol',
    'ListProtocols': 'List Protocols',
    'checkbtsupdate:status': 'Check BTS Update',
    'CheckBtsUpdate': 'Check BTS Update',
}

# ── Hotlist types — sourced from ADS (not RDS) ───────────────────────
HOTLIST_WRITE_TYPES = [
    'createEntry', 'updateEntry', 'deleteEntry', 'deleteEntries', 'upload',
    'activateOrDeactivateEntry', 'bulkActivateOrDeactivateEntries', 'bulkUpdateEntries',
]
HOTLIST_READ_TYPES = [
    'getEntryByKey', 'listEntries',
]
HOTLIST_ALL_TYPES = set(HOTLIST_WRITE_TYPES + HOTLIST_READ_TYPES)

# ── Type lists for targeted queries (no DeleteFeaturesByBts, no platform) ─
# NOTE: Hotlist entry operations removed — now sourced from ADS (faster pipeline)
WRITE_TYPES = [
    'AddAggregationFeature', 'AddHotlistFeature', 'AddExpressionFeature',
    'UpdateAggregationFeature', 'UpdateHotlistFeature', 'UpdateExpressionFeature',
    'DeleteSelectedFeatures', 'ArchiveSelectedFeatures',
    'PublishSelectedFeatures', 'PublishFeatures',
    'publishFeatureSet', 'createFeatureSet', 'createFeatureSetVersion',
    'PutAggregationTimestamp',
]

READ_TYPES = [
    'GetAggregationFeature', 'GetAggregationFeatureList',
    'GetHotlistFeature', 'GetHotlistFeatureList',
    'GetExpressionFeatureList', 'GetPrimitiveFeatureList',
    'GetAggregationTimestamp', 'aggregationfeatures',
]


def _type_in_clause(types):
    """Build a SQL IN clause for AuditEventType types."""
    quoted = ", ".join(f"'AuditEventType : {t}'" for t in types)
    return f"type IN ({quoted})"


# ═══════════════════════════════════════════════════════════════════════
# Helper functions
# ═══════════════════════════════════════════════════════════════════════

def fetch_token():
    """Get an OAuth2 access token from ForgeRock."""
    ctx = ssl._create_unverified_context()
    body = b'grant_type=client_credentials&scope=default'
    req = urllib.request.Request(
        TOKEN_URL,
        data=body,
        headers={
            'Content-Type': 'application/x-www-form-urlencoded',
            'Authorization': AUTH_HEADER,
        },
        method='POST',
    )
    with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    token = data['access_token']
    print(f'[OK] OAuth token obtained ({len(token)} chars)')
    return token


def determine_date():
    """Read .last_fetch for the target date; default to today UTC."""
    now = datetime.now(timezone.utc)
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r') as f:
            ts = f.read().strip()
        try:
            last = datetime.fromisoformat(ts)
            print(f'[INFO] Last fetch: {ts}')
            # Use today's date (we always re-fetch today's full partition)
            return now.year, now.month, now.day
        except ValueError:
            pass
    print('[INFO] No .last_fetch found; defaulting to today')
    return now.year, now.month, now.day


def _run_query(token, sql, retries=2):
    """Run a single gRPC query with automatic retry on metadata-only responses.
    Iceberg non-deterministically returns metadata-only (0 rows) for valid queries;
    retrying the same query often succeeds on the next attempt."""
    import time as _time
    payload = json.dumps({
        'parent': DATABASE,
        'sql_statement': {'sql': sql},
        'page_size': 200,
    })
    cmd = [
        GRPCURL, '-insecure',
        '-H', f'Authorization: Bearer {token}',
        '-d', payload,
        GRPC_HOST,
        GRPC_SERVICE,
    ]
    for attempt in range(1, retries + 1):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            print(f'[WARN] grpcurl exit {result.returncode}: {result.stderr[:120]}')
            return []
        data = json.loads(result.stdout)
        rows = parse_rows(data)

        # Detect metadata-only response
        rs = data.get('result_set', data.get('resultSet', {}))
        is_metadata_only = 'column_metadata' in rs and 'rows' not in rs and not rows
        if is_metadata_only and attempt < retries:
            _time.sleep(1)  # brief pause before retry
            continue
        if is_metadata_only:
            print(f'[WARN] metadata-only response after {retries} attempts')
        return rows
    return []


def _chunk_types(types, max_per_chunk=10):
    """Split a type list into chunks to keep SQL under ~700 chars.
    Iceberg returns metadata-only for SQL > ~1000 chars."""
    for i in range(0, len(types), max_per_chunk):
        yield types[i:i + max_per_chunk]


def _load_hour_cache():
    """Load cached completed-hour rows for today."""
    if not os.path.exists(HOUR_CACHE_FILE):
        return {}
    try:
        with open(HOUR_CACHE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_hour_cache(cache):
    """Save completed-hour rows cache."""
    with open(HOUR_CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False)


def run_grpc_query(token, year, month, day, now=None):
    """Simple refresh: ~5 queries for current hour, cached for completed hours.

    Current hour: narrow 20-min window, sequential queries:
      - Write discovery chunk A (first 10 types)
      - Write discovery chunk B (remaining types)
      - Read discovery (all read types)
      - Write enrichment chunk A (with data + userName)
      - Write enrichment chunk B (with data + userName)

    Completed hours today: queried once on completion, then cached.
    Past days: handled separately by query_past_day + audit_cache.json.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    base = f"WHERE year = {year} AND month = {month} AND day = {day}"
    current_hour = now.hour
    today_str = f'{year}-{month:02d}-{day:02d}'
    all_rows = []

    # ── 1. Current hour: narrow 20-min window ─────────────────────────
    window_start = max(
        datetime(year, month, day, current_hour, tzinfo=timezone.utc),
        now - timedelta(minutes=20),
    )
    ws = window_start.strftime('%Y-%m-%d %H:%M:%S')
    we = now.strftime('%Y-%m-%d %H:%M:%S')
    tf = f" AND time >= TIMESTAMP '{ws}' AND time < TIMESTAMP '{we}'"

    write_a = WRITE_TYPES[:10]
    write_b = WRITE_TYPES[10:]

    current_queries = [
        # Discovery: write chunk A
        ('disc', f"SELECT type, time, source FROM business_audit_event_type "
                 f"{base}{tf} AND {_type_in_clause(write_a)} "
                 f"ORDER BY time DESC LIMIT 50"),
        # Discovery: write chunk B
        ('disc', f"SELECT type, time, source FROM business_audit_event_type "
                 f"{base}{tf} AND {_type_in_clause(write_b)} "
                 f"ORDER BY time DESC LIMIT 50"),
        # Discovery: all read types
        ('disc', f"SELECT type, time, source FROM business_audit_event_type "
                 f"{base}{tf} AND {_type_in_clause(READ_TYPES)} "
                 f"ORDER BY time DESC LIMIT 50"),
        # Catch-all: empty/unknown AuditEventType (type = 'AuditEventType :  ')
        ('enrich', f"SELECT type, time, source, data FROM business_audit_event_type "
                   f"{base}{tf} AND type LIKE 'AuditEventType%' "
                   f"AND data LIKE '%userName%' ORDER BY time DESC LIMIT 50"),
        # Enrichment: write chunk A with data column
        ('enrich', f"SELECT type, time, source, data FROM business_audit_event_type "
                   f"{base}{tf} AND {_type_in_clause(write_a)} "
                   f"AND data LIKE '%userName%' ORDER BY time DESC LIMIT 50"),
        # Enrichment: write chunk B with data column
        ('enrich', f"SELECT type, time, source, data FROM business_audit_event_type "
                   f"{base}{tf} AND {_type_in_clause(write_b)} "
                   f"AND data LIKE '%userName%' ORDER BY time DESC LIMIT 50"),
    ]

    print(f'[INFO] Current hour ({current_hour:02d}): {len(current_queries)} queries, '
          f'window {ws[11:]} to {we[11:]}')

    enriched_keys = set()
    enriched_rows = []
    discovery_rows = []

    for qtype, sql in current_queries:
        rows = _run_query(token, sql)
        if qtype == 'enrich':
            for r in rows:
                rkey = (r[0], r[1][:19])
                if rkey not in enriched_keys:
                    enriched_keys.add(rkey)
                    enriched_rows.append(r)
        else:
            discovery_rows.extend(rows)

    # Merge: enriched first, discovery fills gaps
    all_rows.extend(enriched_rows)
    gap = 0
    for r in discovery_rows:
        rkey = (r[0], r[1][:19])
        if rkey not in enriched_keys:
            enriched_keys.add(rkey)
            all_rows.append([r[0], r[1], r[2], '{}'])
            gap += 1

    print(f'[INFO] Current hour: {len(enriched_rows)} enriched + {gap} discovery '
          f'= {len(enriched_rows) + gap} events')

    # ── 2. Completed hours today: query once, then cache ──────────────
    hour_cache = _load_hour_cache()
    # Invalidate cache if it's from a different day
    if hour_cache.get('_date') != today_str:
        hour_cache = {'_date': today_str}

    cached_count = 0
    queried_count = 0

    for h in range(current_hour):  # hours 0..current_hour-1
        h_key = str(h)
        hour_end = datetime(year, month, day, h, tzinfo=timezone.utc) + timedelta(hours=1)
        age_min = (now - hour_end).total_seconds() / 60

        # Decide whether to trust the cache for this hour:
        # 1. Within TTL window: re-query even if cached (Iceberg may still be catching up)
        # 2. Stale-zero safety net: if cached as 0 rows and hour closed < STALE_ZERO window, re-query
        # 3. Otherwise: serve from cache
        in_cache = h_key in hour_cache
        within_ttl = age_min < HOUR_CACHE_TTL_MIN
        stale_zero = in_cache and len(hour_cache[h_key]) == 0 and age_min < HOUR_STALE_ZERO_MIN

        if in_cache and not within_ttl and not stale_zero:
            all_rows.extend(hour_cache[h_key])
            cached_count += len(hour_cache[h_key])
            continue

        if within_ttl:
            reason = f'within TTL ({int(age_min)}m < {HOUR_CACHE_TTL_MIN}m)'
        else:
            reason = f'stale-zero safety ({int(age_min)}m, 0 rows)'

        # Query this completed hour (reliable — fully committed Parquet)
        h_start = datetime(year, month, day, h, tzinfo=timezone.utc)
        h_end = h_start + timedelta(hours=1)
        hs = h_start.strftime('%Y-%m-%d %H:%M:%S')
        he = h_end.strftime('%Y-%m-%d %H:%M:%S')
        htf = f" AND time >= TIMESTAMP '{hs}' AND time < TIMESTAMP '{he}'"

        hour_rows = []
        all_chunks = list(_chunk_types(WRITE_TYPES, 10)) + list(_chunk_types(READ_TYPES, 10))
        for chunk in all_chunks:
            sql = (f"SELECT type, time, source, data FROM business_audit_event_type "
                   f"{base}{htf} AND {_type_in_clause(chunk)} "
                   f"ORDER BY time DESC LIMIT 200")
            hour_rows.extend(_run_query(token, sql))
        # Catch-all: empty/unknown AuditEventType events
        sql = (f"SELECT type, time, source, data FROM business_audit_event_type "
               f"{base}{htf} AND type LIKE 'AuditEventType%' "
               f"AND data LIKE '%userName%' ORDER BY time DESC LIMIT 200")
        hour_rows.extend(_run_query(token, sql))

        hour_cache[h_key] = hour_rows
        all_rows.extend(hour_rows)
        queried_count += len(hour_rows)
        print(f'[INFO] Hour {h:02d}: {len(hour_rows)} events (queried — {reason})')

    _save_hour_cache(hour_cache)

    if cached_count or queried_count:
        print(f'[INFO] Past hours today: {cached_count} cached + {queried_count} fresh')

    print(f'[INFO] Today total: {len(all_rows)} raw rows')
    return {'result_set': {'rows': all_rows}}


# ── Past-day queries & caching ────────────────────────────────────────

def query_past_day(token, year, month, day):
    """Query a completed past day using type IN lists per 1-hour block.
    Past days have fully committed Parquet, so data column is reliable.
    Returns raw rows list, same format as run_grpc_query."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    base = f"WHERE year = {year} AND month = {month} AND day = {day}"
    write_in = _type_in_clause(WRITE_TYPES)
    read_in = _type_in_clause(READ_TYPES)

    queries = []
    for h in range(24):
        # Write events
        queries.append(('write', h,
            f"SELECT type, time, source, data "
            f"FROM business_audit_event_type "
            f"{base} AND hour = {h} AND {write_in} "
            f"ORDER BY time DESC LIMIT 200"))
        # Read events
        queries.append(('read', h,
            f"SELECT type, time, source, data "
            f"FROM business_audit_event_type "
            f"{base} AND hour = {h} AND {read_in} "
            f"ORDER BY time DESC LIMIT 200"))
        # Catch-all: empty/unknown AuditEventType events
        queries.append(('catchall', h,
            f"SELECT type, time, source, data "
            f"FROM business_audit_event_type "
            f"{base} AND hour = {h} AND type LIKE 'AuditEventType%' "
            f"AND data LIKE '%userName%' ORDER BY time DESC LIMIT 200"))

    all_rows = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {
            pool.submit(_run_query, token, sql): (qtype, h)
            for qtype, h, sql in queries
        }
        for future in as_completed(futures):
            rows = future.result()
            all_rows.extend(rows)

    return all_rows


def load_cache():
    """Load cached past-day events from audit_cache.json."""
    if not os.path.exists(CACHE_FILE):
        return {}
    try:
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_cache(cache):
    """Save past-day events to audit_cache.json."""
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False)
    print(f'[OK] Cache saved ({len(cache)} days, {os.path.getsize(CACHE_FILE)} bytes)')


def process_day_rows(raw_rows):
    """Run a day's raw rows through the full pipeline: parse → dedup → build JS.
    Returns list of JS-ready event dicts."""
    rows = parse_rows({'result_set': {'rows': raw_rows}})
    if not rows:
        return []
    parsed = pass1_parse(rows)
    deduped = pass2_dedup(parsed)
    return build_js_rows(deduped)


def parse_rows(grpc_data):
    """Extract the rows array from grpcurl JSON output."""
    rs = grpc_data.get('resultSet', grpc_data.get('result_set', {}))
    rows = rs.get('rows', [])
    # grpcurl returns rows as objects with "values" arrays
    # Each value has a stringValue or intValue field
    parsed_rows = []
    for row in rows:
        if isinstance(row, list):
            # Already a flat list (same format as build_dedup_data.py)
            parsed_rows.append(row)
        elif isinstance(row, dict) and 'values' in row:
            # grpcurl protobuf JSON format: {values: [{stringValue: ...}, ...]}
            vals = []
            for v in row['values']:
                if 'stringValue' in v:
                    vals.append(v['stringValue'])
                elif 'intValue' in v:
                    vals.append(int(v['intValue']))
                elif 'int64Value' in v:
                    vals.append(int(v['int64Value']))
                elif 'doubleValue' in v:
                    vals.append(v['doubleValue'])
                else:
                    vals.append(str(v.get('value', '')))
            parsed_rows.append(vals)
        else:
            parsed_rows.append(row)
    return parsed_rows


# ── Pass 1: Parse SQL rows into intermediate records ──────────────────

# Event types to exclude from output (noise, not useful for governance)
EXCLUDED_EVENT_TYPES = {
    'ListDeploymentLifecycleStages',  # background page-load call, not a user action
}

# Users/sources to exclude (noisy service accounts with no governance value)
EXCLUDED_USERS = {
    'asset-store-service',
}

def pass1_parse(rows):
    """Parse raw SQL rows into structured records."""
    parsed = []
    for r in rows:
        raw_type = r[0]
        evt_type = raw_type.replace('AuditEventType : ', '')
        if evt_type in EXCLUDED_EVENT_TYPES:
            continue
        # Try label from stripped name first, then from full raw type
        label = LABEL_MAP.get(evt_type, LABEL_MAP.get(raw_type, evt_type))

        # Columns: [type, time, source, data] (4 raw columns, no computed cols)
        # Truncate raw timestamp "2026-04-24 18:37:22.123000 UTC" to minute
        time_min = r[1][:16]  # "2026-04-24 18:37"
        source = r[2]
        occurrences = 1  # raw rows, each is one occurrence
        try:
            data = json.loads(r[3]) if isinstance(r[3], str) else r[3]
        except (json.JSONDecodeError, TypeError):
            data = {}
        if data is None:
            data = {}

        # Skip "Operation" labels only when we have real data — if the data
        # is empty (pending lightweight event), the label is just a fallback
        # and filtering it would hide the event entirely
        if label.endswith('Operation') and data:
            continue

        # Determine operation
        op_raw = (data.get('operation') or {}).get('type', '')
        op_map = {
            'OPERATION_CREATE': 'Create',
            'OPERATION_UPDATE': 'Update',
            'OPERATION_DELETE': 'Delete',
        }
        operation = op_map.get(op_raw, '')
        if not operation:
            el = (evt_type + ' ' + label).lower()
            if 'create' in el or 'add' in el:
                operation = 'Create'
            elif 'publish' in el:
                operation = 'Publish'
            elif 'archive' in el:
                operation = 'Archive'
            elif 'activate' in el or 'toggle' in el:
                operation = 'Toggle'
            elif 'delete' in el:
                operation = 'Delete'
            elif 'update' in el:
                operation = 'Update'
            elif 'list' in el or 'get' in el or 'check' in el or 'view' in el or 'search' in el:
                operation = 'Read'
            else:
                operation = 'Action'

        outcome = (data.get('outcome') or {}).get('status', '')
        is_failed = outcome == 'OUTCOME_FAILURE'
        if is_failed:
            operation += ' (FAILED)'

        # Extract user — try multiple paths since platform events have different structures
        initiator = data.get('initiator') or {}
        user = (
            (initiator.get('metadata') or {}).get('userName', '')
            or initiator.get('name', '')
            or source
            or 'Unknown'
        )

        # Skip excluded users/sources
        if user in EXCLUDED_USERS or source in EXCLUDED_USERS:
            continue

        # ── Channel detection ──────────────────────────────────────────────
        # Rule 1 — UI
        #   The Shell UI BFF forwards the browser's Referer/Origin to every
        #   downstream gRPC call. Presence of platform-shell-ui in these
        #   headers is the definitive proof a human was at a browser —
        #   regardless of which actor (human or service account) executed it.
        #
        # Rule 2 — System
        #   ACTOR_SERVICE / ACTOR_SYSTEM = the FICO Platform's own autonomous
        #   internal processes (schedulers, pipelines). These are NOT API calls
        #   made by an external caller; the platform triggered them itself.
        #
        # Rule 3 — Load Test
        #   k6 performance test tool identifies itself in User-Agent.
        #
        # Rule 4 — API  (everything else)
        #   Any caller — human or machine — that hit the REST/gRPC endpoint
        #   directly without going through the Shell UI BFF.
        #   This includes service accounts using client_credentials OAuth2.
        #
        # NOTE: service account name patterns (-service, -account, -client)
        #   are NO LONGER used to infer System. A service account calling the
        #   API directly is an API call, not a System event.
        env = data.get('environment') or {}
        ua = env.get('User-Agent', '')
        referer = env.get('Referer', '')
        origin = env.get('Origin', '')
        actor_type = initiator.get('type', '')

        if 'k6' in ua:
            channel = 'Load Test'
        elif 'platform-shell-ui' in referer or 'platform-shell-ui' in origin:
            channel = 'UI'
        elif actor_type in ('ACTOR_SYSTEM', 'ACTOR_SERVICE'):
            channel = 'System'
        elif user in ('', 'Unknown'):
            channel = 'System'
        else:
            channel = 'API'

        # Build change string
        changes = data.get('changes') or {}
        before = changes.get('before') or {}
        after = changes.get('after') or {}
        change_parts = []
        for k in sorted(set(list(before.keys()) + list(after.keys()))):
            b = str(before.get(k, '(none)'))[:60]
            a = str(after.get(k, '(none)'))[:60]
            if b != a:
                change_parts.append(f'{k}: [{b}] -> [{a}]')
        if not change_parts:
            msgs = data.get('outcome', {}).get('messages', [])
            change_parts = [msgs[0][:120]] if msgs else ['(no change data)']
        change_str = ' | '.join(change_parts)

        hour = time_min[11:13]
        # Mark catch-up rows (empty data from Iceberg delay) so dedup
        # keeps them at minute-level instead of collapsing by hour
        is_pending = not data  # empty dict = catch-up row
        parsed.append({
            'label': label,
            'time': time_min,
            'hour': hour,
            'operation': operation,
            'user': user,
            'channel': channel,
            'occurrences': occurrences,
            'change_str': change_str,
            'is_failed': is_failed,
            'is_pending': is_pending,
        })
    return parsed


# ── Pass 2: Two-level dedup ───────────────────────────────────────────

def pass2_dedup(parsed):
    """Collapse by (label, user, time_bucket, is_failed).
    Human users (UI channel): dedup by MINUTE (keep nearly every action).
    System/API: Read ops grouped by day, write ops grouped by hour."""
    groups = OrderedDict()
    for rec in parsed:
        is_human = rec['channel'] == 'UI'
        is_pending = rec.get('is_pending', False)
        if is_human or is_pending:
            # Human users + pending catch-up events: keep per-minute
            time_bucket = rec['time']
        else:
            is_read = rec['operation'] in ('Read', 'Read (FAILED)')
            time_bucket = 'day' if is_read else rec['hour']
        key = (rec['label'], rec['user'], time_bucket, rec['is_failed'])
        if key not in groups:
            groups[key] = {
                'label': rec['label'],
                'time': rec['time'],
                'operation': rec['operation'],
                'user': rec['user'],
                'channel': rec['channel'],
                'occurrences': rec['occurrences'],
                'change_str': rec['change_str'],
            }
        else:
            groups[key]['occurrences'] += rec['occurrences']
    deduped = list(groups.values())
    deduped.sort(key=lambda x: x['time'], reverse=True)
    return deduped


def build_js_rows(deduped, start_id=1):
    """Convert deduped records to JS-ready dicts."""
    js_rows = []
    for i, rec in enumerate(deduped, start_id):
        # Skip null/empty event types
        if not rec['label'] or rec['label'].strip() == '' or rec['label'] == 'null':
            continue
        js_rows.append({
            'id': i,
            'eventType': rec['label'],
            'time': rec['time'],
            'operation': rec['operation'],
            'user': rec['user'],
            'channel': rec['channel'],
            'details': rec['change_str'].replace('\n', ' ').replace('\r', ''),
        })
    return js_rows


# ── Merge with existing data ──────────────────────────────────────────

def load_existing_events():
    """Load existing EVENTS array from audit_data.js if it exists."""
    if not os.path.exists(JS_FILE):
        return None
    with open(JS_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    # Strip comment line(s) at top, then parse "const EVENTS=[...];""
    # Find the JSON array between "const EVENTS=" and ";"
    match = re.search(r'const EVENTS\s*=\s*(\[.*\])\s*;', content, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None


def merge_events(existing, new_rows):
    """Merge new rows into existing, dedup by (eventType, time, user)."""
    seen = set()
    merged = []
    # Add existing first
    for ev in existing:
        key = (ev['eventType'], ev['time'], ev['user'])
        if key not in seen:
            seen.add(key)
            merged.append(ev)
    # Add new unique rows
    added = 0
    for ev in new_rows:
        key = (ev['eventType'], ev['time'], ev['user'])
        if key not in seen:
            seen.add(key)
            merged.append(ev)
            added += 1
    # Re-sort by time descending
    merged.sort(key=lambda x: x['time'], reverse=True)
    # Re-number IDs
    for i, ev in enumerate(merged, 1):
        ev['id'] = i
    return merged, added


def write_js(events, now_iso):
    """Write audit_data.js with metadata comment."""
    with open(JS_FILE, 'w', encoding='utf-8') as f:
        f.write(f'// Last updated: {now_iso} | Rows: {len(events)}\n')
        f.write('var EVENTS=')
        json.dump(events, f, ensure_ascii=False)
        f.write(';')
    print(f'[OK] Wrote {JS_FILE} ({len(events)} rows, {os.path.getsize(JS_FILE)} bytes)')


def write_state(now_iso):
    """Write current UTC timestamp to .last_fetch."""
    with open(STATE_FILE, 'w') as f:
        f.write(now_iso)
    print(f'[OK] State saved to {STATE_FILE}')


# ═══════════════════════════════════════════════════════════════════════
# Analytical Data Store (ADS) — supplementary near-real-time source
# ═══════════════════════════════════════════════════════════════════════

def ads_query(token, sql, host):
    """Run a Pinot SQL query against an ADS node. Returns list of row dicts."""
    payload = json.dumps({'query': sql})
    try:
        result = subprocess.run(
            [GRPCURL, '-insecure',
             '-H', f'Authorization: Bearer {token}',
             '-d', payload,
             host, ADS_SVC],
            capture_output=True, text=True, timeout=45
        )
        if '"columnDetails"' not in result.stdout:
            return []
        obj = json.loads(result.stdout)
        cols = [c['columnName'] for c in obj['results']['columnDetails']]
        return [{cols[i]: v for i, v in enumerate(row.get('values', []))}
                for row in obj['results'].get('rows', [])]
    except Exception as e:
        print(f'[WARN] ADS query error ({host[:30]}...): {e}')
        return []


def query_ads_hotlist(token, since_iso):
    """Fetch hotlist audit events from ADS EX node since a given ISO timestamp.
    This is the PRIMARY source for all hotlist entry operations.
    Uses double-quoted reserved words (type, time, source) for Pinot SQL."""
    sql = (
        f'SELECT "type", event_time, initiator__name, initiator__type, '
        f'outcome__status, changes__before, changes__after, environment, extensions, '
        f'resources, operation__type '
        f'FROM {ADS_HOTLIST_TABLE} '
        f'WHERE "source" = \'hotlist-management-service\' '
        f'AND event_time >= \'{since_iso}\' '
        f'ORDER BY ingestionTime DESC LIMIT 2000'
    )
    rows = ads_query(token, sql, ADS_EX_HOST)
    print(f'[INFO] ADS hotlist (PRIMARY): {len(rows)} raw rows (since {since_iso[:16]})')
    return rows


def query_ads_metering(token, since_iso):
    """Fetch feature-authoring metering events from ADS CS node."""
    sql = (
        f'SELECT "type", "time", "source", attributes, resource_metrics '
        f'FROM {ADS_METERING_TABLE} '
        f'WHERE "source" = \'feature-authoring-service-account\' '
        f'AND "time" >= \'{since_iso}\' '
        f'ORDER BY ingestionTime DESC LIMIT 200'
    )
    rows = ads_query(token, sql, ADS_CS_HOST)
    print(f'[INFO] ADS metering: {len(rows)} raw rows (since {since_iso[:16]})')
    return rows


def parse_ads_hotlist(rows):
    """Convert ADS BusinessAudit hotlist rows → JS event dicts.
    Uses Raw Store field-level change detail where available."""
    events = []
    for row in rows:
        raw_type = str(row.get('type', ''))
        evt_type = raw_type.replace('AuditEventType : ', '')
        if evt_type in EXCLUDED_EVENT_TYPES:
            continue
        label = LABEL_MAP.get(evt_type, LABEL_MAP.get(raw_type, evt_type))
        if not label or label == 'null':
            continue

        time_str = str(row.get('event_time', ''))
        if not time_str:
            continue
        time_min = time_str[:16].replace('T', ' ')  # "2026-05-05 01:10"

        user = str(row.get('initiator__name', '') or '')
        if not user or user in EXCLUDED_USERS:
            continue

        actor_type = str(row.get('initiator__type', ''))
        # Channel from environment headers
        env_str = str(row.get('environment', '{}'))
        try:
            env = json.loads(env_str)
            ua  = env.get('User-Agent', '')
            ref = env.get('Referer', '') + env.get('Origin', '')
        except Exception:
            ua, ref = '', ''

        if 'k6' in ua:
            channel = 'Load Test'
        elif 'hotlist-management-ui' in ref or 'platform-shell-ui' in ref:
            channel = 'UI'
        elif actor_type in ('ACTOR_SYSTEM', 'ACTOR_SERVICE'):
            channel = 'System'
        elif not ref and not ua:
            # ADS doesn't store browser headers (environment=null).
            # If actor is a human (has email or space in name) and not a service account,
            # default to UI — hotlist management is primarily a browser-based activity.
            is_human = ('@' in user or (' ' in user and '-' not in user.split('@')[0]))
            is_svc   = any(x in user for x in ('-service', '-account', '-client', 'resiliency', 'k6'))
            channel  = 'UI' if is_human and not is_svc else 'API'
        else:
            channel = 'API'

        # Operation
        outcome_str = str(row.get('outcome__status', ''))
        is_failed = 'FAILURE' in outcome_str
        el = (evt_type + ' ' + label).lower()
        if 'create' in el or 'add' in el:       op = 'Create'
        elif 'update' in el:                     op = 'Update'
        elif 'delete' in el:                     op = 'Delete'
        elif 'toggle' in el or 'activat' in el: op = 'Toggle'
        elif 'upload' in el:                     op = 'Upload'
        elif 'list' in el or 'get' in el:        op = 'Read'
        else:                                    op = 'Action'
        if is_failed:
            op += ' (FAILED)'

        # Change detail — use ADS before/after (mirrors Raw Store quality)
        before_str = str(row.get('changes__before', '{}'))
        after_str  = str(row.get('changes__after', '{}'))
        try:
            before = json.loads(before_str) if before_str and before_str not in ('{}','null','') else {}
            after  = json.loads(after_str)  if after_str  and after_str  not in ('{}','null','') else {}
            if not isinstance(before, dict): before = {}
            if not isinstance(after,  dict): after  = {}
        except Exception:
            before, after = {}, {}

        change_parts = []
        for k in sorted(set(list(before.keys()) + list(after.keys()))):
            b = str(before.get(k, '(none)'))[:60]
            a = str(after.get(k, '(none)'))[:60]
            if b != a:
                change_parts.append(f'{k}: [{b}] -> [{a}]')
        if not change_parts:
            # Try resources for hotlist name as fallback detail
            try:
                res_str = str(row.get('resources', '[]'))
                res = json.loads(res_str) if res_str and res_str != 'null' else []
                if res and isinstance(res, list):
                    names = [r.get('display_name', '') for r in res if r.get('display_name')]
                    if names:
                        change_parts = [f'hotlist: {", ".join(names)}']
            except Exception:
                pass
        if not change_parts:
            # Try extensions for request URI as fallback detail
            try:
                ext = json.loads(str(row.get('extensions', '{}')))
                uri = ext.get('request_uri', '')
                if uri:
                    change_parts = [f'endpoint: {uri}']
            except Exception:
                pass
        change_str = ' | '.join(change_parts) if change_parts else '(hotlist event)'

        events.append({
            'eventType': label,
            'time':      time_min,
            'operation': op,
            'user':      user,
            'channel':   channel,
            'details':   change_str,
            '_src':      'ADS-hotlist',
        })
    return events


def parse_ads_metering(rows):
    """Convert ADS BusinessMetering feature rows → JS event dicts.
    Metering has no before/after changes — provides who/when/what signal."""
    events = []
    for row in rows:
        raw_type = str(row.get('type', ''))
        label = ADS_METERING_LABEL.get(raw_type)
        if not label:
            continue

        time_str = str(row.get('time', ''))
        if not time_str:
            continue
        time_min = time_str[:16].replace('T', ' ')

        # Extract userName from attributes JSON
        # attributes: {"userName":{"ce_string":"alikhan@fico.com"}, "activeSU":{"ce_string":"..."}}
        attrs_str = str(row.get('attributes', '{}'))
        user = ''
        try:
            attrs = json.loads(attrs_str)
            user = (attrs.get('userName') or {}).get('ce_string', '')
        except Exception:
            pass
        if not user:
            user = str(row.get('source', '') or 'Unknown')
        if not user or user in EXCLUDED_USERS:
            continue

        # Operation from event sub-type
        sub = raw_type.replace('MeteringEventType : ', '')
        op = ADS_METERING_OP.get(sub, 'Action')

        # Feature detail from resource_metrics
        metrics_str = str(row.get('resource_metrics', '[]'))
        detail = '(ADS metering)'
        try:
            metrics = json.loads(metrics_str)
            # resource_metrics[0].resource.attributes[0].value.string_value = feature service
            # resource_metrics[0].scope_metrics[0].metrics[0].name = metric name
            if metrics:
                m = metrics[0]
                res_attrs = (m.get('resource') or {}).get('attributes', [])
                if res_attrs:
                    svc = (res_attrs[0].get('value') or {}).get('string_value', '')
                    if svc:
                        detail = f'service: {svc}'
                scope = (m.get('scope_metrics') or [{}])[0]
                metric_items = (scope.get('metrics') or [{}])
                for mi in metric_items:
                    dp_list = (mi.get('sum') or mi.get('gauge') or {}).get('data_points', [])
                    for dp in dp_list[:1]:
                        feat_attrs = dp.get('attributes', [])
                        for fa in feat_attrs:
                            v = (fa.get('value') or {}).get('string_value', '')
                            if v:
                                detail = f'feature: {v}'
        except Exception:
            pass

        events.append({
            'eventType': label,
            'time':      time_min,
            'operation': op,
            'user':      user,
            'channel':   'API',  # metering has no browser headers
            'details':   detail,
            '_src':      'ADS-metering',
        })
    return events


def merge_ads_events(rds_events, ads_hotlist_events, ads_metering_events):
    """Merge ADS events into RDS events.
    ADS hotlist is PRIMARY — always included, deduped at minute-level.
    ADS metering is supplementary — fills gaps, deduped at hour-level.
    RDS no longer has hotlist entry events (removed from type lists)."""
    seen = set()
    merged = []

    # 1. ADS hotlist events first (PRIMARY source for hotlist)
    ads_hl_added = 0
    for ev in ads_hotlist_events:
        key = (ev['eventType'], ev['time'][:16], ev['user'])  # minute-level dedup
        if key not in seen:
            seen.add(key)
            ev_clean = {k: v for k, v in ev.items() if not k.startswith('_')}
            merged.append(ev_clean)
            ads_hl_added += 1

    # 2. RDS events (feature authoring — no hotlist entry types)
    rds_added = 0
    for ev in rds_events:
        key = (ev['eventType'], ev['time'][:16], ev['user'])
        if key not in seen:
            seen.add(key)
            merged.append(ev)
            rds_added += 1

    # 3. ADS metering events (supplementary — fills feature authoring gaps)
    ads_met_added = 0
    for ev in ads_metering_events:
        key = (ev['eventType'], ev['time'][:13], ev['user'])  # hour-level dedup
        if key not in seen:
            seen.add(key)
            ev_clean = {k: v for k, v in ev.items() if not k.startswith('_')}
            merged.append(ev_clean)
            ads_met_added += 1

    print(f'[INFO] Merge: {ads_hl_added} ADS-hotlist (primary) + {rds_added} RDS + {ads_met_added} ADS-metering')
    return merged


# ═══════════════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════════════

def main():
    from datetime import timedelta

    now = datetime.now(timezone.utc)
    now_iso = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    print(f'=== refresh_audit.py  |  {now_iso} ===\n')

    # 1) Get OAuth token
    token = fetch_token()

    # 2) Today's date
    year, month, day = now.year, now.month, now.day
    today_str = f'{year}-{month:02d}-{day:02d}'

    # ── TODAY: always fresh query ──────────────────────────────────────
    print(f'[INFO] Querying today ({today_str}) ...')
    grpc_data = run_grpc_query(token, year, month, day, now=now)
    rows = parse_rows(grpc_data)
    print(f'[INFO] Today: {len(rows)} raw rows fetched')

    today_events = []
    if rows:
        parsed = pass1_parse(rows)
        deduped = pass2_dedup(parsed)
        today_events = build_js_rows(deduped)
    print(f'[INFO] Today: {len(today_events)} events after dedup')

    # ── PAST DAYS: load from cache or query if missing ─────────────────
    cache = load_cache()
    past_events = []

    for d in range(1, PAST_DAYS + 1):
        past_date = now - timedelta(days=d)
        date_str = past_date.strftime('%Y-%m-%d')

        if date_str in cache:
            cached = cache[date_str]
            past_events.extend(cached)
            print(f'[INFO] {date_str}: {len(cached)} events (cached)')
        else:
            # Query this past day and cache it
            print(f'[INFO] {date_str}: querying (not cached) ...')
            raw = query_past_day(token, past_date.year, past_date.month,
                                past_date.day)
            day_events = process_day_rows(raw)
            # PROTECTION: never overwrite a day that already has events with 0
            existing = cache.get(date_str, [])
            if len(day_events) == 0 and len(existing) > 0:
                print(f'[WARN] {date_str}: query returned 0 (stale snapshot?) — keeping {len(existing)} cached events')
                day_events = existing
            cache[date_str] = day_events
            past_events.extend(day_events)
            print(f'[INFO] {date_str}: {len(day_events)} events (fetched & cached)')

    # Prune cache: only keep last 7 days to avoid unbounded growth
    cutoff = (now - timedelta(days=7)).strftime('%Y-%m-%d')
    cache = {k: v for k, v in cache.items() if k >= cutoff}
    save_cache(cache)

    # ── MERGE: today + past days ───────────────────────────────────────
    all_events = today_events + past_events

    # ── ADS: hotlist (PRIMARY) + feature metering (supplement) ─────────
    # Query last 8 days to match our RDS window + cover any pipeline gaps
    ads_since = (now - timedelta(days=8)).strftime('%Y-%m-%dT%H:%M:%SZ')
    print(f'\n[INFO] Querying ADS sources (since {ads_since[:10]}) ...')

    # 1. Hotlist from ADS EX node — PRIMARY source (not supplement)
    ads_hl_rows  = query_ads_hotlist(token, ads_since)
    ads_hl_evts  = parse_ads_hotlist(ads_hl_rows)

    # 2. Feature metering from ADS CS node (supplementary)
    ads_met_rows = query_ads_metering(token, ads_since)
    ads_met_evts = parse_ads_metering(ads_met_rows)

    # Merge: ADS hotlist is PRIMARY, RDS provides feature authoring, metering fills gaps
    all_events = merge_ads_events(all_events, ads_hl_evts, ads_met_evts)

    # Sort by time descending, re-number IDs
    all_events.sort(key=lambda e: e['time'], reverse=True)
    for i, e in enumerate(all_events, 1):
        e['id'] = i

    print(f'[INFO] Total: {len(today_events)} RDS-today + {len(past_events)} RDS-past '
          f'+ {len(ads_hl_evts)} ADS-hotlist + {len(ads_met_evts)} ADS-metering = {len(all_events)} events')

    # ── Write output ───────────────────────────────────────────────────
    write_js(all_events, now_iso)
    write_state(now_iso)

    print(f'\n--- Summary ---')
    print(f'  Today ({today_str}):         {len(today_events)} events (RDS — feature authoring)')
    for d in range(1, PAST_DAYS + 1):
        ds = (now - timedelta(days=d)).strftime('%Y-%m-%d')
        cnt = len(cache.get(ds, []))
        print(f'  Past  ({ds}):         {cnt} events (RDS — feature authoring)')
    print(f'  ADS hotlist (PRIMARY):   {len(ads_hl_evts)} events')
    print(f'  ADS metering (suppl.):   {len(ads_met_evts)} events')
    print(f'  Total in file:           {len(all_events)}')
    print(f'  Timestamp:               {now_iso}')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--serve':
        # Run as a threaded HTTP server so static files serve while refresh runs
        from http.server import HTTPServer, SimpleHTTPRequestHandler
        from socketserver import ThreadingMixIn
        import threading

        PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8099

        class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
            daemon_threads = True

        class RefreshHandler(SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=BASE_DIR, **kwargs)

            def do_GET(self):
                if self.path == '/api/refresh':
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    try:
                        main()
                        # Read back the written JS to get count
                        with open(JS_FILE, 'r', encoding='utf-8') as f:
                            content = f.read()
                        import re as _re
                        m = _re.search(r'Rows:\s*(\d+)', content)
                        count = int(m.group(1)) if m else 0
                        now_iso = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
                        resp = json.dumps({'status': 'ok', 'rows': count, 'timestamp': now_iso})
                    except Exception as e:
                        resp = json.dumps({'status': 'error', 'message': str(e)})
                    self.wfile.write(resp.encode())
                elif self.path.startswith('/api/'):
                    self.send_response(404)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(b'{"error":"not found"}')
                else:
                    # Serve static files (audit_data.js, html, css, etc.)
                    super().do_GET()

            def do_OPTIONS(self):
                self.send_response(200)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
                self.end_headers()

            def log_message(self, format, *args):
                print(f'[HTTP] {args[0]}')

        server = ThreadedHTTPServer(('127.0.0.1', PORT), RefreshHandler)

        # Server-side refresh timer: keeps audit_data.js fresh every 3 min
        # Browser just reloads the file — no long-running fetch needed
        def _server_refresh_loop():
            import time as _time
            _time.sleep(5)  # initial delay to let server start
            while True:
                try:
                    print('[AUTO] Running server-side refresh ...')
                    main()
                    print('[AUTO] Refresh complete.')
                except Exception as e:
                    print(f'[AUTO] Refresh error: {e}')
                _time.sleep(180)  # every 3 minutes

        refresh_thread = threading.Thread(target=_server_refresh_loop, daemon=True)
        refresh_thread.start()

        print(f'=== Audit refresh server running on http://localhost:{PORT} ===')
        print(f'    Dashboard: http://localhost:{PORT}/platform-governance-v2.html')
        print(f'    Refresh:   http://localhost:{PORT}/api/refresh')
        print(f'    Auto-refresh: every 3 minutes (server-side)')
        print(f'    Press Ctrl+C to stop.\n')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('\nServer stopped.')
    else:
        main()
