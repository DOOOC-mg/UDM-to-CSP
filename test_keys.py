import unittest, sqlite3, tempfile, contextlib, json
from pathlib import Path
from unittest.mock import patch
import brush_keys as k

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.source=self.root/'UDMPaintVer1_5_0'
        self.target=self.root/'CLIPStudioPaintVer1_5_0'
        for base,key in [(self.source,'P'),(self.target,None)]:
            (base/'Tool').mkdir(parents=True)
            (base/'Shortcut').mkdir()
            (base/'Shortcut/default.khc').write_bytes(b'not-a-sqlite')
            with contextlib.closing(sqlite3.connect(base/'Tool/EditImageTool.todb')) as c:
                c.execute('CREATE TABLE Node(NodeName TEXT,NodeVariantId INTEGER,NodeShortcut TEXT,Texture BLOB)')
                c.execute('INSERT INTO Node VALUES(?,?,?,?)',('铅笔',5,key,b'graphite' if key is None else b'other'))
                c.execute('INSERT INTO Node VALUES(?,?,?,?)',('未选择',6,'E',b'eraser'))
                c.commit()
        self.db=self.target/'Tool/EditImageTool.todb'
    def test_roundtrip(self):
        src=self.source/'Tool/EditImageTool.todb'
        initial=src.read_bytes()
        with patch('builtins.input',side_effect=['1','YES']):
            k.main(self.source,self.target)
        self.assertEqual(initial,src.read_bytes())
        with contextlib.closing(k.connect(self.db)) as c:
            self.assertEqual(c.execute('SELECT NodeShortcut,Texture FROM Node').fetchall(),[('P',b'graphite'),('E',b'eraser')])
        self.assertEqual((self.target/'Shortcut/default.khc').read_bytes(),b'not-a-sqlite')
        with patch('builtins.input',side_effect=['1','1','YES']):
            k.main(None,self.target,True)
        with contextlib.closing(k.connect(self.db)) as c:
            self.assertIsNone(k.rows(c,'NodeShortcut')[0][-1])
    def test_skip(self):
        a=[(1,'x',2,'P'),(2,'x',3,'Q'),(3,'missing',4,'Z'),(4,'conflict',1,'E'),(5,'group',0,'A'),(6,'invalid',2,b'x')]
        b=[(1,'x',9,None),(2,'conflict',8,None),(3,'other',2,'E'),(4,'invalid',1,None)]
        choices,skips=k.plan(a,b)
        self.assertEqual((len(choices),len(skips)),(0,4))
    def test_unknown(self):
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.execute('ALTER TABLE Node RENAME COLUMN NodeShortcut TO Unknown')
        initial=self.db.read_bytes()
        with self.assertRaises(ValueError): k.main(self.source,self.target)
        self.assertEqual(initial,self.db.read_bytes())
        report=next(self.root.glob('CSP_BrushKeys_V3/*/schema.json')).read_text()
        self.assertNotIn('铅笔',report)
        self.assertNotIn(str(self.root),report)
    def test_cancel(self):
        initial=self.db.read_bytes()
        with patch('builtins.input',return_value=''): k.main(self.source,self.target)
        self.assertEqual(initial,self.db.read_bytes())
    def test_stale(self):
        with self.assertRaises(ValueError): k.apply_changes(self.db,'NodeShortcut',[[1,'铅笔',5,'wrong','P']],self.root/'copy')
    def test_rollback(self):
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.execute("CREATE UNIQUE INDEX checkkey ON Node ((1)) WHERE NodeShortcut IS NOT NULL")
        with self.assertRaises(sqlite3.IntegrityError): k.apply_changes(self.db,'NodeShortcut',[[1,'铅笔',5,None,'P']],self.root/'copy')
        with contextlib.closing(k.connect(self.db)) as c:
            self.assertEqual(k.rows(c,'NodeShortcut')[0][-1],None)
    def test_busy(self):
        Path(str(self.db)+'-wal').touch()
        with self.assertRaises(ValueError): k.connect(self.db)
if __name__=='__main__': unittest.main()
