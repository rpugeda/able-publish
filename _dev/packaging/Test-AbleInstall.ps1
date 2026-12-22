#Requires -Version 5.1
<#
.SYNOPSIS
  Post-install check for Analytic BREX Layer Evaluator (ABLE) 1.0.0.

.DESCRIPTION
  Checks, read-only except for one temporary probe file in the log folder:
    1. Install path   the folder is C:\IPS\able
    2. Executables    Evaluate.exe and Evaluate-cli.exe are at the top level
    3. Guides         ABLE_1.0.0_User_Guide.pdf and ABLE_1.0.0_Developer_Guide.pdf
                      are not in the install tree. They ship in pugeda.guides_able_v1.0.0.zip.
    4. Log folder     %LOCALAPPDATA%\ABLE\logs\ exists and is writable (writes and deletes one probe file)
    5. Uninstall      the current user's Apps and features entry exists (HKCU ...\Uninstall\{AppId}_is1),
                      names uninstall.exe in the install folder, and uninstall.exe is present
    6. Hashes         every file listed in SHA256SUMS matches, and no unlisted file is present
                      (except the Inno uninstaller files uninstall.* and the hidden app.ico)
    7. CLI (optional) with -RunCli, runs Evaluate-cli.exe --help and reports its exit code
  Data folders schemas\ and fonts\ are reported (warning when missing). Built-in BREX files are checked in _internal\builtin. A builtin folder beside Evaluate.exe is a failure. A leftover baked-in-brex.zip anywhere in the install folder is a failure.

  Exit code 0 = all checks passed, 1 = at least one check failed.
  Windows PowerShell 5.1. Starts no program unless -RunCli is given. Installs nothing.

.PARAMETER InstallDir
  Default: C:\IPS\able

.PARAMETER LogDir
  Default: $env:LOCALAPPDATA\ABLE\logs

.PARAMETER SumsPath
  SHA256SUMS to check against. Default: <InstallDir>\SHA256SUMS

.PARAMETER AppId
  Inno AppId of able_1.0.0.iss. Default: A31A0C15-CE5D-456B-A70B-B728D85347BF

.PARAMETER SkipRegistry
  Skip the uninstall registry check (for testing a copied folder that was not installed).

.PARAMETER AllowExtraFiles
  Report unlisted files as warnings instead of failures.

.PARAMETER RunCli
  Also run Evaluate-cli.exe --help.
#>
[CmdletBinding()]
param(
    [string]$InstallDir = '',
    [string]$LogDir = '',
    [string]$SumsPath = '',
    [string]$AppId = 'A31A0C15-CE5D-456B-A70B-B728D85347BF',
    [switch]$SkipRegistry,
    [switch]$AllowExtraFiles,
    [switch]$RunCli
)

Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

$GuiExe = 'Evaluate.exe'
$CliExe = 'Evaluate-cli.exe'
$Guides = @('ABLE_1.0.0_User_Guide.pdf', 'ABLE_1.0.0_Developer_Guide.pdf')
$DataFolders = @('schemas', 'fonts')
if (-not $InstallDir) { $InstallDir = 'C:\IPS\able' }
if (-not $LogDir) { $LogDir = Join-Path (Join-Path $env:LOCALAPPDATA 'ABLE') 'logs' }
if (-not $SumsPath) { $SumsPath = Join-Path $InstallDir 'SHA256SUMS' }

