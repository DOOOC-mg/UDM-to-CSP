"""UDM to CSP V3: opt-in, local, field-level shortcut transfer."""
import collections
import contextlib
import datetime
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile

if sys.version_info < (3,10):
    raise SystemExit("需要 Python 3.10 或更新版本。")

def check_closed():
    if os.name == "nt":
        rows = subprocess.check_output(["tasklist.exe", "/FO", "CSV", "/NH"])
        if re.search(rb'(?im)^"(UDMPaint[^"]*|CLIPStudioPaint[^"]*|CLIPStudio)\.exe"', rows):
            raise RuntimeError("请正常退出优动漫、CSP 和 CLIP STUDIO 启动器。")

def quote(s):
    return '"' + s.replace('"','""') + '"'

def connect(path, write=False):
    if not path.is_file() or path.is_symlink():
        raise ValueError("未找到普通数据库文件 " + str(path))
    if any(Path(str(path)+suffix).exists() for suffix in ('-wal','-journal','-shm')):
        raise ValueError("数据库有未关闭的日志，请正常启动并退出软件后再试。")
    c = sqlite3.connect(path.resolve().as_uri()+('?mode=rw' if write else '?mode=ro&immutable=1'),
                        uri=True, timeout=1, isolation_level=None)
    c.execute('PRAGMA trusted_schema=OFF')
    c.execute('PRAGMA foreign_keys=ON')
    return c

def schema(c):
    tables = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    return {t:[row[1] for row in c.execute('PRAGMA table_info('+quote(t)+')')] for t, in tables}

def inspect(root):
    report = {}
    for rel in ('Tool/EditImageTool.todb','Shortcut/default.khc'):
        path = root / rel
        if not path.is_file():
            report[rel] = 'missing'
            continue
        try:
            with contextlib.closing(connect(path)) as c:
                report[rel] = schema(c)
        except (ValueError,sqlite3.Error):
            report[rel] = 'unavailable'
    return report

def layout(c):
    # Only accept a single explicit key field on named nodes with a variant.
    # Never infer a key from a numeric ID, a group or a different database.
    cols = {x[1].lower():x[1] for x in c.execute('PRAGMA table_info("Node")')}
    keys = [cols[k] for k in ('nodeshortcut','nodeshortcutkey','shortcutkey','shortcut') if k in cols]
    if len(keys)!=1 or not {'nodename','nodevariantid'} <= cols.keys():
        raise ValueError("无法确认独立的笔刷快捷键字段。已停止，未复制任何配置。")
    if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND lower(name)='node' AND upper(sql) NOT LIKE '%VIRTUAL TABLE%'").fetchone():
        raise ValueError('无法验证工具表。')
    if c.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' AND lower(tbl_name)='node'").fetchone():
        raise ValueError('表含有触发器，停止写入。')
    return keys[0]

def rows(c,key):
    return list(c.execute('SELECT rowid,NodeName,NodeVariantId,'+quote(key)+' FROM Node'))

def valid_key(key):
    return isinstance(key,str) and bool(re.fullmatch(r'(?i)(?:(?:ctrl|alt|shift)\+)*(?:[A-Z0-9]|F(?:[1-9]|1[0-9]|2[0-4])|[.,/;=\[\]\\\x27-])',key))

def identity(value):
    if isinstance(value,bytes):
        return value.hex() if any(value) else ''
    if isinstance(value,(int,str)) and value not in (0,'0',-1,'-1'):
        return str(value).strip()
    return ''

def records(c,field):
    columns={r[1].lower() for r in c.execute('pragma table_info(Node)')}
    extras=','.join(quote(k) if k.lower() in columns else 'NULL' for k in
                    ('NodeDefaultIdentifier','NodeMaterialUuid','NodeUuid'))
    result=[]
    for rid,name,variant,key,*ids in c.execute('SELECT rowid,NodeName,NodeVariantID,'+quote(field)+','+extras+' FROM Node'):
        if not isinstance(name,str) or not name.strip() or not isinstance(variant,(str,int,type(None))):
            continue
        result.append([rid,name,variant,key if isinstance(key,(str,int,type(None))) else '<unsupported>',*[identity(v) for v in ids]])
    return result

def kind(row):
    return '工具/组' if row[2] in (0,-1,None,'','0','-1') else '子工具'

