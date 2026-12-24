# Analytic BREX Layer Evaluator (ABLE)

ABLE compares two or three S1000D BREX data modules and writes the findings. Application version 1.0.0. The window and the command line run the same comparison.

This tree runs from source. `C:\IPS\able\Evaluate.exe` is an older installed build. It does not include the current HTML report until that executable is rebuilt on Windows.

## Run the window

`C:\Projects\ABLE` and `C:\Projects\ABLE\_dev` are not a git checkout. `git pull` there stops with "not a git repository". The launcher in that folder is `Run-Able.bat`. `Run-ABLE-Dev.cmd` is not inside `_dev`. In PowerShell a file in the current folder needs `.\` in front of the name.

From the copy already on disk:

```powershell
cd C:\Projects\ABLE\_dev
.\Run-Able.bat
```

That starts `_dev\source\align_brex.py` with `pyw -3.13` when that file is present, and otherwise falls back to `packaging\able_v1.0.0\Evaluate.exe`. It runs the files already in that folder. It does not download a newer build.

To run the current source, clone the repository, then start it from `_dev`:

```powershell
cd C:\Projects
git clone https://origin.cursor.com/rynz-ns/able-finishing.git ABLE-src
cd C:\Projects\ABLE-src\_dev
.\Run-Able.bat
```

Python 3.13 with the `py` launcher is required. No console window stays open. Layer 1 and Layer 2 open on the built-in BREX files. Choose Layer 3 if you need it, then select Evaluate.

`Run-ABLE-Dev.cmd` is at the root of that clone, not in `_dev`. From the clone root the command is `.\Run-ABLE-Dev.cmd`.

## Export the report

The evaluation logic model is `_dev/guides/ABLE_1.0.0_Logic_Model.pdf`. Every page is marked Application Version 1.0.0, Revision F, Release Date December 22, 2026. After a comparison, select Export. Only HTML is checked at first. Export writes only the formats that stay selected. When HTML is selected, Export writes those formats to the reports folder and opens the comparison HTML report and that folder. When HTML is not selected, Export opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and the reports folder. Each file and the folder open once. In light mode, Export results uses dark-mode accents and a 7pt navy border. In dark mode, it uses light-mode accents and a 7pt orange border. The Export results window stays above the other windows. Allow BREX changes? and How should ABLE apply corrections? use the same opposite accents and 7pt border. Every window and message box stays above the GUI while it is displayed. A PDF launched from ABLE stays above every other window, message box, and object. An ABLE HTML report may stay above that PDF. On screen the report launches at 90% zoom. It prints as an 11 in by 17 in landscape sheet. The window keeps the 17 by 11 ratio, so every report column and the session-result and paired-rules blocks stay visible. The window is centered when it fits. If the screen is wider than the report window, the window launches at the max height and stays anchored to the left limit. The report keeps a 1 in top and bottom margin and a 0.33 in left and right margin inside the window.

The HTML report is two files in the `reports` folder beside the program (`_dev\source\reports` when you run from source, `C:\IPS\able\reports` when ABLE is installed):

- `Analytic-BREX-Layer-Evaluator_<layers>_<stamp>.html` is the comparison.
- The same name with `.findings.html` is the finding detail. When HTML is selected, Export opens it with the comparison page. **Finding detail** on the comparison page opens it again. **Expand** and **Collapse** open or close every finding. **BREX compared** returns to the comparison page.

The left header is a black rectangle. The title Analytic BREX Layer Evaluator Report is 24pt. The session result block follows the window light or dark mode. In light mode the block has a white background and lines 3, 4, and 6 are black. In dark mode the block has a black background and lines 3, 4, and 6 are white. The session result block text is right aligned at the right margin. Line 1 is SESSION RESULT, in Segoe UI at 18px, weight 600, letter spacing 5.5px, and `#E08A52`, matching the left header eyebrow. SESSION RESULT is top aligned with the left header text. Line 2 is the Evaluation Session Result in Segoe UI at 22pt, bold and right aligned. In light mode, Optimized is `#0070C0`, Compliant is `#339933`, and Non-Compliant is `#C00000`. In dark mode, Optimized is `#40B0FF`, Compliant is `#66CC66`, and Non-Compliant is `#FF4040`. Line 3 is `Conformance Posture:` plus the posture word, in Consolas at 10pt. The label is regular, and the posture word is bold. Lines 4, 5, and 6 are Consolas at 9pt. The count values are bold. The words findings, errors, warnings, and aligned or single-layer stay regular. The error and warning values use the result color. The border is 2pt and follows the Evaluation Session Result. A full or partial conflict rolls up to Non-Compliant. The declared Layers words are Cohesive, Coherent, Overlapping, Permissive, Fragmented, and Fractured. **PDF** prints tabloid landscape (17 in by 11 in), saves that PDF beside the HTML file while ABLE is still open, and opens the PDF and the reports folder. Export also writes the PDF when Microsoft Edge or Google Chrome is installed, and leaves that PDF closed. Table headers are bold. Table body text is Geist at 9 pt.

## Command line

From `_dev\source`:

```bat
py -3.13 -B align_brex_cli.py compare --l1 builtin --l2 C:\path\to\L2.XML --l3 C:\path\to\L3.XML --format html
```

`--l1 builtin` is the shipped S1000D default. `--format` accepts `html`, `xlsx`, `csv`, and `json`. `--format` writes only the selected formats to the `reports` folder beside the program. When `html` is selected, the command opens the comparison HTML report and that folder. When HTML is not selected, the command opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and that folder. `--help` lists the rest of the options.

Exit code 1 means the comparison finished and findings are at or above the fail level. The report files are still written.

## Tests

From `_dev\source`. The `tests` package is in that folder. A command started in `_dev` stops with `No module named 'tests'`.

```bat
py -3.13 -B -m unittest discover -s tests -v
```

`test_html_spacing_tabloid_and_detail_controls` is on `Reports`. `test_tab_and_section_order_and_start_line_only` is on `RulesSheet`.

The longer books are `_dev\guides\ABLE_1.0.0_User_Guide.pdf` and `_dev\guides\ABLE_1.0.0_Developer_Guide.pdf`. The notes behind them are `_dev\docs\USER_GUIDE.md` and `_dev\docs\DEVELOPER_GUIDE.md`.
"# able-repo" 
