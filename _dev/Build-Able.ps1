# Build-Able.ps1
# Analytic BREX Layer Evaluator (ABLE) 1.0.0 - one-command Windows build for the developer's PC.
# Windows PowerShell 5.1, 64-bit Python 3.13, offline. Does not sign. Does not build the Carbon Black scan ZIP.
#
# Steps:
#   0. Refuse to run unless guides\ matches guides_expected.txt (md5 and sha256)
#   1. PyInstaller: Evaluate.exe (GUI, windowed, one folder, no UPX, app.ico) and
#      Evaluate-cli.exe (console, one file, no UPX, app.ico)
#   2. Assemble source\dist\able\ for Build-AblePackage.ps1 -AppDir
#   3. Build-AblePackage.ps1. The guide PDFs are hash-checked and are not copied into the package.
#   4. ISCC able_1.0.0.iss with the approved concept A setup/app icons -> packaging\Output\setup_able_v1.0.0.exe
#      Optional -UninstIconPass2 adds the six SwapUninstallerIcon defines from
#      packaging\uninstall_icon_pass2.defines.txt (produced by make_patch.py) and requires
#      packaging\uninstall_icon.bin. Without the switch the setup is pass 1 (no uninstall-icon swap).
#
# Layout expected next to this script (C:\Projects\ABLE\_dev):
#   source\              app source, packaging_build\*.spec, and source\icon\app.ico
#   guides\              ABLE_1.0.0_User_Guide.pdf and ABLE_1.0.0_Developer_Guide.pdf
#   guides_expected.txt  expected md5 and sha256 for those two PDFs
#   packaging\           Build-AblePackage.ps1 and able_1.0.0.iss
# Project icons (also required): C:\Projects\ABLE\icon\app.ico and setup.ico

param(
    [switch]$UninstIconPass2
)

$ErrorActionPreference = 'Stop'
$env:PYTHONDONTWRITEBYTECODE = '1'

$DevRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Source = Join-Path $DevRoot 'source'
$Guides = Join-Path $DevRoot 'guides'
$Packaging = Join-Path $DevRoot 'packaging'
$ExpectedFile = Join-Path $DevRoot 'guides_expected.txt'
$ProjectIconDir = Join-Path (Split-Path -Parent $DevRoot) 'icon'

$UgName = 'ABLE_1.0.0_User_Guide.pdf'
$DgName = 'ABLE_1.0.0_Developer_Guide.pdf'
$Ug = Join-Path $Guides $UgName
$Dg = Join-Path $Guides $DgName

$GuiSpec = Join-Path $Source 'packaging_build\Evaluate.spec'
$CliSpec = Join-Path $Source 'packaging_build\Evaluate-cli.spec'
$Dist = Join-Path $Source 'dist'
$Work = Join-Path $Source 'build'
$GuiDist = Join-Path $Dist 'Evaluate'
$CliExe = Join-Path $Dist 'Evaluate-cli.exe'
$AppOut = Join-Path $Dist 'able'

$PackageBuilder = Join-Path $Packaging 'Build-AblePackage.ps1'
$Iss = Join-Path $Packaging 'able_1.0.0.iss'
$Iscc = 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
$AppIco = Join-Path $ProjectIconDir 'app.ico'
$SetupIco = Join-Path $ProjectIconDir 'setup.ico'

function Stop-Able([string]$Message) {
    Write-Host "ERROR: $Message"
    exit 2
}

function Get-HashLower([string]$Path, [string]$Algorithm) {
    return (Get-FileHash -LiteralPath $Path -Algorithm $Algorithm).Hash.ToLowerInvariant()
}

function Test-ExpectedGuides {
    if (-not (Test-Path -LiteralPath $ExpectedFile -PathType Leaf)) {
        Stop-Able "guides_expected.txt not found: $ExpectedFile. This file must list the current cleared guide hashes."
    }
    $rows = @()
    foreach ($raw in Get-Content -LiteralPath $ExpectedFile) {
        $line = $raw.Trim()
        if (-not $line -or $line.StartsWith('#')) { continue }
        $parts = $line -split '\s+'
        if ($parts.Count -lt 3) {
            Stop-Able "guides_expected.txt has a bad line (need md5 sha256 filename): $raw"
        }
        $rows += [pscustomobject]@{ Md5 = $parts[0].ToLowerInvariant(); Sha256 = $parts[1].ToLowerInvariant(); Name = $parts[2] }
    }
    if ($rows.Count -lt 2) {
        Stop-Able "guides_expected.txt must list both guide PDFs."
    }
    foreach ($row in $rows) {
        $path = Join-Path $Guides $row.Name
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            Stop-Able "Guide listed in guides_expected.txt is missing: $path"
        }
        $md5 = Get-HashLower $path 'MD5'
        $sha = Get-HashLower $path 'SHA256'
        if ($md5 -ne $row.Md5 -or $sha -ne $row.Sha256) {
            Stop-Able ("Guide hash mismatch for {0}. Expected md5 {1} sha256 {2}, found md5 {3} sha256 {4}. If Design has issued a new cover pair, update guides_expected.txt after Grok Bot X clears it." -f $row.Name, $row.Md5, $row.Sha256, $md5, $sha)
        }
        Write-Host ("Guide OK  {0}  md5 {1}" -f $row.Name, $md5)
    }
}

