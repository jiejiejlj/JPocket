# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
# Review by batch, then recheck the selected driver against the live inventory.
[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('Display','Bluetooth','Rest','All')][string]$Batch = 'All',
    [ValidatePattern('\Aoem[0-9]+\.inf\z')][string]$PublishedName,
    [switch]$Execute
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
Assert-Admin
if ($Execute -and -not $PublishedName) { throw '请指定单个 -PublishedName。' }
$scan = Join-Path $PSScriptRoot 'Get-DuplicateDrivers.ps1'
$rows = @(& $scan | Where-Object {
    ($Batch -eq 'All' -or $Batch -eq $_.Class -or
        ($Batch -eq 'Rest' -and $_.Class -notin 'Display','Bluetooth')) -and
    (-not $PublishedName -or $_.DeleteOEM -eq $PublishedName)
})
$rows | Format-List
if (-not $Execute) { return }
if ($rows.Count -ne 1) { throw "$PublishedName 不在可清理列表或结果不唯一。" }
if (-not $PSCmdlet.ShouldProcess($PublishedName, '删除旧驱动包')) { return }
if (-not (Confirm-Step "确认已备份并删除 $PublishedName？此操作可能影响设备回滚。")) { return }

$selected = $rows[0]
$current = @(& $scan | Where-Object {
    $_.DeleteOEM -eq $PublishedName -and $_.INF -eq $selected.INF -and
    $_.DeleteVersion -eq $selected.DeleteVersion -and $_.Provider -eq $selected.Provider -and
    $_.Class -eq $selected.Class -and $_.KeepOEM -eq $selected.KeepOEM -and
    $_.KeepVersion -eq $selected.KeepVersion
})
if ($current.Count -ne 1) { throw "$PublishedName 状态已变化，请重新审查。" }
# Let Windows refuse a package in use. Never force removal or uninstall devices.
Invoke-SystemTool 'pnputil.exe' @('/delete-driver', $PublishedName)
Write-Host '请先重启并验证设备，再考虑下一项。'