def plan(src,dst,shared=False,details=None):
    def index(data):
        out=collections.defaultdict(list)
        for row in data:
            for n in [4,5,6,1]:
                if len(row)>n and row[n]:
                    out[kind(row),n,row[n]].append(row)
        return out
    a,b=index(src),index(dst)
    proposals=[]
    skipped=[]
    pending=[]
    occupied=collections.defaultdict(list)
    for r in dst:
        if isinstance(r[3],str) and r[3].strip():
            occupied[r[3].strip().upper()].append(r[1])
    for row in src:
        name,key=row[1],row[3]
        if key in (None,'',0):
            continue
        matched=None
        for n in (4,5,6,1):
            if len(row)<=n or not row[n]:
                continue
            token=kind(row),n,row[n]
            if len(a[token])==len(b[token])==1:
                matched=b[token][0]
                break
        if not matched:
            skipped.append((name,'缺失或重名'))
            continue
        rid,other,variant,old=matched[:4]
        if key==old:
            continue
        if not valid_key(key) or (old not in ('',None) and not valid_key(old)):
            skipped.append((name,'不支持的按键编码'))
            continue
        users=occupied[key.upper()]
        if users and not shared:
            skipped.append((name,'目标已有工具占用该键'))
            continue
        note=kind(row)+' '+name+' → '+other+' / '+{4:'默认标识',5:'素材 UUID',6:'节点 UUID',1:'同名'}[n]
        if users:
            note+=' / 共用键 '+', '.join(users)
        pending.append(([rid,other,variant,old,key],note))
    counts=collections.Counter(change[0] for change,_ in pending)
    for change,note in pending:
        if counts[change[0]]>1:
            skipped.append((change[1],'多个来源指向同一工具'))
        else:
            proposals.append(change)
            if details is not None:
                details[change[0]]=note
    return proposals,skipped

def apply_changes(path,field,changes,backup,shared=False):
    if not changes:
        raise ValueError('没有选择变更。')
    check_closed()
    with contextlib.closing(connect(path,True)) as c:
        if layout(c)!=field or c.execute('PRAGMA integrity_check').fetchone()!=('ok',):
            raise ValueError('数据库结构或完整性异常。')
        if c.execute('PRAGMA journal_mode').fetchone()[0].lower() not in ('delete','truncate','persist'):
            raise ValueError('不支持此日志模式，未修改数据库。')
        c.execute('BEGIN IMMEDIATE')
        try:
            original=rows(c,field)
            expected={r[0]:r for r in original}
            for rid,_,_,_,new in changes:
                if not shared and new and any(x!=rid and isinstance(k,str) and k.strip().upper()==new.upper() for x,_,_,k in original):
                    raise ValueError('按键已占用。')
            for rid,name,variant,old,new in changes:
                if expected.get(rid)!=(rid,name,variant,old) or (new not in (None,'') and not valid_key(new)):
                    raise ValueError('预览后工具已变动，操作取消。')
                expected[rid]=(rid,name,variant,new)
            backup.touch(exist_ok=False)
            with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as live, contextlib.closing(sqlite3.connect(backup)) as dest:
                live.backup(dest)
                if dest.execute('PRAGMA integrity_check').fetchone()!=('ok',) or rows(dest,field)!=original:
                    raise ValueError('备份校验失败。')
            for rid,name,variant,old,new in changes:
                cur=c.execute('UPDATE Node SET '+quote(field)+'=? WHERE rowid=? AND NodeName=? AND NodeVariantId IS ? AND '+quote(field)+' IS ?', (new,rid,name,variant,old))
                if cur.rowcount!=1:
                    raise ValueError('匹配失败。')
            if {r[0]:r for r in rows(c,field)}!=expected or c.execute('PRAGMA integrity_check').fetchone()!=('ok',):
                raise ValueError('写入校验失败。')
            c.commit()
        except BaseException:
            c.rollback()
            raise

def select(items,details=None):
    for i,(rid,name,_,old,new) in enumerate(items,1):
        name=(details or {}).get(rid,name)
        print(f'[{i}] {name}   {old or "未设置"} → {new or "未设置"}')
    raw=input('只选你确认的工具编号（逗号分隔），直接回车取消 > ').strip()
    if not raw:
        return []
    ids=list(dict.fromkeys(int(s.strip()) for s in raw.replace('，',',').split(',')))
    if not all(1<=i<=len(items) for i in ids):
        raise ValueError('编号超出范围。')
    chosen=[items[i-1] for i in ids]
    keys=[x[4].upper() for x in chosen if x[4]]
    if len(set(keys))!=len(keys):
        print('注意：所选工具之间存在共用快捷键。')
    return chosen

