# Standalone BREX/XML layout normalizer.
# Examples:
#   .\Normalize-BrexXml.ps1 file.xml
#   .\Normalize-BrexXml.ps1 --dry-run file.xml
#   .\Normalize-BrexXml.ps1 -o out.xml in.xml

$ErrorActionPreference = "Stop"
$script = Join-Path $PSScriptRoot "normalize_brex_xml.py"

$py = $null
foreach ($c in @("py", "python")) {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd) { $py = $cmd.Source; break }
}
if (-not $py) {
    Write-Error "Python 3 not found on PATH (tried py and python)."
}

if ($py -like "*\py.exe" -or (Split-Path -Leaf $py) -eq "py.exe") {
    & $py -3 $script @args
} else {
    & $py $script @args
}
exit $LASTEXITCODE
