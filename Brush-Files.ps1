$ErrorActionPreference='Stop'
$raw=Read-Host '拖入已导出的 .sut 所在文件夹后按回车（子文件夹按组处理）'
if (!$raw) { return }
$root=Get-Item -LiteralPath ($raw.Trim().Trim('"'))
if (!$root.PSIsContainer) { throw '请选择文件夹。' }
$files=@(Get-ChildItem -LiteralPath $root.FullName -Recurse -File -Filter '*.sut' | Where-Object { $_.Extension -ieq '.sut' -and $_.Length -gt 0 } | Sort-Object FullName)
if (!$files.Count) { throw '没有找到非空 .sut。请先在优动漫导出子工具。' }
$seen=@{}
$dir=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) ('CSP-SUT-'+[guid]::NewGuid().ToString('N').Substring(0,8))
$groups=@()
foreach ($file in $files) {
    $hash=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    $relative=$file.DirectoryName.Substring($root.FullName.TrimEnd('\').Length).TrimStart('\')
    $folder=if ($relative) { Join-Path (Join-Path $dir 'Groups') $relative } else { Join-Path $dir 'Ungrouped' }
    $key=$folder+'|'+$hash
    if ($seen.ContainsKey($key)) { continue }
    [void][IO.Directory]::CreateDirectory($folder)
    $out=Join-Path $folder $file.Name
    [IO.File]::Copy($file.FullName,$out,$false)
    if ((Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash -ne $hash) { throw "校验失败 $out" }
    $seen[$key]=$true
    if ($groups -notcontains $folder) { $groups+=$folder }
}
Write-Host "已整理 $($seen.Count) 个文件。原件保留。输出 $dir"
foreach ($folder in $groups) {
    Write-Host "请在 CSP 选择相应子工具组，再把此目录中的 .sut 拖入：$folder"
    Start-Process explorer.exe -ArgumentList ('"'+$folder+'"')
    if ((Read-Host '回车查看下一组，Q 结束') -eq 'Q') { break }
}
