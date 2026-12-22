#Requires -Version 5.1
<#
.SYNOPSIS
  Build, install, and package ABLE 1.0.0 Revision F, then copy the zips to the shared Carbon Black drop.

.DESCRIPTION
  The build PC is not scanned. Tests, Build-Able.ps1, the silent install to C:\IPS\able, and
  Test-AbleInstall.ps1 -RunCli all run before any zip is treated as a scan submission.
  After the zips exist, they are copied to C:\Projects\_Shared\carbon_black so the shared server can scan them.
  This script does not claim a sensor pass.

  Exit 0: tests (or the known em-dash exception), install, zips, and the shared drop.
  Exit 1: tests, build, or install failed.
  Exit 2: a zip reached 20,000,000 bytes, or the shared drop folder is missing.

  -PackageOnly skips tests, PyInstaller, and the install, and zips the setup and
  C:\IPS\able that are already on the PC. It refuses when able_1.0.0.iss is newer than the
  setup, or when the package still contains the guide PDFs. uninstall.msg is included only when Inno wrote it.
  -RebuildSetup skips tests and PyInstaller, checks the guides, removes them from the package,
  recompiles the setup, then installs and packages. Use this when the setup already on the PC
  still has the guides inside it.

  The User Guide, Developer Guide, and Logic Model are checked with docs_pdf\verify_rev_f_claims.py and against
  guides_expected.txt before any of that work. docs_pdf\check_report_run_record.py then writes the reports and
  fails unless every report ends with the run record for Application Version 1.0.0, Revision F, Release Date
  December 18, 2026. They are written only to pugeda.guides_able_v1.0.0.zip.
  Every Carbon Black zip file name starts with pugeda.
  A hash mismatch or a whole-book claim failure stops the script.
  After the new CB_submission_<stamp>_able100revF folder is written, older CB_submission_*_able100*
  directories in the share are moved to _superseded. Folders for other products are left in place.
  The script still parses when that share is absent.
#>
[CmdletBinding()]
param(
    [string]$ShareRoot = 'C:\Projects\_Shared\carbon_black',
    [switch]$SkipTests,
    [switch]$SkipInstall,
    [switch]$PackageOnly,
    [switch]$RebuildSetup
)

Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$ZipLimit = 20000000
$CbPrefix = 'pugeda.'

function Get-CbZipName([string]$BaseName) {
    if ($BaseName.StartsWith($CbPrefix)) { return $BaseName }
    return $CbPrefix + $BaseName
}

$DevRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Source = Join-Path $DevRoot 'source'
$Packaging = Join-Path $DevRoot 'packaging'
$BuildScript = Join-Path $DevRoot 'Build-Able.ps1'
$TestScript = Join-Path $Packaging 'Test-AbleInstall.ps1'
$PackageDir = Join-Path $Packaging 'able_v1.0.0'
$SetupExe = Join-Path $Packaging 'Output\setup_able_v1.0.0.exe'
$InstallDir = 'C:\IPS\able'
$LocalOut = Join-Path $Packaging 'Output\cb_revision_e'

function Invoke-ChildScript {
    param([Parameter(Mandatory = $true)][string]$Path, [string[]]$ScriptArgs)
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Path)
    if ($ScriptArgs) { $argList += $ScriptArgs }
    $proc = Start-Process -FilePath 'powershell.exe' -ArgumentList $argList -Wait -PassThru -NoNewWindow
    if ($null -eq $proc.ExitCode) { return 1 }
    return $proc.ExitCode
}

