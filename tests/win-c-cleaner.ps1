#Requires -Version 7.0
# Offline. Only temporary fixtures contain writable targets.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$sourceDir = Join-Path $PSScriptRoot '..\skills\tools\win-c-cleaner\scripts'
function Assert-True($Condition, $Message) { if (-not $Condition) { throw $Message } }
function Assert-Rejected([scriptblock]$Run, [string]$Pattern) {
    try { & $Run | Out-Null } catch {
        if ($_.Exception.Message -notmatch $Pattern) { throw }
        return
    }
    throw "Expected rejection: $Pattern"
}
$files = @(Get-ChildItem -LiteralPath $sourceDir -Filter '*.ps1')
Assert-True ($files.Count -eq 14) 'Missing scripts'
foreach ($file in $files) {
    $errors = $null
    $ast = [Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$null, [ref]$errors)
    Assert-True ($errors.Count -eq 0) "$($file.Name): $errors"
    Assert-True ($ast.ScriptRequirements.RequiredPSVersion -eq [version]'7.0') "Expected PowerShell 7.0 minimum: $file"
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
$blockedPath = Join-Path $fixture 'Minidump'
$dump = Join-Path $fixture 'MEMORY.DMP'
$state = @{
    Allow = $false; SameVolume = $false; BadHash = $false; ChangeDriver = $false
    Running = $false; StartOnConfirm = $false; ChangeCache = $false; DumpQueries = 0
    Checks = 0; RestartAt = 0
    ChangeFile = $false; VolumeQuery = 0
    LegacyModule = ''; BrokenModule = ''; MissingCommand = ''; QueryFailure = $false
    Imports = [Collections.Generic.List[string]]::new()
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
            Assert-True ($body.Contains("'C:\Windows\Minidump'")) 'Cannot isolate Minidump'
            Assert-True ($body.Contains('Get-UserAppData') -and -not $body.Contains('GetFolderPath')) 'Cannot isolate user caches'
        }
        if ($file.Name -like 'Invoke-Stage8-*') {
            Assert-True ($body.Contains("'C:\Recovery'")) 'Cannot isolate recovery'
        }
        $body = $body.Replace("'C:\Windows\Temp'", '$cache').Replace("'C:\Recovery'", '$recoveryRoot')
        $body = $body.Replace("'C:\Windows\Minidump'", '$blockedPath')
        $body = $body.Replace('$env:LOCALAPPDATA', '$outside').Replace('$env:APPDATA', '$outside')
        [IO.File]::WriteAllText((Join-Path $scripts $file.Name), $body)
    }
    $mock = @'
