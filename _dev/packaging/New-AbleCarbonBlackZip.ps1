#Requires -Version 5.1
<#
.SYNOPSIS
  Build the ABLE 1.0.0 Carbon Black submission ZIP pugeda.setup_able_v1.0.0.exe.

.DESCRIPTION
  Revision F does not use this script. Publish-AbleRevisionF.ps1 writes pugeda.guides_able_v1.0.0.zip,
  and the setup no longer contains the guide PDFs. This script still expects those PDFs inside able_v1.0.0.

  The Carbon Black submission ZIP for ABLE is named pugeda.setup_able_v1.0.0.exe (HANDOFF.md section 13).
  It is a ZIP archive even though the name ends in .exe. Do not double-click it; open it with a zip tool.

  Contents (flat, modeled on the suite's pugeda.setup.<app>_<ver>.zip submissions):
    setup_able_v1.0.0.exe                                 the Inno setup compiled from able_1.0.0.iss
    ABLE_1.0.0_User_Guide.pdf          copy of the User Guide from able_v1.0.0 (top level)
    ABLE_1.0.0_Developer_Guide.pdf     copy of the Developer Guide from able_v1.0.0 (top level)
    installed/uninstall.exe                               optional: uninstall.exe from a temporary per-user test install
    MANIFEST.csv                                          file, bytes, sha256, sha1, pe for every payload file
    SHA256SUMS                                            coreutils text format for every payload file

  Checks before writing:
    - the setup is named setup_able_v1.0.0.exe
    - the setup is an Inno Setup executable
    - both guide PDFs are at the top level of able_v1.0.0, next to Evaluate.exe and Evaluate-cli.exe
    - both guide PDFs match the package SHA256SUMS
    - the setup is not older than the newest file in able_v1.0.0 (otherwise it may not carry these guides)
    - no .txt copy of the zip is made, ever
  Check after writing:
    - the ZIP is smaller than 20 MB. "20 MB" is read as 20,000,000 bytes (the stricter reading; 20 MiB is
      20,971,520 bytes). If it is too large, it is renamed to <name>.OVERSIZE so it cannot be submitted by mistake.
    - the ZIP holds both guide PDFs, byte-identical to the package copies.

  Windows PowerShell 5.1, standard cmdlets and .NET only, offline, starts no executables, installs nothing.

.PARAMETER SetupExe
  The compiled setup, named setup_able_v1.0.0.exe.

.PARAMETER PackageDir
  The able_v1.0.0 package folder written by Build-AblePackage.ps1.

.PARAMETER UninstallerExe
  Optional. uninstall.exe copied from a temporary per-user test install (then uninstalled).

.PARAMETER OutputDir
  Folder that receives pugeda.setup_able_v1.0.0.exe and the pugeda.setup_able_v1.0.0.* sidecars.
  Default: the folder that holds this script.

.PARAMETER LimitBytes
  Size limit in bytes. Default 20000000.

.PARAMETER Force
  Replace an existing output ZIP.

.PARAMETER DryRun
  Run every input check and print the planned contents. Write nothing.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$SetupExe,
    [Parameter(Mandatory = $true)][string]$PackageDir,
    [string]$UninstallerExe = '',
    [string]$OutputDir = '',
    [int64]$LimitBytes = 20000000,
    [switch]$Force,
    [switch]$DryRun
)

Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

$ZipName = 'pugeda.setup_able_v1.0.0.exe'
$SetupName = 'setup_able_v1.0.0.exe'
$GuiExe = 'Evaluate.exe'
$CliExe = 'Evaluate-cli.exe'
$Guides = @('ABLE_1.0.0_User_Guide.pdf', 'ABLE_1.0.0_Developer_Guide.pdf')