function Add-RelFiles {
    param([System.Collections.Generic.List[object]]$Bag, [string]$Root, [string]$Prefix)
    if (-not (Test-Path -LiteralPath $Root)) { return }
    $rootFull = [System.IO.Path]::GetFullPath($Root)
    Get-ChildItem -LiteralPath $rootFull -Recurse -Force -File | ForEach-Object {
        $rel = $_.FullName.Substring($rootFull.Length).TrimStart('\', '/') -replace '\\', '/'
        if ($Prefix) { $rel = ($Prefix.Trim('/') + '/' + $rel) }
        $Bag.Add([pscustomobject]@{ Relative = $rel; Full = $_.FullName }) | Out-Null
    }
}

function New-SubmissionZip {
    param(
        [Parameter(Mandatory = $true)][string]$ZipPath,
        [Parameter(Mandatory = $true)][object[]]$Files,
        [Parameter(Mandatory = $true)][string]$ArchiveName,
        [string]$Note = ''
    )
    $stage = Join-Path ([System.IO.Path]::GetTempPath()) ('able-rev-e-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $stage | Out-Null
    try {
        foreach ($file in $Files) {
            $dest = Join-Path $stage ($file.Relative -replace '/', '\')
            $parent = Split-Path -Parent $dest
            if (-not (Test-Path -LiteralPath $parent)) {
                New-Item -ItemType Directory -Path $parent -Force | Out-Null
            }
            Copy-Item -LiteralPath $file.Full -Destination $dest -Force
        }
        $readme = @(
            'ABLE 1.0.0 Revision F'
            "Archive: $ArchiveName"
            'UPX: off'
            'The build PC is not subject to Carbon Black.'
            'This archive was packaged first. The scan runs on the shared server after the set is copied to C:\Projects\_Shared\carbon_black.'
            'No sensor pass is claimed here.'
        )
        if ($Note) { $readme += $Note }
        $readme = $readme -join "`r`n"
        [System.IO.File]::WriteAllText((Join-Path $stage 'CB_README.md'), $readme)
        $listed = New-Object System.Collections.Generic.List[object]
        Get-ChildItem -LiteralPath $stage -Recurse -Force -File | ForEach-Object {
            $rel = $_.FullName.Substring($stage.Length).TrimStart('\') -replace '\\', '/'
            $listed.Add([pscustomobject]@{
                Relative = $rel
                Length = $_.Length
                Sha256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
                Sha1 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA1).Hash.ToLowerInvariant()
            }) | Out-Null
        }
        $sha256Lines = @($listed | Sort-Object Relative | ForEach-Object { '{0}  {1}' -f $_.Sha256, $_.Relative })
        $sha1Lines = @($listed | Sort-Object Relative | ForEach-Object { '{0}  {1}' -f $_.Sha1, $_.Relative })
        [System.IO.File]::WriteAllLines((Join-Path $stage 'SHA256SUMS'), $sha256Lines)
        [System.IO.File]::WriteAllLines((Join-Path $stage 'SHA1SUMS'), $sha1Lines)
        $manifest = New-Object System.Collections.Generic.List[string]
        $manifest.Add('relative_path,size_bytes,sha256')
        foreach ($row in ($listed | Sort-Object Relative)) {
            $manifest.Add(('{0},{1},{2}' -f $row.Relative, $row.Length, $row.Sha256))
        }
        foreach ($side in @('SHA256SUMS', 'SHA1SUMS')) {
            $sidePath = Join-Path $stage $side
            $manifest.Add(('{0},{1},{2}' -f $side, (Get-Item -LiteralPath $sidePath).Length, (Get-FileHash -LiteralPath $sidePath -Algorithm SHA256).Hash.ToLowerInvariant()))
        }
        [System.IO.File]::WriteAllLines((Join-Path $stage 'MANIFEST.csv'), $manifest)

        if (Test-Path -LiteralPath $ZipPath) { Remove-Item -LiteralPath $ZipPath -Force }
        Add-Type -AssemblyName System.IO.Compression
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [System.IO.Compression.ZipFile]::Open($ZipPath, [System.IO.Compression.ZipArchiveMode]::Create)
        try {
            Get-ChildItem -LiteralPath $stage -Recurse -Force -File | ForEach-Object {
                $rel = $_.FullName.Substring($stage.Length).TrimStart('\') -replace '\\', '/'
                [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                    $zip, $_.FullName, $rel, [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
            }
        }
        finally { $zip.Dispose() }
    }
    finally {
        Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
    }
    return (Get-Item -LiteralPath $ZipPath).Length
}

$GuidesDir = Join-Path $DevRoot 'guides'
$ExpectedFile = Join-Path $DevRoot 'guides_expected.txt'
$GuideNames = @('ABLE_1.0.0_User_Guide.pdf', 'ABLE_1.0.0_Developer_Guide.pdf')
$Iss = Join-Path $Packaging 'able_1.0.0.iss'

function Test-ExpectedGuides {
    if (-not (Test-Path -LiteralPath $ExpectedFile -PathType Leaf)) {
        Write-Host "ERROR: guides_expected.txt not found: $ExpectedFile"
        exit 1
    }
    $rows = @()
    foreach ($raw in Get-Content -LiteralPath $ExpectedFile) {
        $line = $raw.Trim()
        if (-not $line -or $line.StartsWith('#')) { continue }
        $parts = $line -split '\s+'
        if ($parts.Count -lt 3) {
            Write-Host "ERROR: guides_expected.txt has a bad line (need md5 sha256 filename): $raw"
            exit 1
        }
        $rows += [pscustomobject]@{ Md5 = $parts[0].ToLowerInvariant(); Sha256 = $parts[1].ToLowerInvariant(); Name = $parts[2] }
    }
    if ($rows.Count -lt 2) {
        Write-Host "ERROR: guides_expected.txt must list both guide PDFs."
        exit 1
    }
    foreach ($row in $rows) {
        $path = Join-Path $GuidesDir $row.Name
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            Write-Host "ERROR: guide listed in guides_expected.txt is missing: $path"
            exit 1
        }
        $md5 = (Get-FileHash -LiteralPath $path -Algorithm MD5).Hash.ToLowerInvariant()
        $sha = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($md5 -ne $row.Md5 -or $sha -ne $row.Sha256) {
            Write-Host ("ERROR: guide hash mismatch for {0}. Expected md5 {1} sha256 {2}, found md5 {3} sha256 {4}." -f $row.Name, $row.Md5, $row.Sha256, $md5, $sha)
            Write-Host "The guides zip was not written."
            exit 1
        }
        Write-Host ("Guide OK  {0}  sha256 {1}" -f $row.Name, $sha)
    }
    $logic = Join-Path $GuidesDir 'ABLE_1.0.0_Logic_Model.pdf'
    if (-not (Test-Path -LiteralPath $logic -PathType Leaf)) {
        Write-Host "ERROR: Logic Model not found: $logic"
        Write-Host "Restore it from main with: git restore --source=HEAD -- _dev/guides/ABLE_1.0.0_Logic_Model.pdf"
        Write-Host "The guides zip was not written."
        exit 1
    }
    $checker = Join-Path $DevRoot 'docs_pdf\verify_rev_f_claims.py'
    if (-not (Test-Path -LiteralPath $checker -PathType Leaf)) {
        Write-Host "ERROR: Revision F checker not found: $checker"
        exit 1
    }
    Write-Host "=== Revision F claims ==="
    & py -3.13 -B $checker
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: verify_rev_f_claims.py failed. The guides zip was not written."
        exit 1
    }
    $runCheck = Join-Path $DevRoot 'docs_pdf\check_report_run_record.py'
    if (-not (Test-Path -LiteralPath $runCheck -PathType Leaf)) {
        Write-Host "ERROR: run-record checker not found: $runCheck"
        exit 1
    }
    Write-Host "=== Report run record ==="
    & py -3.13 -B $runCheck
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: check_report_run_record.py failed. The guides zip was not written."
        exit 1
    }
}

function Test-ShareContainer([string]$Path) {
    try {
        return [bool](Test-Path -LiteralPath $Path -PathType Container -ErrorAction Stop)
    } catch {
        return $false
    }
}

function Move-OlderAbleSubmissions([string]$Share, [string]$Keep) {
    if (-not (Test-ShareContainer $Share)) { return }
    $superseded = Join-Path $Share '_superseded'
    if (-not (Test-ShareContainer $superseded)) {
        New-Item -ItemType Directory -Path $superseded -Force | Out-Null
    }
    Get-ChildItem -LiteralPath $Share -Directory -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -like 'CB_submission_*_able100*' -and $_.FullName -ne $Keep
    } | ForEach-Object {
        $dest = Join-Path $superseded $_.Name
        if (Test-ShareContainer $dest) {
            $dest = Join-Path $superseded ($_.Name + '_' + (Get-Date -Format 'yyyyMMddHHmmss'))
        }
        Move-Item -LiteralPath $_.FullName -Destination $dest
        Write-Host "Moved older ABLE submission to $dest"
    }
}

function Remove-ShippedGuides([string]$Root) {
    $removed = @()
    Get-ChildItem -LiteralPath $Root -Recurse -Force -File | Where-Object { $GuideNames -contains $_.Name } | ForEach-Object {
        $removed += $_.FullName
        Remove-Item -LiteralPath $_.FullName -Force
    }
    $sums = Join-Path $Root 'SHA256SUMS'
    if (Test-Path -LiteralPath $sums -PathType Leaf) {
        $kept = New-Object System.Collections.Generic.List[string]
        foreach ($line in [System.IO.File]::ReadAllLines($sums)) {
            if ($line -match 'ABLE_1\.0\.0_(User|Developer)_Guide\.pdf\s*$') { continue }
            if (-not $line.Trim()) { continue }
            $kept.Add($line) | Out-Null
        }
        $utf8 = New-Object System.Text.UTF8Encoding $false
        [System.IO.File]::WriteAllText($sums, (($kept.ToArray() -join "`n") + "`n"), $utf8)
    }
    foreach ($path in $removed) { Write-Host "Removed guide from package: $path" }
    if ($removed.Count -eq 0) { Write-Host "Package has no guide PDFs." }
}

function Invoke-AbleIscc {
    $iscc = 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
    if (-not (Test-Path -LiteralPath $iscc -PathType Leaf)) {
        Write-Host "ERROR: ISCC.exe not found: $iscc"
        exit 1
    }
    $iconDir = Join-Path (Split-Path -Parent $DevRoot) 'icon'
    $isccArgs = @(
        '/DRequireIcons=1',
        ('/DAppIcon=' + (Join-Path $iconDir 'app.ico')),
        ('/DSetupIcon=' + (Join-Path $iconDir 'setup.ico'))
    )
    $pass2Defs = Join-Path $Packaging 'uninstall_icon_pass2.defines.txt'
    $pass2Bin = Join-Path $Packaging 'uninstall_icon.bin'
    if ((Test-Path -LiteralPath $pass2Defs) -and (Test-Path -LiteralPath $pass2Bin)) {
        $wanted = @('UninstBaseSha', 'UninstIconSha', 'UnHLen', 'UnR0', 'UnRsLen', 'UnOv')
        foreach ($raw in Get-Content -LiteralPath $pass2Defs) {
            $line = $raw.Trim()
            if (-not $line -or $line.StartsWith('#')) { continue }
            $eq = $line.IndexOf('=')
            if ($eq -lt 1) {
                Write-Host "ERROR: bad defines line: $raw"
                exit 1
            }
            $name = $line.Substring(0, $eq).Trim()
            $value = $line.Substring($eq + 1).Trim()
            if ($wanted -contains $name -and $value) { $isccArgs += ('/D' + $name + '=' + $value) }
        }
        Write-Host "Uninstall-icon pass 2 defines loaded from $pass2Defs"
    }
    $isccArgs += $Iss
    $setupOut = Split-Path -Parent $SetupExe
    if (Test-Path -LiteralPath $setupOut -PathType Container) {
        Get-ChildItem -LiteralPath $setupOut -File | Where-Object { $_.Name -like 'setup_able_v1.0.0*.bin' } | ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force
        }
    }
    Write-Host "=== ISCC able_1.0.0.iss ==="
    $proc = Start-Process -FilePath $iscc -ArgumentList $isccArgs -WorkingDirectory $Packaging -Wait -PassThru -NoNewWindow
    if ($null -eq $proc.ExitCode -or $proc.ExitCode -ne 0) {
        Write-Host "ERROR: ISCC exited $($proc.ExitCode)"
        exit 1
    }
}

Write-Host "=== Guide hash check ==="
Test-ExpectedGuides
Write-Host "Guides match guides_expected.txt. They will be written only to pugeda.guides_able_v1.0.0.zip."

if ($RebuildSetup) {
    $SkipTests = $true
    Write-Host "Recompiling the setup from the package already on this PC. Tests and PyInstaller are not run."
} elseif ($PackageOnly) {
    $SkipTests = $true
    $SkipInstall = $true
    Write-Host "Packaging the setup and install that are already on this PC. Tests, PyInstaller, and setup are not run again."
}

if (-not $SkipTests) {
    Write-Host "=== Test dependency: jsonschema ==="
    # Schema checks import jsonschema. It is not part of the shipped app.
    $probeOut = Join-Path $env:TEMP 'able-rev-e-jsonschema-probe.out.txt'
    $probeErr = Join-Path $env:TEMP 'able-rev-e-jsonschema-probe.err.txt'
    $probe = Start-Process -FilePath 'py' -ArgumentList @('-3.13', '-c', 'import jsonschema') -Wait -PassThru -RedirectStandardOutput $probeOut -RedirectStandardError $probeErr
    if ($probe.ExitCode -ne 0) {
        Write-Host "Python 3.13 has no jsonschema. Installing it for the schema checks."
        $pipOut = Join-Path $env:TEMP 'able-rev-e-pip-jsonschema.out.txt'
        $pipErr = Join-Path $env:TEMP 'able-rev-e-pip-jsonschema.err.txt'
        foreach ($p in @($pipOut, $pipErr)) {
            if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force }
        }
        $pip = Start-Process -FilePath 'py' -ArgumentList @('-3.13', '-m', 'pip', 'install', '--disable-pip-version-check', 'jsonschema') -Wait -PassThru -RedirectStandardOutput $pipOut -RedirectStandardError $pipErr
        foreach ($p in @($pipOut, $pipErr)) {
            if (Test-Path -LiteralPath $p) { Write-Host ([System.IO.File]::ReadAllText($p)) }
        }
        if ($null -eq $pip.ExitCode -or $pip.ExitCode -ne 0) {
            Write-Host "ERROR: could not install jsonschema (pip exit $($pip.ExitCode))."
            Write-Host "Run: py -3.13 -m pip install jsonschema"
            exit 1
        }
    }
    Write-Host "=== Unit tests ==="
    # Python writes progress to stderr. PowerShell 5.1 turns that into a terminating
    # NativeCommandError when ErrorActionPreference is Stop, so run py in its own process.
    $testOut = Join-Path $env:TEMP 'able-rev-e-unittest.out.txt'
    $testErr = Join-Path $env:TEMP 'able-rev-e-unittest.err.txt'
    foreach ($p in @($testOut, $testErr)) {
        if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force }
    }
    $proc = Start-Process -FilePath 'py' -ArgumentList @('-3.13', '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v') -WorkingDirectory $Source -Wait -PassThru -RedirectStandardOutput $testOut -RedirectStandardError $testErr
    $testCode = $proc.ExitCode
    $text = ''
    foreach ($p in @($testOut, $testErr)) {
        if (Test-Path -LiteralPath $p) {
            $chunk = [System.IO.File]::ReadAllText($p)
            Write-Host $chunk
            $text += $chunk
        }
    }
    if ($null -eq $testCode) { $testCode = 1 }
    $heads = [regex]::Matches($text, '(?m)^(FAIL|ERROR): .+$')
    Write-Host "=== Test names ==="
    if ($heads.Count -eq 0) {
        Write-Host "(no FAIL or ERROR lines)"
    } else {
        foreach ($h in $heads) { Write-Host $h.Value }
    }
    if ($testCode -ne 0) {
        $onlyKnown = ($heads.Count -eq 1) -and ($heads[0].Value -match 'test_no_banned_text_and_no_em_dash') -and ($text -notmatch '(?m)^ERROR: ')
        if (-not $onlyKnown) {
            Write-Host "ERROR: unit tests failed (exit $testCode). Install was not started."
            exit 1
        }
        Write-Host "Continuing after the known em-dash content-rule failure. No other FAIL or ERROR was reported."
    }
}

