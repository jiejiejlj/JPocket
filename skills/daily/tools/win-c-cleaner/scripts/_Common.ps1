# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 5.1
# Dot-source from the script directory, never from the current working directory.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Assert-Admin {
    $principal = [Security.Principal.WindowsPrincipal]::new(
        [Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw '此操作需要管理员 PowerShell。未执行。'
    }
}

function Assert-Windows10Plus {
    if ([Environment]::OSVersion.Platform -ne 'Win32NT' -or
        ([Environment]::Is64BitOperatingSystem -and -not [Environment]::Is64BitProcess)) {
        throw '请使用与 Windows 系统一致的 PowerShell 位数。'
    }
    # Basic reports must work in ordinary shells without access to WMI.
    $os = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
    if ($os.InstallationType -ne 'Client' -or [int]$os.CurrentBuildNumber -lt 19041 -or
        [Environment]::SystemDirectory -ne 'C:\Windows\System32') {
        throw '仅支持 Windows 10 (19041+) / 11，系统目录须为 C:\Windows。'
    }
}

function Assert-AppxAvailable {
    if (-not (Get-Command Get-AppxPackage -ErrorAction SilentlyContinue)) {
        throw 'Appx 模块不可用。请改用 Windows PowerShell 5.1 (powershell.exe) 或在设置中查看应用。'
    }
}

function Format-GB([long]$bytes) { '{0:N2} GB' -f ($bytes / 1GB) }

function Get-SystemFileInfo {
    # Enumerate the parent because the provider cannot open locked system files.
    param([Parameter(Mandatory)][string]$Path)
    Get-ChildItem -LiteralPath (Split-Path -Parent $Path) -Force -File -Filter (Split-Path -Leaf $Path) -ErrorAction SilentlyContinue |
        Select-Object -First 1
}

function Test-LocalPath {
    # Reject provider paths, traversal, alternate streams and junctions/symlinks
    # anywhere in an existing path. Fail closed on missing/inaccessible parents.
    param([Parameter(Mandatory)][string]$Path)
    if ($Path -notmatch '^[a-z]:\\[^\\:]' -or $Path.Substring(2).Contains(':') -or
        $Path -match '[. ](\\|$)|[/*?]' -or $Path -match '[\x00-\x1f]') { return $false }
    try {
        if ([IO.Path]::GetFullPath($Path) -cne $Path) { return $false }
        $current = $Path.Substring(0, 3)
        foreach ($part in $Path.Substring(3).Split('\')) {
            $current = [IO.Path]::Combine($current, $part)
            if ([IO.File]::GetAttributes($current) -band [IO.FileAttributes]::ReparsePoint) { return $false }
        }
        return $true
    } catch { return $false }
}

function Get-LocalFiles {
    # Walk without -Recurse: Windows PowerShell 5.1 can follow reparse points.
    param([Parameter(Mandatory)][string]$Path, [switch]$ReportSkipped)
    if (-not (Test-LocalPath $Path)) {
        if ($ReportSkipped) { Write-Warning "目录不存在、不可读或包含链接，已跳过 $Path" }
        return
    }
    $pending = [Collections.Generic.Stack[IO.DirectoryInfo]]::new()
    $pending.Push([IO.DirectoryInfo]::new($Path))
    while ($pending.Count) {
        $dir = $pending.Pop()
        try {
            if ([IO.File]::GetAttributes($dir.FullName) -band [IO.FileAttributes]::ReparsePoint) { continue }
            $children = $dir.GetFileSystemInfos()
        } catch {
            if ($ReportSkipped) { Write-Warning "无法读取 $($dir.FullName)，已跳过。" }
            continue
        }
        foreach ($item in $children) {
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
            if ($item -is [IO.DirectoryInfo]) { $pending.Push($item) }
            else { $item }
        }
    }
}

function Get-FolderSize {
    param([Parameter(Mandatory)][string]$Path)
    $measured = Get-LocalFiles $Path | Measure-Object Length -Sum
    if ($null -ne $measured) { [long]$measured.Sum } else { [long]0 }
}

function Get-SystemDisk {
    [IO.DriveInfo]::new('C:\')
}

function Get-FreeSpaceGB {
    [math]::Round((Get-SystemDisk).AvailableFreeSpace / 1GB, 2)
}

function Get-PropertyOrNull {
    param($InputObject, [Parameter(Mandatory)][string]$Name)
    if ($null -eq $InputObject) { return $null }
    $prop = $InputObject.PSObject.Properties[$Name]
    if ($prop) { $prop.Value } else { $null }
}

function Invoke-SystemTool {
    param(
        [ValidateSet('dism.exe','powercfg.exe','pnputil.exe')][string]$Name,
        [string[]]$Arguments
    )
    $exe = Join-Path ([Environment]::SystemDirectory) $Name
    & $exe @Arguments
    if ($LASTEXITCODE -eq 3010) {
        Write-Warning "$Name 需要重启才能完成，请先保存工作。"
    } elseif ($LASTEXITCODE -ne 0) {
        throw "$Name 执行失败，退出码 $LASTEXITCODE。"
    }
}

function Confirm-Step {
    param([Parameter(Mandatory)][string]$Message)
    $ans = Read-Host "$Message  [y/N]"
    return ($ans -match '^(y|yes)$')
}

function Write-Section($title) {
    Write-Host ''
    Write-Host ('=' * 70) -ForegroundColor Cyan
    Write-Host " $title " -ForegroundColor Cyan
    Write-Host ('=' * 70) -ForegroundColor Cyan
}
