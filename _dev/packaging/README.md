# Analytic BREX Layer Evaluator (ABLE) 1.0.0: packaging prep

Prepared 2026-12-04 (Pacific); current release updated 2026-12-18 for Application Version 1.0.0 | Revision F. Release Date December 18, 2026.
The executables are compiled on the developer's PC with `..\Build-Able.ps1`. The two guide PDFs are in `..\guides`.
`Publish-AbleRevisionF.ps1` checks them with `docs_pdf\verify_rev_f_claims.py` and against `..\guides_expected.txt`
before it writes a submission. They ship only as `pugeda.guides_able_v1.0.0.zip`. They are not installed under `C:\IPS\able`
and they are not inside `setup_able_v1.0.0.exe`.

## Release 1.0.0 Revision F (2026-12-18)

- Guides: `ABLE_1.0.0_User_Guide.pdf` and `ABLE_1.0.0_Developer_Guide.pdf`, both
  "Application Version 1.0.0 | Revision F", Release Date December 18, 2026. The revision summary lists Version 1.0.0 and Rev A through Rev F. Rev F is the current revision. The books were edited in place.
  Claims: `..\docs\REVISION_F.md`. The whole-book check is `py -3.13 -B ..\docs_pdf\verify_rev_f_claims.py`.

## Historical: Release 1.0.0 Revision E (2026-12-11)

This section is the December 11 record. It is not the current release.

- Guides: `ABLE_1.0.0_User_Guide.pdf` and `ABLE_1.0.0_Developer_Guide.pdf`, both
  "Application Version 1.0.0 | Revision E", publication date December 11, 2026. The books were edited in place.
  `build_guides.py` does not splice pages back into them. Hashes are in `..\guides_expected.txt`.
  Claims: `..\docs\REVISION_E.md`. The whole-book check is `py -3.13 -B ..\docs_pdf\verify_rev_e_claims.py`.
- Install folder: `C:\IPS\able`. `setup_able_v1.0.0.exe` does not request administrator rights. The folder holds
  `Evaluate.exe` and `Evaluate-cli.exe`. PATH is not changed. Logs stay in `%LOCALAPPDATA%\ABLE\logs`.
- Built-ins in `_internal\builtin`: S1000D default issue 010-00, United States Air Force BREX issue 004-00
  (`L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-01_EN-US.XML`), and General Atomics Aeronautical Systems BREX
  issue 002-00. They are not synthetic demo modules. A normal Layers start loads Layer 1 and Layer 2.
  Layer 3 stays empty until Browse or Use built-in.
- Uninstaller files are `uninstall.exe` and `uninstall.dat`. Current Inno Setup stores uninstaller messages
  inside `uninstall.exe` and does not write `uninstall.msg`.
- Schemas folder ships `findings.schema.able-1.1.json` and does not include `brex.xsd`.
- `Publish-AbleRevisionE.ps1` writes `CB_submission_<stamp>_able100revE` and moves older
  `CB_submission_*_able100*` directories in that share into `_superseded`.

## Historical: Release 1.0.0 Revision D (2026-12-07)

This section is the December 7 record. It is not the current release.

- Guides: `ABLE_1.0.0_User_Guide.pdf` and `ABLE_1.0.0_Developer_Guide.pdf`, both
  "Application Version 1.0.0 | Revision D" (Revision B WeasyPrint body + Revision D insert). Rebuild with
  `py -3.13 -B ..\docs_pdf\build_guides.py`. Hashes are in `..\guides_expected.txt`. Claim matrix:
  `..\docs\REVISION_D.md`.
- Builtins: package `able_v1.0.0\_internal\builtin` must include `L1-*.xml`, `L2-*.xml`, and `L3-*.xml` so Layers 1–3
  show **Use built-in**. The setup does not install a `builtin` folder beside `Evaluate.exe`. An upgrade removes a leftover `baked-in-brex.zip` beside `Evaluate.exe` and under `_internal\builtin`.
- Build: `..\Build-Able.ps1 -UninstIconPass2`. It refuses to run if `able_v1.0.0` already exists here; move the
  previous one aside first. It copies `..\RELEASE.json` (revision D) into `able_v1.0.0`.

## Prior: Release 1.0.0 Revision C (2026-12-06)

