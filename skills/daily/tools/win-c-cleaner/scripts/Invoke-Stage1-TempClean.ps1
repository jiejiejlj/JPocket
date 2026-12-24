# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 5.1
<#
.SYNOPSIS
  Preview one scope at a time. Never follow links or recursively delete a folder.
  Let Windows Storage handle update caches and Delivery Optimization.
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('UserTemp','WindowsTemp','Thumbnails','ErrorReports','CrashDumps','RecycleBin')]
    [string]$Target = 'UserTemp',
    [switch]$Execute
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
if ($Execute -and -not $PSBoundParameters.ContainsKey('Target')) { throw '请明确指定一个 -Target。' }

Write-Section "阶段 1：$Target"
if ($Target -eq 'RecycleBin') {
    Write-Host '仅清空 C 盘上当前用户的回收站。清空后无法从回收站还原。'
    if ($Execute -and $PSCmdlet.ShouldProcess('C:', '清空回收站') -and
        (Confirm-Step '永久清空 C 盘回收站？')) {
        Clear-RecycleBin -DriveLetter C -Force -ErrorAction Stop
    }
    return
}

$local = [Environment]::GetFolderPath('LocalApplicationData')
if ($Target -in 'UserTemp','Thumbnails') {
    $profileRoot = [Environment]::GetFolderPath('UserProfile')
    if ($profileRoot -notmatch '^C:\\Users\\[^\\]+$' -or $local -ne "$profileRoot\AppData\Local") {
        throw '用户目录已重定向，请用 Windows 存储设置检查。'
    }
} elseif ($Execute) { Assert-Admin }

$roots = switch ($Target) {
    'UserTemp'     { "$local\Temp" }
    'WindowsTemp'  { 'C:\Windows\Temp' }
    'Thumbnails'   { "$local\Microsoft\Windows\Explorer" }
    'ErrorReports' { 'C:\ProgramData\Microsoft\Windows\WER\ReportQueue'
                     'C:\ProgramData\Microsoft\Windows\WER\ReportArchive' }
    'CrashDumps'   { 'C:\Windows\Minidump' }
}

$cutoff = [DateTime]::UtcNow.AddDays(-7)
$files = @(
    foreach ($root in $roots) {
        if (-not (Test-LocalPath $root)) { Write-Warning "跳过不存在、不可读或包含链接的目录 $root"; continue }
        if ($Target -in 'Thumbnails','CrashDumps') {
            Get-ChildItem -LiteralPath $root -File -Force | Where-Object {
                if ($Target -eq 'Thumbnails') { $_.Name -match '^(thumb|icon)cache_.*\.db$' }
                else { $_.Extension -eq '.dmp' }
            }
        } else { Get-LocalFiles $root -ReportSkipped }
    }
    if ($Target -eq 'CrashDumps') { Get-SystemFileInfo 'C:\Windows\MEMORY.DMP' }
) | Where-Object {
    $_.LastWriteTimeUtc -lt $cutoff -and $_.CreationTimeUtc -lt $cutoff -and
    -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint)
}
$files = @($files | Where-Object { $null -ne $_ })
if (-not $files.Count) { Write-Host '未发现可清理的旧文件。'; return }
# Flush full paths before the interactive confirmation, even for a single file.
$files | Select-Object FullName, Length, LastWriteTime | Format-List | Out-Host
$size = Format-GB (($files | Measure-Object Length -Sum).Sum)
Write-Host "超过 7 天的候选文件共 $($files.Count) 个，合计 $size。"
if (-not $Execute -or -not $PSCmdlet.ShouldProcess($Target, '删除列出的旧文件')) { return }
if (-not (Confirm-Step "永久删除 $Target 中这 $($files.Count) 个文件？")) { return }

$before = Get-FreeSpaceGB
foreach ($file in $files) {
    $path = $file.FullName
    if (-not (Test-LocalPath $path)) { Write-Warning "跳过不安全路径 $path"; continue }
    try {
        $current = [IO.FileInfo]::new($path)
        if (-not $current.Exists -or $current.LastWriteTimeUtc -ne $file.LastWriteTimeUtc -or
            $current.CreationTimeUtc -ne $file.CreationTimeUtc -or $current.Length -ne $file.Length) {
            Write-Warning "文件已变化，跳过 $path"
            continue
        }
        [IO.File]::Delete($path)
    } catch { Write-Warning "跳过 $path，$_" }
}
$after = Get-FreeSpaceGB
Write-Host ("Before {0} GB → After {1} GB（净变化 {2:N2} GB）" -f $before, $after, ($after - $before))