function Invoke-Checked([string]$Label, [string]$File, [string[]]$Arguments) {
    Write-Host ""
    Write-Host "=== $Label ==="
    & $File @Arguments
    if ($LASTEXITCODE -ne 0) {
        Stop-Able "$Label failed with exit code $LASTEXITCODE"
    }
}

foreach ($need in @(
    @{ Path = $Source; Kind = 'folder'; Name = 'source' },
    @{ Path = $Guides; Kind = 'folder'; Name = 'guides' },
    @{ Path = $Packaging; Kind = 'folder'; Name = 'packaging' },
    @{ Path = $Ug; Kind = 'file'; Name = $UgName },
    @{ Path = $Dg; Kind = 'file'; Name = $DgName },
    @{ Path = $ExpectedFile; Kind = 'file'; Name = 'guides_expected.txt' },
    @{ Path = $GuiSpec; Kind = 'file'; Name = 'Evaluate.spec' },
    @{ Path = $CliSpec; Kind = 'file'; Name = 'Evaluate-cli.spec' },
    @{ Path = $PackageBuilder; Kind = 'file'; Name = 'Build-AblePackage.ps1' },
    @{ Path = $Iss; Kind = 'file'; Name = 'able_1.0.0.iss' },
    @{ Path = $Iscc; Kind = 'file'; Name = 'ISCC.exe' },
    @{ Path = $AppIco; Kind = 'file'; Name = 'app.ico' },
    @{ Path = $SetupIco; Kind = 'file'; Name = 'setup.ico' }
)) {
    $ok = if ($need.Kind -eq 'folder') {
        Test-Path -LiteralPath $need.Path -PathType Container
    } else {
        Test-Path -LiteralPath $need.Path -PathType Leaf
    }
    if (-not $ok) { Stop-Able "$($need.Name) not found: $($need.Path)" }
}

$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { Stop-Able 'py launcher not found. 64-bit Python 3.13 is required.' }

Write-Host "ABLE 1.0.0 build"
Write-Host "  Dev root   : $DevRoot"
Write-Host "  Source     : $Source"
Write-Host "  Guides     : $Guides"
Write-Host "  Packaging  : $Packaging"
Write-Host "  Icons      : $ProjectIconDir"

Test-ExpectedGuides

Invoke-Checked 'PyInstaller GUI (Evaluate)' 'py' @(
    '-3.13', '-B', '-m', 'PyInstaller', '--noconfirm',
    '--distpath', $Dist, '--workpath', $Work, $GuiSpec
)
Invoke-Checked 'PyInstaller CLI (Evaluate-cli)' 'py' @(
    '-3.13', '-B', '-m', 'PyInstaller', '--noconfirm',
    '--distpath', $Dist, '--workpath', $Work, $CliSpec
)

$GuiExe = Join-Path $GuiDist 'Evaluate.exe'
if (-not (Test-Path -LiteralPath $GuiExe -PathType Leaf)) { Stop-Able "GUI exe not found: $GuiExe" }
if (-not (Test-Path -LiteralPath $CliExe -PathType Leaf)) { Stop-Able "CLI exe not found: $CliExe" }

if (Test-Path -LiteralPath $AppOut) {
    $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
    $aside = Join-Path $Dist ("_prev_able_" + $stamp)
    Move-Item -LiteralPath $AppOut -Destination $aside
    Write-Host "Moved previous assembled app folder to $aside"
}
[void][System.IO.Directory]::CreateDirectory($AppOut)

Get-ChildItem -LiteralPath $GuiDist -Force | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $AppOut $_.Name) -Recurse -Force
}
Copy-Item -LiteralPath $CliExe -Destination (Join-Path $AppOut 'Evaluate-cli.exe') -Force
# Version stamp (RELEASE.json) travels with the app folder, so SHA256SUMS and the installer include it.
$stampSrc = Join-Path $DevRoot 'RELEASE.json'
if (Test-Path -LiteralPath $stampSrc -PathType Leaf) { Copy-Item -LiteralPath $stampSrc -Destination (Join-Path $AppOut 'RELEASE.json') -Force }

