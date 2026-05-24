import json, subprocess, ssl, urllib.request
from datetime import datetime, timezone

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


def run(sql):
    payload = json.dumps({'parent': DB, 'sql_statement': {'sql': sql}, 'page_size': 10})
    cmd = [r'C:\Users\AliKhan\bin\grpcurl.exe', '-insecure',
           '-H', f'Authorization: Bearer {token}', '-d', payload,
           HOST, 'fico.platform.rawdatastore.v1beta1.RawDataStoreService/ExecuteQuery']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        return None, None
    data = json.loads(r.stdout)
    rs = data.get('resultSet', data.get('result_set', {}))
    return rs.get('rows', []), rs.get('column_metadata', rs.get('columnMetadata', []))


print(f'nsds-0002  |  Now: {now.strftime("%H:%M UTC")}')
print()

# Latest event (any type)
rows, cols = run('SELECT time, type, source FROM business_audit_event_type ORDER BY time DESC LIMIT 1')
if cols and not rows:
    print('Latest event: STALE snapshot (metadata-only)')
elif rows:
    vals = [v.get('stringValue', '') for v in rows[0]['values']] if isinstance(rows[0], dict) else rows[0]
    t = str(vals[0])[:19]
    from datetime import datetime as dt2
    le = dt2.strptime(t, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
    lag = int((now - le).total_seconds() // 60)
    print(f'Latest event:  {t} UTC  ({lag}m behind)')
    print(f'Type:          {str(vals[1])[:60]}')
    print(f'Source:        {vals[2]}')
else:
    print('Latest event: 0 rows returned')

print()

# Latest AuditEventType events
print('Latest AuditEventType events:')
rows2, cols2 = run(
    f"SELECT type, time, source FROM business_audit_event_type "
    f"WHERE year={now.year} AND month={now.month} "
    f"AND type LIKE 'AuditEventType%' ORDER BY time DESC LIMIT 10"
)
if cols2 and not rows2:
    print('  STALE snapshot')
elif rows2:
    for row in rows2:
        vals = [v.get('stringValue', '') for v in row['values']] if isinstance(row, dict) else row
        print(f'  {str(vals[1])[:16]}  {str(vals[0]).replace("AuditEventType : ", "")[:40]}  {vals[2]}')
else:
    print('  0 AuditEventType rows')
