import unittest
from contextlib import closing
from compliance import evaluate, GR, IR, CLEAR, AMOUNT

def e(pos,act,day,value='10'):
    return (pos,act,f'2018-01-{day:02d}T00:00:00Z',{AMOUNT:value})

def run(category,events):
    return evaluate({'Item Category':category},events)

class Controls(unittest.TestCase):
    def test_invoice_first_allowed(self):
        r=run('3-way match, invoice before GR',[e(1,IR,1),e(2,GR,2),e(3,CLEAR,3)])
        self.assertEqual(r['issues'],[]); self.assertEqual(len(r['candidate_pairs']),1)
    def test_invoice_first_after_category(self):
        r=run('3-way match, invoice after GR',[e(1,IR,1),e(2,GR,2),e(3,CLEAR,3)])
        self.assertIn('review',[i['state'] for i in r['issues']]); self.assertFalse(r['candidate_pairs'])
    def test_clear_before_receipt(self):
        r=run('3-way match, invoice before GR',[e(1,IR,1),e(2,CLEAR,2),e(3,GR,3)])
        self.assertIn('Clear Invoice_WITHOUT_PRIOR_Record Goods Receipt',[i['rule'] for i in r['issues']])
    def test_two_way(self):
        self.assertEqual(run('2-way match',[e(1,IR,1),e(2,CLEAR,2)])['issues'],[])
    def test_consignment(self):
        self.assertEqual(run('Consignment',[e(1,GR,1)])['issues'],[])
        self.assertEqual(run('Consignment',[e(1,IR,1)])['issues'][0]['rule'],'CONSIGNMENT_INVOICE_ACTIVITY')
    def test_tied(self):
        r=run('3-way match, invoice after GR',[e(1,GR,1),e(2,IR,1),e(3,CLEAR,2)])
        self.assertTrue(all(i['state']=='indeterminate' for i in r['issues'])); self.assertFalse(r['candidate_pairs'])
    def test_ambiguous(self):
        r=run('3-way match, invoice before GR',[e(1,IR,1),e(2,GR,2),e(3,GR,3),e(4,CLEAR,4)])
        self.assertFalse(r['candidate_pairs']); self.assertIn('AMBIGUOUS_EQUAL_VALUES',[i['rule'] for i in r['issues']])
    def test_partial_not_invented(self):
        r=run('3-way match, invoice before GR',[e(1,IR,1,'20'),e(2,GR,2),e(3,GR,3),e(4,CLEAR,4)])
        self.assertFalse(r['candidate_pairs']); self.assertIn('NO_EXACT_VALUE_CANDIDATE',[i['rule'] for i in r['issues']])
    def test_adjustment(self):
        r=run('3-way match, invoice before GR',[e(1,IR,1),e(2,GR,2),e(3,'Cancel Goods Receipt',3),e(4,CLEAR,4)])
        self.assertFalse(r['candidate_pairs']); self.assertIn('ADJUSTMENTS_REQUIRE_REVIEW',[i['rule'] for i in r['issues']])
    def test_unknown_category(self):
        self.assertEqual(run('Other',[])['issues'][0]['state'],'indeterminate')
    def test_bad_timestamp(self):
        r=run('3-way match, invoice before GR',[(1,IR,'bad',{AMOUNT:'10'}),e(2,GR,2),e(3,CLEAR,3)])
        self.assertFalse(r['candidate_pairs']); self.assertTrue(all(i['state']=='indeterminate' for i in r['issues']))
    def test_missing_clearance(self):
        self.assertIn('NO_OBSERVED_CLEARANCE',[i['rule'] for i in run('2-way match',[e(1,IR,1)])['issues']])

    def test_pipeline(self):
        import tempfile, sqlite3, io, json
        from pathlib import Path
        from warehouse import build
        from compliance import analyze
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'test.xes'; dest=Path(tmp)/'stage.db'
            events=''.join(f'<event><string key="concept:name" value="{act}"/><date key="time:timestamp" value="2018-01-0{day}T00:00:00Z"/><float key="{AMOUNT}" value="10"/></event>' for day,act in enumerate([IR,CLEAR,GR],1))
            source.write_text(f'<log><trace><string key="concept:name" value="A"/><string key="Item Category" value="3-way match, invoice before GR"/>{events}</trace><trace><string key="concept:name" value="B"/></trace></log>')
            stage=build(source,dest); out=io.StringIO()
            with closing(sqlite3.connect(dest)) as db: result=analyze(db,out)
            self.assertEqual(result['source_sha256'],stage['sha256'])
            self.assertEqual(result['counts']['review'],1)
            self.assertEqual(result['counts']['indeterminate'],1)
            cases=[json.loads(line) for line in out.getvalue().splitlines()]
            self.assertEqual([c['case_id'] for c in cases],['A','B'])
            self.assertEqual(cases[0]['issues'][0]['event_positions'],[2])
