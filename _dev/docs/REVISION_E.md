# Analytic BREX Layer Evaluator — Guide Revision E

**Superseded by [REVISION_F.md](REVISION_F.md)** (December 18, 2026). Keep this file as the Revision E record. The current claim matrix and the Revision F check are `REVISION_F.md` and `docs_pdf/verify_rev_f_claims.py`.

**Application version:** 1.0.0  
**Guide revision:** E  
**Release date:** December 11, 2026  

December 11 claims for the User Guide and the Developer Guide. The books were edited in place for Revision E on December 11, 2026. The December 11 history row below keeps that wording. Current Revision F claims are in `REVISION_F.md`.

Command recipes for `Evaluate-cli.exe` are in the User Guide, chapter 10. The Developer Guide describes the implementation and does not repeat the recipes.

---

## Revision history row (both guides)

| Application version | Revision | Date | Change |
|---|---|---|---|
| 1.0.0 | E | December 11, 2026 | Default install `C:\IPS\able`. The setup does not request administrator rights. Theme crossfade is 350 ms with slot cards lagging 350 ms; the switch has no mouse-over tooltip. Launch loads the shipped Layer 1 and Layer 2 built-ins. Built-ins are the S1000D 010-00 default, the USAF BREX, and the GA-ASI BREX. Open at line follows the markup's rule. HTML prints Tabloid landscape. CLI examples require `--out` with `--format`. Test counts 26/47. |

---

## Claim → evidence