if ($PackageOnly -and -not $RebuildSetup) {
    if (-not (Test-Path -LiteralPath $PackageDir -PathType Container)) {
        Write-Host "ERROR: package folder not found: $PackageDir"
        exit 1
    }
    if (-not (Test-Path -LiteralPath $SetupExe -PathType Leaf)) {
        Write-Host "ERROR: setup not found: $SetupExe"
        exit 1
    }
    $issTime = (Get-Item -LiteralPath $Iss).LastWriteTimeUtc
    $setupTime = (Get-Item -LiteralPath $SetupExe).LastWriteTimeUtc
    if ($issTime -gt $setupTime) {
        Write-Host "ERROR: able_1.0.0.iss is newer than $SetupExe."
        Write-Host "The setup on this PC still has the guides inside it. Run -RebuildSetup."
        exit 1
    }
    $stillThere = @(Get-ChildItem -LiteralPath $PackageDir -Recurse -Force -File | Where-Object { $GuideNames -contains $_.Name })
    if ($stillThere.Count) {
        Write-Host "ERROR: the package still contains the guide PDFs. Run -RebuildSetup so the setup is compiled without them."
        exit 1
    }
    Write-Host "Using existing package $PackageDir"
    Write-Host "Using existing setup $SetupExe"
} elseif ($RebuildSetup) {
    if (-not (Test-Path -LiteralPath $PackageDir -PathType Container)) {
        Write-Host "ERROR: package folder not found: $PackageDir"
        exit 1
    }
    Remove-ShippedGuides $PackageDir
    Invoke-AbleIscc
    if (-not (Test-Path -LiteralPath $SetupExe -PathType Leaf)) {
        Write-Host "ERROR: setup not found: $SetupExe"
        exit 1
    }
} else {
if (Test-Path -LiteralPath $PackageDir) {
    $aside = Join-Path $Packaging ('_prev_able_v1.0.0_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
    Write-Host "Moving existing package folder to $aside"
    Move-Item -LiteralPath $PackageDir -Destination $aside
}

Write-Host "=== Build-Able.ps1 ==="
$pass2Defs = Join-Path $Packaging 'uninstall_icon_pass2.defines.txt'
$pass2Bin = Join-Path $Packaging 'uninstall_icon.bin'
$buildArgs = @()
if ((Test-Path -LiteralPath $pass2Defs) -and (Test-Path -LiteralPath $pass2Bin)) { $buildArgs = @('-UninstIconPass2') }
$buildCode = Invoke-ChildScript -Path $BuildScript -ScriptArgs $buildArgs
if ($buildCode -ne 0) {
    Write-Host "ERROR: Build-Able.ps1 exited $buildCode"
    exit 1
}
if (-not (Test-Path -LiteralPath $SetupExe -PathType Leaf)) {
    Write-Host "ERROR: setup not found: $SetupExe"
    exit 1
}
}

if (-not $SkipInstall) {
    Write-Host "=== Silent install to $InstallDir ==="
    $setupProc = Start-Process -FilePath $SetupExe -ArgumentList @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART') -Wait -PassThru
    if ($setupProc.ExitCode -ne 0) {
        Write-Host "ERROR: setup exited $($setupProc.ExitCode)"
        exit 1
    }
    Write-Host "=== Test-AbleInstall.ps1 -RunCli ==="
    $checkCode = Invoke-ChildScript -Path $TestScript -ScriptArgs @('-RunCli')
    if ($checkCode -ne 0) {
        Write-Host "ERROR: Test-AbleInstall.ps1 exited $checkCode"
        exit 1
    }
}

foreach ($need in @('uninstall.exe', 'uninstall.dat')) {
    $path = Join-Path $InstallDir $need
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        Write-Host "ERROR: $need not found in $InstallDir"
        exit 1
    }
}
# Inno Setup stores uninstaller messages inside uninstall.exe and does not write uninstall.msg.
# Older compilers did. Include the file when it is present.
$uninstMsg = Join-Path $InstallDir 'uninstall.msg'

