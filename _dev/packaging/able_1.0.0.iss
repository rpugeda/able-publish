; able 1.0.0 (Analytic BREX Layer Evaluator) - Inno Setup 6.3+ script
; Built on the DATUM Suite 1.0.3 / S1KV 3.0.0 / S1KG 2.0.0 installer pattern.
;
; Layout next to this file before compiling:
;   .\able_1.0.0.iss
;   .\able_v1.0.0\            the distribution package built by Build-AblePackage.ps1:
;                            Evaluate.exe, Evaluate-cli.exe, schemas\, fonts\
;                            and _internal\ (the PyInstaller one-folder runtime of Evaluate.exe,
;                            including _internal\builtin)
;                            The guide PDFs are not in this folder. They ship as guides_able_v1.0.0.zip.
;   App source: ..\app (align_brex.py, align_brex_cli.py, able\). PyInstaller specs:
;   ..\app\packaging_build\Evaluate.spec and Evaluate-cli.spec (see README "Compile the app").
;   The guide PDFs are added only after Design's layout pass.
;   ..\icon\app.ico          ABLE app icon (the architect, concept A): shortcuts and the bundled window icon
;   ..\icon\setup.ico        ABLE setup icon (concept A, plus tab), embedded in the setup exe
;   ..\icon\uninstall.ico    ABLE uninstall icon (concept A, minus tab). The two-pass
;                            SwapUninstallerIcon patch is not applied in this pass; see the packaging notes.
; Compile (unsigned, default): "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" able_1.0.0.iss
;
; Signing (optional, off by default): a code-signing certificate and signtool.exe (Windows SDK) are required.
; When they exist, define a sign tool named "signtool" in ISCC and compile with
;   ISCC.exe /DSIGN=1 "/Ssigntool=C:\path\signtool.exe sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a $f" able_1.0.0.iss
; Sign Evaluate.exe and Evaluate-cli.exe first, then compile, so the setup carries the signed exes.
; Note: signing changes every hash, so any Carbon Black approval by hash must be redone afterward.
;
; Carbon Black: this script runs no helper programs (no icacls, no attrib). Attributes are Inno-native only.
; Inno Setup wildcards skip hidden files and hidden folders. Build-AblePackage.ps1 refuses hidden sources,
; so the package it writes has none.
;
; When ..\icon\setup.ico or ..\icon\app.ico is missing, the setup compiles with the default Inno icons
; and without an installed app.ico. Pass /DRequireIcons=1 to make them mandatory (Build-Able.ps1 does).
; The minus-tab uninstall.exe icon swap (SwapUninstallerIcon) is the suite's two-pass procedure; it only
; acts when the script is compiled with /DUninstBaseSha=... (see _Shared\tools\installer_icon).

#ifndef SIGN
  #define SIGN 0
#endif
#ifndef RequireIcons
  #define RequireIcons 0
#endif
#define AppName "able"
#define AppLong "Analytic BREX Layer Evaluator"
#define AppShort "ABLE"
#define AppVer  "1.0.0"
#define GuiExe  "Evaluate.exe"
#define CliExe  "Evaluate-cli.exe"
#define UserGuide "ABLE_1.0.0_User_Guide.pdf"
#define DevGuide  "ABLE_1.0.0_Developer_Guide.pdf"
#ifndef SrcDir
  #define SrcDir "able_v1.0.0"
#endif
#ifndef AppIcon
  #define AppIcon "..\icon\app.ico"
#endif
#ifndef SetupIcon
  #define SetupIcon "..\icon\setup.ico"
#endif
; Build-Able.ps1 passes absolute /DAppIcon and /DSetupIcon (C:\Projects\ABLE\icon\...).
; SourcePath is the script folder, so do not prepend it to an absolute path.
#define AppIconIsAbs   (Copy(AppIcon, 2, 1) == ":")
#define SetupIconIsAbs (Copy(SetupIcon, 2, 1) == ":")
#if AppIconIsAbs
  #define HaveAppIcon FileExists(AppIcon)
