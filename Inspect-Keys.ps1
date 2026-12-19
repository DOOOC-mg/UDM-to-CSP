param([string]$SourceRoot,[string]$TargetRoot)
# Read only SQLite schema metadata with the Windows system library.
$ErrorActionPreference='Stop'
Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
using System.Collections.Generic;
public static class BrushSchema {
    const CallingConvention CC = CallingConvention.Cdecl;
    [DllImport("winsqlite3.dll",CallingConvention=CC)] static extern int sqlite3_open_v2(byte[] fn,out IntPtr db,int flags,IntPtr vfs);
    [DllImport("winsqlite3.dll",CallingConvention=CC)] static extern int sqlite3_close(IntPtr db);
    [DllImport("winsqlite3.dll",CallingConvention=CC)] static extern int sqlite3_prepare_v2(IntPtr db,byte[] sql,int n,out IntPtr stmt,IntPtr tail);
    [DllImport("winsqlite3.dll",CallingConvention=CC)] static extern int sqlite3_step(IntPtr stmt);
    [DllImport("winsqlite3.dll",CallingConvention=CC)] static extern IntPtr sqlite3_column_text16(IntPtr stmt,int n);
    [DllImport("winsqlite3.dll",CallingConvention=CC)] static extern int sqlite3_finalize(IntPtr stmt);
    static byte[] Utf(string s) { return Encoding.UTF8.GetBytes(s+"\0"); }
    public static string[] Read(string path) {
        var result=new List<string>();
        IntPtr db=IntPtr.Zero,stmt=IntPtr.Zero;
        try {
            string uri=new Uri(path).AbsoluteUri+"?mode=ro&immutable=1";
            if(sqlite3_open_v2(Utf(uri),out db,65,IntPtr.Zero)!=0) throw new Exception("OPEN");
            string sql="SELECT m.name, p.name FROM sqlite_master m JOIN pragma_table_info(m.name) p WHERE m.type='table' AND m.name NOT LIKE 'sqlite_%' ORDER BY m.name,p.cid";
            if(sqlite3_prepare_v2(db,Utf(sql),-1,out stmt,IntPtr.Zero)!=0) throw new Exception("SCHEMA");
            int status;
            while((status=sqlite3_step(stmt))==100) {
                result.Add(Marshal.PtrToStringUni(sqlite3_column_text16(stmt,0))+"."+Marshal.PtrToStringUni(sqlite3_column_text16(stmt,1)));
            }
            if(status!=101) throw new Exception("READ");
            return result.ToArray();
        } finally {
            if(stmt!=IntPtr.Zero) sqlite3_finalize(stmt);
            if(db!=IntPtr.Zero) sqlite3_close(db);
        }
    }
}
'@
$lines=@('UDM-to-CSP v3 / schema only')
foreach ($label in @('UDM','CSP')) {
    $rootPath=if ($label -eq 'UDM') { $SourceRoot } else { $TargetRoot }
    foreach ($folder in @('Tool','Shortcut')) {
        $folderPath=Join-Path $rootPath $folder
        $lines+="[$label / $folder]"
        if (!(Test-Path -LiteralPath $folderPath -PathType Container)) { $lines+='missing'; continue }
        $i=0
        foreach ($dbFile in @(Get-ChildItem -LiteralPath $folderPath -File | Sort-Object Name)) {
            $i++
            $aliasName=if ($dbFile.Name -in @('EditImageTool.todb','default.khc','DefaultToolModifyKey.tomd')) { $dbFile.Name } else { "file-$i" }
            $lines+="--- $aliasName"
            try { $lines+=@([BrushSchema]::Read($dbFile.FullName)) } catch { $lines+='unavailable' }
        }
    }
}
$report=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) ('CSP-schema-'+[guid]::NewGuid().ToString('N').Substring(0,8)+'.txt')
$lines | Set-Content -LiteralPath $report -Encoding UTF8
Write-Host "已生成只读结构报告 $report"
Write-Host '仅列出数据库表和列，不导出笔刷、键位或个人路径。'
