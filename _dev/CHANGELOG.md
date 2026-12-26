# ABLE changelog

All entries are for Analytic BREX Layer Evaluator (ABLE) Application Version 1.0.0. Dates are Pacific time.

## Paired-rules left header (2026-12-26)

- On screen the Current Layering Integrity Tableau left header is a black banner. The eyebrow is BREX LAYERING ASSESSMENT REPORT in cyan with letter spacing. The title is white. Generated, Layers, and Not loaded labels are white. The generated time and the loaded layer names are cyan. The PDF control is a light outlined pill. The selected pair link is a blue pill.
- Print and PDF use a printer-friendly left header: white background, dark text, and a light pair pill, so printing conserves ink. The PAIRED RULES card is unchanged.

## Evaluation report header font sizes (2026-12-25)

- The title Analytic BREX Layer Evaluator Report stays 24pt. The eyebrow BREX LAYER EVALUATION is 8.5pt. The two meta lines under the title are 9pt. Print uses the same three sizes.

## Evaluation report title size (2026-12-23)

- The title Analytic BREX Layer Evaluator Report is 24pt. The previous title was 56px, which is 42pt. A uniform shrink to 57.14% brings that title to 24pt and keeps the header height and width ratio.

## Evaluation session card alignment (2026-12-23)

- The session result block text is right aligned at the right margin.
- SESSION RESULT matches the left header eyebrow font and style. It is Segoe UI at 18px, weight 600, letter spacing 5.5px, and `#E08A52`. SESSION RESULT is top aligned with the left header text.
- Line 2 stays bold and is right aligned.

## Evaluation session card updated samples (2026-12-23)

- The evaluation session result block follows the window light or dark mode. In light mode the block has a white background and lines 3, 4, and 6 are black. In dark mode the block has a black background and lines 3, 4, and 6 are white.
- Line 2 reads Optimized, Compliant, or Non-Compliant. It is bold and centered. In light mode, Optimized is `#0070C0`, Compliant is `#339933`, and Non-Compliant is `#C00000`. In dark mode, Optimized is `#40B0FF`, Compliant is `#66CC66`, and Non-Compliant is `#FF4040`. The error and warning values use that result color.
- SESSION RESULT stays `#E08A52`. The border stays 2pt and follows the Evaluation Session Result.

## PDF window order (2026-12-23)

- A PDF launched from ABLE stays above every other window, message box, and object. An ABLE HTML report may stay above that PDF.

## Evaluation session card fill (2026-12-23)

- The evaluation session result block has a white background in light mode and in dark mode. Lines 3, 4, and 6 are `#000000`, and the error and warning values are `#800000`. The border stays 2pt and follows the Evaluation Session Result. The left header stays a black rectangle.

## Evaluation report left header (2026-12-23)

- The comparison and findings reports use a black left header with a blue frame. The eyebrow is BREX LAYER EVALUATION. The title is Analytic BREX Layer Evaluator Report. The first meta line is Generated, the date and time, Version, the version, Compared, and the compared layers. The second meta line is S1000D Issue, the issue number, Rules, the compared count, and compared. Labels are white. The date and time, version, layer names, issue number, compared count, and compared are cyan. The PDF button stays under that panel.

## Session result card type (2026-12-23)

- Line 1 is SESSION RESULT, in Calibri at 9pt and `#E08A52`. Line 2 is the Evaluation Session Result in Segoe UI at 22pt. Optimal is `#0070C0`, Compliant is `#339933`, and Non-Compliant is `#B91C1C`. Line 3 is `Conformance Posture:` plus the posture word, in Consolas at 10pt. The label is regular, and the posture word is bold. Lines 4, 5, and 6 are Consolas at 9pt. The count values are bold. On the light block, lines 3, 4, and 6 are `#000000`, and the error and warning values are `#800000`. On the dark block, those lines are white, and the error and warning values are `#FF8A8A`.

## Session result card type and gradient (2026-12-23)

- Optimal, Compliant, and Non-Compliant are upright. Lines 4, 5, and 6 are 2pt smaller than line 3. Lines 2 and 3 use a light-to-dark gradient of the assigned result color, from the bottom right of the conformance posture line to the top left of the evaluation result.

