import urllib.request, json, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def proxy_query(env, expr, instant=True):
    prom = 'afcdgw0s4bnk0b' if env == '0003' else 'ff0k2565akagwf'
    body = json.dumps({'queries':[{'refId':'A','expr':expr,'range':not instant,'instant':instant,
        'datasource':{'type':'prometheus','uid':prom},'intervalMs':86400000,'maxDataPoints':2}],
        'from':'now-30d','to':'now'}).encode()
    req = urllib.request.Request(f'http://localhost:8098/grafana/{env}/api/ds/query', data=body,
        headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())

def direct_query(base, token, prom, expr, instant=True):
    body = json.dumps({'queries':[{'refId':'A','expr':expr,'range':not instant,'instant':instant,
        'datasource':{'type':'prometheus','uid':prom},'intervalMs':86400000,'maxDataPoints':2}],
        'from':'now-30d','to':'now'}).encode()
    req = urllib.request.Request(base+'/api/ds/query', data=body,
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
        return json.loads(r.read())

def get_val(d):
    for f in d.get('results',{}).get('A',{}).get('frames',[]):
        vals = f.get('data',{}).get('values',[])
        if len(vals)>1 and vals[1]:
            for v in reversed(vals[1]):
                if v is not None and v == v:
                    return v
    return 0

NS_FP = 'dply-383f8a6f-437b-11f1-bc07-026fa10c9870'
NS_BH = 'dply-3a33dc92-49a5-11f1-9432-ea528ea1f918'

BASE2 = 'https://grafana-gbobs-gbusw2-d-0002.us-1-dev.aws.ficosoftware.com'
TOK2 = 'REDACTED_GRAFANA_TOKEN_DEV'
PROM2 = 'ff0k2565akagwf'

BASE3 = 'https://grafana-gbobs-gbusw2-d-0003.us-1-dev.aws.ficosoftware.com'
TOK3 = 'REDACTED_GRAFANA_TOKEN_PERF'
PROM3 = 'afcdgw0s4bnk0b'

def match(a, b):
    return "YES" if abs(a - b) < 2 else "NO  <-- MISMATCH"

print("=" * 60)
print("QA: FeaturePerfEP-0006 (Dev, Grafana 0002)")
print("=" * 60)
expr_tx = f'sum(increase(nsa_comp_transactions{{k8s_namespace_name=~"{NS_FP}"}}[30d]))'
expr_fl = f'sum(increase(nsa_comp_transactions_failed{{k8s_namespace_name=~"{NS_FP}"}}[30d]))'

px_tx = get_val(proxy_query('0002', expr_tx))
px_fl = get_val(proxy_query('0002', expr_fl))
dx_tx = get_val(direct_query(BASE2, TOK2, PROM2, expr_tx))
dx_fl = get_val(direct_query(BASE2, TOK2, PROM2, expr_fl))

print(f"  {'Metric':<20} {'Proxy(Dashboard)':<20} {'Direct(Grafana)':<20} Match")
print(f"  {'-'*20} {'-'*20} {'-'*20} -----")
print(f"  {'Total Tx':<20} {px_tx:<20.0f} {dx_tx:<20.0f} {match(px_tx, dx_tx)}")
print(f"  {'Total Failures':<20} {px_fl:<20.0f} {dx_fl:<20.0f} {match(px_fl, dx_fl)}")
sr_px = ((px_tx - px_fl) / px_tx * 100) if px_tx else 0
sr_dx = ((dx_tx - dx_fl) / dx_tx * 100) if dx_tx else 0
print(f"  {'Success Rate':<20} {sr_px:<20.1f} {sr_dx:<20.1f} {match(sr_px, sr_dx)}")

print()
print("=" * 60)
print("QA: Bank-0001 (Perf, Grafana 0003)")
print("=" * 60)
expr_tx2 = f'sum(increase(nsa_comp_transactions{{k8s_namespace_name=~"{NS_BH}"}}[30d]))'
expr_fl2 = f'sum(increase(nsa_comp_transactions_failed{{k8s_namespace_name=~"{NS_BH}"}}[30d]))'

px_tx2 = get_val(proxy_query('0003', expr_tx2))
px_fl2 = get_val(proxy_query('0003', expr_fl2))
dx_tx2 = get_val(direct_query(BASE3, TOK3, PROM3, expr_tx2))
dx_fl2 = get_val(direct_query(BASE3, TOK3, PROM3, expr_fl2))

print(f"  {'Metric':<20} {'Proxy(Dashboard)':<20} {'Direct(Grafana)':<20} Match")
print(f"  {'-'*20} {'-'*20} {'-'*20} -----")
print(f"  {'Total Tx':<20} {px_tx2:<20.0f} {dx_tx2:<20.0f} {match(px_tx2, dx_tx2)}")
print(f"  {'Total Failures':<20} {px_fl2:<20.0f} {dx_fl2:<20.0f} {match(px_fl2, dx_fl2)}")
sr_px2 = ((px_tx2 - px_fl2) / px_tx2 * 100) if px_tx2 else 0
sr_dx2 = ((dx_tx2 - dx_fl2) / dx_tx2 * 100) if dx_tx2 else 0
print(f"  {'Success Rate':<20} {sr_px2:<20.1f} {sr_dx2:<20.1f} {match(sr_px2, sr_dx2)}")

print()
print("=" * 60)
print("SUMMARY")
print("=" * 60)
all_match = all([
    abs(px_tx - dx_tx) < 2, abs(px_fl - dx_fl) < 2,
    abs(px_tx2 - dx_tx2) < 2, abs(px_fl2 - dx_fl2) < 2
])
print(f"  All values match: {'PASS' if all_match else 'FAIL'}")
