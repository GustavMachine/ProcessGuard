"""Build a self-contained dashboard from reconciled pipeline reports."""
import argparse,json
from pathlib import Path
from collections import Counter

def build(root):
    def read(p): return json.loads((root/p).read_text(encoding='utf-8'))
    a=read('F00/audit.json'); d=read('F02/diagnostics.json'); c=read('F03/summary.json'); o=read('F04/policies.json')
    if not a['count_gate_passed'] or a['sha256']!=c['source_sha256']: raise ValueError('Audit gate or source mismatch')
    n=a['observed']['cases']; counts=c['counts']; q=d['quality']
    if n!=counts['cases'] or n!=q.get('traces',0) or a['observed']['events']!=q.get('events',0): raise ValueError('Count mismatch')
    if n!=sum(counts.get(k,0) for k in ('review','indeterminate','no_flag_observed')): raise ValueError('Disposition mismatch')
    if o['eligible_cases']!=counts.get('review',0)+counts.get('indeterminate',0): raise ValueError('Eligible mismatch')
    # Aggregate identical rule-count profiles, never publish case IDs.
    profiles=Counter(); rules=Counter(); categories=Counter(); seen=set()
    with (root/'F03/cases.jsonl').open(encoding='utf-8') as f:
        for line in f:
            row=json.loads(line); pos=row['trace_position']
            if pos in seen: raise ValueError('Duplicate case position')
            seen.add(pos); categories[row['category'] or 'unknown']+=1
            rules.update(i['rule'] for i in row['issues'])
            r=len({i['rule'] for i in row['issues'] if i['state']=='review'}); u=len({i['rule'] for i in row['issues'] if i['state']=='indeterminate'})
            if r or u: profiles[r,u]+=1
    if len(seen)!=n or sum(profiles.values())!=o['eligible_cases'] or dict(rules)!=c['rule_occurrences'] or dict(categories)!=c['categories']: raise ValueError('Case evidence mismatch')
    return dict(status='unapproved',audit=a,diagnostics=d,compliance=c,policies={k:{x:y for x,y in v.items() if x!='trace_positions'} for k,v in o['policies'].items()},capacity=o['capacity'],profiles=[dict(review=r,uncertain=u,count=v) for (r,u),v in sorted(profiles.items())])

def main():
    p=argparse.ArgumentParser();p.add_argument('--reports',type=Path,default=Path('reports'));p.add_argument('--output',type=Path,default=Path('docs/data.js'));p.add_argument('--allow-local-derived-data',action='store_true');a=p.parse_args()
    if not a.allow_local_derived_data: p.error('Confirm source usage rights before exporting derived data; local export only.')
    payload=build(a.reports);a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8') as f: f.write('window.PG_DATA = '+json.dumps(payload,ensure_ascii=True)+';\n')
if __name__=='__main__': main()
