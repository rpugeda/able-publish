Start the current source GUI from _dev. The four launchers all open the same window, and none of them leaves a console open.

From this clone:
cd C:\Users\rpuge\repos\able-publish\_dev
.\Run-Able.bat


The same window also starts with:
cd C:\agent\repos\able-publish\_dev
.\Run-Able.ps1
cd C:\agent\repos\able-publish\_dev
wscript //nologo .\Run-Able.vbs
cd C:\agent\repos\able-publish
.\Run-ABLE-Dev.cmd


Run-Able.bat calls Run-Able.vbs. Run-Able.ps1 does the same. Run-ABLE-Dev.cmd starts the source directly and sets the debug title. On the usual disk copy, use C:\Projects\ABLE\_dev and .\Run-Able.bat.


Each launcher runs pyw -3.13 -B align_brex.py. Python 3.13 with the py launcher is required. Layer 1 and Layer 2 open on the built-in BREX files. Choose Layer 3 if you need it, select Evaluate, then Export to open the HTML report.


If the window does not appear, run the source with a console so the error stays visible:
cd C:\agent\repos\able-publish\_dev\source
py -3.13 -B align_brex.py


This machine currently has Python 3.12 only, so those launchers will not start here until Python 3.13 is installed. C:\IPS\able\Evaluate.exe is the installed build, and it does not include the current HTML report until that executable is rebuilt.