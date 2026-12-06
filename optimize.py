"""F04: capacity-constrained review selection. Scores are policy assumptions."""
import argparse
import json
from pathlib import Path
from collections import Counter


def candidates(rows):
    seen=set()
    for row in rows:
        key=row['trace_position']
        if key in seen: raise ValueError('Duplicate trace position')
        seen.add(key)
        if row['disposition'] not in ('review','indeterminate','no_flag_observed'):
            raise ValueError('Unknown disposition')
        states={i['state'] for i in row['issues']}
        if not states <= {'review','indeterminate'}: raise ValueError('Unknown issue state')
        expected='review' if 'review' in states else 'indeterminate' if states else 'no_flag_observed'
        if expected!=row['disposition']: raise ValueError('Inconsistent disposition')
        if not states: continue
        # Distinct rule IDs prevent repetitive events inflating assumed benefit.
        review={i['rule'] for i in row['issues'] if i['state']=='review'}
        uncertain={i['rule'] for i in row['issues'] if i['state']=='indeterminate'}
        yield {'trace_position':key,'review_rules':len(review),'uncertain_rules':len(uncertain),'disposition':expected}


def compare(items, capacity, review_weight=5, uncertain_weight=1):
    if capacity<0 or review_weight<0 or uncertain_weight<0: raise ValueError('Negative policy parameter')
    def score(x): return review_weight*x['review_rules']+uncertain_weight*x['uncertain_rules']
    policies={
      'source_order': sorted(items,key=lambda x:x['trace_position']),
      'review_first': sorted(items,key=lambda x:(x['disposition']!='review',x['trace_position'])),
      'weighted_optimal': sorted(items,key=lambda x:(-score(x),x['trace_position'])),
    }
    result={}
    for name, ordered in policies.items():
        selected=ordered[:capacity]
        result[name]={'selected':len(selected),'pending':len(items)-len(selected),'assumed_utility':sum(map(score,selected)), 'review_cases':sum(x['disposition']=='review' for x in selected),'uncertain_cases':sum(x['disposition']=='indeterminate' for x in selected),'trace_positions':[x['trace_position'] for x in selected]}
    assert result['weighted_optimal']['assumed_utility']>=max(p['assumed_utility'] for p in result.values())
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--capacity',type=int,default=100);a=p.parse_args()
    with a.input.open(encoding='utf-8') as f: items=list(candidates(json.loads(line) for line in f if line.strip()))
    report={'eligible_cases':len(items),'capacity':a.capacity,'assumptions':{'review_weight':5,'uncertain_weight':1,'equal_effort_per_case':True,'source_order_not_arrival_time':True},'policies':compare(items,a.capacity),'sensitivity':[{'capacity':k,'review_weight':w,'uncertain_weight':1,'policies':{name:{key:val for key,val in r.items() if key!='trace_positions'} for name,r in compare(items,k,w,1).items()}} for k in sorted({0,a.capacity//2,a.capacity,a.capacity*2}) for w in (1,5,10)],'limitations':['Utility is assumed, not measured savings or true risk.','Static batch; no service durations, arrivals or causal intervention outcomes.','Optimality only for additive nonnegative utility and unit review effort.'],'phase_approved':False}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2)

if __name__=='__main__': main()