function Assert-Admin {}
function Assert-Windows10Plus {}
function Get-SystemFileInfo($Path, $Scan) {
    if ($Path -eq 'C:\Windows\MEMORY.DMP') {
        $state.DumpQueries++
        if ([IO.File]::Exists($dump)) { [IO.FileInfo]::new($dump) }
    }
}
function Get-UserAppData($Kind) { Join-Path $fixture $Kind }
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
function Get-Module($Name, [switch]$ListAvailable, [Alias('PSEdition')]$Edition) {
    $module = [IO.Path]::GetFileNameWithoutExtension($Name)
    $editions = if ($module -eq $state.LegacyModule) { 'Desktop' } else { 'Core' }
    [pscustomobject]@{ Name=$module; Path=$Name; CompatiblePSEditions=$editions }
}
function Import-Module($Name, [switch]$PassThru, [switch]$UseWindowsPowerShell) {
    $module = [IO.Path]::GetFileNameWithoutExtension($Name)
    $state.Imports.Add($module)
    if ($UseWindowsPowerShell -or $module -eq $state.BrokenModule) { throw "Cannot load $module" }
    $names = switch ($module) {
        'Appx' { 'Get-AppxPackage','Remove-AppxPackage' }
        'Dism' { 'Get-WindowsDriver' }
        'Storage' { 'Get-Volume' }
        default { throw "Unexpected import $module" }
    }
    $exports = @{}
    foreach ($cmd in $names) {
        if ($cmd -ne $state.MissingCommand) { $exports[$cmd] = Get-Command $cmd -CommandType Function }
    }
    [pscustomobject]@{ ExportedCommands=$exports }
}
function Get-AppxPackage($Name) {
    if ($state.QueryFailure) { throw 'Appx query failed' }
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
    if ($state.StartOnConfirm) { $state.Running = $true }
    if ($state.ChangeCache) { [IO.File]::WriteAllText($changedCache, 'changed while reviewing') }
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
    $processMock = @'
function Test-CacheAppRunning {
    $state.Checks++
    $state.Running -or $state.Checks -eq $state.RestartAt
}
'@
    Add-Content -LiteralPath (Join-Path $scripts '_AppCache.ps1') -Encoding UTF8 -Value ("`n" + $processMock)

    $tempStage = Join-Path $scripts 'Invoke-Stage1-TempClean.ps1'
    $stage2 = Join-Path $scripts 'Invoke-Stage2-HiberPagefile.ps1'
    $stage3 = Join-Path $scripts 'Invoke-Stage3-DismCleanup.ps1'
    $stage4 = Join-Path $scripts 'Invoke-Stage4-UwpBloat.ps1'
    $stage5 = Join-Path $scripts 'Invoke-Stage5-MoveApps.ps1'
    $stage6 = Join-Path $scripts 'Invoke-Stage6-DriverCleanup.ps1'
    $stage8 = Join-Path $scripts 'Invoke-Stage8-RemovePpkg.ps1'
    & "$scripts\Clean-All.ps1" | Out-Null
    & "$scripts\Get-AppDataTopConsumers.ps1" | Out-Null
    & $tempStage -Target WindowsTemp | Out-Null
    & $tempStage -Target WindowsTemp -Execute | Out-Null
    & $stage2 -DisableHibernation | Out-Null
    Assert-True ($state.Imports.Count -eq 0) 'Optional modules loaded for unrelated stages'
    foreach ($failure in 'LegacyModule','BrokenModule','MissingCommand','QueryFailure') {
        $state[$failure] = switch ($failure) {
            'MissingCommand' { 'Get-AppxPackage' }
            'QueryFailure' { $true }
            default { 'Appx' }
        }
        foreach ($stage in $stage4,$stage5) {
            $warning = @(& $stage 3>&1)
            Assert-True ($warning.Count -eq 1 -and $warning[0] -is [Management.Automation.WarningRecord] -and
                $warning[0].Message.Contains('Appx')) "Appx preview did not skip cleanly: $failure"
        }
        Assert-Rejected { & $stage4 -PackageFullName PCManager_1 -Execute } 'Appx'
        if ($failure -eq 'LegacyModule') {
            Assert-True ($state.Imports.Count -eq 0) 'Desktop-only module was imported'
        }
        $state[$failure] = if ($failure -eq 'QueryFailure') { $false } else { '' }
    }
    $state.MissingCommand = 'Remove-AppxPackage'
    Assert-True ((& $stage4 | Out-String).Contains('PCManager_1')) 'Read-only Appx preview unavailable'
    & $stage4 -PackageFullName PCManager_1 -Execute -WhatIf | Out-Null
    Assert-Rejected { & $stage4 -PackageFullName PCManager_1 -Execute } 'Remove-AppxPackage'
    $state.MissingCommand = ''
    & $stage5 | Out-Null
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

    # Force directory enumeration to fail without altering Windows ACLs. The
    # independent MEMORY.DMP check must still run, even when there is no match.
    [IO.File]::WriteAllText($blockedPath, 'not a directory')
    $state.DumpQueries = 0
    $warnings = @(& $tempStage -Target CrashDumps -WhatIf 3>&1 | Where-Object { $_ -is [Management.Automation.WarningRecord] })
    Assert-True ($warnings.Count -eq 1 -and $warnings[0].Message.Contains($blockedPath)) 'Missing partial-scan warning'
    Assert-True ($state.DumpQueries -eq 1) 'Stopped before checking MEMORY.DMP'
    [IO.File]::WriteAllText($dump, 'crash')
    [IO.File]::SetCreationTimeUtc($dump, [datetime]::UtcNow.AddDays(-10))
    [IO.File]::SetLastWriteTimeUtc($dump, [datetime]::UtcNow.AddDays(-10))
    & $tempStage -Target CrashDumps -Execute | Out-Null
    Assert-True (-not [IO.File]::Exists($dump) -and [IO.File]::Exists($blockedPath)) 'Wrong dump handling'

    $chrome = "$fixture\Local\Google\Chrome\User Data"
    $feishu = "$fixture\Roaming\LarkShell"
    $main = "$feishu\aha\users\user-1\profile_main"
    $changedCache = "$chrome\Default\GPUCache\data_0"
    $chromeFiles = @(
        "$chrome\Default\Cache\Cache_Data\f_000002",
        "$chrome\Default\Cache\Cache_Data\index-dir\the-real-index",
        "$chrome\Default\Cache\No_Vary_Search\snapshot.baf",
        "$chrome\Profile 2\Code Cache\js\0123456789abcdef_0",
        "$chrome\Profile 2\Code Cache\wasm\index-dir\the-real-index",
        "$chrome\Profile 8\Storage\ext\glic\abc999\GPUCache\index"
    )
    $feishuFiles = @(
        "$main\Cache\Cache_Data\data_1",
        "$feishu\iron\users\user-2\profile_main\GPUCache\data_0",
        "$feishu\aha\users\user-1\PartitionsV2\preview-file\Code Cache\js\0123456789abcdef_1",
        "$feishu\aha\users\global\profile_global\Code Cache\wasm\index",
        "$feishu\aha\users\user-1\profile_explorer\Cache\Cache_Data\index"
    )
    $protected = @(
        "$chrome\Default\Service Worker\CacheStorage\index",
        "$chrome\Default\Cookies", "$chrome\Default\History", "$chrome\Default\Login Data",
        "$chrome\Default\Code Cache\js\notes.txt", "$chrome\Default\GPUCache\subfolder\data_0",
        "$chrome\Default\Storage\ext\app\CacheStorage\Cache\Cache_Data\index",
        "$chrome\Profile 1 backup\GPUCache\index", "$chrome\Default\Shared Dictionary\cache\index",
        "$main\Service Worker\CacheStorage\Cache\Cache_Data\index",
        "$main\IndexedDB\index", "$main\Local Storage\index", "$main\Downloads\index",
        "$feishu\sandbox_runtime\node_modules\cache\Cache_Data\index",
        "$feishu\aha\users\user-1\workspace\profile_main\GPUCache\index",
        "$feishu\aha\users\user-1\PartitionsV2\CacheStorage\GPUCache\index",
        "$feishu\iron\users\user-2\PartitionsV2\Downloads\Code Cache\js\index",
        "$outside\Cache_Data\index"
    )
    foreach ($file in ($chromeFiles + $feishuFiles + $protected + $changedCache)) {
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($file))
        [IO.File]::WriteAllText($file, 'fixture')
    }
    $cacheLink = "$chrome\Profile 2\Cache"
    New-Item -ItemType Junction -Path $cacheLink -Target $outside | Out-Null
    try {
        $state.Running = $true
        & $tempStage -Target ChromeCache | Out-Null
        Assert-Rejected { & $tempStage -Target ChromeCache -Execute } 'ChromeCache'
        Assert-Rejected { & $tempStage -Target FeishuCache -Execute } 'FeishuCache'
        $state.Running = $false
        & $tempStage -Target FeishuCache -Execute -WhatIf | Out-Null
        $state.Allow = $false
        & $tempStage -Target ChromeCache -Execute | Out-Null
        $state.Allow = $true
        $state.StartOnConfirm = $true
        & $tempStage -Target ChromeCache -Execute | Out-Null
        Assert-True $state.Running 'Cache confirmation did not run'
        $state.StartOnConfirm = $false
        $state.Running = $false
        foreach ($file in ($chromeFiles + $feishuFiles)) {
            Assert-True ([IO.File]::Exists($file)) 'Preview, cancellation or restart deleted cache'
        }
        Assert-Rejected { & $tempStage -Target WindowsTemp -CacheType Cache -Execute } 'CacheType'
        $state.Checks = 0
        $state.RestartAt = 3
        & $tempStage -Target ChromeCache -CacheType Cache -Execute | Out-Null
        $state.RestartAt = 0
        Assert-True (@($chromeFiles | Where-Object { [IO.File]::Exists($_) }).Count -eq ($chromeFiles.Count - 1)) 'App restart did not interrupt the batch'
        $state.ChangeCache = $true
        & $tempStage -Target ChromeCache -Execute | Out-Null
        $state.ChangeCache = $false
        Assert-True ([IO.File]::Exists($changedCache)) 'File modified during confirmation was deleted'
        foreach ($file in $chromeFiles) { Assert-True (-not [IO.File]::Exists($file)) "Chrome cache missed: $file" }
        foreach ($file in $feishuFiles) { Assert-True ([IO.File]::Exists($file)) 'Chrome cleanup affected Feishu' }
        & $tempStage -Target FeishuCache -CacheType Cache -Execute | Out-Null
        Assert-True (-not [IO.File]::Exists($feishuFiles[0])) 'HTTP cache remained'
        Assert-True ([IO.File]::Exists($feishuFiles[1]) -and [IO.File]::Exists($feishuFiles[2])) 'HTTP-only cleanup exceeded scope'
        & $tempStage -Target FeishuCache -CacheType CodeCache -Execute | Out-Null
        Assert-True ([IO.File]::Exists($feishuFiles[1]) -and -not [IO.File]::Exists($feishuFiles[2])) 'Code cache scope mismatch'
        & $tempStage -Target FeishuCache -CacheType GPUCache -Execute | Out-Null
        foreach ($file in $feishuFiles) { Assert-True (-not [IO.File]::Exists($file)) "Feishu cache missed: $file" }
        foreach ($file in $protected) { Assert-True ([IO.File]::ReadAllText($file) -eq 'fixture') "Protected file changed: $file" }
    } finally {
        if ([IO.Directory]::Exists($cacheLink)) { [IO.Directory]::Delete($cacheLink) }
    }

    & $tempStage -Target RecycleBin -Execute | Out-Null
    & $stage2 -DisableHibernation -Execute | Out-Null
    & $stage4 -PackageFullName PCManager_1 -Execute | Out-Null
    Assert-Rejected { & $stage4 -PackageFullName '*' -Execute } '.*'
    Assert-True (($state.Calls -join ',') -eq 'bin C,powercfg.exe /h off,app PCManager_1') 'Wrong mutation or scope'
    $state.Calls.Clear()
    $state.LegacyModule = 'Dism'
    $warnings = @(& $stage6 3>&1)
    Assert-True ($warnings.Count -eq 1 -and $warnings[0].Message -match 'Dism') 'No driver dependency warning'
    Assert-Rejected { & $stage6 -PublishedName 'oem1.inf' -Execute } 'Dism|oem1.inf'
    Assert-True ($state.Calls.Count -eq 0) 'Driver changed without inventory'
    $state.LegacyModule = ''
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
    $state.BrokenModule = 'Storage'
    Assert-Rejected { & $stage8 -Execute -PackagePath $pkg -BackupDir $backup } 'Storage'
    Assert-True ([IO.File]::Exists($pkg) -and $state.VolumeQuery -eq 0) 'Unverified backup volume'
    $state.BrokenModule = ''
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
    "PASS: $($files.Count) scripts, native module checks, partial scans, Chrome/Feishu caches, preview, cancellation, file boundaries, app/driver scope and verified backups on PowerShell $($PSVersionTable.PSVersion)"
} finally {
    if ([IO.Directory]::Exists($link)) { [IO.Directory]::Delete($link) }
    if ([IO.Directory]::Exists($fixture) -and (Test-LocalPath $fixture) -and
        [IO.Path]::GetFullPath($fixture).StartsWith($base, [StringComparison]::OrdinalIgnoreCase) -and
        [IO.Path]::GetFileName($fixture) -match '^jpocket-cleaner-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $fixture -Recurse -Force
    }
}
