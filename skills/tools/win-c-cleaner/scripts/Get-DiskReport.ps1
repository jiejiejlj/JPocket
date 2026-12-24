# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
<#
.SYNOPSIS
  System drive baseline report: total / used / free, top folders, key bloat files.
.EXAMPLE
  .\Get-DiskReport.ps1
#>
[CmdletBinding()]
param(
    [ValidateRange(1, 100)][int]$TopN = 15,
    [switch]$ScanFolders
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
$Drive = 'C:'

Write-Section "磁盘报告 - $Drive"

$d = Get-SystemDisk
if (-not $d.IsReady -or -not $d.TotalSize) { throw '无法读取 C 盘容量。' }
$usedBytes = $d.TotalSize - $d.TotalFreeSpace
$total = [math]::Round($d.TotalSize / 1GB, 2)
$free  = [math]::Round($d.AvailableFreeSpace / 1GB, 2)
$used  = [math]::Round($usedBytes / 1GB, 2)
$pct   = [math]::Round($usedBytes / $d.TotalSize * 100, 1)

[PSCustomObject]@{
    Drive     = $Drive
    TotalGB   = $total
    UsedGB    = $used
    FreeGB    = $free
    UsedPct   = "$pct%"
} | Format-Table -AutoSize

Write-Host "已知大户文件:" -ForegroundColor Yellow
$candidates = @(
    "$Drive\hiberfil.sys",
    "$Drive\pagefile.sys",
    "$Drive\swapfile.sys",
    "$Drive\Windows\MEMORY.DMP"
)
$scan = @{Skipped = 0}
foreach ($p in $candidates) {
    # Test-Path/Get-Item report kernel-locked files (hiberfil, pagefile,
    # swapfile) as missing; Get-SystemFileInfo enumerates the parent instead.
    $item = Get-SystemFileInfo -Path $p -Scan $scan
    if ($item) {
        "  {0,-35} {1}" -f $p, (Format-GB $item.Length) | Write-Host
    }
}

if (-not $ScanFolders) { Write-ScanSummary $scan; return }
Write-Host "仅估算可读取的文件，跳过重解析点。硬链接可能重复计数。"
$rootItems = try {
    foreach ($entry in [IO.DirectoryInfo]::new("$Drive\").GetFileSystemInfos()) {
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { Add-ScanSkip $scan $entry.FullName }
        else { $entry }
    }
} catch { Add-ScanSkip $scan "$Drive\" }
Write-Host "C 盘根目录 Top $TopN 其他文件:" -ForegroundColor Yellow
$rootItems | Where-Object { $_ -is [IO.FileInfo] -and $_.FullName -notin $candidates } |
    Sort-Object Length -Descending | Select-Object -First $TopN FullName,
        @{Name='SizeGB';Expression={[math]::Round($_.Length / 1GB, 2)}} | Format-Table -AutoSize
Write-Host "C 盘根目录 Top $TopN 大文件夹:" -ForegroundColor Yellow
$rootItems | Where-Object { $_ -is [IO.DirectoryInfo] } | ForEach-Object {
    $skippedBefore = $scan.Skipped
    $bytes = Get-FolderSize -Path $_.FullName -Scan $scan
    $sizeGB = if ($bytes -or $scan.Skipped -eq $skippedBefore) { [math]::Round($bytes / 1GB, 2) }
    [PSCustomObject]@{
        Folder  = $_.FullName
        SizeGB  = $sizeGB
        Skipped = $scan.Skipped - $skippedBefore
    }
} | Sort-Object SizeGB -Descending | Select-Object -First $TopN | Format-Table -AutoSize
Write-ScanSummary $scan

Write-Host ""
Write-Host "可用空间: $free GB / $total GB" -ForegroundColor Green