function Stop-Build([string]$Message) {
    Write-Host "REFUSED: $Message" -ForegroundColor Red
    exit 2
}
function Get-FullPath([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { return '' }
    if ([System.IO.Path]::IsPathRooted($Path)) { return [System.IO.Path]::GetFullPath($Path) }
    return [System.IO.Path]::GetFullPath([System.IO.Path]::Combine((Get-Location).ProviderPath, $Path))
}
function Assert-SafePath([string]$Path, [string]$What) {
    if (-not $Path) { return }
    $p = (Get-FullPath $Path) -replace '/', '\'
    if ($p -match '(^|\\)_Keys(\\|$)') { Stop-Build "$What is under _Keys: $Path" }
    if ($env:USERPROFILE) {
        foreach ($leaf in @('.s1kv', '.s1kg')) {
            $bad = (Join-Path $env:USERPROFILE $leaf).TrimEnd('\') + '\'
            if ((($p.TrimEnd('\')) + '\').StartsWith($bad, [System.StringComparison]::OrdinalIgnoreCase)) {
                Stop-Build "$What is under $leaf`: $Path"
            }
        }
    }
}
function Get-HashHex([string]$Path, [string]$Algorithm) {
    return (Get-FileHash -LiteralPath $Path -Algorithm $Algorithm).Hash.ToLowerInvariant()
}
function Get-Head([string]$Path, [int]$Count) {
    $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
    try {
        $buf = New-Object byte[] $Count
        $n = $fs.Read($buf, 0, $Count)
        if ($n -lt $Count) { return ,($buf[0..([Math]::Max($n - 1, 0))]) }
        return ,$buf
    } finally { $fs.Dispose() }
}
function Test-InnoSetup([string]$Path) {
    # Inno Setup embeds its version string, for example "Inno Setup Setup Data (6.7.4)".
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -lt 2 -or $bytes[0] -ne 0x4D -or $bytes[1] -ne 0x5A) { return $false }
    $ascii = [System.Text.Encoding]::ASCII.GetString($bytes)
    return ($ascii.Contains('Inno Setup Setup Data') -or $ascii.Contains('Inno Setup Messages'))
}

# ------------------------------------------------------------------ inputs
if (-not $OutputDir) { $OutputDir = Split-Path -Parent $MyInvocation.MyCommand.Path }
$SetupExe = Get-FullPath $SetupExe
$PackageDir = Get-FullPath $PackageDir
$OutputDir = Get-FullPath $OutputDir
foreach ($pair in @(@($SetupExe, 'SetupExe'), @($PackageDir, 'PackageDir'), @($OutputDir, 'OutputDir'), @($UninstallerExe, 'UninstallerExe'))) {
    Assert-SafePath $pair[0] $pair[1]
}

if (-not (Test-Path -LiteralPath $SetupExe -PathType Leaf)) { Stop-Build "setup not found: $SetupExe" }
if ((Split-Path -Leaf $SetupExe) -cne $SetupName) { Stop-Build "the setup must be named $SetupName (got $(Split-Path -Leaf $SetupExe))" }
if (-not (Test-InnoSetup $SetupExe)) { Stop-Build "$SetupExe is not an Inno Setup executable" }
if (-not (Test-Path -LiteralPath $PackageDir -PathType Container)) { Stop-Build "package folder not found: $PackageDir" }

foreach ($exe in @($GuiExe, $CliExe)) {
    if (-not (Test-Path -LiteralPath (Join-Path $PackageDir $exe) -PathType Leaf)) { Stop-Build "$exe not found at the top level of $PackageDir" }
}
$guidePaths = @{}
foreach ($g in $Guides) {
    $p = Join-Path $PackageDir $g
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) {
        $elsewhere = @(Get-ChildItem -LiteralPath $PackageDir -Recurse -Force -File -Filter $g | ForEach-Object { $_.FullName })
        if ($elsewhere.Count) { Stop-Build "$g is not at the top level of the package; found: $($elsewhere -join ', ')" }
        Stop-Build "$g not found in $PackageDir"
    }
    $h = Get-Head $p 5
    if ([System.Text.Encoding]::ASCII.GetString($h) -ne '%PDF-') { Stop-Build "not a PDF file: $p" }
    $guidePaths[$g] = $p
}

# guides match the package SHA256SUMS
$pkgSums = Join-Path $PackageDir 'SHA256SUMS'
if (Test-Path -LiteralPath $pkgSums -PathType Leaf) {
    $map = @{}
    foreach ($line in (Get-Content -LiteralPath $pkgSums)) {
        if ($line -match '^([0-9a-fA-F]{64}) [ *](.+)$') { $map[$Matches[2]] = $Matches[1].ToLowerInvariant() }
    }
    foreach ($g in $Guides) {
        if (-not $map.ContainsKey($g)) { Stop-Build "$g is not listed in the package SHA256SUMS" }
        if ($map[$g] -ne (Get-HashHex $guidePaths[$g] 'SHA256')) { Stop-Build "$g does not match the package SHA256SUMS" }
    }
} else {
    Write-Host "WARNING: no SHA256SUMS in $PackageDir; guide hashes are not cross-checked against the package list"
}

# setup newer than the package
$newest = Get-ChildItem -LiteralPath $PackageDir -Recurse -Force -File | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
$setupTime = (Get-Item -LiteralPath $SetupExe -Force).LastWriteTimeUtc
if ($newest -and $setupTime -lt $newest.LastWriteTimeUtc) {
    Stop-Build "the setup is older than $($newest.FullName). Rebuild the setup from this package so it carries the current guides."
}

if ($UninstallerExe) {
    $UninstallerExe = Get-FullPath $UninstallerExe
    if (-not (Test-Path -LiteralPath $UninstallerExe -PathType Leaf)) { Stop-Build "uninstaller not found: $UninstallerExe" }
}

# ------------------------------------------------------------------ payload list
$payload = New-Object System.Collections.Generic.List[object]
$payload.Add([pscustomobject]@{ Source = $SetupExe; Entry = $SetupName }) | Out-Null
foreach ($g in $Guides) { $payload.Add([pscustomobject]@{ Source = $guidePaths[$g]; Entry = $g }) | Out-Null }
if ($UninstallerExe) { $payload.Add([pscustomobject]@{ Source = $UninstallerExe; Entry = 'installed/uninstall.exe' }) | Out-Null }

$rows = foreach ($p in $payload) {
    $fi = Get-Item -LiteralPath $p.Source -Force
    $head = Get-Head $p.Source 2
    $isPe = ($head.Length -ge 2 -and $head[0] -eq 0x4D -and $head[1] -eq 0x5A)
    [pscustomobject]@{
        Entry  = $p.Entry
        Source = $p.Source
        Bytes  = $fi.Length
        SHA256 = (Get-HashHex $p.Source 'SHA256')
        SHA1   = (Get-HashHex $p.Source 'SHA1')
        PE     = $(if ($isPe) { 'PE' } else { '' })
    }
}
$rows = @($rows)

Write-Host "ABLE 1.0.0 Carbon Black ZIP plan: $ZipName"
foreach ($r in $rows) { Write-Host ("  {0,-45} {1,12} bytes  {2}" -f $r.Entry, $r.Bytes, $r.SHA256) }
$payloadBytes = ($rows | Measure-Object Bytes -Sum).Sum
Write-Host ("  Payload total: {0} bytes (limit {1} bytes; compression only makes the ZIP smaller)" -f $payloadBytes, $LimitBytes)
if ($DryRun) { Write-Host "DRY RUN: nothing written."; exit 0 }

# ------------------------------------------------------------------ write
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
if (-not (Test-Path -LiteralPath $OutputDir)) { [void][System.IO.Directory]::CreateDirectory($OutputDir) }
$ZipPath = Join-Path $OutputDir $ZipName
if (Test-Path -LiteralPath $ZipPath) {
    if (-not $Force) { Stop-Build "$ZipPath already exists. Use -Force to replace it." }
    Remove-Item -LiteralPath $ZipPath -Force
}

$utf8 = New-Object System.Text.UTF8Encoding($false)
$csv = New-Object System.Text.StringBuilder
[void]$csv.Append("file,bytes,sha256,sha1,pe`n")
foreach ($r in $rows) { [void]$csv.Append(('{0},{1},{2},{3},{4}' -f $r.Entry, $r.Bytes, $r.SHA256, $r.SHA1, $r.PE) + "`n") }
$sums = (($rows | ForEach-Object { '{0}  {1}' -f $_.SHA256, $_.Entry }) -join "`n") + "`n"

$zip = [System.IO.Compression.ZipFile]::Open($ZipPath, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($r in $rows) {
        $e = [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $r.Source, $r.Entry, [System.IO.Compression.CompressionLevel]::Optimal)
    }
    foreach ($meta in @(@('MANIFEST.csv', $csv.ToString()), @('SHA256SUMS', $sums))) {
        $e = $zip.CreateEntry($meta[0], [System.IO.Compression.CompressionLevel]::Optimal)
        $s = $e.Open()
        try { $b = $utf8.GetBytes($meta[1]); $s.Write($b, 0, $b.Length) } finally { $s.Dispose() }
    }
} finally { $zip.Dispose() }

# ------------------------------------------------------------------ verify the ZIP
$fail = New-Object System.Collections.Generic.List[string]
$zip = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
try {
    $entries = @{}
    foreach ($e in $zip.Entries) { $entries[$e.FullName] = $e }
    foreach ($r in $rows) {
        if (-not $entries.ContainsKey($r.Entry)) { $fail.Add("missing in ZIP: $($r.Entry)") | Out-Null; continue }
        $s = $entries[$r.Entry].Open()
        try {
            $sha = [System.Security.Cryptography.SHA256]::Create()
            $h = ([BitConverter]::ToString($sha.ComputeHash($s)) -replace '-', '').ToLowerInvariant()
        } finally { $s.Dispose() }
        if ($h -ne $r.SHA256) { $fail.Add("hash mismatch in ZIP: $($r.Entry)") | Out-Null }
    }
    foreach ($g in $Guides) { if (-not $entries.ContainsKey($g)) { $fail.Add("guide not in ZIP: $g") | Out-Null } }
    $entryCount = $zip.Entries.Count
} finally { $zip.Dispose() }

$zipBytes = (Get-Item -LiteralPath $ZipPath).Length
$txtVariants = @(Get-ChildItem -LiteralPath $OutputDir -Force -File | Where-Object { $_.Name -like 'pugeda.setup_able_v1.0.0*' -and $_.Name -match '\.txt$' })
if ($txtVariants.Count) { Write-Host "NOTE: .txt variants exist in $OutputDir and were not created by this script: $(($txtVariants | ForEach-Object { $_.Name }) -join ', ')" }

Write-Host ""
Write-Host "ZIP           : $ZipPath"
Write-Host ("ZIP bytes     : {0} ({1:N2} MB decimal, {2:N2} MiB)" -f $zipBytes, ($zipBytes / 1MB * 1.048576), ($zipBytes / 1MB))
Write-Host "ZIP SHA-256   : $(Get-HashHex $ZipPath 'SHA256')"
Write-Host "ZIP SHA-1     : $(Get-HashHex $ZipPath 'SHA1')"
Write-Host "ZIP entries   : $entryCount"

if ($zipBytes -ge $LimitBytes) {
    $over = $ZipPath + '.OVERSIZE'
    if (Test-Path -LiteralPath $over) { Remove-Item -LiteralPath $over -Force }
    Move-Item -LiteralPath $ZipPath -Destination $over
    $fail.Add("ZIP is $zipBytes bytes, not under the $LimitBytes byte limit. Renamed to $(Split-Path -Leaf $over). Do not submit it.") | Out-Null
}
if ($fail.Count) {
    foreach ($f in $fail) { Write-Host "FAILED: $f" -ForegroundColor Red }
    exit 1
}

# sidecars beside the ZIP (not inside it)
$base = 'pugeda.setup_able_v1.0.0'
[System.IO.File]::WriteAllText((Join-Path $OutputDir "$base.MANIFEST.csv"), $csv.ToString(), $utf8)
[System.IO.File]::WriteAllText((Join-Path $OutputDir "$base.SHA256SUMS"), ('{0}  {1}' -f (Get-HashHex $ZipPath 'SHA256'), $ZipName) + "`n" + $sums, $utf8)
Write-Host "Guides in ZIP : both present and identical to the package copies"
Write-Host "Size check    : PASS (under $LimitBytes bytes)"
exit 0
