@echo off
setlocal
REM Standalone BREX/XML layout normalizer. Pass one or more .xml paths.
REM Examples:
REM   Normalize-BrexXml.bat file.xml
REM   Normalize-BrexXml.bat --dry-run file.xml
REM   Normalize-BrexXml.bat -o out.xml in.xml

set "SCRIPT=%~dp0normalize_brex_xml.py"
where py >nul 2>&1 && (
  py -3 "%SCRIPT%" %*
  exit /b %ERRORLEVEL%
)
where python >nul 2>&1 && (
  python "%SCRIPT%" %*
  exit /b %ERRORLEVEL%
)
echo error: Python 3 not found on PATH (tried py and python). 1>&2
exit /b 1
