@echo off
rem ABLE launcher: no console with the GUI. Delegates to Run-Able.vbs (pyw / Evaluate.exe).
setlocal
wscript //nologo "%~dp0Run-Able.vbs" %*
exit /b %ERRORLEVEL%
