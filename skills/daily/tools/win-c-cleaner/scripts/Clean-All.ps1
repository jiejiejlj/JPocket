# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 5.1
<#
.SYNOPSIS
  Interactive review of stages 1-5. By default show only the baseline.
  Run individual stage scripts separately to apply a reviewed change.
#>
[CmdletBinding()]
param([switch]$Interactive)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
Write-Section 'win-c-cleaner：只读检查'
& (Join-Path $PSScriptRoot 'Get-DiskReport.ps1')
if ($Interactive) {
    if (Confirm-Step '预览用户临时文件？') { & (Join-Path $PSScriptRoot 'Invoke-Stage1-TempClean.ps1') }
    if (Confirm-Step '预览 Chrome 的普通、代码和 GPU 缓存？') { & (Join-Path $PSScriptRoot 'Invoke-Stage1-TempClean.ps1') -Target ChromeCache }
    if (Confirm-Step '预览飞书的普通、代码和 GPU 缓存？') { & (Join-Path $PSScriptRoot 'Invoke-Stage1-TempClean.ps1') -Target FeishuCache }
    if (Confirm-Step '检查休眠和分页文件？') { & (Join-Path $PSScriptRoot 'Invoke-Stage2-HiberPagefile.ps1') }
    if (Confirm-Step '分析 WinSxS（需要管理员）？') { & (Join-Path $PSScriptRoot 'Invoke-Stage3-DismCleanup.ps1') }
    if (Confirm-Step '查看 UWP 应用候选？') { & (Join-Path $PSScriptRoot 'Invoke-Stage4-UwpBloat.ps1') }
    if (Confirm-Step '查看大型 UWP 应用？') { & (Join-Path $PSScriptRoot 'Invoke-Stage5-MoveApps.ps1') }
}
Write-Host '检查完成。按需单独运行各阶段脚本。阶段 6–8 涉及驱动、OEM 软件和系统恢复包。'
