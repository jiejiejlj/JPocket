# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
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
    if (-not $IsWindows -or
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

function Get-NativeCommands {
    param(
        [Parameter(Mandatory)][ValidateSet('Appx','Dism','Storage')][string]$Module,
        [Parameter(Mandatory)][string[]]$Names
    )
    # These Windows inbox modules share a system directory. Check the manifest
    # before importing so discovery never falls back to a desktop session.
    $manifest = Join-Path ([Environment]::SystemDirectory) "WindowsPowerShell\v1.0\Modules\$Module\$Module.psd1"
    $info = Get-Module -ListAvailable -Name $manifest -PSEdition Core -ErrorAction Stop
    if (-not $info -or 'Core' -notin $info.CompatiblePSEditions) {
        throw "当前系统没有可供 PowerShell 7 原生加载的 $Module 模块。"
    }
    try {
        $loaded = Import-Module -Name $manifest -Scope Local -PassThru -ErrorAction Stop
    } catch { throw "PowerShell 7 无法加载 $Module 模块。$($_.Exception.Message)" }
    # Invoke the exports directly. A bare command name could auto-load a different module.
    $commands = $loaded.ExportedCommands
    foreach ($name in $Names) {
        if (-not $commands[$name]) { throw "$Module 模块缺少 $name 命令。" }
    }
    $commands
}

function Format-GB([long]$bytes) { '{0:N2} GB' -f ($bytes / 1GB) }

function Get-UserAppData {
    param([ValidateSet('Local','Roaming')][string]$Kind)
    $folder = $Kind -eq 'Local' ? 'LocalApplicationData' : 'ApplicationData'
    $path = [Environment]::GetFolderPath($folder)
    $profileRoot = [Environment]::GetFolderPath('UserProfile')
    if ($profileRoot -notmatch '^C:\\Users\\[^\\]+$' -or $path -ne "$profileRoot\AppData\$Kind" -or
        -not (Test-LocalPath $path)) {
        throw '用户目录已重定向、含链接或不可访问，请检查当前用户及存储设置。'
    }
    $path
}

# A partial scan must not look like an empty directory. Keep warnings bounded.
function Add-ScanSkip([hashtable]$Scan, [string]$Path) {
    if ($null -eq $Scan) { return }
    if (-not $Scan['Skipped']) { $Scan.FirstSkipped = $Path }
    $Scan['Skipped'] += 1
}

function Write-ScanSummary([hashtable]$Scan) {
    if ($Scan['Skipped']) {
        Write-Warning "扫描不完整。已跳过 $($Scan.Skipped) 个不可访问、失效或含链接的路径，结果仅覆盖可读范围。首个跳过的路径为 $($Scan.FirstSkipped)"
    }
}

function Get-SystemFileInfo {
    # Enumerate the parent because the provider cannot open locked system files.
    param([Parameter(Mandatory)][string]$Path, [hashtable]$Scan)
    try {
        Get-ChildItem -LiteralPath (Split-Path -Parent $Path) -Force -File -Filter (Split-Path -Leaf $Path) -ErrorAction Stop |
            Select-Object -First 1
    } catch { Add-ScanSkip $Scan $Path }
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

function Get-LocalDirectories {
    param([Parameter(Mandatory)][string]$Path, [hashtable]$Scan, [string]$NamePattern = '.*')
    if (-not (Test-LocalPath $Path)) { Add-ScanSkip $Scan $Path; return }
    try {
        $dirs = [IO.DirectoryInfo]::new($Path).GetDirectories()
    } catch { Add-ScanSkip $Scan $Path; return }
    foreach ($dir in $dirs) {
        if ($dir.Name -cnotmatch "\A(?:$NamePattern)\z") { continue }
        if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            Add-ScanSkip $Scan $dir.FullName
            continue
        }
        $dir
    }
}

function Get-LocalFiles {
    # Inspect each directory before descending and count unreadable paths and links.
    param([Parameter(Mandatory)][string]$Path, [switch]$ReportSkipped, [switch]$TopOnly, [hashtable]$Scan)
    if (-not (Test-LocalPath $Path)) {
        Add-ScanSkip $Scan $Path
        if ($ReportSkipped) { Write-Warning "目录不存在、不可读或包含链接，已跳过 $Path" }
        return
    }
    $pending = [Collections.Generic.Stack[IO.DirectoryInfo]]::new()
    $pending.Push([IO.DirectoryInfo]::new($Path))
    while ($pending.Count) {
        $dir = $pending.Pop()
        try {
            if ([IO.File]::GetAttributes($dir.FullName) -band [IO.FileAttributes]::ReparsePoint) {
                Add-ScanSkip $Scan $dir.FullName
                continue
            }
            $children = $dir.GetFileSystemInfos()
        } catch {
            Add-ScanSkip $Scan $dir.FullName
            if ($ReportSkipped) { Write-Warning "无法读取 $($dir.FullName)，已跳过。" }
            continue
        }
        foreach ($item in $children) {
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                Add-ScanSkip $Scan $item.FullName
                continue
            }
            if ($item -is [IO.DirectoryInfo]) {
                if (-not $TopOnly) { $pending.Push($item) }
            }
            else { $item }
        }
    }
}

function Get-FolderSize {
    param([Parameter(Mandatory)][string]$Path, [hashtable]$Scan)
    $measured = Get-LocalFiles $Path -Scan $Scan | Measure-Object Length -Sum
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
