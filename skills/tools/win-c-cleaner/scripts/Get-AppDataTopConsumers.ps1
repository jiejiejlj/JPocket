# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
<#
.SYNOPSIS
  Audit AppData\Local and AppData\Roaming top consumers.
.PARAMETER TopN
  Number of folders to display per location (default 15).
.PARAMETER MinGB
  Minimum size in GB to include (default 0.1).
#>
[CmdletBinding()]
param(
    [ValidateRange(1,100)][int]$TopN = 15,
    [double]$MinGB = 0.1
)

. "$PSScriptRoot\_Common.ps1"

Assert-Windows10Plus

function Get-TopFolders([string]$Root, [int]$N, [double]$Min) {
    $scan = @{Skipped = 0}
    Get-LocalDirectories $Root -Scan $scan | ForEach-Object {
        $skippedBefore = $scan.Skipped
        $bytes = Get-FolderSize -Path $_.FullName -Scan $scan
        $sizeGB = if ($bytes -or $scan.Skipped -eq $skippedBefore) { [math]::Round($bytes / 1GB, 2) }
        [PSCustomObject]@{
            Name   = $_.Name
            SizeGB = $sizeGB
            Skipped = $scan.Skipped - $skippedBefore
        }
    } | Where-Object { $_.SizeGB -ge $Min } |
        Sort-Object SizeGB -Descending |
        Select-Object -First $N
    Write-ScanSummary $scan
}

Write-Section "AppData\Local Top $TopN ($env:LOCALAPPDATA)"
Get-TopFolders $env:LOCALAPPDATA $TopN $MinGB | Format-Table -AutoSize

Write-Section "AppData\Roaming Top $TopN ($env:APPDATA)"
Get-TopFolders $env:APPDATA $TopN $MinGB | Format-Table -AutoSize
