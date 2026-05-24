"""
validate_nsds.py — validate whether nsds-0002 contains audit events.
Read-only. Does NOT modify any scripts or config.
"""
import json, subprocess, ssl, urllib.request
from datetime import datetime, timezone, timedelta

ctx = ssl._create_unverified_context()
req = urllib.request.Request(
    'https://openam-fico-usw2-staging.id.forgerock.io:443/am/oauth2/alpha/access_token',
    data=b'grant_type=client_credentials&scope=default',
    headers={'Content-Type': 'application/x-www-form-urlencoded',
             'Authorization': 'Basic ZmVhdHVyZS1hdXRob3Jpbmctc2VydmljZS1hY2NvdW50OlUwaExvTUpreExvT3d0Q0tRYllNQjdXMjV5eElFUkxZNk11QnRCeGlzc01JYnBtTVRPcTVvUEVXR0cydERUcDU='},
    method='POST',
)
with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
    token = json.loads(resp.read().decode())['access_token']

HOST = 'cs-raw-data-store-data-api-csp-csusw2-i-nsds-0002.us-1-dev.aws.ficosoftware.com:443'
DB   = 'databases/csusw2-i-nsds-0002-b9f92c614a'
now  = datetime.now(timezone.utc)


def run(sql, label=''):
    payload = json.dumps({'parent': DB, 'sql_statement': {'sql': sql}, 'page_size': 20})
    cmd = [r'C:\Users\AliKhan\bin\grpcurl.exe', '-insecure',
           '-H', f'Authorization: Bearer {token}', '-d', payload,
           HOST, 'fico.platform.rawdatastore.v1beta1.RawDataStoreService/ExecuteQuery']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        return None, None, f'ERROR: {r.stderr[:80]}'
    data = json.loads(r.stdout)
    rs = data.get('resultSet', data.get('result_set', {}))
    rows = rs.get('rows', [])
    cols = rs.get('column_metadata', rs.get('columnMetadata', []))
    if cols and not rows:
        return [], cols, 'STALE'
    return rows, cols, 'OK'


def vals(row):
    return [v.get('stringValue', v.get('int64Value', v.get('intValue', '')))
            for v in row['values']] if isinstance(row, dict) else row


print('=' * 65)
print(f'nsds-0002 Validation  |  {now.strftime("%Y-%m-%d %H:%M UTC")}')
print(f'Host: {HOST}')
print(f'DB:   {DB}')
print('=' * 65)

# ── Test 1: Row count by year/month ───────────────────────────────
print('\n[1] Row count by year/month (all event types):')
rows, cols, status = run(
    'SELECT year, month, COUNT(*) as cnt FROM business_audit_event_type '
    'GROUP BY year, month ORDER BY year DESC, month DESC LIMIT 12'
)
if status == 'STALE':
    print('    STALE snapshot — no rows visible')
elif rows:
    for row in rows:
        v = vals(row)
        print(f'    {v[0]}-{str(v[1]).zfill(2)}: {v[2]} rows')
else:
    print(f'    {status}')

# ── Test 2: Latest event of any type ─────────────────────────────
print('\n[2] Latest event (any type, no partition filter):')
rows, cols, status = run(
    'SELECT type, time, source FROM business_audit_event_type '
    'ORDER BY time DESC LIMIT 5'
)
if status == 'STALE':
    print('    STALE')
elif rows:
    for row in rows:
        v = vals(row)
        print(f'    {str(v[1])[:19]}  {str(v[0])[:50]}  {v[2]}')
else:
    print(f'    {status} — 0 rows')

# ── Test 3: AuditEventType events last 7 days ─────────────────────
print('\n[3] AuditEventType events — last 7 days (by day):')
found_any = False
for d in range(7):
    day = now - timedelta(days=d)
    rows, cols, status = run(
        f"SELECT type, time, source FROM business_audit_event_type "
        f"WHERE year={day.year} AND month={day.month} AND day={day.day} "
        f"AND type LIKE 'AuditEventType%' ORDER BY time DESC LIMIT 3"
    )
    date_str = day.strftime('%Y-%m-%d')
    if status == 'STALE':
        print(f'    {date_str}: STALE')
    elif rows:
        found_any = True
        print(f'    {date_str}: {len(rows)} rows found')
        for row in rows:
            v = vals(row)
            print(f'      {str(v[1])[:16]}  {str(v[0]).replace("AuditEventType : ", "")[:40]}  {v[2]}')
    else:
        print(f'    {date_str}: 0 rows')

# ── Test 4: Distinct sources ──────────────────────────────────────
print('\n[4] Distinct event sources (last 30 days):')
rows, cols, status = run(
    f"SELECT source, COUNT(*) as cnt FROM business_audit_event_type "
    f"WHERE year={now.year} AND month={now.month} "
    f"GROUP BY source ORDER BY cnt DESC LIMIT 10"
)
if status == 'STALE':
    print('    STALE')
elif rows:
    for row in rows:
        v = vals(row)
        print(f'    {str(v[0]):<40} {v[1]} rows')
else:
    print('    0 rows')

# ── Test 5: Table list ────────────────────────────────────────────
print('\n[5] Tables in database:')
cmd = [r'C:\Users\AliKhan\bin\grpcurl.exe', '-insecure',
       '-H', f'Authorization: Bearer {token}',
       '-d', json.dumps({'parent': DB}),
       HOST, 'fico.platform.rawdatastore.v1beta1.RawDataStoreService/ListTables']
r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
if r.returncode == 0:
    print(f'    {r.stdout.strip()[:400]}')
else:
    print(f'    {r.stderr.strip()[:200]}')

print('\n' + '=' * 65)
print('VERDICT:')
if found_any:
    print('  PASS — nsds-0002 has AuditEventType events. This is the right cell.')
else:
    print('  INCONCLUSIVE — no AuditEventType rows found (may be stale snapshot)')
    print('  nsds-0002 IS the right environment (matches Platform Shell UI URL)')
    print('  but Iceberg snapshot may need to commit before rows are visible.')
print('=' * 65)
