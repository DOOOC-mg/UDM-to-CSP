# Windows PowerShell 5.1; save/close both apps before use.
param([switch]$Restore, [switch]$BrushRestore, [switch]$KeysOnly, [switch]$UndoKeys, [switch]$InspectKeys, [switch]$BrushFiles, [switch]$SaveKeys, [switch]$ReloadKeys)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$basic = @('Shortcut','WorkSpace','Action','ToolBar','QuickMenu','ColorSet','BrushSize','ColorBlend','ColorGuide')
$legacyBrush = @('Tool','BrushPreset')
$advanced = @('Preference')
$allowed = $basic + $legacyBrush + $advanced
$labels = @{
    Shortcut='快捷键、修饰键'; WorkSpace='已保存的工作区'; Action='自动动作'
    ToolBar='命令栏 / 快速访问'; QuickMenu='快捷菜单'; ColorSet='色板'
    BrushSize='笔刷尺寸列表'; ColorBlend='颜色混合'; ColorGuide='颜色参考'
    Tool='工具、子工具及笔刷配置'; BrushPreset='笔刷预设'; Preference='环境设置'
}

function Assert-AppsClosed {
    $running = @(Get-Process -ErrorAction SilentlyContinue |
        Where-Object { $_.ProcessName -match '^(UDMPaint|CLIPStudioPaint|CLIPStudio$)' })
    if ($running.Count -gt 0) {
        throw ('请先保存作品并完全退出优动漫和 CLIP STUDIO（包括启动器）：' +
            (($running | Select-Object -ExpandProperty ProcessName -Unique) -join ', '))
    }
}

function Add-ExistingDir {
    param([System.Collections.Generic.List[string]]$List, [string]$Path)
    if ($Path -and (Test-Path -LiteralPath $Path -PathType Container)) {
        $full = (Get-Item -LiteralPath $Path -Force).FullName
        if ($List -notcontains $full) { $List.Add($full) }
    }
}

function Find-AppRoots {
    param([string]$Kind)
    $roots = New-Object 'System.Collections.Generic.List[string]'
    $vendors = New-Object 'System.Collections.Generic.List[string]'
    $parents = New-Object 'System.Collections.Generic.List[string]'
    $result = New-Object 'System.Collections.Generic.List[string]'
    Add-ExistingDir $roots ([Environment]::GetFolderPath('MyDocuments'))
    Add-ExistingDir $roots (Join-Path $env:USERPROFILE 'Documents')
    Add-ExistingDir $roots $env:APPDATA
    Add-ExistingDir $roots $env:LOCALAPPDATA
    foreach ($oneDrive in @($env:OneDrive, $env:OneDriveConsumer, $env:OneDriveCommercial)) {
        if ($oneDrive) { Add-ExistingDir $roots (Join-Path $oneDrive 'Documents') }
    }
    if ($Kind -eq 'UDM') {
        $vendorPattern = '^(Unicorn|UDM|独角兽)'
        $appPattern = '^UDMPaintVer'
    } else {
        $vendorPattern = '^CELSYS'
        $appPattern = '^CLIPStudioPaintVer'
    }
    foreach ($root in $roots) {
        foreach ($dir in @(Get-ChildItem -LiteralPath $root -Directory -Force -ErrorAction SilentlyContinue)) {
            if ($dir.Name -match $vendorPattern) { Add-ExistingDir $vendors $dir.FullName }
        }
    }
    foreach ($vendor in $vendors) {
        Add-ExistingDir $parents $vendor
        foreach ($dir in @(Get-ChildItem -LiteralPath $vendor -Directory -Force -ErrorAction SilentlyContinue)) {
            if ($dir.Name -match $vendorPattern) { Add-ExistingDir $parents $dir.FullName }
        }
    }
    foreach ($parent in $parents) {
        foreach ($dir in @(Get-ChildItem -LiteralPath $parent -Directory -Force -ErrorAction SilentlyContinue)) {
            if ($dir.Name -match $appPattern) {
                $presentCategories = @($allowed | Where-Object {
                    Test-Path -LiteralPath (Join-Path $dir.FullName $_) -PathType Container
                })
                if ($presentCategories.Count -gt 0) { Add-ExistingDir $result $dir.FullName }
            }
        }
    }
    return @($result.ToArray())
}

