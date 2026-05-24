#!/usr/bin/env python3
"""
QA: Reconciliation Double-Count Check for New-Bank-0001
Sends N test transactions, waits for metrics, then queries Grafana
to verify per-node counts don't exceed total ingress.
"""
import urllib.request, json, ssl, sys, time, uuid, random
from datetime import datetime, timezone

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# ── Config ──
NS = 'dply-96d0ca92-50c3-11f1-af82-36fae470c57b'
ENDPOINT = 'https://dev-exusw2-d-nspf-0001.us-1-dev.aws.ficosoftware.com/96d0ca92-50c3-11f1-af82-36fae470c57b/v1/Bank'
TOKEN = sys.argv[1] if len(sys.argv) > 1 else ''
NUM_TX = int(sys.argv[2]) if len(sys.argv) > 2 else 5

# Grafana (Perf 0003)
GRAFANA_BASE = 'https://grafana-gbobs-gbusw2-d-0003.us-1-dev.aws.ficosoftware.com'
GRAFANA_TOKEN = 'REDACTED_GRAFANA_TOKEN_PERF'
PROM_UID = 'afcdgw0s4bnk0b'

# ── Helpers ──
def grafana_query(expr, instant=True):
    body = json.dumps({
        'queries': [{'refId': 'A', 'expr': expr, 'range': not instant, 'instant': instant,
                     'datasource': {'type': 'prometheus', 'uid': PROM_UID},
                     'intervalMs': 86400000, 'maxDataPoints': 2}],
        'from': 'now-5m', 'to': 'now'
    }).encode()
    req = urllib.request.Request(GRAFANA_BASE + '/api/ds/query', data=body,
        headers={'Authorization': 'Bearer ' + GRAFANA_TOKEN, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
        return json.loads(r.read())

def get_val(d):
    for f in d.get('results', {}).get('A', {}).get('frames', []):
        vals = f.get('data', {}).get('values', [])
        if len(vals) > 1 and vals[1]:
            for v in reversed(vals[1]):
                if v is not None and v == v:
                    return round(v)
    return 0

def get_by_label(d, label_key='node_id'):
    """Extract per-label values from Grafana frames."""
    results = {}
    for f in d.get('results', {}).get('A', {}).get('frames', []):
        node_id = ''
        fields = f.get('schema', {}).get('fields', [])
        for field in fields:
            labels = field.get('labels', {})
            if label_key in labels:
                node_id = labels[label_key]
        vals = f.get('data', {}).get('values', [])
        count = 0
        if len(vals) > 1 and vals[1]:
            for v in reversed(vals[1]):
                if v is not None and v == v:
                    count = round(v)
                    break
        if node_id:
            results[node_id] = results.get(node_id, 0) + count
    return results

def send_transaction():
    now = datetime.now(timezone.utc)
    payload = {
        "depositWithdrawalFlag": "W", "paymentOrderFlag": "Y",
        "debitAcctBankId": "RBOS0001", "debitAcctBranchId": "BR-1042",
        "debitAcctSortCode": "12-34-56", "debitAcctCountry": "US",
        "debitSegmentId": "SEG-PREM", "debitSegmentLevel": "PREMIUM",
        "debitCurrencyCode": "USD", "debitName": "QA Test User",
        "debitMessage": "Reconciliation QA test",
        "creditAcctBankId": "CHAS0002", "creditAcctBranchId": "BR-2087",
        "creditAcctSortCode": "65-43-21", "creditSegmentId": "SEG-STD",
        "creditSegmentLevel": "STANDARD", "creditCurrencyCode": "USD",
        "creditName": "QA Vendor LLC",
        "creditMessage": "QA-recon-test",
        "exchangeRate": 1.0,
        "transactionTimeMilliseconds": int(now.timestamp() * 1000),
        "transactionCurrencyCode": "USD", "transactionCurrencyConversionRate": 1.0,
        "transactionStreet": "100 QA Street", "transactionPostalCode": "10001",
        "transactionCity": "New York", "transactionStateProvince": "NY",
        "transactionCountryCode": "US", "processingType": "ACH",
        "authentication": "MFA", "serviceRepresentativeId": "", "decision": "",
        "reversalIndicator": "N", "reversedTransactionDate": "",
        "reversedTransactionTime": "", "reversalReason": "",
        "recurringFrequency": "ONCE", "recurringExpireDate": "",
        "sessionId": str(uuid.uuid4()), "modelControl1": "", "modelControl2": "",
        "modelControl3": "", "modelControl4": "",
        "debitCustomerId": f"QA-CUST-{random.randint(1000,9999)}",
        "debitAcctNumber": f"{random.randint(1000000000,9999999999)}",
        "debitAmount": round(random.uniform(50, 500), 2),
        "debitDate": now.strftime('%Y-%m-%d'),
        "creditCustomerId": f"QA-VEND-{random.randint(1000,9999)}",
        "creditAcctNumber": f"{random.randint(1000000000,9999999999)}",
        "creditAmount": round(random.uniform(50, 500), 2),
        "creditDate": now.strftime('%Y-%m-%d'),
        "transactionReferenceNumber": f"QA-RECON-{uuid.uuid4().hex[:8]}",
        "transactionDate": now.strftime('%Y-%m-%d'),
        "transactionTime": now.strftime('%H:%M:%S'),
        "transactionAmount": round(random.uniform(50, 500), 2),
        "transactionType": "TRANSFER", "accessChannel": "ONLINE_BANKING",
        "processingChannel": "ACH", "internationalIndicator": "N",
        "deviceId": f"QA-DEV-{uuid.uuid4().hex[:8]}", "onUsFlag": "N",
        "creditAcctCountry": "US"
    }
    body = json.dumps(payload).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method='POST', headers={
        'Authorization': f'Bearer {TOKEN}', 'Content-Type': 'application/json'
    })
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
            return (r.status, r.read().decode('utf-8', errors='replace')[:200])
    except urllib.error.HTTPError as e:
        return (e.code, e.read().decode('utf-8', errors='replace')[:200])
    except Exception as e:
        return (0, str(e)[:200])


# ── Phase 1: Query BEFORE sending ──
print('=' * 60)
print('  QA: Reconciliation Double-Count Check — New-Bank-0001')
print('=' * 60)
print()

print('[1/4] Querying Grafana for BASELINE metrics...')
try:
    base_total = get_val(grafana_query(f'sum(increase(nsa_comp_transactions{{k8s_namespace_name=~"{NS}"}}[1d]))'))
    base_failed = get_val(grafana_query(f'sum(increase(nsa_comp_transactions_failed{{k8s_namespace_name=~"{NS}"}}[1d]))'))
    base_nodes = get_by_label(grafana_query(f'sum by(node_id)(increase(nsa_comp_node_transactions{{k8s_namespace_name=~"{NS}"}}[1d]))'))
    base_node_fail = get_by_label(grafana_query(f'sum by(node_id)(increase(nsa_comp_node_transactions_failed{{k8s_namespace_name=~"{NS}"}}[1d]))'))
    print(f'  Baseline total transactions: {base_total}')
    print(f'  Baseline total failures:     {base_failed}')
    print(f'  Baseline per-node:')
    for nid, cnt in sorted(base_nodes.items()):
        fail = base_node_fail.get(nid, 0)
        print(f'    {nid:<50} tx={cnt:<8} fail={fail}')
    print()
except Exception as e:
    print(f'  ERROR querying Grafana: {e}')
    print()

# ── Phase 2: Send test transactions ──
if not TOKEN:
    print('[2/4] SKIPPED — No bearer token provided (pass as arg 1)')
    print('  Usage: python qa_reconciliation.py <TOKEN> [num_transactions]')
    print()
else:
    print(f'[2/4] Sending {NUM_TX} test transactions to New-Bank-0001...')
    success = 0
    for i in range(NUM_TX):
        status, resp = send_transaction()
        icon = '+' if status == 200 else 'X'
        print(f'  [{icon}] TX {i+1}/{NUM_TX}: HTTP {status}')
        if status == 200:
            success += 1
        elif i == 0:
            print(f'      Response: {resp}')
        time.sleep(0.3)  # small delay between sends
    print(f'  Result: {success}/{NUM_TX} successful')
    print()

    # ── Phase 3: Wait for metrics propagation ──
    print('[3/4] Waiting 15s for Grafana metrics to propagate...')
    time.sleep(15)
    print()

# ── Phase 4: Query AFTER and check reconciliation ──
print('[4/4] Querying Grafana for POST-SEND metrics...')
try:
    post_total = get_val(grafana_query(f'sum(increase(nsa_comp_transactions{{k8s_namespace_name=~"{NS}"}}[1d]))'))
    post_failed = get_val(grafana_query(f'sum(increase(nsa_comp_transactions_failed{{k8s_namespace_name=~"{NS}"}}[1d]))'))
    # Query WITH filter (what dashboard now uses)
    post_nodes = get_by_label(grafana_query(f'sum by(node_id)(increase(nsa_comp_node_transactions{{k8s_namespace_name=~"{NS}",node_id!~"__.*__"}}[1d]))'))
    post_node_fail = get_by_label(grafana_query(f'sum by(node_id)(increase(nsa_comp_node_transactions_failed{{k8s_namespace_name=~"{NS}",node_id!~"__.*__"}}[1d]))'))

    print(f'  Total transactions (1d):  {post_total}')
    print(f'  Total failures (1d):      {post_failed}')
    print()

    # Classify nodes
    def classify(node_id):
        import re
        if re.search(r'Ingress', node_id, re.I): return 'Ingress'
        if re.search(r'Egress', node_id, re.I): return 'Egress'
        if re.search(r'FeatureManager|FeatureSet', node_id, re.I): return 'Features'
        if re.search(r'SetOfRules|Rule|Ruleset', node_id, re.I): return 'Ruleset'
        if re.search(r'Transform|Step', node_id, re.I): return 'Transformation'
        return 'Processing'

    print('  Per-node breakdown:')
    print(f'  {"node_id":<50} {"type":<15} {"tx":<8} {"fail":<8}')
    print(f'  {"-"*50} {"-"*15} {"-"*8} {"-"*8}')

    type_totals = {}
    for nid, cnt in sorted(post_nodes.items()):
        ntype = classify(nid)
        fail = post_node_fail.get(nid, 0)
        print(f'  {nid:<50} {ntype:<15} {cnt:<8} {fail:<8}')
        if ntype not in type_totals:
            type_totals[ntype] = {'tx': 0, 'fail': 0, 'nodes': []}
        type_totals[ntype]['tx'] += cnt
        type_totals[ntype]['fail'] += fail
        type_totals[ntype]['nodes'].append(nid)

    print()
    print('  AGGREGATED BY TYPE (what Reconciliation tab shows):')
    print(f'  {"Type":<18} {"Total Tx":<12} {"Failures":<10} {"Nodes":<5}')
    print(f'  {"-"*18} {"-"*12} {"-"*10} {"-"*5}')
    sum_all_node_tx = 0
    for ntype in ['Ingress', 'Features', 'Ruleset', 'Transformation', 'Processing', 'Egress']:
        if ntype in type_totals:
            t = type_totals[ntype]
            sum_all_node_tx += t['tx']
            print(f'  {ntype:<18} {t["tx"]:<12} {t["fail"]:<10} {len(t["nodes"]):<5}')

    print()
    print('  RECONCILIATION CHECK:')
    print(f'  {"-"*50}')
    ingress_tx = type_totals.get('Ingress', {}).get('tx', 0)
    print(f'  Total (nsa_comp_transactions):     {post_total}')
    print(f'  Ingress node_tx sum:               {ingress_tx}')
    print(f'  Sum of ALL node_tx:                {sum_all_node_tx}')
    print(f'  Ratio (all_nodes / total):         {(sum_all_node_tx / post_total):.2f}x' if post_total else '  Ratio: N/A (no transactions)')
    print()

    # Simulate the dashboard's MAX-based dedup
    type_max = {}
    for nid, cnt in post_nodes.items():
        ntype = classify(nid)
        fail = post_node_fail.get(nid, 0)
        if ntype in type_max:
            type_max[ntype]['tx'] = max(type_max[ntype]['tx'], cnt)
            type_max[ntype]['fail'] = max(type_max[ntype]['fail'], fail)
        else:
            type_max[ntype] = {'tx': cnt, 'fail': fail}

    print()
    print('  AFTER FIX (MAX-based dedup, what dashboard now shows):')
    print(f'  {"Type":<18} {"Max Tx":<12} {"Max Fail":<10}')
    print(f'  {"-"*18} {"-"*12} {"-"*10}')
    for ntype in ['Ingress', 'Features', 'Ruleset', 'Transformation', 'Processing', 'Egress']:
        if ntype in type_max:
            t = type_max[ntype]
            print(f'  {ntype:<18} {t["tx"]:<12} {t["fail"]:<10}')

    ingress_max = type_max.get('Ingress', {}).get('tx', 0)
    if sum_all_node_tx > post_total * 1.1:
        print()
        print('  [!] DOUBLE-COUNT CONFIRMED in raw data:')
        print(f'      Sum of per-node tx:  {sum_all_node_tx}')
        print(f'      Actual total tx:     {post_total}')
        print(f'      Overcounted by:      {sum_all_node_tx - post_total}')
        if len(type_totals.get('Ingress', {}).get('nodes', [])) > 1:
            print(f'      Duplicate Ingress:   {type_totals["Ingress"]["nodes"]}')
        if len(type_totals.get('Egress', {}).get('nodes', [])) > 1:
            print(f'      Duplicate Egress:    {type_totals["Egress"]["nodes"]}')
        print()
        if ingress_max == post_total or abs(ingress_max - post_total) < 3:
            print('  [OK] Dashboard FIX VERIFIED: MAX-dedup gives correct Ingress count')
            print(f'       Ingress (max): {ingress_max}  ==  Total: {post_total}')
        else:
            print(f'  [?] Ingress (max): {ingress_max}  vs  Total: {post_total}')
    elif ingress_tx > 0 and abs(ingress_tx - post_total) < 3:
        print()
        print('  [OK] PASS: No double-count detected')
    else:
        print()
        print(f'  [i] Ingress(sum)={ingress_tx}, Ingress(max)={ingress_max}, Total={post_total}')

except Exception as e:
    print(f'  ERROR: {e}')
    import traceback
    traceback.print_exc()

print()
print('=' * 60)
