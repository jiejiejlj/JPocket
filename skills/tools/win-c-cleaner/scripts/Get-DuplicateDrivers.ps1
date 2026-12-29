# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
<#
.SYNOPSIS
  Read structured driver metadata and return older, inactive OEM driver candidates.
  Do not generate scripts or modify the driver store.
#>
[CmdletBinding()]
param()

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
Assert-Admin

try {
    $dism = Get-NativeCommands -Module Dism -Names Get-WindowsDriver
    $inventory = & $dism['Get-WindowsDriver'] -Online -ErrorAction Stop
} catch {
    Write-Warning "已跳过旧驱动检查，Dism 驱动清单不可用。$_"
    return
}
$active = @(Get-CimInstance Win32_PnPSignedDriver -ErrorAction Stop |
    Where-Object { $_.InfName } | Select-Object -ExpandProperty InfName)
if (-not $active.Count) { throw '未取得在用驱动列表，已停止。' }

# DISM fields avoid guessing localized pnputil headings, dates and versions.
$entries = foreach ($item in $inventory) {
    if ($item.Driver -notmatch '^oem[0-9]+\.inf$' -or -not $item.OriginalFileName -or
        -not $item.ProviderName -or -not $item.ClassName -or
        $item.BootCritical -ne $false -or $item.Inbox -ne $false) { continue }
    $inf = [IO.Path]::GetFileName($item.OriginalFileName)
    if ($inf -notlike '*.inf' -or $inf -eq 'ntprint.inf' -or $inf -like 'prnms*.inf') { continue }
    $version = $null
    if (-not [version]::TryParse([string]$item.Version, [ref]$version)) { continue }
    [PSCustomObject]@{
        INF = $inf
        PublishedName = $item.Driver
        Class = $item.ClassName
        Provider = $item.ProviderName
        Version = $version
    }
}

foreach ($g in ($entries | Group-Object INF,Provider,Class)) {
    if ($g.Count -lt 2) { continue }
    $sorted = @($g.Group | Sort-Object Version -Descending)
    $keep = $sorted[0]
    foreach ($old in $sorted) {
        if ($old.Version -ge $keep.Version -or $active -contains $old.PublishedName) { continue }
        [PSCustomObject]@{
            INF           = $old.INF
            DeleteOEM     = $old.PublishedName
            DeleteVersion = $old.Version
            KeepOEM       = $keep.PublishedName
            KeepVersion   = $keep.Version
            Provider      = $old.Provider
            Class         = $old.Class
        }
    }
}