| Claim | Evidence |
|---|---|
| Default install folder is `C:\IPS\able`. The setup does not request administrator rights. PATH is not changed. Logs stay in `%LOCALAPPDATA%\ABLE\logs` and survive uninstall. The uninstall entry is under HKCU for the installing user. The uninstaller is `uninstall.exe` plus `uninstall.dat`. Current Inno Setup stores uninstaller messages in `uninstall.exe` and does not write `uninstall.msg`. | `able_1.0.0.iss` `DefaultDirName=C:\IPS\able`, `PrivilegesRequired=lowest`, `ChangesEnvironment=no`, log dir `{localappdata}\ABLE\logs` with `uninsneveruninstall`. `RenameUninstaller` copies `uninstall.msg` only when Inno created it. `Test-AbleInstall.ps1` reads `HKCU\...\Uninstall\{AppId}_is1` |
| Executables are `Evaluate.exe` and `Evaluate-cli.exe` | `able_1.0.0.iss` `GuiExe` / `CliExe`; `align_brex.py`; `align_brex_cli.py` |
| The User Guide and Developer Guide ship as `pugeda.guides_able_v1.0.0.zip`. They are not installed under `C:\IPS\able` and they are not inside `setup_able_v1.0.0.exe`. The zip is written only after both files match `guides_expected.txt`. | `Publish-AbleRevisionF.ps1` `Test-ExpectedGuides`; `able_1.0.0.iss` `Excludes` and `InstallDelete`; `Build-AblePackage.ps1` `Test-ClearedGuides` |
| The window settles in the light theme. The first paint is the other theme, then one crossfade into light. Later switches are session-only. | `align_brex.py` sets the opposite theme, then `schedule_initial_transition`; `AbleApp` is constructed with `theme="light"` |
| Main chrome crossfades for 350 ms. Layer and Iteration cards (`theme_slot`) wait 350 ms, then fade for 350 ms. A click during the fade reverses it. | `theme_switch.py` `THEME_FADE_MS`, `PANEL_DELAY_MS`, `PANEL_FADE_MS`; `gui.py` `toggle_theme`, `_reverse_theme_animation` |
| The day/night switch has no text label and no mouse-over tooltip. Its accessible name is "Switch to dark mode" or "Switch to light mode". Enter or Space activates it. | `gui.py` `tooltip_text` returns None for `theme`; `accessible_name`; `on_key` Return/space calls `activate` |
| There is no `_THEME_HOLD_KEYS` and no `primary_ms`. The title band is part of the main fade. | Those names are absent from `able/*.py`. `toggle_theme` tags only `theme_slot` cards as the lag group |
| A normal Layers start with no file arguments loads Layer 1 and Layer 2 from the built-in files when those files exist. Layer 3 stays empty. | `align_brex.py` `builtin_brex()` and `demo_brex("L2")` |
| Built-in files live in `_internal/builtin` (fallback `builtin/`). Layer 1 is the S1000D default, issue 010-00. Layer 2 is the United States Air Force BREX. The file name is `L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-01_EN-US.XML` and its issueInfo is issueNumber 004, inWork 00. Layer 3 is the General Atomics Aeronautical Systems BREX, issue 002-00 (`L3-DMC-GAASIB0-00-00-00-00-00AAA-022A-D_002-00_EN-US.XML`). They are not synthetic demo modules. | `session.builtin_dir`, `builtin_brex`, `demo_brex`; the three files under `_dev/source/_internal/builtin/` |
| Empty slots show Browse, and Use built-in when the matching `L1-*.xml`, `L2-*.xml`, or `L3-*.xml` exists. There is no file drag-and-drop onto a slot. Column dividers, the splitter, and the log thumbs drag. | `gui.py` slot buttons; no drop binding; `_drag_column`, splitter drag, `_sb_drag` |
| Apply to BREX is a real control on a course of action that has S1000D change markup. The first Apply asks "Allow BREX changes?" with Allow and Deny. Allow then asks "How should ABLE apply corrections?" with Apply all now and Apply manually. Allow lasts 30 minutes or until the app closes (`APPLY_AUTH_SECONDS = 30 * 60`). Compare does not ask. If the target file is not writable, the message is "BREX file is not writable". Built-in files are not a special read-only class. A course with no markup has no Apply control. Copy XML remains available. | `gui.py` `detail_markup`, `ensure_apply_auth`; `gui_dialogs.py` `ask_allow_deny`, `ask_apply_scope`; `brex_apply.py` |
| Open at line opens the BREX the recommended markup changes. When two layers share a data module code, the rule id inside the markup selects the copy. | `open_at.py` `markup_rule` |
| An element with `changeType="delete"`, and everything inside it, is left out of the rule index. | `engine/loader.py` module docstring and `_is_delete` |
| Export writes two HTML files, the comparison page and the findings page. Print CSS is `@page{size:17in 11in;margin:0.5in}`. Export opens both at page height, at the left when the screen is wider than the page, otherwise centered. A PDF is saved beside each HTML file and left closed. The evaluation workbook is written from the evaluation template, and a selected workbook opens its folder instead of Excel. Finding details expand and collapse on the findings page. Overlap, Duplicate, and Aligned tables use fixed columns. Export writers are html, xlsx, csv, json. | `html_report.py` `@page` size; `session.write_reports` and `report_launch_paths`; `xlsx_report.py` evaluation template; Expand/Collapse; `table-layout:fixed`; `session.FORMATS` |
| The evaluation result is Fragmented when any finding is an error or a warning, and Cohesive when it is not. The report card uses those two words. The window and the command line still lead with the error count when there is an error. | `html_report.py` `_result_card`; `gui_model.py` `verdict_state`; `reports/common.py` `verdict` |
| `schemas\` ships `findings.schema.able-1.1.json`. The issue check reads `xsi:noNamespaceSchemaLocation` from the BREX. The package does not include `brex.xsd`. | `source/schemas/`; `loader.py` reads the attribute; no `.xsd` in the tree |
| CLI: `--format` without `--out` exits 3. With `--out` and no `--format`, JSON is written. `--l1 builtin` is the Layer 1 built-in. Exit codes 0, 1, 2, 3, 4, 5, 70. Verify mismatch is exit 1 and prints `ABLE-V001 FAIL`. A match prints `OK: record hash`. | `able/cli.py` |
| `--include-aligned` adds aligned and single-layer rules to HTML, XLSX, and CSV. `--pairs` maps `1-2`, `2-3`, and `1-3` to `L1-L2`, `L2-L3`, and `L1-L3`. `--fail-on` is `error` (default), `warning`, `info`, or `never`. | `able/cli.py` `_pairs_arg`, `_fail_code`, `--include-aligned` |
| Unknown option is `ABLE-E011` (exit 3). Missing built-in is `ABLE-E001` with text `error: L1: built-in BREX not found in _internal/builtin` (exit 2). Stopped is `ABLE-E020` (exit 4). Internal error is `ABLE-E070` (exit 70) and a crash log under `%LOCALAPPDATA%\ABLE\logs`. Verify also fails `ABLE-V001` when a stored input path still exists and its SHA-256 differs. | `cli.py` `usage_line`, `cmd_verify`, crash handler; `session.resolve_input` |
| The logger threshold is `--log-level`, else `ABLE_LOG_LEVEL`, else `info`. The only logger line in 1.0.0 is the RunError line on stderr: ISO timestamp, level, stage `run`, then the code and message. Load warnings are printed separately and are not filtered by that threshold. | `cli.py` `Log` and the single `log("error", "run", ...)` call |
| `Evaluate-cli.exe` is a one-file console PyInstaller build, UPX off, tkinter excluded, with the four Geist variable fonts inside the bundle. Entry is `align_brex_cli.py` → `able.cli.main` → `able.session`. | `packaging_build/Evaluate-cli.spec`; `align_brex_cli.py` |
| `tests/test_gui.py` has 28 test functions. `tests/test_app.py` has 55. Counted from `def test_` on December 18, 2026. | `def test_` counts |

---

## Explicit corrections (do not leave these as current)

| Obsolete statement | Current fact |
|---|---|
| Install folder `%LOCALAPPDATA%\Programs\IPS\able\1.0.0` | `C:\IPS\able`. The setup does not request administrator rights |
| The install folder holds both guide PDFs next to the executables | The guides ship only in `pugeda.guides_able_v1.0.0.zip`. They are not installed under `C:\IPS\able` and they are not inside the setup. |
| Theme tooltip "Switch between the light and dark themes" | No mouse-over tooltip |
| Title band does not fade; `primary_ms`; `_THEME_HOLD_KEYS` | Main fade includes the title band; slot cards lag |
| Layer 1 built-in is issue 001-00 | Issue 010-00 |
| Layer 2 and Layer 3 built-ins are synthetic modules with induced errors | USAF BREX issue 004-00 and GA-ASI BREX issue 002-00 |
| Figures 2-1 and 3-1 show the window before any BREX is loaded, as a normal start | A normal start loads Layer 1 and Layer 2 |
| Chapter 10.2 iterations example uses `--format json` without `--out` | That command exits 3. `--format` requires `--out` |
| Verify prints `PASS` | Verify prints `OK: record hash` |
| `schemas\` includes `brex.xsd` | Findings JSON schema only; issue check does not load an XSD |
| GUI tests 20, app tests 38 (and the earlier 17). The December 11 insert recorded 26 and 47. | 28 and 55, counted December 18, 2026. The history row keeps 26/47 as the record of that insert. |
| One HTML page, and no PDF writer. The report prints on US Letter or Letter landscape, and a workbook starts Excel. | Two HTML files. Print CSS is 17 in by 11 in. A PDF is saved beside each HTML file and left closed. A selected workbook opens its folder. |
| Layers says Select Compare, the running verdict is Comparing, and a file that cannot be used says Comparison did not run. | Layers says Evaluate. The running headline is Evaluating. The can't-use headline is Evaluation did not run. Iterations still says Compare. |