#else
  #define HaveAppIcon FileExists(SourcePath + AppIcon)
#endif
#if SetupIconIsAbs
  #define HaveSetupIcon FileExists(SetupIcon)
#else
  #define HaveSetupIcon FileExists(SourcePath + SetupIcon)
#endif

#if RequireIcons
  #if !HaveAppIcon
    #error App icon not found (AppIcon). Put the ABLE app icon at ..\icon\app.ico or pass /DAppIcon=<path>
  #endif
  #if !HaveSetupIcon
    #error Setup icon not found (SetupIcon). Put the ABLE setup icon at ..\icon\setup.ico or pass /DSetupIcon=<path>
  #endif
#endif

#if !FileExists(SourcePath + SrcDir + "\" + GuiExe)
  #error Package not found: able_v1.0.0\Evaluate.exe is missing. Run Build-AblePackage.ps1 first.
#endif
#if !FileExists(SourcePath + SrcDir + "\" + CliExe)
  #error Package not found: able_v1.0.0\Evaluate-cli.exe is missing. Run Build-AblePackage.ps1 first.
#endif
[Setup]
AppId={{A31A0C15-CE5D-456B-A70B-B728D85347BF}
AppName={#AppName}
AppVersion={#AppVer}
AppVerName={#AppName} {#AppVer}
AppPublisher=IPS
UninstallDisplayName={#AppLong} ({#AppShort}) {#AppVer}
VersionInfoVersion={#AppVer}
VersionInfoCompany=IPS
VersionInfoDescription={#AppLong} setup
VersionInfoProductName={#AppLong}
VersionInfoProductVersion={#AppVer}
VersionInfoCopyright=IPS
; Current-user setup. Does not request administrator rights. Default folder is still C:\IPS\able.
PrivilegesRequired=lowest
DefaultDirName=C:\IPS\able
DisableDirPage=no
UsePreviousAppDir=no
DefaultGroupName=IPS\{#AppName} {#AppVer}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename=setup_{#AppName}_v{#AppVer}
; SetupIconFile is the plus-tab setup icon. Inno also stamps that icon on unins000.exe; a distinct minus-tab
; uninstall.exe icon needs the suite two-pass SwapUninstallerIcon procedure (not applied in this pass).
; Apps and features uses the installed app icon (or the GUI exe if app.ico is not installed).
#if HaveSetupIcon
SetupIconFile={#SetupIcon}
#endif
#if HaveAppIcon
UninstallDisplayIcon={app}\app.ico
#else
UninstallDisplayIcon={app}\{#GuiExe}
#endif
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
; The Carbon Black zip limit is 20,000,000 bytes. Cap the setup executable at 19,500,000
; bytes so that zip stays under the limit. Compressed data past that cap is written to
; setup_able_v1.0.0-2.bin, which must sit in the same folder as the exe to install.
DiskSpanning=yes
SlicesPerDisk=1
DiskSliceSize=19500000
SetupLogging=yes
CloseApplications=yes
; No PATH changes (User Guide 2.2: the installer does not add the install folder to PATH).
ChangesEnvironment=no

#if SIGN
; Requires a code-signing certificate and a sign tool named "signtool" passed to ISCC with /S (see the header)
SignTool=signtool
SignedUninstaller=yes
#endif

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
NotCDrive=Please choose a folder on the C: drive.%n%nThe recommended location is:%n%1

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Dirs]
; Data folders listed under "Installed components" (Developer Guide), created even when empty
Name: "{app}\schemas"
Name: "{app}\fonts"
; Reports are written here, beside Evaluate.exe. Kept on uninstall when the folder holds reports.
Name: "{app}\reports"
#if DirExists(SourcePath + SrcDir + "\_internal")
; PyInstaller one-folder program files: hidden on purpose, as in the other IPS installers
Name: "{app}\_internal"; Attribs: hidden
#endif
; Log folder: %LOCALAPPDATA%\ABLE\logs\ (Developer Guide 16.6). Kept on uninstall (User Guide 2.2).
Name: "{localappdata}\ABLE\logs"; Flags: uninsneveruninstall

[Files]
; The whole package except the guide PDFs. Those ship in guides_able_v1.0.0.zip.
; Built-in BREX files stay in _internal\builtin. A top-level builtin folder is not installed beside Evaluate.exe.
; An Excludes pattern without a leading backslash matches the end of the path, so builtin\* would also skip _internal\builtin.
; \builtin\* matches only the top-level builtin folder.
Source: "{#SrcDir}\*"; Excludes: "{#UserGuide},{#DevGuide},\builtin\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs overwritereadonly uninsremovereadonly
#if HaveAppIcon
; Icon for the shortcuts
Source: "{#AppIcon}"; DestDir: "{app}"; DestName: "app.ico"; Attribs: hidden; Flags: ignoreversion
#endif

#ifdef UninstBaseSha
[Files]
Source: "uninstall_icon.bin"; Flags: dontcopy
#endif

[InstallDelete]
; An earlier setup installed the guides next to the executables. Remove them on upgrade.
Type: files; Name: "{app}\{#UserGuide}"
Type: files; Name: "{app}\{#DevGuide}"
; An earlier setup created an empty builtin folder beside Evaluate.exe. The built-in files are in _internal\builtin.
Type: filesandordirs; Name: "{app}\builtin"
; An earlier package left baked-in-brex.zip beside Evaluate.exe. The setup does not install that archive.
Type: files; Name: "{app}\baked-in-brex.zip"
; An earlier install also left that archive inside the built-in folder. An upgrade keeps extra files in _internal.
Type: files; Name: "{app}\_internal\baked-in-brex.zip"
Type: files; Name: "{app}\_internal\builtin\baked-in-brex.zip"

[Icons]
#if HaveAppIcon
Name: "{group}\{#AppLong}"; Filename: "{app}\{#GuiExe}"; WorkingDir: "{app}"; IconFilename: "{app}\app.ico"
Name: "{autodesktop}\{#AppLong}"; Filename: "{app}\{#GuiExe}"; WorkingDir: "{app}"; IconFilename: "{app}\app.ico"; Tasks: desktopicon
#else
Name: "{group}\{#AppLong}"; Filename: "{app}\{#GuiExe}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#AppLong}"; Filename: "{app}\{#GuiExe}"; WorkingDir: "{app}"; Tasks: desktopicon
#endif
Name: "{group}\Uninstall {#AppName} {#AppVer}"; Filename: "{app}\uninstall.exe"

[Run]
Filename: "{app}\{#GuiExe}"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#AppLong}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Program files go. Logs in %LOCALAPPDATA%\ABLE\logs\ stay. The reports folder stays when it holds reports (User Guide 2.2).
Type: files; Name: "{app}\*"
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\schemas"
Type: filesandordirs; Name: "{app}\builtin"
Type: filesandordirs; Name: "{app}\fonts"
Type: dirifempty; Name: "{app}\reports"
Type: dirifempty; Name: "{app}"

[Code]
const
  UninstKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{A31A0C15-CE5D-456B-A70B-B728D85347BF}_is1';

function OnCDrive(const Dir: String): Boolean;
begin
  Result := CompareText(ExtractFileDrive(Dir), 'C:') = 0;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpSelectDir) and not OnCDrive(WizardDirValue) then begin
    SuppressibleMsgBox(FmtMessage(CustomMessage('NotCDrive'), ['C:\IPS\able']),
      mbError, MB_OK, IDOK);
    Result := False;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if not OnCDrive(ExpandConstant('{app}')) then
    Result := FmtMessage(CustomMessage('NotCDrive'), ['C:\IPS\able']);
end;

{ Inno names the uninstaller unins000.exe; it finds its .dat/.msg by its own base name,
  so renaming all three and repointing the Apps & features entry gives a working uninstall.exe }
procedure RenameUninstaller(const FromBase, ToBase: String);
var
  App: String;
begin
  App := ExpandConstant('{app}\');
  if FileExists(App + FromBase + '.exe') and FileExists(App + FromBase + '.dat') then begin
    DeleteFile(App + ToBase + '.exe');
    DeleteFile(App + ToBase + '.dat');
    DeleteFile(App + ToBase + '.msg');
    RenameFile(App + FromBase + '.exe', App + ToBase + '.exe');
    RenameFile(App + FromBase + '.dat', App + ToBase + '.dat');
    if FileExists(App + FromBase + '.msg') then
      RenameFile(App + FromBase + '.msg', App + ToBase + '.msg');
  end;
end;

{ Setup and uninstall share one exe in Inno Setup, so uninstall.exe would carry the setup icon.
  uninstall_icon.bin holds this build's uninstaller headers, icon resources and message-tail offset with
  the minus-tab icon; the rest is taken from the uninstaller Setup just wrote. It is applied only when the
  generated uninstaller is the exact one it was made from, and only when the result has the expected hash.
  Compile pass 2 with /DUninstBaseSha= /DUninstIconSha= /DUnHLen= /DUnR0= /DUnRsLen= /DUnOv= (make_patch.py). }
procedure SwapUninstallerIcon;
var
  Dst: String;
  B, Pt, R: AnsiString;
begin
#ifdef UninstBaseSha
  Dst := ExpandConstant('{app}\uninstall.exe');
  if FileExists(Dst) and (CompareText(GetSHA256OfFile(Dst), '{#UninstBaseSha}') = 0) then begin
    ExtractTemporaryFile('uninstall_icon.bin');
    if LoadStringFromFile(Dst, B) and LoadStringFromFile(ExpandConstant('{tmp}\uninstall_icon.bin'), Pt) then begin
      R := Copy(Pt, 1, {#UnHLen}) + Copy(B, {#UnHLen} + 1, {#UnR0} - {#UnHLen}) + Copy(Pt, {#UnHLen} + 1, {#UnRsLen}) +
           Copy(B, {#UnOv} + 1, Length(B) - {#UnOv} - 8) + Copy(Pt, {#UnHLen} + {#UnRsLen} + 1, 8);
      if CompareText(GetSHA256OfString(R), '{#UninstIconSha}') = 0 then begin
        if not SaveStringToFile(Dst, R, False) then
          Log('SwapUninstallerIcon: write failed');
      end else
        Log('SwapUninstallerIcon: rebuilt uninstaller hash mismatch; left as is');
    end;
  end else
    Log('SwapUninstallerIcon: uninstaller differs from the expected build; left as is');
#endif
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Base: String;
begin
  if CurStep = ssInstall then begin
    { Reinstall: hand the old uninstall log back to Inno so it can append to it }
    if not FileExists(ExpandConstant('{app}\unins000.dat')) then
      RenameUninstaller('uninstall', 'unins000');
  end;
  if CurStep = ssPostInstall then begin
    { createallsubdirs can leave an empty builtin folder. Built-in files stay in _internal\builtin. }
    DelTree(ExpandConstant('{app}\builtin'), True, True, True);
    Base := ChangeFileExt(ExtractFileName(ExpandConstant('{uninstallexe}')), '');
    RenameUninstaller(Base, 'uninstall');
    SwapUninstallerIcon;
    if FileExists(ExpandConstant('{app}\uninstall.exe')) then begin
      RegWriteStringValue(HKA, UninstKey, 'UninstallString', '"' + ExpandConstant('{app}\uninstall.exe') + '"');
      RegWriteStringValue(HKA, UninstKey, 'QuietUninstallString', '"' + ExpandConstant('{app}\uninstall.exe') + '" /SILENT');
    end;
  end;
end;
