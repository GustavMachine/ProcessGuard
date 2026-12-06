"""Local aggregate exports; no raw cases or identifiers are distributed."""
import argparse,csv,json
from pathlib import Path
from dashboard import build

SCHEMAS = {'summary': ['metric','value'], 'rules':['rule','occurrences'], 'categories':['category','cases'], 'profiles':['review_rules','uncertain_rules','cases'], 'policies':['policy','selected','pending','assumed_utility','review_cases','uncertain_cases']}

def export(root, output):
    d=build(root); c=d['compliance']; a=d['audit']; counts=c['counts']
    rows={'summary':[(k,v) for k,v in [('cases',a['observed']['cases']),('events',a['observed']['events']),('review',counts.get('review',0)),('indeterminate',counts.get('indeterminate',0)),('no_flag_observed',counts.get('no_flag_observed',0)),('capacity',d['capacity'])]], 'rules':sorted(c['rule_occurrences'].items()),'categories':sorted(c['categories'].items()),'profiles':[(p['review'],p['uncertain'],p['count']) for p in d['profiles']], 'policies':[(k,*(v.get(col) for col in SCHEMAS['policies'][1:])) for k,v in sorted(d['policies'].items())]}
    output.mkdir(parents=True,exist_ok=False)
    for name,header in SCHEMAS.items():
        with (output/f'{name}.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f);w.writerow(header);w.writerows(rows[name])
    (output/'manifest.json').write_text(json.dumps({'status':'unapproved','source_sha256':a['sha256'],'tables':{k:len(v) for k,v in rows.items()}},indent=2),encoding='utf-8')
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reports',type=Path,default=Path('reports'));p.add_argument('--output',type=Path,default=Path('data/processed/bi'));p.add_argument('--allow-local-derived-data',action='store_true');args=p.parse_args()
    if not args.allow_local_derived_data:p.error('Confirm source usage rights first; local use only.')
    export(args.reports,args.output)
