# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
# Only the current user's exact, reviewed package can be uninstalled.
[CmdletBinding(SupportsShouldProcess)]
param(
    [switch]$AggressiveList,
    [switch]$DryRun,
    [string]$PackageFullName,
    [switch]$Execute
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
if ($Execute -and ($DryRun -or -not $PackageFullName)) { throw '必须指定一个完整包名，预览与执行不能同时使用。' }
Write-Section '阶段 4：核对当前用户的 UWP 应用'

$standard = @(
    '*PCManager*',          # 微软电脑管家
    '*MSPCManager*',
    '*Timeline*',           # 时间线（已弃用）
    '*WebExperience*',      # Win11 小组件
    '*GetHelp*',
    '*DevHome*',
    '*IntelArcSoftware*',   # 可能包含显卡控制功能
    '*ZuneVideo*'           # 电影和电视
)

$aggressive = @(
    '*YourPhone*', '*CrossDevice*',
    '*communicationsapps*',
    '*BingNews*', '*BingWeather*',
    '*MicrosoftSolitaireCollection*',
    '*Xbox*',
    '*OfficeHub*',
    '*Microsoft3DViewer*',
    '*MixedReality.Portal*',
    '*MicrosoftStickyNotes*',
    '*Microsoft.Wallet*',
    '*Print3D*'
)

$patterns = if ($AggressiveList) { $standard + $aggressive } else { $standard }

$preview = -not $Execute -or $WhatIfPreference
try {
    $required = @('Get-AppxPackage')
    if (-not $preview) { $required += 'Remove-AppxPackage' }
    $appx = Get-NativeCommands -Module Appx -Names $required
    $matched = @(
        foreach ($pattern in $patterns) {
            & $appx['Get-AppxPackage'] -Name $pattern -ErrorAction Stop |
                Where-Object { -not $_.NonRemovable -and -not $_.IsFramework }
        }
    )
} catch {
    if (-not $preview) { throw }
    Write-Warning "已跳过 UWP 候选检查，Appx 查询不可用。请在 Windows 设置中查看应用。$_"
    return
}
$matched = @($matched | Sort-Object PackageFullName -Unique)
if ($PackageFullName) {
    $matched = @($matched | Where-Object { $_.PackageFullName -eq $PackageFullName })
    if ($matched.Count -ne 1) { throw '完整包名未唯一匹配可移除的候选项。' }
}
if (-not $matched.Count) { Write-Host '未找到匹配的包。'; return }
$matched | Select-Object Name, PackageFullName | Format-List
if (-not $Execute) { return }
$package = $matched[0].PackageFullName
if ($PSCmdlet.ShouldProcess($package, '卸载') -and (Confirm-Step "仅为当前用户卸载 $package？应用数据可能丢失。")) {
    & $appx['Remove-AppxPackage'] -Package $package -ErrorAction Stop
}
