# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 5.1
# Analyze first. /ResetBase is a separate, irreversible opt-in.
[CmdletBinding(SupportsShouldProcess)]
param([switch]$Execute, [switch]$ResetBase)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
Assert-Admin
if ($ResetBase -and -not $Execute) { throw '仅在明确执行清理时才可选用 -ResetBase。' }
Write-Section '阶段 3：分析 WinSxS'
$common = @('/Online','/English','/Cleanup-Image')
Invoke-SystemTool 'dism.exe' ($common + '/AnalyzeComponentStore')
if (-not $Execute) { return }
$options = $common + '/StartComponentCleanup'
if ($ResetBase) {
    $options += '/ResetBase'
    Write-Warning '/ResetBase 不可逆，之后不能卸载当前已安装的更新。'
}
if (-not $PSCmdlet.ShouldProcess('WinSxS', ($options -join ' '))) { return }
if (-not (Confirm-Step "确认执行 DISM $($options -join ' ')？")) { return }
$before = Get-FreeSpaceGB
Invoke-SystemTool 'dism.exe' $options
$after = Get-FreeSpaceGB
Write-Host ("Before {0} GB → After {1} GB（净变化 {2:N2} GB）" -f $before, $after, ($after - $before))