## Apply dialogs and windows on top (2026-12-23)

- In light mode, Allow BREX changes? and How should ABLE apply corrections? use dark-mode accents and a 7pt border in `#1A253D`. In dark mode, they use light-mode accents and a 7pt border in `#E08A52`.
- Every window and message box stays above the GUI and the other windows while it is displayed.

## Session result borders and Outfit card lines (2026-12-23)

- The session-result border and the paired-rules border are 2pt. The border follows the Evaluation Session Result: Optimal, Compliant, or Non-Compliant.
- Optimal is a light-blue feathered border with a blue band, white and silver hints, and gold rays. Compliant is vibrant light green with a reddish-burnt-brown feather. Non-Compliant is bright red with maroon and a small black accent, and the path is broken.
- Line 2 of the session-result card is the italic Evaluation Session Result in Outfit. Line 3 is 4pt larger than the previous line 3 size. Lines 4, 5, and 6 use the same Outfit size as line 3. Conformance Posture, findings, errors, warnings, and aligned or single-layer are bold. The count values stay regular. The paired-rules block uses Outfit for its count and for Loaded pairs, and Loaded pairs is 4pt larger.

## Session result categories and report presentation (2026-12-22)

- The declared Layers posture words are Cohesive, Coherent, Overlapping, Permissive, Fragmented, and Fractured. Optimal applies only to Cohesive. Compliant applies to Coherent, Overlapping, and Permissive. Non-Compliant applies to Fragmented and Fractured. Disjointed remains the Iterations moved-only word. Normalized stays defined and unemitted.
- The session word is the worst finding. The Evaluation Logic Model records the category analysis, the pairing method, and why that worst-finding rule is the source of truth for one layer and for the L1-L2-L3 chain.
- Line 1 of the session-result card is Session result, in `#E08A52`. Line 2 is the Evaluation Session Result. Line 3 is `Conformance Posture:` plus the posture word. Lines 3 through 6 use the report-info subtitle font and size.
- The session-result border and the paired-rules border are 6.5pt. The black stops are removed from the Fractured, Fragmented, and Permissive gradients. The border still follows the worst category. A full or partial conflict selects the Fractured border.
- On screen the report launches at 90% zoom. The window keeps the 17 by 11 ratio. It is centered when it fits. If the screen is wider than the report window, the window launches at the max height and stays anchored to the left limit.
- In light mode, Export results uses dark-mode accents and a 7pt border in `#1A253D`. In dark mode, it uses light-mode accents and a 7pt border in `#E08A52`. The Export results window stays above the other windows.
- Application Version 1.0.0, Revision F, Release Date December 22, 2026.

## Report sheet, export, and session block (2026-12-22)

- Header separators on the evaluation reports and the paired-rules report are larger, so each field has a visible start and end.
- Except the session category word, text in the session result block is white when the block is dark and black when the block is light.
- The session result border is 9pt. It keeps the assigned color range and is blended so the edge has no sharp lines.
- The evaluation session report does not scale with the window. It prints as an 11 in by 17 in landscape sheet. On launch the window uses the full work-area height, stays anchored to the left limit, and shows the left and right margins and the session result block.
- Export writes only the selected formats. When HTML is selected, Export opens the comparison HTML report and the reports folder. The findings page stays closed. When HTML is not selected, Export opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and the reports folder. One export event opens one report of the launched format.

## Session result card (2026-12-21)

- The session-result card shows the session category for that run. The border follows the most serious result in the block.

## Report documentation (2026-12-20)

- The User Guide, the Developer Guide, the Evaluation Logic Model, the Revision F claim matrix, the repository notes, and the briefings that describe export now match the report behavior on main. Export opens the HTML reports and the reports folder only when HTML is selected. The report window keeps the 17 by 11 ratio. The PDF button opens the PDF and the reports folder. Table headers are bold. The session result text uses the contrast colors of the opposite mode.
- The December 18 revision-history row still records the export sentences checked that day.

## Report export, window, PDF, and session result (2026-12-20)

