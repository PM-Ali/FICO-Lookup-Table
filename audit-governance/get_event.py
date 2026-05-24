import json, subprocess, ssl, urllib.request

TOKEN_URL = 'https://openam-fico-usw2-staging.id.forgerock.io:443/am/oauth2/alpha/access_token'
AUTH_HEADER = 'Basic YW5hbHl0aWNhbC1kYXRhLXN0b3JlLWludGVybmFsLWNsaWVudDpOTTZKUlV3U3FYQ2pwT015bXQ4cTg1TFplVGRnZVlBaXFvR2EzbHVESlE1dkhKM1o3dVY4dzFlT3RSR3hsZE1w'
ctx = ssl._create_unverified_context()
body = b'grant_type=client_credentials&scope=default'
req = urllib.request.Request(TOKEN_URL, data=body,
    headers={'Content-Type':'application/x-www-form-urlencoded','Authorization':AUTH_HEADER}, method='POST')
with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
    token = json.loads(resp.read().decode())['access_token']

GRPCURL = r'C:\Users\AliKhan\bin\grpcurl.exe'
GRPC_HOST = 'cs-raw-data-store-data-api-csp-csusw2-d-nsci-0006.us-1-dev.aws.ficosoftware.com:443'
GRPC_SERVICE = 'fico.platform.rawdatastore.v1beta1.RawDataStoreService/ExecuteQuery'
DATABASE = 'databases/csusw2-d-nsci-0006-b9f92c614a'

def run(sql):
    payload = json.dumps({'parent': DATABASE, 'sql_statement': {'sql': sql}, 'page_size': 200})
    cmd = [GRPCURL, '-insecure', '-H', f'Authorization: Bearer {token}', '-d', payload, GRPC_HOST, GRPC_SERVICE]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        print(f'ERROR: {r.stderr[:200]}')
        return []
    data = json.loads(r.stdout)
    rs = data.get('resultSet', data.get('result_set', {}))
    rows = rs.get('rows', [])
    parsed = []
    for row in rows:
        if isinstance(row, dict) and 'values' in row:
            vals = [v.get('stringValue', str(list(v.values())[0]) if v else '') for v in row['values']]
            parsed.append(vals)
        elif isinstance(row, list):
            parsed.append(row)
    return parsed

# Exact event at 12:06 on Apr 28
rows = run("""
SELECT type, time, source, data
FROM business_audit_event_type
WHERE year = 2026 AND month = 4 AND day = 28
  AND type = 'AuditEventType : ListDeploymentLifecycleStages'
  AND time >= TIMESTAMP '2026-04-28 12:06:00'
  AND time < TIMESTAMP '2026-04-28 12:07:00'
ORDER BY time DESC LIMIT 10
""")

print(f'Found {len(rows)} event(s) at 12:06 on Apr 28\n')
for r in rows:
    try:
        d = json.loads(r[3]) if r[3] else {}
    except:
        d = {}

    initiator  = d.get('initiator', {}) or {}
    meta       = initiator.get('metadata', {}) or {}
    operation  = d.get('operation', {}) or {}
    outcome    = d.get('outcome', {}) or {}
    env        = d.get('environment', {}) or {}
    extensions = d.get('extensions', {}) or {}
    resources  = d.get('resources', []) or []
    changes    = d.get('changes', {}) or {}
    trace      = d.get('trace_context', {}) or {}

    print('━' * 60)
    print(f'  Timestamp  : {r[1]}')
    print(f'  Event Type : {r[0].replace("AuditEventType : ", "")}')
    print(f'  Source     : {r[2]}')
    print()
    print(f'  ── Initiator ──')
    print(f'  User Name  : {meta.get("userName", "?")}')
    print(f'  Full Name  : {initiator.get("name", "?")}')
    print(f'  Actor Type : {initiator.get("type", "?")}')
    print(f'  User ID    : {initiator.get("id", "?")}')
    print(f'  Org Unit   : {meta.get("ou", "?")}')
    print()
    print(f'  ── Operation ──')
    print(f'  Op Type    : {operation.get("type", "?")}')
    print(f'  Method     : {extensions.get("method_name", "?")}')
    print(f'  Outcome    : {outcome.get("status", "?")}  (code={outcome.get("code","?")})')
    msgs = outcome.get('messages', [])
    if msgs:
        print(f'  Message    : {msgs[0]}')
    print()
    print(f'  ── Environment ──')
    print(f'  Referer    : {env.get("Referer", "(none)")}')
    print(f'  Origin     : {env.get("Origin", "(none)")}')
    print(f'  User-Agent : {env.get("User-Agent", "(none)")}')
    print(f'  Source IP  : {env.get("source_ip", "(none)")}')
    print()
    print(f'  ── Resources ──')
    if resources:
        for res in resources:
            print(f'  {res}')
    else:
        print('  (none)')
    print()
    print(f'  ── Changes ──')
    before = changes.get('before', {})
    after  = changes.get('after', {})
    if before or after:
        print(f'  Before: {before}')
        print(f'  After : {after}')
    else:
        print('  (no changes recorded)')
    print()
    print(f'  ── Trace ──')
    print(f'  Trace ID   : {trace.get("trace_id", "?")}')
    print(f'  Event ID   : {d.get("event_id", "?")}')
    print()
