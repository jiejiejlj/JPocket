#Requires -Version 5.1
# Offline. Only temporary fixtures contain writable targets.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$sourceDir = Join-Path $PSScriptRoot '..\skills\daily\tools\win-c-cleaner\scripts'
function Assert-True($Condition, $Message) { if (-not $Condition) { throw $Message } }
function Assert-Rejected([scriptblock]$Run, [string]$Pattern) {
    try { & $Run | Out-Null } catch {
        if ($_.Exception.Message -notmatch $Pattern) { throw }
        return
    }
    throw "Expected rejection: $Pattern"
}
$files = @(Get-ChildItem -LiteralPath $sourceDir -Filter '*.ps1')
Assert-True ($files.Count -eq 13) 'Missing scripts'
foreach ($file in $files) {
    $errors = $null
    [void][Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$null, [ref]$errors)
    Assert-True ($errors.Count -eq 0) "$($file.Name): $errors"
    $bytes = [IO.File]::ReadAllBytes($file.FullName)
    Assert-True (($bytes[0..2] -join ',') -eq '239,187,191') "Missing BOM: $file"
}
. (Join-Path $sourceDir '_Common.ps1')
$base = [IO.Path]::GetTempPath()
$fixture = Join-Path $base ('jpocket-cleaner-' + [Guid]::NewGuid().ToString('N'))
$cache = Join-Path $fixture 'cache'
$recoveryRoot = Join-Path $fixture 'Recovery'
$backup = Join-Path $fixture 'backup'
$outside = Join-Path $fixture 'outside'
$link = Join-Path $cache 'junction'
$scripts = Join-Path $fixture 'scripts'
$state = @{
    Allow = $false; SameVolume = $false; BadHash = $false; ChangeDriver = $false
    ChangeFile = $false; VolumeQuery = 0
    Active = 'oem2.inf'; Calls = [Collections.Generic.List[string]]::new()
}
try {
    foreach ($dir in $cache,$backup,$outside,$scripts,"$recoveryRoot\OEM","$recoveryRoot\Customizations") {
        [void][IO.Directory]::CreateDirectory($dir)
    }
    Assert-True (Test-LocalPath $fixture) 'Fixture must be local and link-free'
    Assert-True ((Get-FolderSize $cache) -eq 0) 'Empty folder'
    Assert-True ((Get-FolderSize "$cache\missing") -eq 0) 'Missing folder'
    Assert-True (-not (Test-LocalPath "$cache\..\outside")) 'Traversal'
    Assert-True (-not (Test-LocalPath "$cache`:stream")) 'Alternate stream'
    Assert-True (-not (Test-LocalPath '\\server\share')) 'Network path'
    $keep = Join-Path $outside 'keep.bin'
    $old = Join-Path $cache 'old[1].tmp'
    $recent = Join-Path $cache 'recent.tmp'
    foreach ($path in $keep,$old,$recent) { [IO.File]::WriteAllText($path, 'abc') }
    foreach ($path in $keep,$old) {
        [IO.File]::SetCreationTimeUtc($path, [datetime]::UtcNow.AddDays(-10))
        [IO.File]::SetLastWriteTimeUtc($path, [datetime]::UtcNow.AddDays(-10))
    }
    New-Item -ItemType Junction -Path $link -Target $outside | Out-Null
    Assert-True (-not (Test-LocalPath "$link\keep.bin")) 'Junction ancestor'
    Assert-True ((Get-FolderSize $cache) -eq 6) 'Followed junction or wrong size'

    # Use private copies. Substitute fixed roots and OS boundaries only.
    foreach ($file in $files) {
        $body = [IO.File]::ReadAllText($file.FullName)
        if ($file.Name -like 'Invoke-Stage1-*') {
            Assert-True ($body.Contains("'C:\Windows\Temp'")) 'Cannot isolate WindowsTemp'
        }
        if ($file.Name -like 'Invoke-Stage8-*') {
            Assert-True ($body.Contains("'C:\Recovery'")) 'Cannot isolate recovery'
        }
        $body = $body.Replace("'C:\Windows\Temp'", '$cache').Replace("'C:\Recovery'", '$recoveryRoot')
        $body = $body.Replace('$env:LOCALAPPDATA', '$outside').Replace('$env:APPDATA', '$outside')
        [IO.File]::WriteAllText((Join-Path $scripts $file.Name), $body, [Text.Encoding]::UTF8)
    }
    $mock = @'
function Assert-Admin {}
function Assert-Windows10Plus {}
function Get-SystemFileInfo {}
function Get-SystemDisk { [pscustomobject]@{IsReady=$true; TotalSize=100GB; TotalFreeSpace=2GB; AvailableFreeSpace=2GB} }
function Get-CimInstance($ClassName) {
    switch ($ClassName) {
        'Win32_ComputerSystem' { [pscustomobject]@{TotalPhysicalMemory=8GB; AutomaticManagedPagefile=$true} }
        'Win32_PageFileUsage' {}
        'Win32_PnPSignedDriver' { [pscustomobject]@{InfName=$state.Active} }
        default { throw "Unexpected query: $ClassName" }
    }
}
function Get-ItemProperty {
    [pscustomobject]@{}
    foreach ($pub in 'VendorA','VendorB') { [pscustomobject]@{DisplayName='Dell SupportAssist OS Recovery'; Publisher=$pub} }
}
function Get-AppxPackage($Name) {
    if (-not $Name -or $Name -eq '*PCManager*') {
        [pscustomobject]@{Name='PCManager'; PackageFullName='PCManager_1'; InstallLocation=$null; NonRemovable=$false; IsFramework=$false}
    }
}
function Remove-AppxPackage($Package) { $state.Calls.Add("app $Package") }
function Clear-RecycleBin($DriveLetter) { $state.Calls.Add("bin $DriveLetter") }
function Start-Process { throw 'Unexpected process' }
function Invoke-SystemTool($Name, $Arguments) { $state.Calls.Add("$Name $($Arguments -join ' ')") }
function Confirm-Step {
    if ($state.ChangeDriver) { $state.Active = 'oem1.inf' }
    if ($state.ChangeFile) { [IO.File]::WriteAllText($pkg, 'NEW') }
    $state.Allow
}
function Get-WindowsDriver {
    foreach ($id in 1..7) {
        [pscustomobject]@{
            Driver="oem$id.inf"; OriginalFileName=if ($id -gt 5) {'prnms555.inf'} else {'example.inf'}
            ClassName='Display'; ProviderName='Example'; Version="1.$id"; BootCritical=($id -eq 4); Inbox=($id -eq 5)
        }
    }
}
function Get-Volume {
    $state.VolumeQuery++
    $id = if ($state.SameVolume -or $state.VolumeQuery % 2) { 'system' } else { 'backup' }
    [pscustomobject]@{UniqueId=$id; DriveType='Fixed'}
}
function Get-FileHash($LiteralPath,$Algorithm) {
    if ($state.BadHash -and $LiteralPath.StartsWith($backup)) { return [pscustomobject]@{Hash='invalid'} }
    Microsoft.PowerShell.Utility\Get-FileHash -LiteralPath $LiteralPath -Algorithm $Algorithm
}
'@
    Add-Content -LiteralPath (Join-Path $scripts '_Common.ps1') -Value ("`n" + $mock) -Encoding UTF8

    $tempStage = Join-Path $scripts 'Invoke-Stage1-TempClean.ps1'
    $stage2 = Join-Path $scripts 'Invoke-Stage2-HiberPagefile.ps1'
    $stage3 = Join-Path $scripts 'Invoke-Stage3-DismCleanup.ps1'
    $stage4 = Join-Path $scripts 'Invoke-Stage4-UwpBloat.ps1'
    $stage6 = Join-Path $scripts 'Invoke-Stage6-DriverCleanup.ps1'
    $stage8 = Join-Path $scripts 'Invoke-Stage8-RemovePpkg.ps1'
    & "$scripts\Clean-All.ps1" | Out-Null
    & "$scripts\Get-AppDataTopConsumers.ps1" | Out-Null
    & $tempStage -Target WindowsTemp | Out-Null
    & $tempStage -Target WindowsTemp -Execute | Out-Null
    & $stage2 -DisableHibernation | Out-Null
    & $stage4 | Out-Null
    & "$scripts\Invoke-Stage5-MoveApps.ps1" | Out-Null
    $oem = & "$scripts\Invoke-Stage7-OemBloat.ps1" | Out-String -Width 200
    Assert-True ($oem.Contains('VendorA') -and $oem.Contains('VendorB')) 'Lost distinct publishers'
    Assert-True ($state.Calls.Count -eq 0 -and [IO.File]::Exists($old)) 'Preview or cancellation caused changes'
    & $stage3 | Out-Null
    Assert-True (($state.Calls -join ',') -eq 'dism.exe /Online /English /Cleanup-Image /AnalyzeComponentStore') 'DISM should analyze only'
    $state.Calls.Clear()
    $state.Allow = $true
    & $tempStage -Target WindowsTemp -Execute -WhatIf | Out-Null
    Assert-True ([IO.File]::Exists($old)) 'WhatIf deleted file'
    & $tempStage -Target WindowsTemp -Execute | Out-Null
    Assert-True (-not [IO.File]::Exists($old)) 'Old file not cleaned'
    Assert-True ([IO.File]::Exists($recent) -and [IO.File]::Exists($keep)) 'Deleted recent file or followed link'
    & $tempStage -Target RecycleBin -Execute | Out-Null
    & $stage2 -DisableHibernation -Execute | Out-Null
    & $stage4 -PackageFullName PCManager_1 -Execute | Out-Null
    Assert-Rejected { & $stage4 -PackageFullName '*' -Execute } '.*'
    Assert-True (($state.Calls -join ',') -eq 'bin C,powercfg.exe /h off,app PCManager_1') 'Wrong mutation or scope'
    $state.Calls.Clear()
    $drivers = @(& "$scripts\Get-DuplicateDrivers.ps1")
    Assert-True ($drivers.Count -eq 1 -and $drivers[0].DeleteOEM -eq 'oem1.inf' -and $drivers[0].KeepOEM -eq 'oem3.inf') 'Driver filtering'
    & $stage6 -Batch Display | Out-Null
    Assert-Rejected { & $stage6 -PublishedName 'oem2.inf' -Execute } 'oem2.inf'
    Assert-Rejected { & $stage6 -PublishedName 'oem1.inf extra' -Execute } 'PublishedName'
    $state.ChangeDriver = $true
    Assert-Rejected { & $stage6 -PublishedName 'oem1.inf' -Execute } 'oem1.inf'
    Assert-True ($state.Active -eq 'oem1.inf') 'Expected a live driver recheck after confirmation'
    Assert-True ($state.Calls.Count -eq 0) 'Active driver mutation'
    $state.ChangeDriver = $false
    $state.Active = 'oem2.inf'
    & $stage6 -PublishedName 'oem1.inf' -Execute | Out-Null
    Assert-True (($state.Calls -join ',') -eq 'pnputil.exe /delete-driver oem1.inf') 'Unexpected driver removal arguments'

    $pkg = "$recoveryRoot\OEM\same.ppkg"
    $other = "$recoveryRoot\Customizations\same.ppkg"
    [IO.File]::WriteAllText($pkg, 'OEM')
    [IO.File]::WriteAllText($other, 'Other')
    & $stage8 | Out-Null
    Assert-Rejected { & $stage8 -Execute -PackagePath $pkg } 'BackupDir'
    Assert-Rejected { & $stage8 -Execute -PackagePath $keep -BackupDir $backup } 'PackagePath'
    $state.SameVolume = $true
    Assert-Rejected { & $stage8 -Execute -PackagePath $pkg -BackupDir $backup } 'BackupDir'
    $state.SameVolume = $false
    $state.Allow = $false
    & $stage8 -Execute -PackagePath $pkg -BackupDir $backup | Out-Null
    Assert-True ([IO.File]::Exists($pkg) -and [IO.Directory]::GetDirectories($backup).Length -eq 0) 'Cancelled or invalid backup wrote data'
    $state.Allow = $true
    $state.BadHash = $true
    Assert-Rejected { & $stage8 -Execute -PackagePath $pkg -BackupDir $backup } 'SHA-256'
    Assert-True ([IO.File]::Exists($pkg)) 'Hash mismatch deleted original'
    $state.BadHash = $false
    $state.ChangeFile = $true
    Assert-Rejected { & $stage8 -Execute -PackagePath $pkg -BackupDir $backup } 'SHA-256'
    Assert-True ([IO.File]::ReadAllText($pkg) -eq 'NEW') 'Replaced file deleted'
    $state.ChangeFile = $false
    [IO.File]::WriteAllText($pkg, 'OEM')
    & $stage8 -Execute -PackagePath $pkg -BackupDir $backup | Out-Null
    Assert-True (-not [IO.File]::Exists($pkg) -and [IO.File]::Exists($other)) 'Wrong source removed'
    $runs = [IO.Directory]::GetDirectories($backup)
    Assert-True ($runs.Length -eq 2) 'Backup collision'
    foreach ($run in $runs) {
        Assert-True ([IO.File]::ReadAllText("$run\OEM\same.ppkg") -eq 'OEM') 'Bad backup'
    }
    "PASS: 13 scripts, preview, cancellation, file boundaries, app/driver scope and verified backups on PowerShell $($PSVersionTable.PSVersion)"
} finally {
    if ([IO.Directory]::Exists($link)) { [IO.Directory]::Delete($link) }
    if ([IO.Directory]::Exists($fixture) -and (Test-LocalPath $fixture) -and
        [IO.Path]::GetFullPath($fixture).StartsWith($base, [StringComparison]::OrdinalIgnoreCase) -and
        [IO.Path]::GetFileName($fixture) -match '^jpocket-cleaner-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $fixture -Recurse -Force
    }
}
