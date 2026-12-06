import csv,json,tempfile,unittest
from pathlib import Path
from export_bi import export,SCHEMAS
import test_dashboard

class ExportTests(unittest.TestCase):
    def test_reconciled_tables(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); test_dashboard.DashboardTests().fixture(root); out=root/'bi'; rows=export(root,out)
            self.assertEqual(dict(rows['summary'])['cases'],1)
            self.assertEqual(rows['profiles'],[(1,0,1)])
            for name,header in SCHEMAS.items():
                with (out/f'{name}.csv').open() as f:self.assertEqual(next(csv.reader(f)),header)
            self.assertNotIn('PRIVATE',''.join(p.read_text() for p in out.iterdir()))
            self.assertEqual(json.loads((out/'manifest.json').read_text())['status'],'unapproved')
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);test_dashboard.DashboardTests().fixture(root);out=root/'bi';export(root,out)
            with self.assertRaises(FileExistsError):export(root,out)
    def test_reject_bad_counts(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);test_dashboard.DashboardTests().fixture(root);p=root/'F00/audit.json';a=json.loads(p.read_text());a['observed']['cases']=2;p.write_text(json.dumps(a))
            with self.assertRaises(ValueError):export(root,root/'bi')
            self.assertFalse((root/'bi').exists())