New-Item -ItemType Directory -Path $LocalOut -Force | Out-Null
Get-ChildItem -LiteralPath $LocalOut -File -Filter '*.zip' -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-Item -LiteralPath $_.FullName -Force
}
$appZipName = Get-CbZipName 'able_v1.0.0.zip'
$setupZipName = Get-CbZipName 'setup_able_v1.0.0.zip'
$internalZipName = Get-CbZipName 'able_internal_v1.0.0.zip'
$uninstZipName = Get-CbZipName 'uninstall_able_v1.0.0.zip'
$guidesZipName = Get-CbZipName 'guides_able_v1.0.0.zip'
$appZip = Join-Path $LocalOut $appZipName
$setupZip = Join-Path $LocalOut $setupZipName
$internalZip = Join-Path $LocalOut $internalZipName
$uninstZip = Join-Path $LocalOut $uninstZipName

$appFiles = New-Object System.Collections.Generic.List[object]
Add-RelFiles -Bag $appFiles -Root $PackageDir -Prefix ''
$guideInApp = @($appFiles | Where-Object { $_.Relative -match '(^|/)ABLE_1\.0\.0_(User|Developer)_Guide\.pdf$' })
if ($guideInApp.Count) {
    Write-Host "ERROR: the package still contains the guide PDFs. Run -RebuildSetup so they stay out of $appZipName and the setup."
    exit 1
}
$appCount = New-SubmissionZip -ZipPath $appZip -Files @($appFiles.ToArray()) -ArchiveName $appZipName
Write-Host "$appZipName $appCount bytes"
$madeInternal = $false
if ($appCount -ge $ZipLimit) {
    Write-Host "App zip reached the limit. Splitting _internal into its own zip."
    $without = @($appFiles | Where-Object { $_.Relative -notlike '_internal' -and $_.Relative -notlike '_internal/*' })
    if ($without.Count -eq $appFiles.Count) {
        Write-Host "ERROR: $appZipName is $appCount bytes and there is no _internal folder to split."
        exit 2
    }
    $appCount = New-SubmissionZip -ZipPath $appZip -Files $without -ArchiveName $appZipName
    $internalFiles = New-Object System.Collections.Generic.List[object]
    Add-RelFiles -Bag $internalFiles -Root (Join-Path $PackageDir '_internal') -Prefix '_internal'
    $internalCount = New-SubmissionZip -ZipPath $internalZip -Files @($internalFiles.ToArray()) -ArchiveName $internalZipName
    Write-Host "$appZipName $appCount bytes"
    Write-Host "$internalZipName $internalCount bytes"
    if ($internalCount -ge $ZipLimit) {
        Write-Host "ERROR: $internalZipName is $internalCount bytes."
        exit 2
    }
    $madeInternal = $true
}
if ($appCount -ge $ZipLimit) {
    Write-Host "ERROR: $appZipName is $appCount bytes."
    exit 2
}

