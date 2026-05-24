import json, csv, os

LABEL_MAP = {
    'AddAggregationFeature': 'Create Aggregation Feature',
    'AddHotlistFeature': 'Create Hotlist Feature',
    'AddExpressionFeature': 'Create Expression Feature',
    'UpdateAggregationFeature': 'Update Aggregation Feature',
    'UpdateHotlistFeature': 'Update Hotlist Feature',
    'UpdateExpressionFeature': 'Update Expression Feature',
    'GetAggregationFeature': 'View Aggregation Feature',
    'GetHotlistFeature': 'View Hotlist Feature',
    'GetExpressionFeature': 'View Expression Feature',
    'GetAggregationFeatureList': 'List Aggregation Features',
    'GetHotlistFeatureList': 'List Hotlist Features',
    'GetExpressionFeatureList': 'List Expression Features',
    'GetPrimitiveFeatureList': 'List Primitive Features',
    'createFeatureSet': 'Create Feature Set',
    'createFeatureSetVersion': 'Create Feature Set Version',
    'publishFeatureSet': 'Publish Feature Set',
    'PublishSelectedFeatures': 'Publish Features',
    'PublishFeatures': 'Publish Features (Batch)',
    'ArchiveSelectedFeatures': 'Archive Features',
    'DeleteSelectedFeatures': 'Delete Features',
    'DeleteFeaturesByBts': 'Delete Features by BTS',
    'GetProtocol': 'View Protocol',
    'ListProtocols': 'List Protocols',
    'checkbtsupdate:status': 'Check BTS Update Status',
    'CheckBtsUpdate': 'Check BTS Update',
    'PutAggregationTimestamp': 'Set Aggregation Cutoff',
    'GetAggregationTimestamp': 'View Aggregation Cutoff',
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
}

fp = os.path.join(r'C:\Users\AliKhan\AppData\Local\Temp', 'audit_dedup_full.json')
with open(fp) as f:
    d = json.load(f)
rows = d.get('result_set', {}).get('rows', [])
print(f'Deduplicated rows: {len(rows)}')

csv_path = r'C:\Users\AliKhan\Business audit\fico_audit_apr24.csv'
js_path = r'C:\Users\AliKhan\Business audit\audit_data.js'

# ── Pass 1: Parse SQL-level deduped rows into intermediate records ──
parsed = []
for r in rows:
    evt_type = r[0].replace('AuditEventType : ', '')
    label = LABEL_MAP.get(evt_type, evt_type)
    time_min = r[1][:16]  # "2026-04-24 18:37"
    source = r[2]
    occurrences = r[3]
    data = json.loads(r[4])

    op_raw = data.get('operation', {}).get('type', '')
    op_map = {'OPERATION_CREATE': 'Create', 'OPERATION_UPDATE': 'Update', 'OPERATION_DELETE': 'Delete'}
    operation = op_map.get(op_raw, '')
    if not operation:
        el = evt_type.lower()
        if 'publish' in el: operation = 'Publish'
        elif 'archive' in el: operation = 'Archive'
        elif 'activate' in el: operation = 'Toggle'
        elif 'delete' in el: operation = 'Delete'
        elif 'list' in el or 'get' in el or 'check' in el: operation = 'Read'
        else: operation = 'Action'
    outcome = data.get('outcome', {}).get('status', '')
    is_failed = outcome == 'OUTCOME_FAILURE'
    if is_failed:
        operation += ' (FAILED)'

    initiator = data.get('initiator', {})
    user = initiator.get('metadata', {}).get('userName', '') or initiator.get('name', 'Unknown')

    changes = data.get('changes', {})
    before = changes.get('before', {})
    after = changes.get('after', {})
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

    hour = time_min[11:13]  # extract hour from "2026-04-24 18:37"
    parsed.append({
        'label': label, 'time': time_min, 'hour': hour,
        'operation': operation, 'user': user, 'occurrences': occurrences,
        'change_str': change_str, 'is_failed': is_failed,
    })

print(f'After SQL dedup: {len(parsed)} rows')

# ── Pass 2: Collapse by label + user + time_bucket + failed_status ──
# Write ops (Create/Update/Delete/Publish/Archive/Toggle/Upload): group by HOUR
# Read ops (View/List/Check): group by DAY (passive, no changes made)
from collections import OrderedDict
groups = OrderedDict()
for rec in parsed:
    is_read = rec['operation'] in ('Read', 'Read (FAILED)')
    time_bucket = 'day' if is_read else rec['hour']
    key = (rec['label'], rec['user'], time_bucket, rec['is_failed'])
    if key not in groups:
        groups[key] = {
            'label': rec['label'],
            'time': rec['time'],       # keep the most recent (first, since sorted DESC)
            'operation': rec['operation'],
            'user': rec['user'],
            'occurrences': rec['occurrences'],
            'change_str': rec['change_str'],
        }
    else:
        groups[key]['occurrences'] += rec['occurrences']

deduped = list(groups.values())
# Re-sort by time descending
deduped.sort(key=lambda x: x['time'], reverse=True)
print(f'After hour-level dedup: {len(deduped)} rows')

# ── Build output ──
js_rows = []
csv_rows = []
for i, rec in enumerate(deduped, 1):
    occ = rec['occurrences']
    occ_str = f'{occ}x' if occ > 1 else ''

    csv_rows.append([rec['label'], rec['time'], rec['operation'], rec['user'], occ_str, rec['change_str']])
    js_rows.append({
        'id': i, 'eventType': rec['label'], 'time': rec['time'],
        'operation': rec['operation'], 'user': rec['user'],
        'occurrences': occ,
        'details': rec['change_str'].replace('\n', ' ').replace('\r', '')
    })

with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['Event Type', 'Date/Time (UTC)', 'Operation', 'User Name', 'Occurrences', 'What Changed (Before -> After)'])
    w.writerows(csv_rows)
print(f'CSV: {csv_path} ({len(csv_rows)} rows)')

with open(js_path, 'w', encoding='utf-8') as f:
    f.write('const EVENTS=')
    json.dump(js_rows, f, ensure_ascii=False)
    f.write(';')
print(f'JS: {js_path} ({os.path.getsize(js_path)} bytes)')
