"""Streaming XES audit. No source records are modified or discarded."""
import argparse
import gzip
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

EXPECTED = dict(cases=251734, events=1595923, orders=76349, activities=42)

def tag(e): return e.tag.rsplit('}', 1)[-1]

def attrs(e):
    return {c.get('key'): c.get('value') for c in e if c.get('key') is not None}

def audit(path, expected=EXPECTED):
    with open(path, 'rb') as f:
        checksum = hashlib.file_digest(f, 'sha256').hexdigest()
    counts, missing, case_ids, acts, resources, categories = (Counter() for _ in range(6))
    case_fields, event_fields, order_ids, order_keys = Counter(), Counter(), set(), Counter()
    min_dt = max_dt = None
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rb') as f:
        context = ET.iterparse(f, events=('start','end'))
        _, root = next(context)
        if tag(root) != 'log': raise ValueError('Not an XES log')
        for action, trace in context:
            if action != 'end' or tag(trace) != 'trace': continue
            counts['cases'] += 1
            a = attrs(trace)
            case_fields.update(a.keys())
            cid = a.get('concept:name')
            if cid: case_ids[cid] += 1
            else: missing['case_id'] += 1
            order = a.get('Purchasing Document')
            if order: order_keys['Purchasing Document'] += 1
            elif cid and '_' in cid:
                order = cid.rsplit('_',1)[0]
                order_keys['derived_from_case_id'] += 1
            if order: order_ids.add(order)
            else: missing['order_id'] += 1
            categories[a.get('Item Category') or 'MISSING'] += 1
            previous = None
            seen = set()
            n = 0
            for event in trace:
                if tag(event) != 'event': continue
                n += 1
                counts['events'] += 1
                b = attrs(event)
                event_fields.update(b.keys())
                sig = tuple(sorted(b.items()))
                if sig in seen: counts['repeated_identical_event_attributes'] += 1
                seen.add(sig)
                for key, counter in [('concept:name',acts),('org:resource',resources)]:
                    value = b.get(key)
                    if value and value.upper() != 'NONE': counter[value] += 1
                    else: missing[key] += 1
                ts = b.get('time:timestamp')
                if ts:
                    try:
                        dt = datetime.fromisoformat(ts.replace('Z','+00:00'))
                        if dt.tzinfo is None: raise ValueError('Naive timestamp')
                        dt = dt.astimezone(timezone.utc)
                        if previous is not None:
                            if dt < previous: counts['out_of_order_events'] += 1
                            if dt == previous: counts['adjacent_equal_timestamps'] += 1
                        previous = dt
                        min_dt = dt if min_dt is None else min(min_dt,dt)
                        max_dt = dt if max_dt is None else max(max_dt,dt)
                    except (ValueError, OverflowError): missing['invalid_timestamp'] += 1
                else: missing['timestamp'] += 1
                value = b.get('Cumulative net worth (EUR)')
                if value is None: missing['cumulative_net_worth'] += 1
                else:
                    try:
                        d = Decimal(value)
                        if not d.is_finite(): raise InvalidOperation
                        counts['numeric_amount_events'] += 1
                        if d < 0: counts['negative_amount_events'] += 1
                    except InvalidOperation: missing['invalid_amount'] += 1
            if not n: counts['empty_traces'] += 1
            trace.clear(); root.remove(trace)
    observed = dict(cases=counts['cases'],events=counts['events'],orders=len(order_ids),activities=len(acts))
    checks = {k:observed[k]==v for k,v in expected.items()}
    return dict(sha256=checksum, observed=observed, expected=expected, count_checks=checks,
        case_fields=dict(case_fields), event_fields=dict(event_fields), order_id_provenance=dict(order_keys),
        unique_case_ids=len(case_ids), duplicate_case_ids=sum(v-1 for v in case_ids.values()),
        activities=dict(acts), categories=dict(categories), unique_known_resources=len(resources),
        missing=dict(missing), diagnostics=dict(counts),
        timestamp_min=min_dt.isoformat() if min_dt else None, timestamp_max=max_dt.isoformat() if max_dt else None,
        count_gate_passed=all(checks.values()), phase_approved=False)

def main():
    p=argparse.ArgumentParser(); p.add_argument('source',type=Path); p.add_argument('--output',type=Path,default=Path('reports/F00/audit.json')); args=p.parse_args()
    report=audit(args.source); args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('observed','count_checks','sha256','missing')},indent=2))
    return 0 if report['count_gate_passed'] else 1

if __name__=='__main__': raise SystemExit(main())
