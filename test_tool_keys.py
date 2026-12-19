from pathlib import Path
import contextlib,sqlite3,tempfile,unittest
from unittest.mock import patch
import tool_keys as k

class ToolKeys(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir=Path(t.name)
        self.root=self.dir/'CLIPStudioPaintVer1_5_0'
        self.db=self.root/'Tool/EditImageTool.todb'
        self.make(self.db,'铅笔')
    def make(self,path,name):
        path.parent.mkdir(parents=True,exist_ok=True)
        with contextlib.closing(sqlite3.connect(path)) as c:
            c.execute('CREATE TABLE Node(_PW_ID INTEGER PRIMARY KEY, NodeName TEXT, NodeVariantID INTEGER,NodeShortCutKey TEXT,NodeDefaultIdentifier TEXT,NodeMaterialUuid BLOB,NodeUuid BLOB,Texture TEXT)')
            c.execute("INSERT INTO Node VALUES(1,?,NULL,'P','pencil',NULL,NULL,'grain')",(name,))
            c.commit()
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
    def test_transfer_keys_only(self):
        source=self.dir/'UDMPaintVer1_5_0'
        db=source/'Tool/EditImageTool.todb'
        self.make(db,'铅笔')
        with contextlib.closing(sqlite3.connect(db)) as c:
            c.execute("UPDATE Node SET NodeShortCutKey='J',Texture='source'")
            c.execute("INSERT INTO Node VALUES(2,'Exclusive',42,'F','extra',NULL,NULL,'new')")
            c.commit()
        before=db.read_bytes()
        with patch('builtins.input',side_effect=['1','YES']):
            k.main(source,self.root)
        with contextlib.closing(k.connect(self.db)) as c:
            self.assertEqual(c.execute('SELECT * FROM Node').fetchall(),[(1,'铅笔',None,'J','pencil',None,None,'grain')])
        self.assertEqual(before,db.read_bytes())
        self.assertFalse((self.root/'BrushPreset').exists())

    def test_manifest_guards(self):
        code=Path(__file__).with_name('Migrate-Config.ps1').read_text(encoding='utf-8-sig')
        basic=next(line for line in code.splitlines() if line.startswith('$basic ='))
        for folder in ('Tool','BrushPreset','BrushSize'):
            self.assertNotIn("'"+folder+"'",basic)
        self.assertIn("$allowed = $basic + @('Preference')",code)
        self.assertIn("$excluded=@('Tool','BrushPreset','BrushSize')",code)
        self.assertIn('if ($name -notin $allowed)',code)
        self.assertIn('Where-Object { $_.Name -notin $excluded }',code)