- Guides were Application Version 1.0.0 | Revision C (superseded by Revision D).
- Build: `..\Build-Able.ps1 -UninstIconPass2`. It refuses to run if `able_v1.0.0` already exists here; move the
  previous one aside first. It copies `..\RELEASE.json` into `able_v1.0.0`.
- Signing: no Authenticode certificate is used, so the exes and the setup are NotSigned. Release integrity is a
  detached Ed25519 signature made with the release seed read in place (never copied):
  `ABLE_1.0.0_release_manifest.txt` lists the SHA-256 and size of `setup_able_v1.0.0.exe`, `Evaluate.exe`,
  `Evaluate-cli.exe` and `able_v1.0.0\SHA256SUMS`; `ABLE_1.0.0_release_manifest.sig.json` holds the algorithm,
  the public key and the signature (hex) over the exact manifest bytes (Developer Guide 17.7).
- Release: Release-App publishes `able_v1.0.0` to `C:\Projects\ABLE\1.0.0\app` and the setup, `SHA256SUMS`,
  the manifest and the signature to `C:\Projects\ABLE\1.0.0\deliverables`.
- Carbon Black: one set per app in `C:\Projects\_Shared\carbon_black\CB_submission_<stamp>_able100revC`, with four
  zips (`pugeda.able_v1.0.0.zip`, `pugeda.able_internal_v1.0.0.zip`, `pugeda.setup_able_v1.0.0.zip`,
  `pugeda.uninstall_able_v1.0.0.zip`), each under 20,000,000 bytes, plus SHA256SUMS, SHA1SUMS, HASHLIST, both
  guide PDFs, the manifest and the signature. Earlier ABLE sets are moved to `_superseded`.
- Changes in this revision: see `..\CHANGELOG.md`.

## App source layout (`..\app`)

```
app\
    align_brex.py               entry point for Evaluate.exe (tkinter GUI)
    align_brex_cli.py           entry point for Evaluate-cli.exe (compare, iterations, verify)
    able\                      Python package: gui, gui_dialogs, gui_model, theme, glyphs_tk, session, cli,
                                markup (S1000D change markup), iterations, snippet_format
    able\engine\               loader, paths, values, pairing, classify (seven categories), report, jcs
    able\reports\              html_report, xlsx_report (zipfile only), csv_report, glyphs, common
    fonts\                     Geist and Geist Mono (TTF), loaded for this process only on Windows
    _internal\builtin\         shipped BREX files: S1000D 010-00, USAF 004-00, GA-ASI 003-00 (not synthetic demos)
    schemas\findings.schema.able-1.1.json
    samples\                   able.findings/1.1 sample JSON (Layers, Layers with all seven categories, Iterations)
    tests\                     python -B -m unittest discover -s tests
    packaging_build\           Evaluate.spec, Evaluate-cli.spec (PyInstaller)
```

## Compile the app (on the developer's PC, 64-bit Python 3.13)