- Export always writes HTML to the reports folder. When HTML is selected, Export opens the HTML reports and the reports folder. When HTML is not selected, the HTML reports stay closed and Export opens the reports folder. XLSX, CSV, JSON, and the PDFs written during export stay closed. Each path opens once.
- The report window uses the largest height that keeps the 17 by 11 ratio. When the screen is wider than that window, the window sits 0.25 in from the left and top limits and fills the top-left quadrant at that ratio. On screen the report has a 1 in top and bottom margin and a 0.33 in left and right margin, shows its full width, and scales with the window and with zoom.
- The PDF button saves the PDF beside the HTML file and opens the PDF and the reports folder.
- The session result block uses the opposite of the GUI light or dark mode. Text uses the contrast colors of that opposite mode. A bright border outlines the block.
- Table headers on every HTML report, and on the PDF printed from that HTML, are bold. Workbook header cells stay bold.

## Leftover built-in archive (2026-12-20)

- An upgrade removes a leftover `baked-in-brex.zip` under `_internal\builtin`, as well as a leftover beside `Evaluate.exe`. The post-install check fails when that archive is anywhere in the install folder. The package build stops if the archive is in the built app folder.

## User Guide voice, Figure 3-2, and leftover setup zip (2026-12-20)

- The User Guide is written in the third person. Figure 3-2 spans the page margins, with the aspect ratio kept. Figure 6-2 stays at its current width because a full-width scale would push the tables below it off the page.
- An upgrade removes a leftover `baked-in-brex.zip` beside `Evaluate.exe`. Built-in BREX files stay in `_internal\builtin`.

## Guide covers (2026-12-20)

- The User Guide and the Developer Guide covers no longer carry the orange revision badge. The identity card on each cover still reads Application Version 1.0.0, Revision F, and Release Date December 18, 2026.

## Guide revision history (2026-12-20)

- The User Guide and the Developer Guide keep the revision history on its own page. The Revision F change text wraps inside the history table. The following page holds the install and component notes.

## Setup built-in files (2026-12-20)

- The setup installs the built-in BREX files in `_internal\builtin`. The exclude for a top-level `builtin` folder is anchored to the package root, so `_internal\builtin` is installed.

## Run record (2026-12-20)

- Every report ends with the run record. The section opens with the Run record heading. Application Version is 1.0.0, Revision is F, and Release Date December 18, 2026 sits under Revision. `docs_pdf/check_report_run_record.py` checks that section before release.

## Reports folder and built-in layout (2026-12-20)

- Every report is written to the `reports` folder beside the program. When ABLE is installed, that folder is `C:\IPS\able\reports`. Export shows that folder and writes there. `--format` writes there. `--out` may name that folder. A different folder exits 3. Uninstall leaves the reports folder when it holds reports.
- The setup does not install a `builtin` folder beside `Evaluate.exe`. Built-in BREX files stay in `_internal\builtin`. An upgrade removes a leftover `builtin` folder beside `Evaluate.exe`.

## Built-in BREX files (2026-12-19)

- The shipped Layer 2 file is the United States Air Force BREX `L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-00_EN-US.XML`, issue 004-00, issued 2023-06-15, with 74 structure rules. The shipped Layer 3 file is the General Atomics Aeronautical Systems BREX `L3-DMC-GAASIB0-00-00-00-00-00AAA-022A-D_003-00_EN-US.XML`, issue 003-00, issued 2022-01-31, with 102 structure rules. Layer 1 stays the S1000D default, issue 010-00.
- The User Guide, the Developer Guide, the Logic Model, the Revision F claim matrix, and the briefings that name those files now use that identity. A Layers run of the three built-in files on December 19, 2026 compares 420 structure rules.

## Documentation check (2026-12-18)

