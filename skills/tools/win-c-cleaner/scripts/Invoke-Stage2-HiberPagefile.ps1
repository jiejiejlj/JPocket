# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
# Review memory settings. Leave pagefile sizing to the Windows control panel.
[CmdletBinding(SupportsShouldProcess)]
param(
    [switch]$DisableHibernation,
    [switch]$OpenPagefileSettings,
    [switch]$Execute
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
if ($DisableHibernation -and $OpenPagefileSettings) { throw '请分别处理休眠和虚拟内存。' }
if ($Execute -and -not $DisableHibernation) { throw '只有关闭休眠操作可指定 -Execute。' }

Write-Section '阶段 2：休眠和虚拟内存'
$cs = Get-CimInstance Win32_ComputerSystem
Write-Host ("系统内存 {0}，分页文件自动管理 {1}" -f (Format-GB $cs.TotalPhysicalMemory), $cs.AutomaticManagedPagefile)
Get-CimInstance Win32_PageFileUsage | Select-Object Name,AllocatedBaseSize,CurrentUsage,PeakUsage | Format-Table
$hiberInfo = Get-SystemFileInfo 'C:\hiberfil.sys'
if ($hiberInfo) { Write-Host ("当前 hiberfil.sys: {0}" -f (Format-GB $hiberInfo.Length)) }

if ($OpenPagefileSettings) {
    Write-Host '高级 → 性能设置 → 高级 → 虚拟内存。请先记录原设置。缩小分页文件可能影响内存提交上限和崩溃转储。'
    if ($PSCmdlet.ShouldProcess('虚拟内存', '打开系统属性')) {
        Start-Process -FilePath (Join-Path ([Environment]::SystemDirectory) 'SystemPropertiesAdvanced.exe')
    }
}
if ($DisableHibernation) {
    Write-Warning '关闭休眠也会影响快速启动和混合睡眠。'
    if (-not $Execute -or -not $PSCmdlet.ShouldProcess('休眠', '关闭')) { return }
    Assert-Admin
    if (Confirm-Step '确认关闭休眠？') {
        Invoke-SystemTool 'powercfg.exe' @('/h','off')
        Write-Host '已关闭休眠。需要恢复时由管理员执行 powercfg /h on。'
    }
}
