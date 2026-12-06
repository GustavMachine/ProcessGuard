"""F02 descriptive diagnostics; source order is not causal order."""
import argparse
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median


def timestamp(value):
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return dt.timestamp() if dt.utcoffset() is not None else None
    except (AttributeError, ValueError, OverflowError, OSError):
        return None


def analyze(db):
    variants, transitions, repeats, quality = Counter(), Counter(), Counter(), Counter()
    gaps = defaultdict(list)
    durations = []
    def consume(rows):
        quality['traces'] += 1
        labels = [r[0] for r in rows]
        times = [timestamp(r[1]) for r in rows]
        quality['events'] += len(rows)
        quality['invalid_or_missing_timestamps'] += times.count(None)
        quality['missing_activities'] += labels.count(None)
        variants[tuple(labels)] += 1
        if not rows:
            quality['empty_traces'] += 1
        counts = Counter(x for x in labels if x is not None)
        repeats.update({k: v-1 for k,v in counts.items() if v>1})
        for a,b,t,u in zip(labels,labels[1:],times,times[1:]):
            transitions[a,b] += 1
            if t is None or u is None:
                quality['unmeasurable_transitions'] += 1
            elif u<t:
                quality['negative_gaps'] += 1
            else:
                gaps[a,b].append(u-t)
                if u==t: quality['simultaneous_transitions'] += 1
        if times and None not in times and all(a<=b for a,b in zip(times,times[1:])):
            durations.append(times[-1]-times[0])
    current, rows = None, []
    for tid,pos,activity,ts in db.execute('SELECT t.trace_position,e.event_position,e.activity,e.timestamp FROM traces t LEFT JOIN events e USING(trace_position) ORDER BY t.trace_position,e.event_position'):
        if tid != current:
            if current is not None: consume(rows)
            current,rows=tid,[]
        if pos is not None: rows.append((activity,ts))
    if current is not None: consume(rows)
    def stats(values):
        return {'n':len(values),'median_seconds':median(values) if values else None,'total_seconds':sum(values)}
    if sum(variants.values()) != quality['traces'] or sum(transitions.values()) != quality['events']-quality['traces']+quality['empty_traces']:
        raise ValueError('Diagnostic reconciliation failed')
    return {'quality':dict(quality),'variant_count':len(variants),'variants':[{'activities':list(k),'traces':v} for k,v in variants.most_common()], 'transitions':[{'from':a,'to':b,'count':n,**stats(gaps[a,b])} for (a,b),n in transitions.most_common()], 'repeated_activity_occurrences':dict(repeats),'observed_trace_spans':stats(durations),'limitations':['Repeated activities are not confirmed rework.','Elapsed gaps are not service or waiting times.','Observed spans are not necessarily completed cycle times.','Missing or reversed timestamps exclude affected durations.'],'phase_approved':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('database',type=Path); p.add_argument('output',type=Path); a=p.parse_args()
    with sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True) as db: report=analyze(db)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2,ensure_ascii=False)
