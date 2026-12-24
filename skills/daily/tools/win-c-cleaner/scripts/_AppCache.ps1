#Requires -Version 5.1
# JPocket extension. Dot-source from Invoke-Stage1-TempClean.ps1 after _Common.ps1.

function Test-CacheAppRunning {
    param([ValidateSet('ChromeCache','FeishuCache')][string]$Target)
    $names = if ($Target -eq 'ChromeCache') { 'chrome' } else { 'Feishu','Lark','LarkShell' }
    foreach ($name in $names) {
        if ([Diagnostics.Process]::GetProcessesByName($name).Length) { return $true }
    }
    return $false
}

# Follow a fixed number of known path components, without searching arbitrary
# workspaces, extension sources, CacheStorage or downloaded content for "cache".
function Get-CacheSubfolder([string]$Root, [string[]]$Segments, [hashtable]$Scan) {
    $parents = @($Root)
    foreach ($segment in $Segments) {
        $parents = @(
            foreach ($parent in $parents) {
                foreach ($dir in (Get-LocalDirectories -Path $parent -NamePattern $segment -Scan $Scan)) {
                    # Variable extension/partition identifiers must never select data stores.
                    if ($dir.Name -in 'CacheStorage','IndexedDB','Downloads','Cookies','History',
                        'workspace','node_modules','.pytest_cache') { continue }
                    $dir.FullName
                }
            }
        )
    }
    $parents
}

function Get-AppCacheFiles {
    param(
        [ValidateSet('ChromeCache','FeishuCache')][string]$Target,
        [ValidateSet('All','Cache','CodeCache','GPUCache')][string]$CacheType,
        [string]$AppData,
        [hashtable]$Scan
    )
    $profiles = if ($Target -eq 'ChromeCache') {
        foreach ($profilePath in (Get-CacheSubfolder $AppData @('Google','Chrome','User Data','Default|Profile [0-9]+') $Scan)) {
            $profilePath
            Get-CacheSubfolder $profilePath @('Storage','ext','[A-Za-z0-9_-]+','[A-Za-z0-9_-]+') $Scan
        }
    } else {
        foreach ($userDir in (Get-CacheSubfolder $AppData @('LarkShell','aha|iron','users','[A-Za-z0-9_-]+') $Scan)) {
            Get-CacheSubfolder $userDir @('profile_main|profile_global|profile_explorer') $Scan
            Get-CacheSubfolder $userDir @('PartitionsV2','[A-Za-z0-9_.-]+') $Scan
        }
    }

    foreach ($profilePath in $profiles) {
        $folders = @(
            if ($CacheType -in 'All','Cache') {
                foreach ($data in (Get-CacheSubfolder $profilePath @('Cache','Cache_Data|No_Vary_Search') $Scan)) {
                    $data
                    if ([IO.Path]::GetFileName($data) -eq 'Cache_Data') {
                        Get-CacheSubfolder $data @('index-dir') $Scan
                    }
                }
            }
            if ($CacheType -in 'All','GPUCache') {
                Get-CacheSubfolder $profilePath @('GPUCache') $Scan
            }
            if ($CacheType -in 'All','CodeCache') {
                foreach ($code in (Get-CacheSubfolder $profilePath @('Code Cache','js|wasm') $Scan)) {
                    $code
                    Get-CacheSubfolder $code @('index-dir') $Scan
                }
            }
        )
        foreach ($folder in $folders) {
            foreach ($file in (Get-LocalFiles $folder -TopOnly -Scan $Scan)) {
                # Chromium block files, simple-cache entries, indexes and search metadata.
                if ($file.Name -cmatch '\A(?:index|the-real-index|data_[0-9]+|f_[a-fA-F0-9]+|[a-fA-F0-9]{16}_[01s]|[A-Za-z0-9_-]+\.ba[fj])\z') {
                    $file
                }
            }
        }
    }
}