- The User Guide, the Developer Guide, and the Evaluation Logic Model covers, and every interior page that already carries a version or revision mark, read Application Version 1.0.0, Revision F, Release Date December 18, 2026. The revision summary lists Version 1.0.0, Rev A through Rev F, and Rev F is the current revision. Current sentences now match the application: two HTML files, page-height placement, a PDF saved beside each HTML file and left closed, the evaluation workbook opening its folder, the Layers button Evaluate, the running headline Evaluating, and the can't-use headline Evaluation did not run. Iterations still says Compare.
- Test functions counted from `def test_` are 28 in `tests\test_gui.py` and 55 in `tests\test_app.py`. The December 11 history row still records 26 and 47.
- The official seven-category sample hash in the Developer Guide is `129416039b9ef3a6bf9208ef977f5f05cb3fb0378b38aadcfee782c737bddfc1`.
- The Evaluation Logic Model is `_dev\guides\ABLE_1.0.0_Logic_Model.pdf`, with the editable source in `_dev\docs\LOGIC_MODEL.md`. The December 18 proof re-ran the seven-all and iterations fixtures.
- The Logic Model was rebuilt from the December 14 comprehensive book and checked against this tree on December 18, 2026. The cover document type is Logic Model. Every page reads Application Version 1.0.0, Revision F, Release Date December 18, 2026. The book stays in the repository and stays out of the package, the setup, `C:\IPS\able`, and `pugeda.guides_able_v1.0.0.zip`.
- The orientation briefing and the user-guide briefing name Application Version 1.0.0 and Revision F as the current edition. The HTML-report briefing and the S1000D alignment overview stay on Application Version 1.0.0. The guides ship in the zip, not beside the programs.
- The Carbon Black drop is `CB_submission_<stamp>_able100revF`. `Publish-AbleRevisionF.ps1` writes that set. Every Carbon Black zip file name starts with `pugeda.`: `pugeda.able_v1.0.0.zip`, `pugeda.setup_able_v1.0.0.zip`, and `pugeda.guides_able_v1.0.0.zip`, plus `pugeda.able_internal_v1.0.0.zip`, `pugeda.uninstall_able_v1.0.0.zip`, and `pugeda.setup_able_v1.0.0-2.zip` when those archives are needed.
- The User Guide section 1.4 note about Apply to BREX is Geist 8.5, the same body face and size as the bullets around it. The Revision F history row names the December 18 guide changes instead of repeating the version and release date.
- User Guide section 12.5 and the Questions and Answers item "Does the application change my BREX files?" use the same Geist heading and body styles as the sections and questions around them.
- The User Guide glossary is a two-column table. Column A is headed Term and is centered. Column B is headed Definition and is left aligned. Each cell starts with one space.
- The Revision F claim matrix is `_dev\docs\REVISION_F.md`. `Publish-AbleRevisionF.ps1` runs `docs_pdf\verify_rev_f_claims.py` before it writes the guides zip. `_dev\docs\REVISION_E.md` remains the December 11 record.

## 1.0.0 Revision E (2026-12-11)

- Default install folder is `C:\IPS\able`. The setup does not request administrator rights. PATH is still not changed. Logs stay in `%LOCALAPPDATA%\ABLE\logs` and still survive uninstall. The uninstall entry is under HKCU for the user who ran the setup.
- Guides reissued as Application Version 1.0.0 | Revision E. The User Guide command-line chapter gives the installed `Evaluate-cli.exe` commands, including `--out` with `--format`. The Developer Guide adds the implementation behind those commands (error codes, logger line, verify hash, PyInstaller spec) and does not repeat the recipes.
- Claims brought back in line with the source: theme fade is 350 ms with Layer and Iteration cards lagging 350 ms, and the switch has no mouse-over tooltip; a normal start loads the shipped Layer 1 and Layer 2 built-ins; those files are the S1000D default issue 010-00, the USAF BREX issue 004-00, and the GA-ASI BREX issue 002-00; Open at line follows the rule the markup changes; HTML prints on Tabloid landscape. Test counts are 26 in `tests\test_gui.py` and 47 in `tests\test_app.py`.
- Claim matrix: `_dev\docs\REVISION_E.md`. Revision D remains as history.
- The User Guide and Developer Guide ship as `guides_able_v1.0.0.zip`. Both files are checked against `guides_expected.txt` before that zip is written. The setup does not install them.
- The setup executable is capped at 19,500,000 bytes. Compressed data past that cap is `setup_able_v1.0.0-2.bin`, zipped on its own, and it has to sit beside the exe to install.
- The checks row no longer has a Pause animation label. The header switch animation is not user-pausable. The User Guide and Developer Guide no longer mention that label.
- The findings HTML report shows the report header once. It is not repeated above Findings detail.
- The session result card keeps the gold mono Session result kicker and the green findings count. Fragmented is red. Cohesive stays white. Errors and warnings are yellow. The aligned line is light green.
- The evaluation workbook is written from the attached template (column widths, freezes, fills, and stylesheet). Export checks only HTML at first and opens both HTML reports at page height (17 in by 11 in). When the screen is wider than the report, the window sits at the left of the screen. Otherwise the report is centered. A selected workbook opens its folder instead of Excel.
- The evaluation workbook keeps each cell within the 32,767 characters Excel will store, so Excel opens the file without a repair prompt. A longer change-markup snippet is cut and marked truncated.
- The evaluation result reads Fragmented when the run has an error or a warning, and Cohesive when it does not. The window and the command line still lead with the error count when there is an error.