1. Copy `app\` to the PC, for example `C:\Projects\ABLE\_dev\app`.
2. In that folder run the tests: `py -3.13 -B -m unittest discover -s tests -v` (set `PYTHONDONTWRITEBYTECODE=1`).
3. Build both executables with PyInstaller 6.22 (one folder for the GUI, one file for the CLI):
   ```
   py -3.13 -B -m PyInstaller --noconfirm --distpath dist --workpath build packaging_build\Evaluate.spec
   py -3.13 -B -m PyInstaller --noconfirm --distpath dist --workpath build packaging_build\Evaluate-cli.spec
   ```
4. Assemble one app folder for `Build-AblePackage.ps1 -AppDir`:
   ```
   dist\able\
       Evaluate.exe            from dist\Evaluate\
       _internal\                from dist\Evaluate\ (PyInstaller one-folder runtime)
       Evaluate-cli.exe        from dist\
       fonts\  schemas\             copied from app\
       _internal\builtin\           copied from app\_internal\builtin\
   ```
   The app looks for `fonts` and `schemas` next to the exe; built-in BREX files live in `_internal\builtin`.
5. Run `Build-AblePackage.ps1 -AppDir dist\able`. It hash-checks `..\guides` against `guides_expected.txt`
   and does not copy the PDFs into `able_v1.0.0`.
6. Compile the setup with ISCC (`able_1.0.0.iss`), then `Publish-AbleRevisionF.ps1`, which writes
   `pugeda.guides_able_v1.0.0.zip` and runs `Test-AbleInstall.ps1`. Do not use `New-AbleCarbonBlackZip.ps1` for Revision F.

## Names (Design HANDOFF.md section 13)

The executables were locked by the architect on 2026-12-03 at 10:35 PM and 10:38 PM PT as `align-brex.exe` and
`align-brex-cli.exe`. On 2026-12-04 at 8:35 AM PT the architect renamed them to `Evaluate.exe` and `Evaluate-cli.exe`.
On 2026-12-04 at 1:11 AM PT the architect renamed the app: title "Analytic BREX Layer Evaluator", short name
ABLE (lowercase `able` in file and folder names). The installer, package, install, log and guide names below follow that.
The error-code prefix stays ABLE-Exxx. Revision E installs to `C:\IPS\able`. The setup does not request administrator rights.

| Item | Name |
|---|---|
| GUI executable | `Evaluate.exe` |
| Command-line tool | `Evaluate-cli.exe` |
| Installer | `setup_able_v1.0.0.exe` |
| Distribution package | `able_v1.0.0` |
| Install location | `C:\IPS\able` (current user, no administrator rights) |
| Carbon Black submission | `pugeda.able_v1.0.0.zip`, `pugeda.setup_able_v1.0.0.zip`, and `pugeda.guides_able_v1.0.0.zip` (both guide PDFs). Every Carbon Black zip file name starts with `pugeda.`. The setup zip also carries `uninstall.exe` and `uninstall.dat` when they fit. Current Inno Setup does not write `uninstall.msg`. Each archive is a real `.zip` under 20,000,000 bytes. The PyInstaller runtime is another zip only when the app zip would otherwise reach that limit. The build PC is not scanned. After the zips are packaged they go to the shared drop `C:\Projects\_Shared\carbon_black`, and the scan runs on that server. Older `CB_submission_*_able100*` folders are moved to `_superseded`. |
| Log folder | `%LOCALAPPDATA%\ABLE\logs\` |
| User Guide | `ABLE_1.0.0_User_Guide.pdf` (Developer Guide, "Installed components") |
| Developer Guide | `ABLE_1.0.0_Developer_Guide.pdf` (Developer Guide, "Installed components") |

## Files in this folder

| File | Purpose |
|---|---|
| `able_1.0.0.iss` | Inno Setup 6 script for `setup_able_v1.0.0.exe`. Signing is optional and off by default (`/DSIGN=1` turns it on). |
| `Build-AblePackage.ps1` | Lays out `able_v1.0.0` without the guide PDFs, after those PDFs match `guides_expected.txt`, and writes `SHA256SUMS` inside it. |
| `New-AbleCarbonBlackZip.ps1` | Builds `pugeda.setup_able_v1.0.0.exe` (setup plus both guide PDFs, optional installed `uninstall.exe`), checks both guides are inside, checks the size is under 20 MB. |
| `Test-AbleInstall.ps1` | Post-install check: install path, both exes, no guide PDFs in the install tree, log folder writable, uninstall entry, hashes against `SHA256SUMS`. |
| `README.md` | This file. |

All scripts are Windows PowerShell 5.1, standard cmdlets and .NET only, offline. They start no executables
(except `Test-AbleInstall.ps1 -RunCli`, which runs `Evaluate-cli.exe --help` only when you ask). They refuse
paths under `C:\Projects\_Keys` and the user's `.s1kv` and `.s1kg` folders. They create no .TXT variants.

## Installed layout (HANDOFF.md section 13, Developer Guide "Installed components", User Guide 2.2)

```
C:\IPS\able\
    Evaluate.exe
    Evaluate-cli.exe
    SHA256SUMS                                          hash list of the package (used by Test-AbleInstall.ps1)
    schemas\                                            findings.schema.able-1.1.json (no brex.xsd)
    fonts\                                              Geist and Geist Mono
    reports\                                            every report is written here, beside Evaluate.exe
    _internal\                                          PyInstaller one-folder runtime (hidden), including builtin\
    uninstall.exe, uninstall.dat                        Inno uninstaller. Messages stay inside uninstall.exe; uninstall.msg is not written