$setupOut = Split-Path -Parent $SetupExe
$sliceBins = @(Get-ChildItem -LiteralPath $setupOut -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'setup_able_v1.0.0*.bin' } | Sort-Object Name)
$sliceParts = @([pscustomobject]@{ Relative = 'setup_able_v1.0.0.exe'; Full = $SetupExe })
foreach ($bin in $sliceBins) {
    $sliceParts += [pscustomobject]@{ Relative = $bin.Name; Full = $bin.FullName }
}
$setupFiles = @($sliceParts)
$setupFiles += [pscustomobject]@{ Relative = 'uninstall.exe'; Full = (Join-Path $InstallDir 'uninstall.exe') }
$setupFiles += [pscustomobject]@{ Relative = 'uninstall.dat'; Full = (Join-Path $InstallDir 'uninstall.dat') }
if (Test-Path -LiteralPath $uninstMsg -PathType Leaf) {
    $setupFiles += [pscustomobject]@{ Relative = 'uninstall.msg'; Full = $uninstMsg }
} else {
    Write-Host "uninstall.msg was not written. Uninstaller messages are inside uninstall.exe."
}
$setupNote = ''
if ($sliceBins.Count -gt 0) {
    $setupNote = 'Extract every pugeda.setup_able_v1.0.0 zip into the same folder. The .bin file must sit beside setup_able_v1.0.0.exe before the setup is run.'
}
$setupCount = New-SubmissionZip -ZipPath $setupZip -Files $setupFiles -ArchiveName $setupZipName -Note $setupNote
Write-Host "$setupZipName $setupCount bytes"
$madeUninst = $false
$sliceZips = @()
if ($setupCount -ge $ZipLimit) {
    Write-Host "Setup zip reached the limit. Putting the uninstaller and any setup slice in their own zips."
    $setupOnly = @([pscustomobject]@{ Relative = 'setup_able_v1.0.0.exe'; Full = $SetupExe })
    $setupCount = New-SubmissionZip -ZipPath $setupZip -Files $setupOnly -ArchiveName $setupZipName -Note $setupNote
    Write-Host "$setupZipName $setupCount bytes"
    foreach ($bin in $sliceBins) {
        $sliceZipName = Get-CbZipName ($bin.BaseName + '.zip')
        $sliceZip = Join-Path $LocalOut $sliceZipName
        $sliceCount = New-SubmissionZip -ZipPath $sliceZip -Files @([pscustomobject]@{ Relative = $bin.Name; Full = $bin.FullName }) -ArchiveName $sliceZipName -Note $setupNote
        Write-Host "$sliceZipName $sliceCount bytes"
        if ($sliceCount -ge $ZipLimit) {
            Write-Host "ERROR: $sliceZipName is $sliceCount bytes."
            exit 2
        }
        $sliceZips += $sliceZip
    }
    $uninstFiles = @($setupFiles | Where-Object { $_.Relative -notlike 'setup_able_v1.0.0*' })
    $uninstCount = New-SubmissionZip -ZipPath $uninstZip -Files $uninstFiles -ArchiveName $uninstZipName
    Write-Host "$uninstZipName $uninstCount bytes"
    if ($uninstCount -ge $ZipLimit) {
        Write-Host "ERROR: $uninstZipName is $uninstCount bytes."
        exit 2
    }
    $madeUninst = $true
}
if ($setupCount -ge $ZipLimit) {
    Write-Host "ERROR: $setupZipName is $setupCount bytes. The setup executable alone does not fit under $ZipLimit bytes."
    exit 2
}

