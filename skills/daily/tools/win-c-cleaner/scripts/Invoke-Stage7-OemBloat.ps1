# Modified by JPocket from Gutiz/win-c-cleaner (Apache-2.0). See ../UPSTREAM.md.
#Requires -Version 5.1
# Review registry entries as data. Never run an uninstall command from a registry value.
[CmdletBinding()]
param(
    [switch]$IncludeRiskyFunctionKeys,
    [switch]$OpenSettings
)

. "$PSScriptRoot\_Common.ps1"
Assert-Windows10Plus
Write-Section '阶段 7：OEM 预装软件审查'

$commonMatches = @(
    # vendor name patterns => display label
    @{ Pattern = 'Dell SupportAssist';            Vendor = 'Dell';   Note = '厂商支持工具' },
    @{ Pattern = 'Dell SupportAssist OS Recovery';Vendor = 'Dell';   Note = '恢复插件' },
    @{ Pattern = 'Dell Update';                   Vendor = 'Dell';   Note = '先检查更新和维护需求' },
    @{ Pattern = 'Dell Optimizer';                Vendor = 'Dell';   Note = '后台优化器' },
    @{ Pattern = 'Dell Digital Delivery';         Vendor = 'Dell';   Note = '预装软件商城' },
    @{ Pattern = 'Lenovo Vantage';                Vendor = 'Lenovo'; Note = '部分功能 Windows 自带' },
    @{ Pattern = 'Lenovo Now';                    Vendor = 'Lenovo'; Note = '广告应用' },
    @{ Pattern = 'Lenovo Welcome';                Vendor = 'Lenovo'; Note = '欢迎应用' },
    @{ Pattern = 'Lenovo Smart Privacy';          Vendor = 'Lenovo'; Note = '可选' },
    @{ Pattern = 'HP Support Assistant';          Vendor = 'HP';     Note = '先检查更新和维护需求' },
    @{ Pattern = 'HP JumpStart';                  Vendor = 'HP';     Note = '广告应用' },
    @{ Pattern = 'HP Wolf Security';              Vendor = 'HP';     Note = '安全防护软件' },
    @{ Pattern = 'MyASUS';                        Vendor = 'ASUS';   Note = '可选' },
    @{ Pattern = 'ASUS GiftBox';                  Vendor = 'ASUS';   Note = '广告应用' },
    @{ Pattern = 'Acer Care Center';              Vendor = 'Acer';   Note = '可选' },
    @{ Pattern = 'Acer Collection';               Vendor = 'Acer';   Note = '广告应用' },
    @{ Pattern = 'McAfee LiveSafe';               Vendor = 'McAfee'; Note = '请确认许可证和防护需求' },
    @{ Pattern = 'McAfee WebAdvisor';             Vendor = 'McAfee'; Note = '请确认许可证和防护需求' },
    @{ Pattern = 'Norton';                        Vendor = 'Norton'; Note = '请确认许可证和防护需求' },
    @{ Pattern = 'ExpressVPN';                    Vendor = '试用';   Note = '通常是试用捆绑' }
)
$riskyMatches = @(
    @{ Pattern = 'Dell Core Services';            Vendor = 'Dell';   Note = '⚠️ 影响功能键/电源' },
    @{ Pattern = 'Lenovo System Interface';       Vendor = 'Lenovo'; Note = '⚠️ 影响 Fn 键' },
    @{ Pattern = 'Lenovo Power Management';       Vendor = 'Lenovo'; Note = '⚠️ 影响电源' },
    @{ Pattern = 'HP System Default Settings';    Vendor = 'HP';     Note = '⚠️ 系统默认设置' }
)
$matchList = if ($IncludeRiskyFunctionKeys) { $commonMatches + $riskyMatches } else { $commonMatches }

Write-Host "枚举已安装程序 (从注册表读取，几秒)..."
$paths = @(
    'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'
)
# Some registry keys lack display metadata.
$installed = foreach ($p in $paths) {
    foreach ($item in @(Get-ItemProperty -Path $p -ErrorAction SilentlyContinue)) {
        $name = Get-PropertyOrNull $item 'DisplayName'
        if (-not $name) { continue }
        [PSCustomObject]@{
            DisplayName          = $name
            DisplayVersion       = Get-PropertyOrNull $item 'DisplayVersion'
            Publisher            = Get-PropertyOrNull $item 'Publisher'
        }
    }
}

# Prefer the more specific recovery plugin over the generic SupportAssist name.
$patterns = $matchList | Sort-Object { $_.Pattern.Length } -Descending
$found = foreach ($app in $installed) {
    foreach ($m in $patterns) {
        if ($app.DisplayName -notlike "*$($m.Pattern)*") { continue }
        [PSCustomObject]@{
            DisplayName = $app.DisplayName
            Publisher   = $app.Publisher
            Version     = $app.DisplayVersion
            Note        = $m.Note
        }
        break
    }
}
$found = $found | Sort-Object DisplayName,Publisher,Version -Unique

if (-not $found) {
    Write-Host "可读的卸载注册表项中没有匹配记录。"
    return
}

$found | Select-Object DisplayName, Version, Publisher, Note | Format-Table -AutoSize
Write-Warning '名称匹配仅供参考。请核对发布者、用途和恢复方式，在设置中逐项选择卸载。'
if ($OpenSettings) { Start-Process 'ms-settings:appsfeatures' }
