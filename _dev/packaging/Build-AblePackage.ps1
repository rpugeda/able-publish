#Requires -Version 5.1
<#
.SYNOPSIS
  Lay out the Analytic BREX Layer Evaluator (ABLE) 1.0.0 distribution package folder able_v1.0.0 and write its SHA256SUMS.

.DESCRIPTION
  Copies the built application (Evaluate.exe, Evaluate-cli.exe and everything beside them, such as
  _internal\), the schemas\ and fonts\ folders, and builtin BREX under _internal\builtin\ into
  <OutputRoot>\able_v1.0.0. The User Guide and Developer Guide are not copied. Publish-AbleRevisionF.ps1
  checks them against guides_expected.txt and writes pugeda.guides_able_v1.0.0.zip. A guide PDF found in AppDir
  is left out of the package when it matches that hash, and the build stops when it differs.

  Names (HANDOFF.md section 13): GUI Evaluate.exe and CLI Evaluate-cli.exe (locked by the architect), package able_v1.0.0
  (app renamed to Analytic BREX Layer Evaluator (ABLE) by the architect, 2026-12-04 1:11 AM PT).
  Guide file names (Developer Guide, "Installed components"): ABLE_1.0.0_User_Guide.pdf and
  ABLE_1.0.0_Developer_Guide.pdf.

  SHA256SUMS is written inside able_v1.0.0 in the coreutils text format (lowercase hash, two spaces, relative
  path with forward slashes, UTF-8 without BOM, LF line endings), sorted by path. It lists every file in the
  package except itself. The installer installs it, so Test-AbleInstall.ps1 can check the installed files.

  Placeholders and configurable values (the app icon, the security marking and the BA- finding-ID prefix)
  are recorded in packaging_options.json beside able_v1.0.0, not inside it, so the installed layout stays as
  specified. Nothing here changes the application.

  Windows PowerShell 5.1, standard cmdlets and .NET only, offline, starts no executables.
  Refuses to read from or write to C:\Projects\_Keys or the user's .s1kv / .s1kg folders.

.PARAMETER AppDir
  Folder that holds the built Evaluate.exe and Evaluate-cli.exe (for example the PyInstaller dist folder).

.PARAMETER UserGuide / -DeveloperGuide
  Paths of the two guide PDFs. They are checked against guides_expected.txt before anything is written,
  and they are not copied into able_v1.0.0. Default: the file name at the top level of AppDir, then
  AppDir\docs, then ..\guides.

.PARAMETER SchemasDir / -BuiltinDir / -FontsDir
  Optional source folders. schemas and fonts copy to able_v1.0.0\schemas and \fonts; builtin copies to
  able_v1.0.0\_internal\builtin. Default: AppDir\schemas, AppDir\_internal\builtin (or AppDir\builtin), AppDir\fonts.

.PARAMETER OutputRoot
  Folder that receives able_v1.0.0 and packaging_options.json. Default: the folder that holds this script.

.PARAMETER AppIcon
  Optional placeholder app icon (.ico). Recorded in packaging_options.json.

.PARAMETER SecurityMarking
  Optional placeholder security or distribution marking text. Recorded in packaging_options.json.

.PARAMETER FindingIdPrefix
  Finding-ID prefix used in Compare mode. Default BA-. Configurable; recorded in packaging_options.json.

.PARAMETER AllowMissingData
  Do not fail when schemas\, _internal\builtin\ or fonts\ is missing; warn instead.

.PARAMETER Force
  Replace an existing <OutputRoot>\able_v1.0.0.

.PARAMETER DryRun
  Check the inputs and print the planned layout. Write nothing.

.EXAMPLE
  .\Build-AblePackage.ps1 -AppDir C:\Projects\ABLE\_dev\build\dist\able -UserGuide C:\Projects\ABLE\_dev\guides\ABLE_1.0.0_User_Guide.pdf -DeveloperGuide C:\Projects\ABLE\_dev\guides\ABLE_1.0.0_Developer_Guide.pdf -DryRun
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$AppDir,
    [string]$UserGuide = '',
    [string]$DeveloperGuide = '',
    [string]$SchemasDir = '',
    [string]$BuiltinDir = '',
    [string]$FontsDir = '',
    [string]$OutputRoot = '',
    [string]$AppIcon = '',
    [string]$SecurityMarking = '',
    [string]$FindingIdPrefix = 'BA-',
    [switch]$AllowMissingData,
    [switch]$Force,
    [switch]$DryRun
)

Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

