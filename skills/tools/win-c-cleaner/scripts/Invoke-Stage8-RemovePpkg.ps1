# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 7.0
<#
.SYNOPSIS
  List local OEM provisioning packages. An explicit removal requires an exact
  source and an existing backup folder on another local volume.
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$PackagePath,
    [string]$BackupDir,
    [switch]$Execute
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
Assert-Admin
Write-Section '阶段 8：核对 OEM 恢复包'
$recovery = 'C:\Recovery'
$candidates = @(
    foreach ($folder in 'Customizations','OEM') {
        $root = Join-Path $recovery $folder
        Get-LocalFiles $root -ReportSkipped | Where-Object {
            $_.Extension -eq '.ppkg' -and
            $_.FullName.StartsWith("$root\", [StringComparison]::OrdinalIgnoreCase) -and
            (-not $PackagePath -or $_.FullName -ceq $PackagePath)
        }
    }
)
$candidates | Select-Object FullName,Length,LastWriteTime | Format-List
if (-not $candidates.Count) { Write-Host '在可读范围内未匹配到恢复包。' }
if (-not $Execute) { return }
if (-not $PackagePath -or -not $BackupDir -or $candidates.Count -ne 1) {
    throw '请指定列表中一个完整的 -PackagePath 和已存在的 -BackupDir。'
}
$source = $candidates[0].FullName
$backupRoot = $BackupDir.TrimEnd('\')
if (-not (Test-LocalPath $backupRoot) -or -not [IO.Directory]::Exists($backupRoot)) {
    throw '请使用已存在、无链接的本地备份目录，例如 D:\Backup。'
}
$storage = Get-NativeCommands -Module Storage -Names Get-Volume
$systemVolume = & $storage['Get-Volume'] -DriveLetter C -ErrorAction Stop
$backupVolume = & $storage['Get-Volume'] -DriveLetter $backupRoot[0] -ErrorAction Stop
if (-not $systemVolume.UniqueId -or -not $backupVolume.UniqueId -or
    $backupVolume.DriveType -notin 'Fixed','Removable' -or
    $backupVolume.UniqueId -eq $systemVolume.UniqueId) {
    throw '-BackupDir 必须位于非系统的本地卷。'
}
if (-not $PSCmdlet.ShouldProcess($source, "备份到 $backupRoot 并删除原件")) { return }
if (-not (Test-LocalPath $source)) { throw '源路径不安全。' }
$originalHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
if (-not (Confirm-Step "删除 $source 可能影响恢复出厂设置。确认先备份到 $backupRoot 再删除？")) { return }
if (-not (Test-LocalPath $source) -or -not (Test-LocalPath $backupRoot)) { throw '路径已变化。' }
if (-not $originalHash -or (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $originalHash) {
    throw '源文件 SHA-256 已变化，保留原文件。'
}

$runBackup = Join-Path $backupRoot ([Guid]::NewGuid().ToString('N'))
$relative = $source.Substring($recovery.Length + 1)
$dest = Join-Path $runBackup $relative
$parent = Split-Path -Parent $dest
[void][IO.Directory]::CreateDirectory($parent)
if (-not (Test-LocalPath $parent)) { throw '备份路径校验失败。' }
[IO.File]::Copy($source, $dest, $false)
Write-Host "备份位置 $dest"
if (-not (Test-LocalPath $dest) -or -not (Test-LocalPath $source)) { throw '源或备份路径已变化。' }
$srcLen = [IO.FileInfo]::new($source).Length
$dstLen = [IO.FileInfo]::new($dest).Length
$srcHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
$dstHash = (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash
if ($srcLen -ne $dstLen -or $srcLen -ne $candidates[0].Length -or
    $srcHash -ne $originalHash -or $srcHash -ne $dstHash) {
    throw '备份大小或 SHA-256 校验失败，保留原文件。'
}
if (-not (Test-LocalPath $source) -or -not (Test-LocalPath $dest)) { throw '路径已变化，保留原文件。' }
[IO.File]::Delete($source)
Write-Host "已删除原文件。恢复时从 $dest 复制回 $source。"
