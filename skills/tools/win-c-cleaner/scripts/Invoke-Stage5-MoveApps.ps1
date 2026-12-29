# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
<#
.SYNOPSIS
  Stage 5: list large apps. Open Settings only on request.
.PARAMETER MinMB
  Minimum install size to list (default 200 MB).
.PARAMETER TargetDrive
  Optional informational drive label to suggest (e.g. 'D:').
#>
[CmdletBinding()]
param(
    [ValidateRange(1, 2147483647)][int]$MinMB = 200,
    [ValidatePattern('^[A-BD-Z]:$')][string]$TargetDrive,
    [switch]$OpenSettings
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus

Write-Section "阶段 5：移动大型 UWP 应用"

Write-Host "扫描 C 盘上 >= ${MinMB} MB 的 UWP 应用..."

$sysDrive = 'C:\'
try {
    $appx = Get-NativeCommands -Module Appx -Names Get-AppxPackage
    $packages = @(& $appx['Get-AppxPackage'] -ErrorAction Stop)
} catch {
    Write-Warning "已跳过大型应用检查，Appx 查询不可用。请在 Windows 设置中查看应用。$_"
    return
}
$rows = $packages | ForEach-Object {
    $loc = $_.InstallLocation
    if (-not $loc) { return }
    if (-not $loc.StartsWith($sysDrive, [StringComparison]::OrdinalIgnoreCase)) { return }
    $size = Get-FolderSize -Path $loc
    if (-not $size) { return }
    if (($size / 1MB) -lt $MinMB) { return }
    [PSCustomObject]@{
        Name    = $_.Name
        SizeMB  = [math]::Round($size / 1MB, 1)
        InstallLocation = $loc
    }
}
$rows = $rows | Sort-Object SizeMB -Descending

if (-not $rows) {
    Write-Host "没有匹配的应用。" -ForegroundColor Green
    return
}

$rows | Format-Table -AutoSize

Write-Host ""
Write-Host "操作方法：" -ForegroundColor Yellow
Write-Host "  1. 打开「已安装的应用」设置页"
Write-Host "  2. 找到上面列出的应用 → 右侧 ⋯ → 移动 → 选目标盘$(if ($TargetDrive) { " (建议 $TargetDrive)" })"
Write-Host "  3. 若没有「移动」按钮，说明该应用是预装或不支持迁移"
Write-Host ""
Write-Host "可选：把以后新装的应用默认装到其他盘："
Write-Host "  设置 → 系统 → 存储 → 高级存储设置 → 保存新内容的位置"
Write-Host ""

if ($OpenSettings) {
    Start-Process 'ms-settings:appsfeatures'
}