foreach ($data in @('fonts', 'builtin', 'schemas')) {
    $from = Join-Path $Source $data
    $to = Join-Path $AppOut $data
    if ($data -eq 'builtin' -and -not (Test-Path -LiteralPath $from -PathType Container)) {
        # Shipped BREX files live here; Build-AblePackage.ps1 also accepts this layout.
        $from = Join-Path $Source '_internal\builtin'
        $to = Join-Path $AppOut '_internal\builtin'
    }
    if (-not (Test-Path -LiteralPath $from -PathType Container)) {
        Stop-Able "$data folder not found in source: $from"
    }
    if (Test-Path -LiteralPath $to) { continue }
    $parent = Split-Path -Parent $to
    if (-not (Test-Path -LiteralPath $parent)) { [void][System.IO.Directory]::CreateDirectory($parent) }
    Copy-Item -LiteralPath $from -Destination $to -Recurse -Force
}

foreach ($needName in @('Evaluate.exe', 'Evaluate-cli.exe')) {
    $p = Join-Path $AppOut $needName
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { Stop-Able "$needName missing from assembled folder $AppOut" }
}
foreach ($data in @('fonts', 'schemas')) {
    $p = Join-Path $AppOut $data
    if (-not (Test-Path -LiteralPath $p -PathType Container)) { Stop-Able "$data\ missing from assembled folder $AppOut" }
}
$builtinOut = Join-Path $AppOut 'builtin'
$builtinInternal = Join-Path $AppOut '_internal\builtin'
if (-not (Test-Path -LiteralPath $builtinOut -PathType Container) -and -not (Test-Path -LiteralPath $builtinInternal -PathType Container)) {
    Stop-Able "builtin\ missing from assembled folder $AppOut (looked in builtin and _internal\builtin)"
}
$bakedZip = @(Get-ChildItem -LiteralPath $AppOut -Recurse -Force -File -Filter 'baked-in-brex.zip' -ErrorAction SilentlyContinue)
if ($bakedZip.Count) {
    Stop-Able ("baked-in-brex.zip is not part of the build: " + (($bakedZip | ForEach-Object { $_.FullName }) -join ', '))
}

Write-Host ""
Write-Host "Assembled app folder: $AppOut"

$pkg = Join-Path $Packaging 'able_v1.0.0'
if (Test-Path -LiteralPath $pkg) {
    Stop-Able "Package folder already exists: $pkg. It was not replaced. Move it aside, then run this script again."
}

Push-Location -LiteralPath $Packaging
try {
    Write-Host ""
    Write-Host "=== Build-AblePackage.ps1 ==="
    & $PackageBuilder -AppDir $AppOut -UserGuide $Ug -DeveloperGuide $Dg -OutputRoot $Packaging
    if ($LASTEXITCODE -ne 0) { Stop-Able "Build-AblePackage.ps1 failed with exit code $LASTEXITCODE" }

    $isccArgs = @(
        '/DRequireIcons=1',
        ('/DAppIcon=' + $AppIco),
        ('/DSetupIcon=' + $SetupIco)
    )
    if ($UninstIconPass2) {
        $defsFile = Join-Path $Packaging 'uninstall_icon_pass2.defines.txt'
        $binFile = Join-Path $Packaging 'uninstall_icon.bin'
        if (-not (Test-Path -LiteralPath $defsFile -PathType Leaf)) {
            Stop-Able "Pass-2 defines file not found: $defsFile"
        }
        if (-not (Test-Path -LiteralPath $binFile -PathType Leaf)) {
            Stop-Able "uninstall_icon.bin not found: $binFile"
        }
        $wanted = @('UninstBaseSha', 'UninstIconSha', 'UnHLen', 'UnR0', 'UnRsLen', 'UnOv')
        $defs = @{}
        foreach ($raw in Get-Content -LiteralPath $defsFile) {
            $line = $raw.Trim()
            if (-not $line -or $line.StartsWith('#')) { continue }
            $eq = $line.IndexOf('=')
            if ($eq -lt 1) { Stop-Able "Bad defines line: $raw" }
            $defs[$line.Substring(0, $eq).Trim()] = $line.Substring($eq + 1).Trim()
        }
        foreach ($name in $wanted) {
            if (-not $defs.ContainsKey($name) -or -not $defs[$name]) {
                Stop-Able "Defines file is missing $name"
            }
            $isccArgs += ('/D' + $name + '=' + $defs[$name])
        }
        Write-Host "Uninstall-icon pass 2 defines loaded from $defsFile"
    }
    $isccArgs += $Iss
    $setupOut = Join-Path $Packaging 'Output'
    if (Test-Path -LiteralPath $setupOut -PathType Container) {
        Get-ChildItem -LiteralPath $setupOut -File | Where-Object { $_.Name -like 'setup_able_v1.0.0*.bin' } | ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force
        }
    }
    Invoke-Checked 'ISCC able_1.0.0.iss' $Iscc $isccArgs
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "Done. Setup: $(Join-Path $Packaging 'Output\setup_able_v1.0.0.exe')"
Write-Host "Package: $pkg"
Write-Host "Carbon Black scan ZIP was not built."
exit 0
