import gzip
import tempfile
import unittest
from pathlib import Path
from audit_f00 import audit

EVENT='<event><string key="concept:name" value="Receive"/><date key="time:timestamp" value="2018-01-01T00:00:00Z"/><string key="org:resource" value="NONE"/><float key="Cumulative net worth (EUR)" value="12.5"/></event>'
class AuditTests(unittest.TestCase):
    def run_audit(self,body,expected=None):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.gz'
            with gzip.open(p,'wb') as f: f.write(body.encode())
            return audit(p, expected or {'cases':1,'events':2,'orders':1,'activities':1})
    def test_counts_and_duplicates(self):
        r=self.run_audit('<log xmlns="http://www.xes-standard.org/"><trace><string key="concept:name" value="123_1"/>'+EVENT*2+'</trace></log>')
        self.assertTrue(r['count_gate_passed']); self.assertFalse(r['phase_approved']); self.assertEqual(r['diagnostics']['repeated_identical_event_attributes'],1); self.assertEqual(r['diagnostics']['adjacent_equal_timestamps'],1)
        self.assertEqual(r['missing']['org:resource'],2); self.assertEqual(len(r['sha256']),64)
    def test_count_mismatch(self):
        self.assertFalse(self.run_audit('<log/>')['count_gate_passed'])
    def test_wrong_root(self):
        with self.assertRaises(ValueError): self.run_audit('<html/>')
    def test_missing_fields(self):
        r=self.run_audit('<log><trace><event/></trace></log>'); self.assertEqual(r['missing']['case_id'],1); self.assertEqual(r['missing']['timestamp'],1)
    def test_invalid_amount(self):
        r=self.run_audit('<log><trace>'+EVENT.replace('12.5','NaN')+'</trace></log>'); self.assertEqual(r['missing']['invalid_amount'],1)
    def test_malformed_xml(self):
        with self.assertRaises(Exception): self.run_audit('<log><trace>')
if __name__=='__main__': unittest.main()