$results = New-Object System.Collections.Generic.List[object]
function Add-Result([string]$Check, [string]$Status, [string]$Detail) {
    $results.Add([pscustomobject]@{ Check = $Check; Status = $Status; Detail = $Detail }) | Out-Null
}
function Get-Sha256([string]$Path) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Get-Rel([string]$Root, [string]$Full) {
    return $Full.Substring($Root.TrimEnd('\', '/').Length).TrimStart('\', '/') -replace '\\', '/'
}

# 1. install path
$expected = 'C:\IPS\able'
$instFull = [System.IO.Path]::GetFullPath($InstallDir).TrimEnd('\', '/')
$expectedFull = [System.IO.Path]::GetFullPath($expected).TrimEnd('\', '/')
if (-not (Test-Path -LiteralPath $instFull -PathType Container)) {
    Add-Result 'Install path' 'FAIL' "folder not found: $instFull"
} elseif ($instFull -ieq $expectedFull) {
    Add-Result 'Install path' 'PASS' $instFull
} else {
    Add-Result 'Install path' 'FAIL' "$instFull is not $expectedFull"
}

# 2. executables
foreach ($exe in @($GuiExe, $CliExe)) {
    $p = Join-Path $instFull $exe
    if (Test-Path -LiteralPath $p -PathType Leaf) { Add-Result "Executable $exe" 'PASS' $p }
    else { Add-Result "Executable $exe" 'FAIL' "not found: $p" }
}

# 3. guides ship in pugeda.guides_able_v1.0.0.zip, not in the install tree
$guideHits = @()
if (Test-Path -LiteralPath $instFull -PathType Container) {
    $guideHits = @(Get-ChildItem -LiteralPath $instFull -Recurse -Force -File | Where-Object { $Guides -contains $_.Name })
}
if ($guideHits.Count) {
    Add-Result 'Guides' 'FAIL' ("installed copy found: " + (($guideHits | ForEach-Object { $_.FullName }) -join ', ') + '. Guides ship in pugeda.guides_able_v1.0.0.zip.')
} else {
    Add-Result 'Guides' 'PASS' 'not installed; pugeda.guides_able_v1.0.0.zip is the delivery'
}

# data folders
foreach ($d in $DataFolders) {
    $p = Join-Path $instFull $d
    if (Test-Path -LiteralPath $p -PathType Container) {
        $n = @(Get-ChildItem -LiteralPath $p -Recurse -Force -File).Count
        Add-Result "Folder $d\" 'PASS' "$n files"
    } else { Add-Result "Folder $d\" 'WARN' "not found: $p" }
}
$legacyBuiltin = Join-Path $instFull 'builtin'
if (Test-Path -LiteralPath $legacyBuiltin) {
    Add-Result 'Folder builtin\' 'FAIL' "present beside Evaluate.exe: $legacyBuiltin"
} else {
    Add-Result 'Folder builtin\' 'PASS' 'absent; built-in files are in _internal\builtin'
}
$legacyZips = @()
if (Test-Path -LiteralPath $instFull -PathType Container) {
    $legacyZips = @(Get-ChildItem -LiteralPath $instFull -Recurse -Force -File | Where-Object { $_.Name -ieq 'baked-in-brex.zip' })
}
if ($legacyZips.Count) {
    Add-Result 'baked-in-brex.zip' 'FAIL' ("present: " + (($legacyZips | ForEach-Object { $_.FullName }) -join ', '))
} else {
    Add-Result 'baked-in-brex.zip' 'PASS' 'absent'
}
$internalBuiltin = Join-Path $instFull '_internal\builtin'
$builtinNames = @(
    'L1-DMC-S1000D-E-04-10-0301-00A-022A-D_010-00_EN-US.XML',
    'L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-00_EN-US.XML',
    'L3-DMC-GAASIB0-00-00-00-00-00AAA-022A-D_003-00_EN-US.XML'
)
if (Test-Path -LiteralPath $internalBuiltin -PathType Container) {
    $builtinFiles = @(Get-ChildItem -LiteralPath $internalBuiltin -Recurse -Force -File)
    $builtinFound = @($builtinFiles | ForEach-Object { $_.Name })
    $missingBuiltin = @($builtinNames | Where-Object { $builtinFound -notcontains $_ })
    $extraBuiltin = @($builtinFiles | Where-Object { $builtinNames -notcontains $_.Name })
    if ($missingBuiltin.Count -or $extraBuiltin.Count) {
        $detail = @()
        if ($missingBuiltin.Count) { $detail += ('missing ' + ($missingBuiltin -join ', ')) }
        if ($extraBuiltin.Count) { $detail += ('extra ' + (($extraBuiltin | ForEach-Object { $_.Name }) -join ', ')) }
        Add-Result 'Folder _internal\builtin\' 'FAIL' ($detail -join '; ')
    } else {
        Add-Result 'Folder _internal\builtin\' 'PASS' '3 files'
    }
} else {
    Add-Result 'Folder _internal\builtin\' 'FAIL' "not found: $internalBuiltin"
}

# 4. log folder writable
if (-not (Test-Path -LiteralPath $LogDir -PathType Container)) {
    Add-Result 'Log folder' 'FAIL' "not found: $LogDir (setup should create %LOCALAPPDATA%\ABLE\logs\)"
} else {
    $probe = Join-Path $LogDir ('.able_write_probe_' + [guid]::NewGuid().ToString('N') + '.tmp')
    try {
        [System.IO.File]::WriteAllText($probe, 'probe')
        Remove-Item -LiteralPath $probe -Force
        Add-Result 'Log folder' 'PASS' "writable: $LogDir"
    } catch {
        Add-Result 'Log folder' 'FAIL' "not writable: $LogDir ($($_.Exception.Message))"
        if (Test-Path -LiteralPath $probe) { Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue }
    }
}

# 5. uninstall entry
if ($SkipRegistry) {
    Add-Result 'Uninstall entry' 'SKIP' '-SkipRegistry'
} elseif ($env:OS -ne 'Windows_NT') {
    Add-Result 'Uninstall entry' 'SKIP' 'not Windows'
} else {
    $key = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{$AppId}_is1"
    if (-not (Test-Path -LiteralPath $key)) {
        Add-Result 'Uninstall entry' 'FAIL' "registry key not found: $key"
    } else {
        $k = Get-ItemProperty -LiteralPath $key
        $name = if ($k.PSObject.Properties['DisplayName']) { [string]$k.DisplayName } else { '' }
        $uns = if ($k.PSObject.Properties['UninstallString']) { [string]$k.UninstallString } else { '' }
        $loc = if ($k.PSObject.Properties['InstallLocation']) { [string]$k.InstallLocation } else { '' }
        $uninstExe = Join-Path $instFull 'uninstall.exe'
        $problems = @()
        if ($name -notmatch 'Analytic BREX Layer Evaluator') { $problems += "DisplayName is '$name'" }
        if ($uns -notmatch [regex]::Escape($uninstExe)) { $problems += "UninstallString is '$uns', expected $uninstExe" }
        if ($loc -and ($loc.TrimEnd('\') -ine $instFull)) { $problems += "InstallLocation is '$loc'" }
        if (-not (Test-Path -LiteralPath $uninstExe -PathType Leaf)) { $problems += "uninstall.exe not found: $uninstExe" }
        if ($problems.Count) { Add-Result 'Uninstall entry' 'FAIL' ($problems -join '; ') }
        else { Add-Result 'Uninstall entry' 'PASS' "'$name' -> $uns" }
    }
}

# 6. hashes against SHA256SUMS
if (-not (Test-Path -LiteralPath $SumsPath -PathType Leaf)) {
    Add-Result 'Hashes' 'FAIL' "SHA256SUMS not found: $SumsPath"
} elseif (Test-Path -LiteralPath $instFull -PathType Container) {
    $listed = @{}
    $bad = New-Object System.Collections.Generic.List[string]
    foreach ($line in (Get-Content -LiteralPath $SumsPath)) {
        if (-not $line.Trim()) { continue }
        if ($line -match '^([0-9a-fA-F]{64}) [ *](.+)$') { $listed[$Matches[2]] = $Matches[1].ToLowerInvariant() }
        else { $bad.Add("unreadable SHA256SUMS line: $line") | Out-Null }
    }
    $ok = 0
    foreach ($rel in ($listed.Keys | Sort-Object -CaseSensitive)) {
        $p = Join-Path $instFull ($rel -replace '/', [System.IO.Path]::DirectorySeparatorChar)
        if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { $bad.Add("missing: $rel") | Out-Null; continue }
        $h = Get-Sha256 $p
        if ($h -ne $listed[$rel]) { $bad.Add("changed: $rel (expected $($listed[$rel]), got $h)") | Out-Null } else { $ok++ }
    }
    $extra = @(Get-ChildItem -LiteralPath $instFull -Recurse -Force -File | ForEach-Object { Get-Rel $instFull $_.FullName } | Where-Object {
        (-not $listed.ContainsKey($_)) -and ($_ -ne 'SHA256SUMS') -and ($_ -notmatch '^uninstall\.(exe|dat|msg)$') -and ($_ -ne 'app.ico') -and ($_ -notmatch '^reports/') })
    if ($bad.Count) { Add-Result 'Hashes' 'FAIL' ("$ok of $($listed.Count) match; " + ($bad -join '; ')) }
    else { Add-Result 'Hashes' 'PASS' "$ok of $($listed.Count) files match SHA256SUMS" }
    if ($extra.Count) {
        Add-Result 'Unlisted files' $(if ($AllowExtraFiles) { 'WARN' } else { 'FAIL' }) ($extra -join ', ')
    } else { Add-Result 'Unlisted files' 'PASS' 'none' }
}

# 7. optional CLI
if ($RunCli) {
    $cli = Join-Path $instFull $CliExe
    if (Test-Path -LiteralPath $cli -PathType Leaf) {
        & $cli --help | Out-Null
        Add-Result 'CLI --help' $(if ($LASTEXITCODE -eq 0) { 'PASS' } else { 'FAIL' }) "exit code $LASTEXITCODE"
    } else { Add-Result 'CLI --help' 'FAIL' "not found: $cli" }
}

# report
Write-Host "ABLE 1.0.0 post-install check"
Write-Host "  Install folder: $instFull"
Write-Host "  Log folder    : $LogDir"
Write-Host ""
$results | Format-Table -AutoSize Check, Status, Detail | Out-String -Width 250 | Write-Host
$fails = @($results | Where-Object { $_.Status -eq 'FAIL' }).Count
$warns = @($results | Where-Object { $_.Status -eq 'WARN' }).Count
if ($fails) { Write-Host "RESULT: FAIL ($fails failed, $warns warnings)" -ForegroundColor Red; exit 1 }
Write-Host "RESULT: PASS ($warns warnings)" -ForegroundColor Green
exit 0