%LOCALAPPDATA%\ABLE\logs\                        created by setup, kept on uninstall
```

Start menu folder `IPS\able 1.0.0`: Analytic BREX Layer Evaluator, Uninstall able 1.0.0.
The guides are not installed and have no Start menu entries. Optional desktop icon (unchecked by default).
The installer does not change PATH (User Guide 2.2). Uninstall removes the install folder only; logs and
exported reports stay (User Guide 2.2).

## Placeholders and configurable values

- App icon and setup icon: the approved concept A icons. Build-Able.ps1 passes `..\..\icon\app.ico` and
  `setup.ico` (copies of `able_A.ico` and `able_A_setup.ico`) to `able_1.0.0.iss`. Run by hand, the script uses `..\icon\app.ico` and `..\icon\setup.ico` when they
  exist, or `/DAppIcon=<path>` and `/DSetupIcon=<path>`; `/DRequireIcons=1` makes them mandatory.
  The minus-tab `uninstall.exe` icon uses the suite's two-pass procedure in `C:\Projects\_Shared\tools\installer_icon`.
- Security marking: placeholder. `Build-AblePackage.ps1 -SecurityMarking "<text>"` records it in
  `packaging_options.json`, beside `able_v1.0.0`, not inside it.
- Finding-ID prefix: `Build-AblePackage.ps1 -FindingIdPrefix BA-` (default `BA-`). Recorded in
  `packaging_options.json`. The packaging never writes it into the app.

## Steps for the developer (Windows PowerShell 5.1)

Open Windows PowerShell 5.1 and go to this folder:

```powershell
Set-Location C:\Projects\ABLE\_dev\packaging
```

### 1. Build the package folder able_v1.0.0

Set the path to the built app. The guides in `..\guides` are hash-checked and are not copied into the package.
Add `-DryRun` first to see the plan without writing.

```powershell
$app    = 'C:\Projects\ABLE\_dev\<build>\dist\able'          # folder with Evaluate.exe and Evaluate-cli.exe
.\Build-AblePackage.ps1 -AppDir $app -OutputRoot . -DryRun
.\Build-AblePackage.ps1 -AppDir $app -OutputRoot .
Get-ChildItem .\able_v1.0.0
```

If `schemas\`, `_internal\builtin\` or `fonts\` are somewhere else, pass `-SchemasDir`, `-BuiltinDir`
or `-FontsDir`. `-BuiltinDir` copies into `able_v1.0.0\_internal\builtin`. Use `-AllowMissingData` only for tests. A hash mismatch in `..\guides_expected.txt` stops the script before it writes the package.

### 2. Compile the setup (unsigned)

```powershell
& 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe' .\able_1.0.0.iss
Get-FileHash -Algorithm SHA256 .\Output\setup_able_v1.0.0.exe
```

Signing, only when a certificate and signtool.exe exist:

```powershell
& 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe' /DSIGN=1 "/Ssigntool=C:\path\signtool.exe sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a `$f" .\able_1.0.0.iss
```

### 3. Install and check (only when you decide to install)

```powershell
.\Output\setup_able_v1.0.0.exe
.\Test-AbleInstall.ps1
```

Silent install, if wanted: `.\Output\setup_able_v1.0.0.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART`.
To get the installed `uninstall.exe` for Carbon Black without leaving ABLE installed, install to a temporary
folder on C: with `/DIR=`, copy `uninstall.exe` out, then uninstall it.

### 4. Build the Carbon Black submission set (Revision F)

Before those release steps, run `py -3.13 -B ..\docs_pdf\check_report_run_record.py`. It writes a Layers report and an Iterations report and fails unless every report file ends with the run record. The section opens with the Run record heading. The record shows Application Version 1.0.0, Revision F, and Release Date December 18, 2026 under Revision. `Publish-AbleRevisionF.ps1` runs this check with the guide check.

On the build PC run `..\Publish-AbleRevisionF.ps1`. It runs the unit tests, `Build-Able.ps1`, the silent install
to `C:\IPS\able`, and `Test-AbleInstall.ps1 -RunCli` before it packages anything. The build PC is not scanned.
Do not use `New-AbleCarbonBlackZip.ps1` for this release: it writes a zip whose name ends in `.exe`.

```
pugeda.able_v1.0.0.zip          Evaluate.exe, Evaluate-cli.exe, fonts\, schemas\,
                                RELEASE.json, SHA256SUMS, and _internal\ (including _internal\builtin\) when the archive stays under the limit
