"""F03 prototype: evidence-based controls, not a certification of compliance."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sqlite3
import xml.etree.ElementTree as ET
from process_metrics import timestamp

GR = 'Record Goods Receipt'
IR = 'Record Invoice Receipt'
CLEAR = 'Clear Invoice'
CREATE = 'Create Purchase Order Item'
AMOUNT = 'Cumulative net worth (EUR)'
CATEGORIES = {'3-way match, invoice after gr': 'after',
              '3-way match, invoice before gr': 'before',
              '2-way match': 'two', 'consignment': 'consignment'}


def attributes(raw):
    result = {}
    for xml in json.loads(raw):
        node = ET.fromstring(xml)
        key = node.get('key')
        if key is not None:
            if key in result:
                raise ValueError(f'Duplicate attribute key: {key}')
            result[key] = node.get('value')
    return result


def amount(value):
    try:
        d = Decimal(value)
        return d if d.is_finite() and d > 0 else None
    except (TypeError, InvalidOperation, ValueError):
        return None


def evaluate(case, events):
    """events: (source position, activity, timestamp, attribute dict)."""
    issues, matches = [], []
    category = CATEGORIES.get((case.get('Item Category') or '').strip().lower())
    def issue(code, state, positions=()):
        issues.append({'rule':code,'state':state,'event_positions':list(positions)})
    if not category:
        issue('CATEGORY_UNKNOWN','indeterminate')
        return {'category':None,'issues':issues,'candidate_pairs':matches}
    relevant = [e for e in events if e[1] in (GR, IR, CLEAR, CREATE)]
    if not events or not relevant:
        issue('NO_CONTROL_EVENTS','indeterminate')
    if any(not e[1] for e in events):
        issue('MISSING_ACTIVITY','indeterminate')
    # Source-order is retained for evidence, but chronology uses strict UTC timestamps.
    timed = [(e, timestamp(e[2])) for e in relevant]
    if any(t is None for _,t in timed):
        issue('INVALID_CONTROL_TIMESTAMP','indeterminate',[e[0] for e,t in timed if t is None])
    else:
        for event,t in timed:
            needed = []
            if event[1] == IR and category == 'after': needed = [GR]
            if event[1] == CLEAR and category in ('before','after'): needed = [GR,IR]
            if event[1] == CLEAR and category == 'two': needed = [IR]
            for predecessor in needed:
                prior = [(e,u) for e,u in timed if e[1] == predecessor and u <= t]
                if not prior:
                    issue(f'{event[1]}_WITHOUT_PRIOR_{predecessor}','review',[event[0]])
                elif not any(u<t for _,u in prior):
                    issue(f'{event[1]}_TIED_WITH_{predecessor}','indeterminate',[event[0],*[e[0] for e,_ in prior]])
    if category == 'consignment':
        invoices = [e[0] for e in events if e[1] in (IR,CLEAR)]
        if invoices: issue('CONSIGNMENT_INVOICE_ACTIVITY','review',invoices)
    if category in ('before','after'):
        receipts = [e for e in events if e[1]==GR]
        invoices = [e for e in events if e[1]==IR]
        # Exact positive values are only candidate evidence; never sum cumulative values.
        if any(amount(e[3].get(AMOUNT)) is None for e in receipts+invoices):
            issue('AMOUNT_UNUSABLE','indeterminate')
        if any(any(w in (e[1] or '').lower() for w in ('cancel','reverse','change','delete')) for e in events):
            issue('ADJUSTMENTS_REQUIRE_REVIEW','indeterminate')
        elif not any(i['rule'] in ('AMOUNT_UNUSABLE','INVALID_CONTROL_TIMESTAMP','MISSING_ACTIVITY') for i in issues):
            by_amount_gr, by_amount_ir = defaultdict(list), defaultdict(list)
            for e in receipts: by_amount_gr[amount(e[3][AMOUNT])].append(e)
            for e in invoices: by_amount_ir[amount(e[3][AMOUNT])].append(e)
            for val, invs in by_amount_ir.items():
                goods = by_amount_gr.get(val,[])
                if len(goods)==len(invs)==1:
                    g,i=goods[0],invs[0]
                    if category=='after' and timestamp(g[2])>=timestamp(i[2]):
                        issue('PAIR_ORDER_UNRESOLVED','indeterminate',[g[0],i[0]])
                    else:
                        matches.append({'receipt_position':g[0],'invoice_position':i[0],'basis':'unique_exact_positive_observed_value','verified_document_match':False})
                elif goods:
                    issue('AMBIGUOUS_EQUAL_VALUES','indeterminate',[e[0] for e in goods+invs])
                else:
                    issue('NO_EXACT_VALUE_CANDIDATE','indeterminate',[e[0] for e in invs])
    if category != 'consignment' and not any(e[1]==CLEAR for e in events):
        issue('NO_OBSERVED_CLEARANCE','indeterminate')
    return {'category':category,'issues':issues,'candidate_pairs':matches}


def analyze(db, output):
    """Stream case-level evidence to JSONL; publish summary separately."""
    counts, rules, categories = Counter(), Counter(), Counter()
    current, case, cid, rows = None, {}, None, []
    def consume():
        result = evaluate(case,rows)
        states = {i['state'] for i in result['issues']}
        disposition = 'review' if 'review' in states else 'indeterminate' if states else 'no_flag_observed'
        counts['cases']+=1
        counts[disposition]+=1
        counts['candidate_pairs']+=len(result['candidate_pairs'])
        categories[result['category'] or 'unknown']+=1
        rules.update(i['rule'] for i in result['issues'])
        output.write(json.dumps({'trace_position':current,'case_id':cid,'disposition':disposition,**result},ensure_ascii=False)+'\n')
    for tid,cid0,raw,pos,act,ts,evraw in db.execute('SELECT t.trace_position,t.case_id,t.attributes_xml,e.event_position,e.activity,e.timestamp,e.attributes_xml FROM traces t LEFT JOIN events e USING(trace_position) ORDER BY t.trace_position,e.event_position'):
        if tid!=current:
            if current is not None: consume()
            current,case,cid,rows=tid,attributes(raw),cid0,[]
        if pos is not None: rows.append((pos,act,ts,attributes(evraw)))
    if current is not None: consume()
    if counts['cases']!=db.execute('SELECT COUNT(*) FROM traces').fetchone()[0]: raise ValueError('Case reconciliation failed')
    if counts['cases']!=sum(counts[k] for k in ('review','indeterminate','no_flag_observed')): raise ValueError('Disposition reconciliation failed')
    return {'counts':dict(counts),'rule_occurrences':dict(rules),'categories':dict(categories),'source_sha256':db.execute('SELECT sha256 FROM source').fetchone()[0], 'phase_approved':False,'limitations':['Flags are review candidates, not confirmed violations.','No flag does not mean compliant.','Exact observed value pairs are hypotheses, not verified invoice IDs.','No financial impact or partial allocation is inferred.']}


def main():
    p=argparse.ArgumentParser(); p.add_argument('database',type=Path); p.add_argument('output_dir',type=Path); a=p.parse_args()
    a.output_dir.mkdir(parents=True,exist_ok=False)
    with sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True) as db, (a.output_dir/'cases.jsonl').open('x',encoding='utf-8') as out:
        summary=analyze(db,out)
    (a.output_dir/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
