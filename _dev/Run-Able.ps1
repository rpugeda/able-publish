# ABLE launcher: run current _dev\source (latest GUI) with no console window.
# Packaged Evaluate.exe is only a fallback when source is missing.
$ErrorActionPreference = 'Stop'
$Dev = Split-Path -Parent $MyInvocation.MyCommand.Path
$Source = Join-Path $Dev 'source'
$Align = Join-Path $Source 'align_brex.py'
$Exe = Join-Path $Dev 'packaging\able_v1.0.0\Evaluate.exe'
$Vbs = Join-Path $Dev 'Run-Able.vbs'

$extra = @($args)
if (Test-Path -LiteralPath $Vbs) {
    Start-Process -FilePath 'wscript.exe' -ArgumentList (@('//nologo', $Vbs) + $extra) -WindowStyle Hidden
    exit 0
}

if (Test-Path -LiteralPath $Align) {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $pyw = Get-Command pyw -ErrorAction SilentlyContinue
    if (-not $pyw) { throw 'ABLE: pyw not found. Install Python with the py launcher (windowed).' }
    Start-Process -FilePath $pyw.Source -ArgumentList (@('-3.13', '-B', 'align_brex.py') + $extra) `
        -WorkingDirectory $Source -WindowStyle Hidden
    exit 0
}

if (Test-Path -LiteralPath $Exe) {
    $SrcBuiltin = Join-Path $Dev 'source\builtin'
    $ExeBuiltin = Join-Path $Dev 'packaging\able_v1.0.0\builtin'
    if (Test-Path -LiteralPath $SrcBuiltin) {
        New-Item -ItemType Directory -Path $ExeBuiltin -Force | Out-Null
        Copy-Item -Path (Join-Path $SrcBuiltin '*') -Destination $ExeBuiltin -Force
    }
    Start-Process -FilePath $Exe
    exit 0
}

Write-Error "ABLE: neither source\align_brex.py nor packaging\able_v1.0.0\Evaluate.exe found under $Dev"
exit 1
