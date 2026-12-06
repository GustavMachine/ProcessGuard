import unittest,tempfile,json
from pathlib import Path
from dashboard import build

class DashboardTests(unittest.TestCase):
    def fixture(self,root):
        values={'F00/audit.json':{'count_gate_passed':True,'sha256':'fixture','observed':{'cases':1,'events':2}},'F02/diagnostics.json':{'quality':{'traces':1,'events':2}},'F03/summary.json':{'source_sha256':'fixture','counts':{'cases':1,'review':1},'rule_occurrences':{'R':1},'categories':{'two':1}},'F04/policies.json':{'eligible_cases':1,'capacity':1,'policies':{'weighted_optimal':{'selected':1,'assumed_utility':5,'trace_positions':[1]}}}}
        for name,value in values.items():
            p=root/name;p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(value))
        (root/'F03/cases.jsonl').write_text(json.dumps({'trace_position':1,'case_id':'PRIVATE','category':'two','issues':[{'rule':'R','state':'review'}]})+'\n')
    def test_aggregate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root);result=build(root)
            self.assertEqual(result['profiles'],[{'review':1,'uncertain':0,'count':1}]);self.assertNotIn('PRIVATE',json.dumps(result));self.assertNotIn('trace_positions',json.dumps(result))
    def test_bad_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root);p=root/'F00/audit.json';a=json.loads(p.read_text());a['count_gate_passed']=False;p.write_text(json.dumps(a))
            with self.assertRaises(ValueError):build(root)
    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root);p=root/'F03/cases.jsonl';p.write_text(p.read_text()*2)
            with self.assertRaises(ValueError):build(root)
