from pathlib import Path
import contextlib,sqlite3,tempfile,unittest
from unittest.mock import patch
import brush_files as f
import brush_keys as k

class V31(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir=Path(t.name)
        self.root=self.dir/'CLIPStudioPaintVer1_5_0'
        self.db=self.root/'Tool/EditImageTool.todb'
        self.src=self.dir/'export'
        self.src.mkdir()
        self.make(self.db,'铅笔')
    def make(self,path,name):
        path.parent.mkdir(parents=True,exist_ok=True)
        with contextlib.closing(sqlite3.connect(path)) as c:
            c.execute('CREATE TABLE Node(_PW_ID INTEGER PRIMARY KEY, NodeName TEXT, NodeVariantID INTEGER,NodeShortCutKey TEXT,NodeDefaultIdentifier TEXT,NodeMaterialUuid BLOB,NodeUuid BLOB,Texture TEXT)')
            c.execute("INSERT INTO Node VALUES(1,?,NULL,'P','pencil',NULL,NULL,'grain')",(name,))
            c.commit()
    def test_queue(self):
        for file,name in [('A/铅笔.sut','别名'),('B/renamed.sut','铅笔'),('A/Ink.sut','ink'),('B/ＩＮＫ.sut','墨水'),('C/other.sut','Ink')]:
            self.make(self.src/file,name)
        (self.src/'bad.sut').write_bytes(b'error')
        dest=self.dir/'dest'
        original=self.db.read_bytes()
        result=f.stage(self.src,self.db,dest)
        self.assertEqual([p.name for p in (dest/'Ready').rglob('*') if p.is_file()],['Ink.sut'])
        self.assertEqual(sum('CSP 同名' in s for s,_ in result),2)
        self.assertEqual(self.db.read_bytes(),original)
    def test_unknown_name(self):
        with contextlib.closing(sqlite3.connect(self.src/'abc.sut')) as c:
            c.execute('create table Variant(dummy text)')
        self.assertFalse(f.stage(self.src,self.db,self.dir/'one')[0][0].startswith('可导入'))
        self.assertTrue(f.stage(self.src,self.db,self.dir/'two',True)[0][0].startswith('可导入'))
    def test_save_after_reset(self):
        k.main(None,self.root,mode='--save')
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.execute("UPDATE Node SET _PW_ID=2,NodeName='Pencil',NodeShortCutKey='X',Texture='factory'")
            c.execute("INSERT INTO Node VALUES(3,'Pen',NULL,'P','pen',NULL,NULL,'ink')")
            c.commit()
        with patch('builtins.input',side_effect=['1','1','YES']):
            k.main(None,self.root,mode='--reload')
        with contextlib.closing(k.connect(self.db)) as c:
            self.assertEqual(c.execute('SELECT NodeName,NodeShortCutKey,Texture FROM Node ORDER BY _PW_ID').fetchall(),[('Pencil','P','factory'),('Pen','P','ink')])
    def test_ambiguous(self):
        self.assertFalse(k.plan([[1,'A',3,'S']],[[2,'A',3,None],[3,'A',4,None]],True)[0])
