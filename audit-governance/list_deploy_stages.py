import json, subprocess, ssl, urllib.request

TOKEN_URL = 'https://openam-fico-usw2-staging.id.forgerock.io:443/am/oauth2/alpha/access_token'
AUTH_HEADER = 'Basic YW5hbHl0aWNhbC1kYXRhLXN0b3JlLWludGVybmFsLWNsaWVudDpOTTZKUlV3U3FYQ2pwT015bXQ4cTg1TFplVGRnZVlBaXFvR2EzbHVESlE1dkhKM1o3dVY4dzFlT3RSR3hsZE1w'
ctx = ssl._create_unverified_context()
body = b'grant_type=client_credentials&scope=default'
req = urllib.request.Request(TOKEN_URL, data=body,
    headers={'Content-Type':'application/x-www-form-urlencoded','Authorization':AUTH_HEADER}, method='POST')
with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
    token = json.loads(resp.read().decode())['access_token']
print('[OK] Token obtained')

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

# 1. Volume by day
print('\n=== ListDeploymentLifecycleStages: volume by day (April 2026) ===')
rows = run("""SELECT year, month, day, COUNT(*) as cnt
FROM business_audit_event_type
WHERE type = 'AuditEventType : ListDeploymentLifecycleStages'
  AND year = 2026 AND month = 4
GROUP BY year, month, day
ORDER BY day DESC LIMIT 10""")
for r in rows:
    print(f'  2026-04-{r[2]:>2}: {r[3]} events')

# 2. Sources
print('\n=== Sources (last 3 days) ===')
rows2 = run("""SELECT source, COUNT(*) as cnt
FROM business_audit_event_type
WHERE type = 'AuditEventType : ListDeploymentLifecycleStages'
  AND year = 2026 AND month = 4 AND day >= 25
GROUP BY source
ORDER BY cnt DESC LIMIT 10""")
for r in rows2:
    print(f'  {r[1]:>6}x  source={r[0]}')

# 3. Sample data payload
print('\n=== Sample events with data (today) ===')
rows3 = run("""SELECT type, time, source, data
FROM business_audit_event_type
WHERE type = 'AuditEventType : ListDeploymentLifecycleStages'
  AND year = 2026 AND month = 4 AND day = 28
  AND data LIKE '%userName%'
ORDER BY time DESC LIMIT 5""")
print(f'{len(rows3)} rows with data')
for r in rows3[:3]:
    try:
        d = json.loads(r[3]) if r[3] else {}
    except:
        d = {}
    user = (d.get('initiator',{}).get('metadata',{}) or {}).get('userName','?')
    op = (d.get('operation',{}) or {}).get('type','?')
    outcome = (d.get('outcome',{}) or {}).get('status','?')
    env = d.get('environment',{}) or {}
    referer = env.get('Referer','')
    ua = env.get('User-Agent','')[:80]
    resources = [res.get('name','') for res in (d.get('resources',[]) or [])]
    actor_type = d.get('initiator',{}).get('type','?')
    print(f'  [{r[1][:19]}] user={user}')
    print(f'    op={op} | outcome={outcome} | actor_type={actor_type}')
    print(f'    source={r[2]}')
    print(f'    referer={referer[:70]}')
    print(f'    UA={ua}')
    print(f'    resources={resources[:3]}')
    print()

# 4. Human-triggered?
print('=== UI/human triggered? ===')
rows4 = run("""SELECT time, source, data
FROM business_audit_event_type
WHERE type = 'AuditEventType : ListDeploymentLifecycleStages'
  AND year = 2026 AND month = 4 AND day >= 26
  AND data LIKE '%platform-shell-ui%'
ORDER BY time DESC LIMIT 5""")
print(f'  With platform-shell-ui referer: {len(rows4)}')

rows5 = run("""SELECT time, source, data
FROM business_audit_event_type
WHERE type = 'AuditEventType : ListDeploymentLifecycleStages'
  AND year = 2026 AND month = 4 AND day >= 26
  AND data LIKE '%@fico.com%'
ORDER BY time DESC LIMIT 5""")
print(f'  With @fico.com username: {len(rows5)}')
for r in rows5[:3]:
    try:
        d = json.loads(r[3]) if r[3] else {}
    except:
        d = {}
    user = (d.get('initiator',{}).get('metadata',{}) or {}).get('userName','?')
    print(f'    [{r[1][:19]}] user={user} source={r[2]}')
