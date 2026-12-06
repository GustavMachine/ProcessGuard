import sqlite3
import unittest
from warehouse import SCHEMA
from process_metrics import analyze

class TestMetrics(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.db.executescript(SCHEMA)
    def tearDown(self): self.db.close()
    def trace(self,i,labels,times):
        self.db.execute('INSERT INTO traces VALUES (?,?,?)',(i,'same','[]'))
        self.db.executemany('INSERT INTO events VALUES (?,?,?,?,?,?)',[(i,j,a,t,None,'[]') for j,(a,t) in enumerate(zip(labels,times),1)])
    def test_variants_and_repeats(self):
        for i in (1,2): self.trace(i,['A','B','A'],['2020-01-01T00:00:00Z']*3)
        r=analyze(self.db); self.assertEqual(r['variant_count'],1); self.assertEqual(r['variants'][0]['traces'],2); self.assertEqual(r['repeated_activity_occurrences'],{'A':2}); self.assertEqual(r['quality']['simultaneous_transitions'],4)
    def test_empty_and_single(self):
        self.trace(1,[],[]); self.trace(2,['A'],['2020-01-01T00:00:00Z']); r=analyze(self.db); self.assertEqual(r['quality']['empty_traces'],1); self.assertEqual(r['transitions'],[]); self.assertEqual(r['observed_trace_spans']['n'],1)
    def test_negative(self):
        self.trace(1,['A','B'],['2020-01-02T00:00:00Z','2020-01-01T00:00:00Z']); r=analyze(self.db); self.assertEqual(r['quality']['negative_gaps'],1); self.assertEqual(r['observed_trace_spans']['n'],0)
    def test_missing(self):
        self.trace(1,[None,'B'],[None,'2020-01-01T00:00:00']); r=analyze(self.db); self.assertEqual(r['quality']['invalid_or_missing_timestamps'],2); self.assertEqual(r['quality']['missing_activities'],1); self.assertEqual(r['transitions'][0]['n'],0)
    def test_timezone(self):
        self.trace(1,['A','B'],['2020-01-01T01:00:00+01:00','2020-01-01T00:01:00Z']); r=analyze(self.db); self.assertEqual(r['transitions'][0]['median_seconds'],60)
    def test_empty_database(self): self.assertEqual(analyze(self.db)['variant_count'],0)
