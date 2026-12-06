import tempfile, unittest, sqlite3, json
from contextlib import closing
from pathlib import Path
from warehouse import build

class WarehouseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.source=Path(self.tmp.name)/'source.xes';self.db=Path(self.tmp.name)/'out.db'
        self.source.write_text('<log><trace><string key="concept:name" value="A"/><event><string key="concept:name" value="Receive"/><list key="nested"><string key="x" value="1"/></list></event><event/><event/></trace><trace><string key="concept:name" value="A"/></trace></log>')
    def test_preserves_rows_and_order(self):
        r=build(self.source,self.db);self.assertEqual((r['traces'],r['events']),(2,3))
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute('select event_position from events order by event_position').fetchall(),[(1,),(2,),(3,)])
            self.assertEqual(c.execute('select count(*) from traces where case_id="A"').fetchone()[0],2)
    def test_nested_attributes(self):
        build(self.source,self.db)
        with closing(sqlite3.connect(self.db)) as c: self.assertIn('nested',c.execute('select attributes_xml from events where event_position=1').fetchone()[0])
    def test_no_overwrite(self):
        self.db.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):build(self.source,self.db)
        self.assertEqual(self.db.read_bytes(),b'keep')
    def test_malformed_no_output(self):
        self.source.write_text('<log><trace>')
        with self.assertRaises(Exception):build(self.source,self.db)
        self.assertFalse(self.db.exists())
    def test_sql(self):
        build(self.source,self.db)
        with closing(sqlite3.connect(self.db)) as c: c.executescript(Path('sql/diagnostics.sql').read_text())