## 1.0.0 Revision D (2026-12-07)

Application and documentation alignment since Revision C:

- Theme switch: primary color lerp is about **350 ms**, with a second ~350 ms lag on secondary field tokens (`gui.py` `toggle_theme`). Title-band tokens in `_THEME_HOLD_KEYS` (navy header fill in light theme, orange separation rule, header ink) stay solid through the transition instead of fading.
- Layers slots: empty **Layer 1**, **Layer 2**, and **Layer 3** each offer **Use built-in** when `builtin/L{n}-*.xml` is present (`builtin_brex` / `demo_brex`). L1 is the S1000D default; L2/L3 are synthetic demo BREX with induced errors. `Run-Able` syncs `source\builtin` into the package before launch.
- Loading: empty-slot hint is Browse-only. File drag-and-drop onto slots is **not** implemented; guides no longer claim it.
- Apply to BREX: first apply prompts **Allow apply?**; Yes authorizes applies for 30 minutes or until the GUI closes. Built-in BREX paths remain read-only for apply.
- Tests: `tests\test_gui.py` has **20** tests; `tests\test_app.py` has **38** tests (counts verified 2026-12-07).

Documentation:

- User Guide and Developer Guide rebuilt as Application Version 1.0.0 | **Revision D** (Rev B WeasyPrint body + Rev D insert). Editable source and claim→evidence matrix: `_dev/docs/REVISION_D.md`. Rebuild: `py -3.13 -B docs_pdf\build_guides.py`.
- `guides_expected.txt`, `RELEASE.json`, `packaging\README.md`, and `KIT_SHA256SUMS.txt` guide lines updated for Revision D.
- Revision C’s documented “~170 ms” theme timing and “Layer 1 only” Use built-in wording are obsolete; see Revision D insert.

## 1.0.0 Revision C (2026-12-06)

Application changes since the Revision B release (2026-12-05):

- Theme switch: the colors crossfade (Revision C guides said about 170 ms; the current source uses ~350 ms primary + field lag — see Revision D). The switch art tracks the settle, and a new switch cancels a fade in progress.
- Tooltips: a hover tip wraps a long objectPath at a slash, an at sign or the middle dot, is never wider than 420 px or taller than about 40% of the window, stays inside the window, and no longer paints a full-window slab over the table. A tip that is already showing is not redrawn on every mouse move. A findings row tip shows the ID, the object and the first sentence of the summary.
- Drawing: text, 1 px lines, rounded rectangles and stroke widths snap to whole device pixels, so they stay sharp at 125% and other display scales.
- Rule kinds: the guides now state that notation rules, SNS rules and non-context rules are counted (`Layer.other_kinds`, listed in the HTML report) but not compared. The comparison is unchanged and covers `structureObjectRule` only.
- Tests: tooltip clamp and theme-blend tests were added. The load-warnings test, which sat after the `if __name__` line and never ran, now runs, so `tests\test_gui.py` runs 17 tests. `tests\test_app.py` runs 33 tests; one comment in `gui.py` held an em dash and failed the content rule, and it was reworded.
- The header title, subtitle, palette, icons, fonts and the `--format` rule (exit 3 without `--out`) are unchanged from Revision B.

