"""Provisional F01: lossless trace/event staging, preserving source order."""
import argparse, gzip, hashlib, json, sqlite3, tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from audit_f00 import tag

SCHEMA = '''
CREATE TABLE source (sha256 TEXT PRIMARY KEY, filename TEXT NOT NULL);
CREATE TABLE traces (trace_position INTEGER PRIMARY KEY, case_id TEXT, attributes_xml TEXT NOT NULL);
CREATE TABLE events (trace_position INTEGER NOT NULL REFERENCES traces(trace_position), event_position INTEGER NOT NULL, activity TEXT, timestamp TEXT, resource TEXT, attributes_xml TEXT NOT NULL, PRIMARY KEY(trace_position,event_position));
CREATE INDEX events_activity ON events(activity);
CREATE INDEX traces_case_id ON traces(case_id);
'''

def value(element,key):
    return next((c.get('value') for c in element if c.get('key')==key),None)

def xml_attributes(element):
    return json.dumps([ET.tostring(c,encoding='unicode') for c in element if tag(c)!='event'],ensure_ascii=False)

def build(source, destination):
    source,destination=Path(source),Path(destination)
    if destination.exists(): raise FileExistsError(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as f: checksum=hashlib.file_digest(f,'sha256').hexdigest()
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staging=Path(tmp)/'stage.db'
        db=sqlite3.connect(staging)
        traces=events=0
        try:
            db.execute('PRAGMA foreign_keys=ON')
            db.executescript(SCHEMA)
            with db:
                db.execute('INSERT INTO source VALUES (?,?)',(checksum,source.name))
                opener=gzip.open if source.suffix=='.gz' else open
                with opener(source,'rb') as stream:
                    parser=ET.iterparse(stream,events=('start','end'))
                    _,root=next(parser)
                    if tag(root)!='log': raise ValueError('Not an XES log')
                    for action,trace in parser:
                        if action!='end' or tag(trace)!='trace': continue
                        traces+=1
                        db.execute('INSERT INTO traces VALUES (?,?,?)',(traces,value(trace,'concept:name'),xml_attributes(trace)))
                        rows=[]
                        for event in trace:
                            if tag(event)!='event': continue
                            rows.append((traces,len(rows)+1,value(event,'concept:name'),value(event,'time:timestamp'),value(event,'org:resource'),xml_attributes(event)))
                        db.executemany('INSERT INTO events VALUES (?,?,?,?,?,?)',rows)
                        events+=len(rows)
                        root.remove(trace)
                assert db.execute('SELECT COUNT(*) FROM traces').fetchone()[0]==traces
                assert db.execute('SELECT COUNT(*) FROM events').fetchone()[0]==events
                if db.execute('PRAGMA foreign_key_check').fetchone(): raise ValueError('Foreign key violation')
                if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Integrity check failed')
        finally: db.close()
        # Exclusive publication: never replace an existing database.
        import os
        if os.name == 'nt':
            # On Windows rename fails if the destination already exists.
            staging.rename(destination)
        else:
            os.link(staging, destination)
    return {'traces':traces,'events':events,'sha256':checksum,'phase_approved':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('destination');a=p.parse_args();print(json.dumps(build(a.source,a.destination),indent=2))