pugeda.setup_able_v1.0.0.zip    setup_able_v1.0.0.exe, plus uninstall.exe, uninstall.dat, and uninstall.msg when they fit
pugeda.setup_able_v1.0.0-2.zip  setup_able_v1.0.0-2.bin, only when the setup executable is capped at 19,500,000 bytes
pugeda.guides_able_v1.0.0.zip   ABLE_1.0.0_User_Guide.pdf and ABLE_1.0.0_Developer_Guide.pdf
pugeda.uninstall_able_v1.0.0.zip the uninstaller files, only when adding them would put the setup zip at 20,000,000 bytes or more
```

Extract `pugeda.setup_able_v1.0.0.zip` and `pugeda.setup_able_v1.0.0-2.zip` into the same folder before running the setup.
`setup_able_v1.0.0-2.bin` has to sit beside `setup_able_v1.0.0.exe`.

`pugeda.guides_able_v1.0.0.zip` is written only after both PDFs match `..\guides_expected.txt`. The setup script
excludes those two file names, and an upgrade deletes them from `C:\IPS\able` if an earlier install left them there.

The setup already built on a PC that packaged the guides inside `setup_able_v1.0.0.exe` has to be compiled again.
`-PackageOnly` refuses in that case. `-RebuildSetup` checks the guides, takes them out of `able_v1.0.0`,
recompiles the setup, installs, and then writes the zips. It does not run PyInstaller again.

If `pugeda.able_v1.0.0.zip` would be 20,000,000 bytes or larger, leave `_internal\` out of it and put only that runtime
in `pugeda.able_internal_v1.0.0.zip`. Every archive is a real `.zip` and stays under 20,000,000 bytes. Each zip also
holds `MANIFEST.csv`, `SHA256SUMS`, `SHA1SUMS` and `CB_README.md`. No build scripts, no UPX, and no `.txt` file
whose name is the zip name. Every Carbon Black zip file name starts with `pugeda.`.

The build PC is not subject to Carbon Black. Run the unit tests, `Build-Able.ps1`, the silent install to
`C:\IPS\able`, and `Test-AbleInstall.ps1` before any scan, and do not wait on a sensor result to install.
After the zips are packaged, copy the set to the shared network drop
`C:\Projects\_Shared\carbon_black\CB_submission_<stamp>_able100revF` (the same share earlier ABLE releases used).
The scan runs on that server. Do not claim a sensor pass from the build PC.
`New-AbleCarbonBlackZip.ps1` remains in the tree for reference only.

## Exit codes

| Script | 0 | 1 | 2 |
|---|---|---|---|
| `Build-AblePackage.ps1` | package written (or dry run ok) | | refused (bad input) |
| `New-AbleCarbonBlackZip.ps1` | ZIP written, checks passed | a check failed (for example oversize) | refused (bad input) |
| `Test-AbleInstall.ps1` | all checks passed | at least one check failed | |
| `Publish-AbleRevisionF.ps1` | tests, install, zips, and the shared drop | tests, build, or install failed | a zip reached 20,000,000 bytes, or the shared drop is missing |

## Notes and open points

- The Carbon Black zips end in `.zip`, and every zip file name starts with `pugeda.`. The guide PDFs are in `pugeda.guides_able_v1.0.0.zip` only.
- "Under 20 MB" is checked as under 20,000,000 bytes, the stricter reading (20 MiB is 20,971,520 bytes).
- `SHA256SUMS` is installed in the install folder. It is not in the spec's "Installed components" list.
  To leave it out, delete it from `able_v1.0.0` before compiling the setup and pass its path to
  `Test-AbleInstall.ps1 -SumsPath <path>`.
- Authenticode signing stays off unless you compile with `/DSIGN=1` and a certificate exists. Revision C is
  signed by the detached Ed25519 release manifest instead (Developer Guide 17.3, 17.7).