Documentation:

- User Guide (46 pages) and Developer Guide (59 pages) reissued as Application Version 1.0.0 | Revision C, December 6, 2026, with the Revision C changes folded into the chapters they belong to (User Guide 2.4, 3.9, 5.2, 11.4, 11.5, 12.1, 12.3; Developer Guide 4.1, 12.2, 12.7, 13.4, 14.3, 17.6) and a Revision C row in each revision history. Every GUI figure was re-shot from the Revision C build in light and dark themes.
- Developer Guide 14.3 now says 17 tests, and all 17 run.
- `guides_expected.txt`, `RELEASE.json`, `packaging\README.md` and `KIT_SHA256SUMS.txt` updated to match.

Release:

- Built once with the kit `Build-Able.ps1 -UninstIconPass2`, which copies `RELEASE.json` (revision C) into `able_v1.0.0`. The earlier 2026-12-06 2:02 AM build had no version stamp in its package and was replaced.
- Signed as in Revision B: `ABLE_1.0.0_release_manifest.txt` and `ABLE_1.0.0_release_manifest.sig.json` (Ed25519, seed read in place).
- Carbon Black set `CB_submission_<stamp>_able100revC` replaces the Revision B set, which is in `_superseded`.

## 1.0.0 Revision B (2026-12-05)

Application changes since the Revision A release (2026-12-05, 1:29 AM PT):

- Filter: an inline filter field replaces the filter prompt. Typing filters after a 120 ms pause. Enter applies at once, Down moves to the table, Esc clears the field, and Esc in an empty field leaves it. Ctrl+F puts focus in the field.
- Category chips: the counts follow the Pair segment and the filter text.
- Table: column dividers can be dragged to resize a column; double-click a divider to reset it. Widths are kept per mode for the session.
- Splitter: the default position is the midpoint. Arrow keys move it 16 px. The panes keep minimum widths of 320 px and 300 px.
- Display scaling: the GUI reads the Windows display scale once at start, sizes fonts and switch art to it (art at 100, 125, 150, 175 and 200 percent), and places the first window inside the work area.
- Command line: `--format` without `--out` prints `error: --format requires --out` and exits 3. `--out` has no default. With `--out` and no `--format`, JSON is written.
- Messages: ABLE-E001 now reads `error: L1: built-in BREX not found in the builtin folder`.
- Earlier the same day (Geist update): Geist and Geist Mono are bundled and loaded for the process only, GUI text is 2 pt smaller except the title, and the recommended COA is bold.

Documentation:

- User Guide and Developer Guide reissued as Application Version 1.0.0 | Revision B (User Guide 46 pages, Developer Guide 59 pages). Every GUI figure was re-shot from the Revision B build in light and dark themes.
- Running headers and footers carry the guide title, chapter and "Application Version 1.0.0 | Revision B".
- Developer Guide source references to the app modules now give the file and function, not line numbers.
- Developer Guide toolchain, build steps, test commands and chapter 14 now describe the kit as built: Python 3.13 standard library only (expat XML parser, zipfile XLSX writer), Build-Able.ps1, and the unittest suites in tests\test_app.py and tests\test_gui.py.
- `guides_expected.txt`, `RELEASE.json`, `packaging\README.md` and `KIT_SHA256SUMS.txt` updated to match.

Release:

- Built with `Build-Able.ps1 -UninstIconPass2` (concept A app, setup and uninstaller icons).
- No Authenticode certificate is used. Release integrity is a detached Ed25519 signature: `ABLE_1.0.0_release_manifest.txt` lists the SHA-256 and size of the setup, both executables and the package `SHA256SUMS`, and `ABLE_1.0.0_release_manifest.sig.json` holds the public key and the signature over the manifest bytes.
- Carbon Black set of four zips (package top level, package `_internal`, setup, uninstaller), each under 20,000,000 bytes, with both guide PDFs and the signed manifest beside them.

## 1.0.0 Revision A (2026-12-05)

- First release of ABLE 1.0.0 with Release-App, with the Revision A guides.