function Resolve-AppRoot {
    param([string]$Raw, [string]$Kind)
    if ([string]::IsNullOrWhiteSpace($Raw)) { return $null }
    $p = [Environment]::ExpandEnvironmentVariables($Raw.Trim().Trim('"'))
    if (-not (Test-Path -LiteralPath $p -PathType Container)) { return $null }
    $dir = Get-Item -LiteralPath $p -Force
    if ($allowed -contains $dir.Name) { $dir = $dir.Parent }
    $pattern = if ($Kind -eq 'UDM') {'^UDMPaintVer'} else {'^CLIPStudioPaintVer'}
    if ($dir.Name -notmatch $pattern) { return $null }
    foreach ($name in $allowed) {
        if (Test-Path -LiteralPath (Join-Path $dir.FullName $name) -PathType Container) {
            return $dir.FullName.TrimEnd('\')
        }
    }
    return $null
}

function Choose-AppRoot {
    param([string]$Kind, [string[]]$Candidates)
    $label = if ($Kind -eq 'UDM') {'优动漫'} else {'CSP'}
    if ($Candidates.Count -eq 1) {
        Write-Host "$label 配置：$($Candidates[0])"
        $choice = Read-Host '按 Enter 确认，M 手动指定'
        if ([string]::IsNullOrWhiteSpace($choice)) { return $Candidates[0] }
    } elseif ($Candidates.Count -gt 1) {
        Write-Host "$label 找到多个配置目录："
        for ($i=0; $i -lt $Candidates.Count; $i++) {
            Write-Host ("[{0}] {1}" -f ($i+1),$Candidates[$i])
        }
        while ($true) {
            $choice = Read-Host '输入编号，M 手动指定，Q 退出'
            if ($choice -match '^[Qq]$') { throw '用户取消。' }
            if ($choice -match '^[Mm]$') { break }
            $n=0
            if ([int]::TryParse($choice,[ref]$n) -and $n -ge 1 -and $n -le $Candidates.Count) {
                return $Candidates[$n-1]
            }
        }
    } else {
        Write-Host "$label 未自动找到；请确认软件至少正常启动并退出过一次。" -ForegroundColor Yellow
    }
    while ($true) {
        $raw=Read-Host "请输入 $label 用户配置目录（例如 *PaintVer1_5_0，不是安装目录），Q 退出"
        if ($raw -match '^[Qq]$') { throw '用户取消。' }
        $resolved=Resolve-AppRoot $raw $Kind
        if ($resolved) { return $resolved }
        Write-Host '目录无效：需要包含 Shortcut、WorkSpace、Action 等配置的用户目录。' -ForegroundColor Yellow
    }
}

function New-UniqueTag {
    return (Get-Date -Format 'yyyyMMdd_HHmmss')+'_'+[Guid]::NewGuid().ToString('N').Substring(0,8)
}

function Make-Dir {
    param([string]$Path)
    [void][System.IO.Directory]::CreateDirectory($Path)
}

function Get-Inventory {
    param([string]$Root)
    $map=@{}
    $prefix=$Root.TrimEnd('\')+'\'
    foreach ($file in @(Get-ChildItem -LiteralPath $Root -Recurse -File -Force)) {
        $relative=$file.FullName.Substring($prefix.Length)
        $map[$relative]=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    }
    return $map
}

function Copy-VerifiedFolder {
    param([string]$From,[string]$To)
    if (Test-Path -LiteralPath $To) { throw "临时路径已存在：$To" }
    $before=Get-Inventory $From
    Copy-Item -LiteralPath $From -Destination $To -Recurse -Force
    $after=Get-Inventory $To
    if ($before.Count -ne $after.Count) { throw "文件数量校验失败：$From" }
    foreach ($name in $before.Keys) {
        if (!$after.ContainsKey($name) -or $before[$name] -ne $after[$name]) {
            throw "哈希校验失败：$From / $name"
        }
    }
}

function Get-ManifestPath {
    param([string]$Backup)
    return (Join-Path $Backup 'manifest.json')
}

function Save-Manifest {
    param($Manifest,[string]$Backup)
    $Manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Get-ManifestPath $Backup) -Encoding UTF8
}

# Transaction. Old folders are moved intact to backup, not deleted.
# A missing staged folder explicitly means restore to an originally absent category.
function Apply-Transaction {
    param([string]$Target,[string]$Stage,[string]$Backup,[string[]]$Names,[string]$Kind,[string]$Source)
    $records=@()
    $originals=Join-Path $Backup 'original'
    Make-Dir $originals
    foreach ($name in $Names) {
        $current=Join-Path $Target $name
        if ((Test-Path -LiteralPath $current) -and -not (Test-Path -LiteralPath $current -PathType Container)) {
            throw "意外的同名文件：$current"
        }
        $records+= [pscustomobject]@{Name=$name;HadOriginal=[bool](Test-Path -LiteralPath $current -PathType Container);MovedOld=$false;Installed=$false}
    }
    $manifest=[pscustomobject]@{
        FormatVersion=1;Kind=$Kind;State='Pending';Target=$Target;Source=$Source
        Created=(Get-Date -Format 'o');Folders=$records
    }
    Save-Manifest $manifest $Backup
    try {
        foreach ($r in $records) {
            Assert-AppsClosed
            $current=Join-Path $Target $r.Name
            $old=Join-Path $originals $r.Name
            $new=Join-Path $Stage $r.Name
            if ($r.HadOriginal) {
                [System.IO.Directory]::Move($current,$old)
                $r.MovedOld=$true
            }
            if (Test-Path -LiteralPath $new -PathType Container) {
                [System.IO.Directory]::Move($new,$current)
                $r.Installed=$true
            } elseif ($Kind -eq 'Migration') {
                throw "迁移暂存目录意外缺失：$new"
            }
            Write-Host "已处理：$($r.Name)"
        }
        $manifest.State='Complete'
        Save-Manifest $manifest $Backup
    } catch {
        $cause=$_.Exception.Message
        Write-Host "发生错误，尝试回滚：$cause" -ForegroundColor Red
        $failures=0
        for ($i=$records.Count-1;$i -ge 0;$i--) {
            $r=$records[$i]
            $current=Join-Path $Target $r.Name
            $old=Join-Path $originals $r.Name
            try {
                if ($r.Installed -and (Test-Path -LiteralPath $current)) {
                    $failed=Join-Path $Backup ('failed_'+$r.Name)
                    [System.IO.Directory]::Move($current,$failed)
                }
                if ($r.MovedOld -and (Test-Path -LiteralPath $old)) {
                    if (Test-Path -LiteralPath $current) { throw "存在意外目录，不覆盖 $current" }
                    [System.IO.Directory]::Move($old,$current)
                }
            } catch {
                $failures++
                Write-Host "无法自动恢复 $($r.Name)：$($_.Exception.Message)" -ForegroundColor Red
            }
        }
        $manifest.State=if ($failures -eq 0) {'RolledBack'} else {'RecoveryNeeded'}
        try { Save-Manifest $manifest $Backup } catch {}
        if ($failures -eq 0) { Write-Host '已回滚本次变更。' -ForegroundColor Yellow }
        else { Write-Host "请勿删除备份；需手动恢复：$Backup" -ForegroundColor Red }
        throw "操作失败：$cause"
    }
}

function Select-Backup {
    param([string]$Target)
    $parent=[System.IO.Path]::GetDirectoryName($Target)
    $found=@()
    foreach ($dir in @(Get-ChildItem -LiteralPath $parent -Directory -Force -Filter 'CSP_MigrationBackup_*' | Sort-Object LastWriteTime -Descending)) {
        try {
            $m=Get-Content -LiteralPath (Get-ManifestPath $dir.FullName) -Raw | ConvertFrom-Json
            if ($m.FormatVersion -eq 1 -and $m.State -eq 'Complete' -and $m.Kind -eq 'Migration' -and $m.Target -ieq $Target) {
                $found += [pscustomobject]@{Path=$dir.FullName;Manifest=$m}
            }
        } catch {}
    }
    if ($found.Count -eq 0) { throw '此 CSP 配置目录旁没有找到本工具创建的完整迁移备份。' }
    Write-Host '可用备份（最新在前）：'
    for ($i=0;$i -lt $found.Count;$i++) { Write-Host ("[{0}] {1}" -f ($i+1),$found[$i].Path) }
    while ($true) {
        $choice=Read-Host '选择编号，Q 退出'
        if ($choice -match '^[Qq]$') { throw '用户取消。' }
        $n=0
        if ([int]::TryParse($choice,[ref]$n) -and $n -ge 1 -and $n -le $found.Count) { return $found[$n-1] }
    }
}

try {
    Write-Host '=== 优动漫与 CLIP STUDIO PAINT 配置迁移 V3.1 ===' -ForegroundColor Cyan
    if ($UndoKeys -or $InspectKeys -or $SaveKeys -or $ReloadKeys -or $BrushFiles) { $KeysOnly=$true }
    if ($BrushRestore) { $Restore=$true }
    if (!$Restore -and !$KeysOnly) {
        Write-Host '1 仅迁移已有笔刷的快捷键（需要 Python 3.10+，不会导入笔刷）'
        Write-Host '2 迁移工作区、自动动作、工具栏和色板（可选全部快捷键）'
        Write-Host '3 从 V2 备份恢复工具和笔刷（会替换现有工具）'
        Write-Host '4 整理 .sut，跳过 CSP 同名笔刷和批内重复项'
        Write-Host '5 备份当前 CSP 工具按键，供工具重置前使用'
        Write-Host '6 从按键备份恢复到现有工具'
        Write-Host '选项 1、4、5、6 需要 Python 3.10+'
        $choice=Read-Host '请选择 1 / 2 / 3 / 4 / 5 / 6，直接回车退出'
        switch ($choice) {
            '1' { $KeysOnly=$true }
            '2' { }
            '3' { $BrushRestore=$true; $Restore=$true }
            '4' { $BrushFiles=$true; $KeysOnly=$true }
            '5' { $SaveKeys=$true; $KeysOnly=$true }
            '6' { $ReloadKeys=$true; $KeysOnly=$true }
            default { exit 0 }
        }
    }
    Assert-AppsClosed
    $src=$null
    if ($UndoKeys) { $src='--undo' }
    elseif ($SaveKeys) { $src='--save' }
    elseif ($ReloadKeys) { $src='--reload' }
    elseif ($BrushFiles) { $src='--files' }
    elseif (!$Restore) { $src=Choose-AppRoot 'UDM' @(Find-AppRoots 'UDM') }
    $target=Choose-AppRoot 'CSP' @(Find-AppRoots 'CSP')
    $target=Resolve-AppRoot $target 'CSP'
    if (!$target) { throw '未找到有效 CSP 用户配置目录。' }
    if ($InspectKeys) {
        & (Join-Path $PSScriptRoot 'Inspect-Keys.ps1') -SourceRoot $src -TargetRoot $target
        exit 0
    }
    if ($KeysOnly) {
        if (!$src -or $src -eq $target) { throw '请核对两端的配置目录。' }
        $helper=Join-Path $PSScriptRoot 'brush_keys.py'
        $parameters=@($src,$target)
        if ($BrushFiles) {
            $helper=Join-Path $PSScriptRoot 'brush_files.py'
            $parameters=@($target, [Environment]::GetFolderPath('DesktopDirectory'))
        }
        if (Get-Command py.exe -ErrorAction SilentlyContinue) {
            & py.exe -3 -X utf8 $helper @parameters
        } elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
            & python.exe -X utf8 $helper @parameters
        } else { throw '仅笔刷快捷键模式需要 Python 3.10 或更新版本。' }
        exit $LASTEXITCODE
    }
    $parent=[System.IO.Path]::GetDirectoryName($target)
    $tag=New-UniqueTag
    $stage=Join-Path $parent ('CSP_MigrationStage_'+$tag)

    if ($Restore) {
        $selected=Select-Backup $target
        $names=@()
        $restoreRecords=@($selected.Manifest.Folders)
        if ($BrushRestore) {
            $restoreRecords=@($restoreRecords | Where-Object { $_.Name -in $legacyBrush -and $_.HadOriginal -eq $true })
            if ('Tool' -notin @($restoreRecords | ForEach-Object { $_.Name })) { throw '该备份没有旧 Tool，请选择 V2 扩展或高级模式的备份。' }
            Write-Host '将替换现有工具和自定义笔刷。请先导出需要保留的 .sut。' -ForegroundColor Yellow
        }
        foreach ($r in $restoreRecords) {
            if ($allowed -notcontains $r.Name -or $names -contains $r.Name -or $r.HadOriginal -isnot [bool]) {
                throw '备份清单无效。'
            }
            $names+=$r.Name
            if ($r.HadOriginal -and -not (Test-Path -LiteralPath (Join-Path (Join-Path $selected.Path 'original') $r.Name) -PathType Container)) {
                throw "原始备份缺失：$($r.Name)"
            }
        }
        if ($names.Count -eq 0) { throw '备份清单为空。' }
        Write-Host "恢复目标：$target"
        Write-Host ('恢复项目：'+($names -join ', '))
        Write-Host '当前 CSP 的同名配置也会另行备份；迁移前不存在的目录将被移出当前配置。'
        if ((Read-Host '输入 Y 恢复，其余取消') -notmatch '^[Yy]$') { Write-Host '已取消。'; exit 0 }
        Make-Dir $stage
        foreach ($r in $restoreRecords) {
            if ($r.HadOriginal) {
                Copy-VerifiedFolder (Join-Path (Join-Path $selected.Path 'original') $r.Name) (Join-Path $stage $r.Name)
            }
        }
        $backup=Join-Path $parent ('CSP_PreRestore_'+$tag)
        Assert-AppsClosed
        Apply-Transaction $target $stage $backup $names 'Restore' $selected.Path
        Write-Host "恢复完成。恢复前的设置保存在：$backup" -ForegroundColor Green
    } else {
        $src=Resolve-AppRoot $src 'UDM'
        if (!$src) { throw '未找到有效优动漫用户配置目录。' }
        if ($src -ieq $target -or $src.StartsWith($target+'\',[StringComparison]::OrdinalIgnoreCase) -or
            $target.StartsWith($src+'\',[StringComparison]::OrdinalIgnoreCase)) { throw '源和目标目录相同或互相嵌套。' }

        Write-Host ''
        $requested=@($basic | Where-Object { $_ -ne 'Shortcut' })
        Write-Host '保留 CSP 工具、笔刷、素材和环境设置。'
        Write-Host '如仅需笔刷按键，请退出并选 1。此处的快捷键选项会整套替换。'
        if ((Read-Host '是否另外替换全部快捷键和修饰键？仅输入 ALL 启用，默认保留') -eq 'ALL') {
            $requested+='Shortcut'
        }
        $names=@()
        Write-Host '检测结果：'
        foreach ($name in $requested) {
            $path=Join-Path $src $name
            if (Test-Path -LiteralPath $path -PathType Container) {
                $file=@(Get-ChildItem -LiteralPath $path -Recurse -File -Force | Select-Object -First 1)
                if ($file.Count -gt 0) {
                    $names+=$name
                    Write-Host "[迁移] $name - $($labels[$name])" -ForegroundColor Green
                } else { Write-Host "[跳过] $name - 源为空" -ForegroundColor Yellow }
            } else { Write-Host "[跳过] $name - 源不存在" -ForegroundColor Yellow }
        }
        if ($names.Count -eq 0) { throw '没有可迁移的配置。' }
        Write-Host "来源：$src"
        Write-Host "目标：$target"
        Write-Host '以上项目会替换 CSP 对应配置（不是合并），原配置会完整备份。'
        Write-Host '不同版本和地区的文件格式不保证兼容；请迁移后验证。'
        if ((Read-Host '核对后输入 Y 开始迁移，其余取消') -notmatch '^[Yy]$') { Write-Host '已取消。'; exit 0 }
        Make-Dir $stage
        foreach ($name in $names) {
            Write-Host "复制与校验：$name"
            Copy-VerifiedFolder (Join-Path $src $name) (Join-Path $stage $name)
        }
        Assert-AppsClosed
        $backup=Join-Path $parent ('CSP_MigrationBackup_'+$tag)
        Apply-Transaction $target $stage $backup $names 'Migration' $src
        Write-Host "完成。旧 CSP 配置备份：$backup" -ForegroundColor Green
        Write-Host '切换工作区时取消勾选快捷键设置，可保留现有按键。需要笔刷请再选 4。'
        Write-Host '请启动 CSP 检查功能。若异常，关闭软件后双击 Restore-Backup.cmd。'
    }
    # Only remove our own empty staging directory; no recursive deletion.
    if ((Test-Path -LiteralPath $stage -PathType Container) -and @(Get-ChildItem -LiteralPath $stage -Force).Count -eq 0) {
        try { [System.IO.Directory]::Delete($stage) } catch { Write-Host "可忽略的空暂存目录：$stage" }
    }
    exit 0
} catch {
    Write-Host ("已停止："+$_.Exception.Message) -ForegroundColor Red
    Write-Host '若脚本提示保留备份，请勿手动删除它。'
    exit 1
}
