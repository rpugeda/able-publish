@echo off
REM Development ABLE from source. Window title ends with "debug".
REM No console window with the GUI (uses pyw).
cd /d "%~dp0_dev\source"
set ABLE_DEBUG=1
set PYTHONDONTWRITEBYTECODE=1
where pyw >nul 2>&1 && (
  start "" pyw -3.13 -B align_brex.py
  exit /b 0
)
where pythonw >nul 2>&1 && (
  start "" pythonw -B align_brex.py
  exit /b 0
)
echo.
echo Could not find pyw/pythonw on PATH.
echo Install 64-bit Python 3.13 with the py launcher, then retry.
echo.
pause
exit /b 1
