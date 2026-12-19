"""Prepare a separate import queue. Never write into a CSP or UDM database."""
import contextlib
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import unicodedata
from brush_keys import check_closed, connect

def norm(value):
    return unicodedata.normalize('NFKC',value).strip().casefold()

def names(db):
    with contextlib.closing(connect(db)) as c:
        return {norm(s) for s, in c.execute('SELECT NodeName FROM Node')
                if isinstance(s,str) and norm(s)}

def file_names(f):
    found=set()
    with contextlib.closing(connect(f)) as c:
        for table,column in [('Node','NodeName'),('Variant','VariantName'),('Tool','ToolName')]:
            if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND lower(name)=lower(?)",(table,)).fetchone():
                continue
            if column.lower() not in {x[1].lower() for x in c.execute('pragma table_info('+table+')')}:
                continue
            for value, in c.execute('SELECT '+column+' FROM '+table):
                if isinstance(value,str) and norm(value):
                    found.add(norm(value))
    return found

def digest(f):
    h=hashlib.sha256()
    with f.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            h.update(block)
    return h.digest()

def stage(root,db,destination,allow_filename=False):
    root=root.resolve(strict=True)
    destination=destination.resolve()
    if not root.is_dir() or destination.is_relative_to(root) or destination.is_relative_to(db.parent.parent.resolve()):
        raise ValueError('请为输入和输出选择独立目录，避免把输出放入原目录或 CSP 配置。')
    existing=names(db)
    if not existing:
        raise ValueError('未读取到 CSP 工具名称，已停止。')
    files=sorted((f for f in root.rglob('*') if f.is_file() and f.suffix.lower()=='.sut'),key=lambda p:str(p).casefold())
    if not files:
        raise ValueError('找不到 .sut 文件。')
    destination.mkdir(exist_ok=False)
    reserved=set()
    hashes=set()
    entries=[]
    for f in files:
        rel=f.relative_to(root)
        stem=norm(f.stem)
        if stem in existing:
            entries.append(('跳过：CSP 同名',rel));continue
        if not stem or f.is_symlink() or not f.resolve().is_relative_to(root):
            entries.append(('跳过：路径异常',rel));continue
        try:
            internal=file_names(f)
        except (sqlite3.Error,ValueError,OSError):
            entries.append(('跳过：无法读取',rel));continue
        aliases=internal|{stem}
        if aliases & existing:
            entries.append(('跳过：CSP 同名',rel));continue
        if aliases & reserved:
            entries.append(('跳过：本批同名',rel));continue
        if len(internal)>1 or (not internal and not allow_filename):
            entries.append(('跳过：无法确定内部名称',rel));continue
        sha=digest(f)
        if sha in hashes:
            entries.append(('跳过：内容重复',rel));continue
        out=destination/'Ready'/rel
        out.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(f,out)
        if digest(out)!=sha:
            out.unlink()
            raise ValueError('文件校验失败，请勿导入本次输出。')
        reserved.update(aliases)
        hashes.add(sha)
        entries.append(('可导入' if internal else '可导入（按文件名）',rel))
    (destination/'Report.txt').write_text(''.join(f'{status}   {rel}\n' for status,rel in entries),encoding='utf-8-sig')
    return entries

def main(target,desktop):
    check_closed()
    raw=input('拖入存放优动漫导出 .sut 的文件夹 > ').strip().strip('"')
    if not raw:
        return
    root=Path(raw).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('请选择文件夹。')
    print('默认跳过无法确认内部名称的文件。如果全部使用原笔刷名导出，可允许按文件名判断。')
    fallback=input('仅输入 NAME 启用文件名回退，改过文件名时请直接回车 > ').strip()=='NAME'
    output=Path(tempfile.mkdtemp(prefix='CSP-SUT-',dir=desktop))
    folder=output/'Queue'
    entries=stage(root,target/'Tool'/'EditImageTool.todb',folder,fallback)
    count=sum(status.startswith('可导入') for status,_ in entries)
    print('可导入',count,'跳过',len(entries)-count,'清单',folder/'Report.txt')
    print('在 CSP 打开目标子工具组，仅拖入 Ready 中的文件。每次导入前重新扫描。')
    os.startfile(str(folder))
if __name__=='__main__':
    try:
        main(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception as e:
        print('准备停止。',e)
        sys.exit(1)
