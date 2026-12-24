# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 5.1
<#
.SYNOPSIS
  Preview one scope at a time. Never follow links or recursively delete a folder.
  Let Windows Storage handle update caches and Delivery Optimization.
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('UserTemp','WindowsTemp','Thumbnails','ErrorReports','CrashDumps','RecycleBin','ChromeCache','FeishuCache')]
    [string]$Target = 'UserTemp',
    [ValidateSet('All','Cache','CodeCache','GPUCache')][string]$CacheType = 'All',
    [switch]$Execute
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
if ($Execute -and -not $PSBoundParameters.ContainsKey('Target')) { throw '请明确指定一个 -Target。' }
$appCache = $Target -in 'ChromeCache','FeishuCache'
if (-not $appCache -and $PSBoundParameters.ContainsKey('CacheType')) {
    throw '-CacheType 仅适用于 ChromeCache 或 FeishuCache。'
}

Write-Section "阶段 1：$Target"
if ($Target -eq 'RecycleBin') {
    Write-Host '仅清空 C 盘上当前用户的回收站。清空后无法从回收站还原。'
    if ($Execute -and $PSCmdlet.ShouldProcess('C:', '清空回收站') -and
        (Confirm-Step '永久清空 C 盘回收站？')) {
        Clear-RecycleBin -DriveLetter C -Force -ErrorAction Stop
    }
    return
}

$scan = @{Skipped = 0}
$preview = -not $Execute -or $WhatIfPreference
if ($appCache -or $Target -in 'UserTemp','Thumbnails') {
    $kind = if ($Target -eq 'FeishuCache') { 'Roaming' } else { 'Local' }
    try { $appData = Get-UserAppData $kind -PreviewOnly:$preview }
    catch {
        if (-not $preview) { throw }
        Write-Warning "未能检查 $Target，空间占用未知。$_"
        return
    }
} elseif (-not $preview) { Assert-Admin }

if ($appCache) {
    . "$PSScriptRoot\_AppCache.ps1"
    if (Test-CacheAppRunning $Target) {
        $notice = "$Target 对应的应用仍在运行，请保存工作并完全退出，包括系统托盘中的后台进程。"
        if (-not $preview) { throw $notice }
        Write-Warning $notice
    }
    $files = @(Get-AppCacheFiles -Target $Target -CacheType $CacheType -AppData $appData -Scan $scan)
    $scope = switch ($CacheType) {
        'All'       { '普通、代码和 GPU 缓存' }
        'Cache'     { '普通缓存' }
        'CodeCache' { '代码缓存' }
        'GPUCache'  { 'GPU 缓存' }
    }
    Write-Host "$scope（不限文件年龄，保留 CacheStorage）"
} else {
    $roots = switch ($Target) {
        'UserTemp'     { "$appData\Temp" }
        'WindowsTemp'  { 'C:\Windows\Temp' }
        'Thumbnails'   { "$appData\Microsoft\Windows\Explorer" }
        'ErrorReports' { 'C:\ProgramData\Microsoft\Windows\WER\ReportQueue'
                         'C:\ProgramData\Microsoft\Windows\WER\ReportArchive' }
        'CrashDumps'   { 'C:\Windows\Minidump' }
    }
    $cutoff = [DateTime]::UtcNow.AddDays(-7)
    $topOnly = $Target -in 'Thumbnails','CrashDumps'
    $candidates = @(
        foreach ($root in $roots) {
            Get-LocalFiles $root -TopOnly:$topOnly -Scan $scan | Where-Object {
                if ($Target -eq 'Thumbnails') { $_.Name -match '^(thumb|icon)cache_.*\.db$' }
                elseif ($Target -eq 'CrashDumps') { $_.Extension -eq '.dmp' }
                else { $true }
            }
        }
        if ($Target -eq 'CrashDumps') { Get-SystemFileInfo 'C:\Windows\MEMORY.DMP' -Scan $scan }
    )
    $files = @($candidates | Where-Object {
        $_.LastWriteTimeUtc -lt $cutoff -and $_.CreationTimeUtc -lt $cutoff -and
        -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint)
    })
    $scope = '超过 7 天的候选文件'
}
Write-ScanSummary $scan
if (-not $files.Count) {
    if ($scan.Skipped) { Write-Host '已检查的范围内没有候选文件，未检查的路径占用未知。' }
    else { Write-Host '未发现符合条件的文件。' }
    return
}
if ($appCache) {
    # A profile can contain tens of thousands of cache entries.
    $files | Group-Object DirectoryName | ForEach-Object {
        [pscustomobject]@{
            Directory = $_.Name
            Files = $_.Count
            MB = [math]::Round(($_.Group | Measure-Object Length -Sum).Sum / 1MB, 2)
        }
    } | Format-List | Out-Host
} else {
    $files | Select-Object FullName, Length, LastWriteTime | Format-List | Out-Host
}
$total = ($files | Measure-Object Length -Sum).Sum
$size = if ($total -ge 1GB) { Format-GB $total }
        elseif ($total -ge 1MB) { '{0:N2} MB' -f ($total / 1MB) }
        else { "$total 字节" }
Write-Host "$($scope)共 $($files.Count) 个，合计 $size。"
if (-not $Execute -or -not $PSCmdlet.ShouldProcess($Target, "删除$scope")) { return }
if (-not (Confirm-Step "永久删除 $Target 的$scope，共 $($files.Count) 个文件？")) { return }

$before = Get-FreeSpaceGB
$removed = 0
$bytes = 0L
$checked = 0
$batch = if ($files.Count -le 128) { 1 } else { 128 }
$lastDir = $null
foreach ($file in $files) {
    if ($appCache -and ($checked % $batch -eq 0 -or $lastDir -ne $file.DirectoryName) -and (Test-CacheAppRunning $Target)) {
        Write-Warning "$Target 已重新启动，停止处理剩余文件。"
        break
    }
    $lastDir = $file.DirectoryName
    $checked++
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
        $bytes += $file.Length
        $removed++
    } catch { Write-Warning "跳过 $path，$_" }
}
$after = Get-FreeSpaceGB
Write-Host "删除 $removed 个文件（$bytes 字节），跳过 $($files.Count - $removed) 个。"
Write-Host ("Before {0} GB → After {1} GB（净变化 {2:N2} GB）" -f $before, $after, ($after - $before))