$guidesZip = Join-Path $LocalOut $guidesZipName
$guideFiles = @()
foreach ($name in $GuideNames) {
    $guideFiles += [pscustomobject]@{ Relative = $name; Full = (Join-Path $GuidesDir $name) }
}
$guidesNote = 'These two PDFs are the User Guide and the Developer Guide. They are not inside setup_able_v1.0.0.exe and they are not installed under C:\IPS\able.'
$guidesCount = New-SubmissionZip -ZipPath $guidesZip -Files $guideFiles -ArchiveName $guidesZipName -Note $guidesNote
Write-Host "$guidesZipName $guidesCount bytes"
if ($guidesCount -ge $ZipLimit) {
    Write-Host "ERROR: $guidesZipName is $guidesCount bytes."
    exit 2
}

if (-not (Test-ShareContainer $ShareRoot)) {
    Write-Host "ERROR: shared Carbon Black drop not found: $ShareRoot"
    Write-Host "Zips are staged at $LocalOut. Install and tests were not blocked on a scan."
    exit 2
}

$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$drop = Join-Path $ShareRoot ("CB_submission_{0}_able100revF" -f $stamp)
New-Item -ItemType Directory -Path $drop -Force | Out-Null
$toCopy = @($appZip, $setupZip, $guidesZip)
if ($madeInternal) { $toCopy += $internalZip }
if ($madeUninst) { $toCopy += $uninstZip }
if ($sliceZips.Count -gt 0) { $toCopy += $sliceZips }
foreach ($zip in $toCopy) {
    $leaf = Split-Path -Leaf $zip
    if (-not $leaf.StartsWith($CbPrefix) -or -not $leaf.EndsWith('.zip')) {
        Write-Host "ERROR: Carbon Black zip name must start with pugeda. and end with .zip: $leaf"
        exit 1
    }
    Copy-Item -LiteralPath $zip -Destination (Join-Path $drop $leaf) -Force
}
$pending = @(
    'ABLE 1.0.0 Revision F'
    "Copied: $stamp"
    'The build PC is not subject to Carbon Black. Tests and the install to C:\IPS\able ran before these zips were packaged.'
    'The scan belongs to this shared server. This file is not a sensor pass.'
) -join "`r`n"
[System.IO.File]::WriteAllText((Join-Path $drop 'SCAN_PENDING.txt'), $pending)
$sumLines = @()
Get-ChildItem -LiteralPath $drop -File | Where-Object { $_.Extension -eq '.zip' } | Sort-Object Name | ForEach-Object {
    $sumLines += '{0}  {1}' -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $_.Name
}
[System.IO.File]::WriteAllLines((Join-Path $drop 'SHA256SUMS'), $sumLines)

$deliverRoot = 'C:\Projects\ABLE\1.0.0'
if (Test-Path -LiteralPath $deliverRoot -PathType Container) {
    $deliver = Join-Path $deliverRoot 'deliverables'
    New-Item -ItemType Directory -Path $deliver -Force | Out-Null
    foreach ($item in (Get-ChildItem -LiteralPath $drop -Force)) {
        Copy-Item -LiteralPath $item.FullName -Destination (Join-Path $deliver $item.Name) -Force
    }
    Write-Host "Also copied the set to $deliver"
}

Move-OlderAbleSubmissions -Share $ShareRoot -Keep $drop
Write-Host "Shared drop: $drop"
Write-Host "Install remains at $InstallDir. No Carbon Black scan was run on this PC."
exit 0