def main(source,target,undo=False,mode=None):
    check_closed()
    if not target.name.lower().startswith('clipstudiopaintver'):
        raise ValueError('请选择 CSP 用户配置目录。')
    db=target/'Tool'/'EditImageTool.todb'
    base=target.parent/'CSP_BrushKeys_V3'
    base.mkdir(exist_ok=True)
    session=Path(tempfile.mkdtemp(prefix=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-'),dir=base))
    print('本次记录目录',session)
    details={}
    if mode=='--save':
        with contextlib.closing(connect(db)) as c:
            field=layout(c)
            data=[r for r in records(c,field) if r[3] not in (None,'',0)]
        supported=sum(valid_key(r[3]) for r in data)
        print('已设置按键',len(data),'可识别',supported,'不支持',len(data)-supported)
        if not supported:
            raise ValueError('无可识别按键，请勿据此重置。')
        saved=session/'keys.json'
        saved.write_text(json.dumps(dict(field=field,rows=data),ensure_ascii=False),encoding='utf-8')
        print('按键快照',saved)
        print('只保存名称、标识和按键。重置会删除新增笔刷，先另行导出 .sut。无法保证恢复所有键。')
        return
    if mode=='--reload':
        files=sorted(base.glob('*/keys.json'),reverse=True)
        if not files:
            raise ValueError('没有重置前的按键快照。')
        for i,f in enumerate(files,1):
            print(i,f.parent.name)
        n=int(input('选择按键快照编号 > '))
        if not 1<=n<=len(files):
            return
        saved=json.loads(files[n-1].read_text(encoding='utf-8'))
        with contextlib.closing(connect(db)) as b:
            field=layout(b)
            if field.lower()!=saved['field'].lower():
                raise ValueError('快照字段与当前版本不同。')
            items,skips=plan(saved['rows'],records(b,field),True,details)
        for name,why in skips:
            print('跳过',name,why)
    elif undo:
        options=[]
        for f in sorted(base.glob('*/applied.json'),reverse=True):
            data=json.loads(f.read_text(encoding='utf-8'))
            if data['target']==str(db) and not data['undo']:
                options.append((f,data))
        if not options:
            raise ValueError('未找到成功写入的按键记录。')
        for i,(f,_) in enumerate(options,1):
            print(i,f.parent.name)
        n=int(input('撤销哪次迁移？输入编号 > '))
        if not 1<=n<=len(options):
            return
        data=options[n-1][1]
        field=data['field']
        items=[[r,name,v,new,old] for r,name,v,old,new in data['changes']]
    else:
        if not source.name.lower().startswith('udmpaintver'):
            raise ValueError('请选择优动漫用户配置目录。')
        report=session/'schema.json'
        report.write_text(json.dumps({'UDM':inspect(source),'CSP':inspect(target)},ensure_ascii=False,indent=2),encoding='utf-8')
        print('诊断文件',report,'（仅表名、列名和可用状态）')
        src=source/'Tool'/'EditImageTool.todb'
        if src.resolve()==db.resolve():
            raise ValueError('来源与目标相同。')
        with contextlib.closing(connect(src)) as a,contextlib.closing(connect(db)) as b:
            field=layout(b)
            if layout(a).lower()!=field.lower():
                raise ValueError('两端按键字段不同。')
            items,skips=plan(records(a,field),records(b,field),True,details)
        for name,why in skips:
            print('跳过',name,why)
    if not items:
        print('无可应用项。缺失、重名、不同语言、按键冲突或未知格式请手动核对。')
        return
    print('实验功能。请核对工具名称、共用按键及菜单冲突。只写入所选工具的按键。')
    chosen=select(items,details)
    if not chosen or input('输入 YES 确认写入所选快捷键 > ').strip()!='YES':
        return
    log=session/'pending.json'
    log.write_text(json.dumps(dict(target=str(db),field=field,changes=chosen,undo=undo),ensure_ascii=False),encoding='utf-8')
    apply_changes(db,field,chosen,session/'before.todb',shared=True)
    log.rename(session/'applied.json')
    print('数据库写入完成。请打开 CSP 验证实际按键。')

if __name__=='__main__':
    try:
        if sys.argv[1] in ('--save','--reload'):
            main(None,Path(sys.argv[2]),mode=sys.argv[1])
        elif sys.argv[1]=='--undo':
            main(None,Path(sys.argv[2]),True)
        else:
            main(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception as e:
        print('操作停止。',e)
        sys.exit(1)