$PackageName = 'able_v1.0.0'
$GuiExe = 'Evaluate.exe'
$CliExe = 'Evaluate-cli.exe'
$UserGuideName = 'ABLE_1.0.0_User_Guide.pdf'
$DevGuideName = 'ABLE_1.0.0_Developer_Guide.pdf'
$DataFolders = @('schemas', 'builtin', 'fonts')
$SumsName = 'SHA256SUMS'

$script:Warnings = New-Object System.Collections.Generic.List[string]

function Stop-Build([string]$Message) {
    Write-Host "REFUSED: $Message" -ForegroundColor Red
    exit 2
}
function Add-Warn([string]$Message) {
    $script:Warnings.Add($Message) | Out-Null
    Write-Host "WARNING: $Message" -ForegroundColor Yellow
}

function Get-FullPath([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { return '' }
    if ([System.IO.Path]::IsPathRooted($Path)) { return [System.IO.Path]::GetFullPath($Path) }
    $base = (Get-Location).ProviderPath
    return [System.IO.Path]::GetFullPath([System.IO.Path]::Combine($base, $Path))
}

function Assert-SafePath([string]$Path, [string]$What) {
    if (-not $Path) { return }
    $p = (Get-FullPath $Path) -replace '/', '\'
    if ($p -match '(^|\\)_Keys(\\|$)') { Stop-Build "$What is under _Keys: $Path" }
    $profile = $env:USERPROFILE
    if ($profile) {
        foreach ($leaf in @('.s1kv', '.s1kg')) {
            $bad = (Join-Path $profile $leaf).TrimEnd('\') + '\'
            if ((($p.TrimEnd('\')) + '\').StartsWith($bad, [System.StringComparison]::OrdinalIgnoreCase)) {
                Stop-Build "$What is under $leaf`: $Path"
            }
        }
    }
}

function Test-Under([string]$Path, [string]$Parent) {
    $a = (Get-FullPath $Path).TrimEnd('\', '/') + [System.IO.Path]::DirectorySeparatorChar
    $b = (Get-FullPath $Parent).TrimEnd('\', '/') + [System.IO.Path]::DirectorySeparatorChar
    return $a.StartsWith($b, [System.StringComparison]::OrdinalIgnoreCase)
}

function Get-Sha256([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-RelPath([string]$Root, [string]$Full) {
    $r = (Get-FullPath $Root).TrimEnd('\', '/')
    $f = Get-FullPath $Full
    if (-not $f.StartsWith($r, [System.StringComparison]::OrdinalIgnoreCase)) { throw "Path $f is not under $r" }
    return $f.Substring($r.Length).TrimStart('\', '/')
}

function Test-Hidden([System.IO.FileSystemInfo]$Item) {
    return (($Item.Attributes -band [System.IO.FileAttributes]::Hidden) -ne 0)
}

function Find-Guide([string]$Given, [string]$Name, [string]$App) {
    if ($Given) {
        $g = Get-FullPath $Given
        if (-not (Test-Path -LiteralPath $g -PathType Leaf)) { Stop-Build "guide not found: $Given" }
        return $g
    }
    $top = Join-Path $App $Name
    if (Test-Path -LiteralPath $top -PathType Leaf) { return (Get-FullPath $top) }
    $docs = Join-Path (Join-Path $App 'docs') $Name
    if (Test-Path -LiteralPath $docs -PathType Leaf) { return (Get-FullPath $docs) }
    $fromDev = Join-Path (Join-Path (Split-Path -Parent $PSScriptRoot) 'guides') $Name
    if (Test-Path -LiteralPath $fromDev -PathType Leaf) { return (Get-FullPath $fromDev) }
    Stop-Build "guide $Name not found in AppDir, AppDir\docs, or ..\guides. Pass it explicitly."
}

function Test-ClearedGuides([string]$UserPath, [string]$DevPath) {
    $expectedFile = Join-Path (Split-Path -Parent $PSScriptRoot) 'guides_expected.txt'
    if (-not (Test-Path -LiteralPath $expectedFile -PathType Leaf)) {
        Stop-Build "guides_expected.txt not found: $expectedFile. Nothing is written until the guides match."
    }
    $want = @{}
    foreach ($raw in Get-Content -LiteralPath $expectedFile) {
        $line = $raw.Trim()
        if (-not $line -or $line.StartsWith('#')) { continue }
        $parts = $line -split '\s+'
        if ($parts.Count -lt 3) { Stop-Build "guides_expected.txt has a bad line (need md5 sha256 filename): $raw" }
        $want[$parts[2]] = [pscustomobject]@{ Md5 = $parts[0].ToLowerInvariant(); Sha256 = $parts[1].ToLowerInvariant() }
    }
    foreach ($pair in @(@($UserGuideName, $UserPath), @($DevGuideName, $DevPath))) {
        $name = $pair[0]
        $path = $pair[1]
        if (-not $want.ContainsKey($name)) { Stop-Build "guides_expected.txt does not list $name" }
        $md5 = (Get-FileHash -LiteralPath $path -Algorithm MD5).Hash.ToLowerInvariant()
        $sha = Get-Sha256 $path
        $row = $want[$name]
        if ($md5 -ne $row.Md5 -or $sha -ne $row.Sha256) {
            Stop-Build ("Guide hash mismatch for {0}. Expected md5 {1} sha256 {2}, found md5 {3} sha256 {4}. The package was not written." -f $name, $row.Md5, $row.Sha256, $md5, $sha)
        }
        Write-Host ("Guide OK  {0}  sha256 {1}" -f $name, $sha)
    }
    Write-Host "Guides match guides_expected.txt. They are not copied into the package."
}

function Test-Pdf([string]$Path) {
    $fs = [System.IO.File]::OpenRead($Path)
    try {
        $buf = New-Object byte[] 5
        $n = $fs.Read($buf, 0, 5)
        return ($n -eq 5 -and [System.Text.Encoding]::ASCII.GetString($buf) -eq '%PDF-')
    } finally { $fs.Dispose() }
}

# ------------------------------------------------------------------ inputs
if (-not $OutputRoot) { $OutputRoot = Split-Path -Parent $MyInvocation.MyCommand.Path }
$AppDir = Get-FullPath $AppDir
$OutputRoot = Get-FullPath $OutputRoot
Assert-SafePath $AppDir 'AppDir'
Assert-SafePath $OutputRoot 'OutputRoot'
Assert-SafePath $UserGuide 'UserGuide'
Assert-SafePath $DeveloperGuide 'DeveloperGuide'

if (-not (Test-Path -LiteralPath $AppDir -PathType Container)) { Stop-Build "AppDir not found: $AppDir" }
foreach ($exe in @($GuiExe, $CliExe)) {
    if (-not (Test-Path -LiteralPath (Join-Path $AppDir $exe) -PathType Leaf)) { Stop-Build "$exe not found in $AppDir" }
}

$ug = Find-Guide $UserGuide $UserGuideName $AppDir
$dg = Find-Guide $DeveloperGuide $DevGuideName $AppDir
Assert-SafePath $ug 'UserGuide'
Assert-SafePath $dg 'DeveloperGuide'
foreach ($g in @($ug, $dg)) { if (-not (Test-Pdf $g)) { Stop-Build "not a PDF file: $g" } }
Test-ClearedGuides $ug $dg

$dataSrc = @{}
$given = @{ 'schemas' = $SchemasDir; 'builtin' = $BuiltinDir; 'fonts' = $FontsDir }
function Get-DataDestPrefix([string]$Name) {
    if ($Name -eq 'builtin') { return '_internal/builtin' }
    return $Name
}
foreach ($d in $DataFolders) {
    if ($given[$d]) {
        $p = Get-FullPath $given[$d]
        Assert-SafePath $p "$d source"
        if (-not (Test-Path -LiteralPath $p -PathType Container)) { Stop-Build "$d source folder not found: $p" }
        $dataSrc[$d] = $p
    } else {
        $candidates = if ($d -eq 'builtin') {
            @((Join-Path $AppDir '_internal\builtin'), (Join-Path $AppDir 'builtin'))
        } else {
            @((Join-Path $AppDir $d))
        }
        $found = $null
        foreach ($p in $candidates) {
            if (Test-Path -LiteralPath $p -PathType Container) { $found = (Get-FullPath $p); break }
        }
        if ($found) { $dataSrc[$d] = $found }
        elseif ($AllowMissingData) { Add-Warn "$(Get-DataDestPrefix $d)\ not found in $AppDir (allowed by -AllowMissingData)" }
        else { Stop-Build "$(Get-DataDestPrefix $d)\ not found in $AppDir. Pass -$($d.Substring(0,1).ToUpper())$($d.Substring(1))Dir, or use -AllowMissingData." }
    }
}

if ($AppIcon) {
    $AppIcon = Get-FullPath $AppIcon
    if (-not (Test-Path -LiteralPath $AppIcon -PathType Leaf)) { Stop-Build "AppIcon not found: $AppIcon" }
}
if ($FindingIdPrefix -notmatch '^[A-Za-z][A-Za-z0-9]{0,7}-$') {
    Stop-Build "FindingIdPrefix must be 1 to 8 letters or digits followed by '-', for example BA-. Got: $FindingIdPrefix"
}

$PackageDir = Join-Path $OutputRoot $PackageName
if ((Test-Under $PackageDir $AppDir)) { Stop-Build "OutputRoot would put $PackageName inside AppDir: $PackageDir" }

# ------------------------------------------------------------------ plan: files to copy
# Each plan row: Source, Relative (inside package), Origin
$plan = New-Object System.Collections.Generic.List[object]
$skipped = New-Object System.Collections.Generic.List[string]
$guideHashes = @{ $UserGuideName = (Get-Sha256 $ug); $DevGuideName = (Get-Sha256 $dg) }

$appItems = Get-ChildItem -LiteralPath $AppDir -Recurse -Force
foreach ($item in $appItems) {
    $rel = Get-RelPath $AppDir $item.FullName
    if (Test-Hidden $item) { Stop-Build "hidden source (Inno Setup would skip it): $($item.FullName)" }
    if ($item.PSIsContainer) { continue }
    $leaf = $item.Name
    $isTop = ($rel -eq $leaf)
    if ($leaf -ieq 'baked-in-brex.zip') { Stop-Build "baked-in-brex.zip is not part of the package: $($item.FullName)" }
    if ($leaf -ieq $SumsName) { $skipped.Add("$rel (replaced by the new $SumsName)") | Out-Null; continue }
    if (($leaf -ieq $UserGuideName) -or ($leaf -ieq $DevGuideName)) {
        if (-not $isTop) {
            $h = Get-Sha256 $item.FullName
            $key = if ($leaf -ieq $UserGuideName) { $UserGuideName } else { $DevGuideName }
            if ($h -eq $guideHashes[$key]) { $skipped.Add("$rel (identical copy of the top-level guide)") | Out-Null; continue }
            Stop-Build "$rel is a guide PDF with different content from the chosen $key. Resolve which one is right before packaging."
        }
        continue   # guides are hash-checked and are not packaged
    }
    # data folders given explicitly replace the copies in AppDir
    $parts = @($rel -split '[\\/]')
    $top = $parts[0]
    if (($DataFolders -contains $top) -and $given[$top] -and $dataSrc.ContainsKey($top) -and ((Get-FullPath (Join-Path $AppDir $top)) -ne $dataSrc[$top])) {
        $skipped.Add("$rel (replaced by -$($top)Dir)") | Out-Null; continue
    }
    # Legacy top-level builtin\ is packaged under _internal\builtin\
    $relOut = ($rel -replace '\\', '/')
    if ($top -eq 'builtin') {
        $relOut = '_internal/' + $relOut
    }
    $plan.Add([pscustomobject]@{ Source = $item.FullName; Relative = $relOut; Origin = 'AppDir' }) | Out-Null
}

foreach ($d in $DataFolders) {
    if (-not $dataSrc.ContainsKey($d)) { continue }
    $src = $dataSrc[$d]
    $already = @(
        (Join-Path $AppDir $d),
        (Join-Path $AppDir '_internal\builtin')
    ) | ForEach-Object { if (Test-Path -LiteralPath $_) { Get-FullPath $_ } }
    if ($already -contains $src) { continue }   # already copied with AppDir (possibly remapped)
    foreach ($item in (Get-ChildItem -LiteralPath $src -Recurse -Force)) {
        if (Test-Hidden $item) { Stop-Build "hidden source (Inno Setup would skip it): $($item.FullName)" }
        if ($item.PSIsContainer) { continue }
        $rel = (Get-DataDestPrefix $d) + '/' + ((Get-RelPath $src $item.FullName) -replace '\\', '/')
        $leaf = $item.Name
        if ($leaf -ieq 'baked-in-brex.zip') { Stop-Build "baked-in-brex.zip is not part of the package: $($item.FullName)" }
        if (($leaf -ieq $UserGuideName) -or ($leaf -ieq $DevGuideName)) {
            $skipped.Add("$rel (guide PDF; the guides go to the top level only)") | Out-Null; continue
        }
        $plan.Add([pscustomobject]@{ Source = $item.FullName; Relative = $rel; Origin = "$d source" }) | Out-Null
    }
}

# The guides were checked above and are delivered as pugeda.guides_able_v1.0.0.zip, not in this folder.

# duplicate relative paths?
$dups = $plan | Group-Object { $_.Relative.ToLowerInvariant() } | Where-Object { $_.Count -gt 1 }
if ($dups) { Stop-Build ("duplicate target paths: " + (($dups | ForEach-Object { $_.Name }) -join ', ')) }

$planSorted = @($plan | Sort-Object { $_.Relative } -CaseSensitive)

# ------------------------------------------------------------------ report plan
Write-Host "ABLE 1.0.0 package plan"
Write-Host "  AppDir      : $AppDir"
Write-Host "  User Guide  : $ug  (checked, not packaged)"
Write-Host "  Dev. Guide  : $dg  (checked, not packaged)"
foreach ($d in $DataFolders) {
    if ($dataSrc.ContainsKey($d)) { Write-Host ("  {0,-12}: {1}" -f ($d + '\'), $dataSrc[$d]) } else { Write-Host ("  {0,-12}: (missing)" -f ($d + '\')) }
}
Write-Host "  Package     : $PackageDir"
Write-Host "  Files       : $($planSorted.Count) (+ $SumsName)"
foreach ($s in $skipped) { Write-Host "  Left out    : $s" }

if ($DryRun) {
    foreach ($row in $planSorted) { Write-Host ("  {0,-60} <- {1}" -f ($PackageName + '/' + $row.Relative), $row.Source) }
    Write-Host "DRY RUN: nothing written."
    exit 0
}

# ------------------------------------------------------------------ write
if (Test-Path -LiteralPath $PackageDir) {
    if (-not $Force) { Stop-Build "$PackageDir already exists. Use -Force to replace it." }
    if ((Split-Path -Leaf $PackageDir) -ne $PackageName) { Stop-Build "refusing to replace unexpected folder: $PackageDir" }
    Remove-Item -LiteralPath $PackageDir -Recurse -Force
}
[void][System.IO.Directory]::CreateDirectory($PackageDir)
foreach ($d in $DataFolders) { [void][System.IO.Directory]::CreateDirectory((Join-Path $PackageDir $d)) }

foreach ($row in $planSorted) {
    $dst = Join-Path $PackageDir ($row.Relative -replace '/', [System.IO.Path]::DirectorySeparatorChar)
    $dstDir = Split-Path -Parent $dst
    if (-not (Test-Path -LiteralPath $dstDir)) { [void][System.IO.Directory]::CreateDirectory($dstDir) }
    Copy-Item -LiteralPath $row.Source -Destination $dst -Force
    $h1 = Get-Sha256 $row.Source
    $h2 = Get-Sha256 $dst
    if ($h1 -ne $h2) { Stop-Build "copy hash mismatch: $($row.Source) -> $dst" }
}

# ------------------------------------------------------------------ checks on the written package
$top = @(Get-ChildItem -LiteralPath $PackageDir -Force -File | ForEach-Object { $_.Name })
$missing = @()
foreach ($need in @($GuiExe, $CliExe)) { if ($top -notcontains $need) { $missing += $need } }
if ($missing.Count) { Stop-Build ("missing at the top level of the package: " + ($missing -join ', ')) }
$shippedGuides = @(Get-ChildItem -LiteralPath $PackageDir -Recurse -Force -File | Where-Object {
    ($_.Name -ieq $UserGuideName) -or ($_.Name -ieq $DevGuideName) })
if ($shippedGuides.Count) { Stop-Build ("guide PDF was copied into the package: " + (($shippedGuides | ForEach-Object { $_.FullName }) -join ', ')) }

# ------------------------------------------------------------------ SHA256SUMS
$files = @(Get-ChildItem -LiteralPath $PackageDir -Recurse -Force -File | Where-Object { $_.Name -ne $SumsName })
$rows = foreach ($f in $files) {
    [pscustomobject]@{ Relative = ((Get-RelPath $PackageDir $f.FullName) -replace '\\', '/'); SHA256 = (Get-Sha256 $f.FullName) }
}
$rows = @($rows | Sort-Object { $_.Relative } -CaseSensitive)
$lines = foreach ($r in $rows) { '{0}  {1}' -f $r.SHA256, $r.Relative }
$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $PackageDir $SumsName), (($lines -join "`n") + "`n"), $utf8)

# ------------------------------------------------------------------ packaging options (beside the package)
function ConvertTo-JsonText([string]$s) {
    if ($null -eq $s) { return '""' }
    $sb = New-Object System.Text.StringBuilder
    foreach ($ch in $s.ToCharArray()) {
        switch ($ch) {
            '"'  { [void]$sb.Append('\"') }
            '\'  { [void]$sb.Append('\\') }
            "`n" { [void]$sb.Append('\n') }
            "`r" { [void]$sb.Append('\r') }
            "`t" { [void]$sb.Append('\t') }
            default {
                if ([int]$ch -lt 32) { [void]$sb.Append(('\u{0:x4}' -f [int]$ch)) } else { [void]$sb.Append($ch) }
            }
        }
    }
    return '"' + $sb.ToString() + '"'
}
$iconText = if ($AppIcon) { $AppIcon } else { '' }
$iconStatus = if ($AppIcon) { 'provided' } else { 'placeholder (not provided)' }
$markingStatus = if ($SecurityMarking) { 'provided' } else { 'placeholder (not provided)' }
$opt = @(
    '{',
    '  "app": "Analytic BREX Layer Evaluator",',
    '  "short_name": "ABLE",',
    '  "version": "1.0.0",',
    '  "package": "able_v1.0.0",',
    ('  "app_icon": ' + (ConvertTo-JsonText $iconText) + ','),
    ('  "app_icon_status": ' + (ConvertTo-JsonText $iconStatus) + ','),
    ('  "security_marking": ' + (ConvertTo-JsonText $SecurityMarking) + ','),
    ('  "security_marking_status": ' + (ConvertTo-JsonText $markingStatus) + ','),
    ('  "finding_id_prefix": ' + (ConvertTo-JsonText $FindingIdPrefix) + ','),
    '  "finding_id_prefix_configurable": true,',
    ('  "built": ' + (ConvertTo-JsonText ((Get-Date).ToString('yyyy-MM-dd HH:mm:ss')))) + ',',
    ('  "file_count": ' + $rows.Count),
    '}'
) -join "`n"
[System.IO.File]::WriteAllText((Join-Path $OutputRoot 'packaging_options.json'), $opt + "`n", $utf8)

Write-Host ""
Write-Host "Package written: $PackageDir ($($rows.Count) files + $SumsName)"
Write-Host "SHA256SUMS     : $(Join-Path $PackageDir $SumsName)  SHA-256 $(Get-Sha256 (Join-Path $PackageDir $SumsName))"
Write-Host "Options        : $(Join-Path $OutputRoot 'packaging_options.json')"
if ($script:Warnings.Count) { Write-Host "Warnings       : $($script:Warnings.Count)" }
exit 0
