# Analytic BREX Layer Evaluator (ABLE)

ABLE version 1.0.0 compares two or three S1000D BREX data modules and evaluates the health and cohesiveness of the disparate layer of BREX rules and writes the findings. In some cases, it has the ability to recommend preferred and alternate Courses of Action (COA)s. Note that these COAs must be human-verified, and upon approval, requires permission from the user(s) charged with the development and/or maintenance of the BREX XML file(s).

This tree runs from source. `C:\IPS\able\Evaluate.exe` may contain a previously installed build. It does not include the current HTML report until that executable is rebuilt on Windows. It is recommended that all legacy versions are uninstalled using the bundled 'Uninstall.exe' tool prior to installing the latest build.

## Run the window

The clone is `C:\Users\rpuge\repos\able-publish`, and its development folder is `C:\Users\rpuge\repos\able-publish\_dev`. Run every git command there.

### Step 1: Push your latest files to `main` before you pull

> **IMPORTANT: Do not skip this step.** Always commit and push your latest files to `main` before you run `git pull origin main`. Until you push, your changes exist only on this computer. If you pull first, git stops with an error when an incoming change touches a file that you edited but did not commit. The copy on GitHub also stays out of date for everyone who pulls it.

Switch to `main` and list what changed:

```powershell
cd C:\Users\rpuge\repos\able-publish
git switch main
git status
```

Read the list before you continue. Move out any file that does not belong in the repository, because the next command adds everything listed. Then commit and push:

```powershell
git add -A
git status
git commit -m "Describe what changed"
git push origin main
```

Replace `Describe what changed` with a short description. If git says "nothing to commit", there are no new changes to commit. Still run the push, because it sends any earlier commits that were never pushed.

If the push is rejected with "fetch first" or "non-fast-forward", `main` on GitHub has commits that this computer does not have. Your commit is safe. Bring those commits in, then push again:

```powershell
git pull --rebase origin main
git push origin main
```

If git reports a conflict, edit each file it names, run `git add` on that file, then run `git rebase --continue` and push again. To back out and return to your own commit, run `git rebase --abort`. Do not use `git push --force`. It can erase other people's work on `main`.

Confirm that the push worked:

```powershell
git fetch origin
git status
```

Continue only when git reports "Your branch is up to date with 'origin/main'" and "nothing to commit, working tree clean". If it says that your branch is behind, Step 2 brings in the newer commits.

### Step 2: Pull `main` and start ABLE

After Step 1 is complete, update the clone and start ABLE from the current source:

```powershell
cd C:\Users\rpuge\repos\able-publish
git pull origin main
cd _dev
.\Run-Able.bat
```

### Start ABLE without updating

To start ABLE from the files already on disk, without downloading anything:

```powershell
cd C:\Users\rpuge\repos\able-publish\_dev
.\Run-Able.bat
```

`Run-Able.bat` starts `_dev\source\align_brex.py` with `pyw -3.13` when that file is present, and otherwise falls back to `_dev\packaging\able_v1.0.0\Evaluate.exe`. It does not download a newer build. In PowerShell a file in the current folder needs `.\` in front of the name.

### Create the clone on a new computer

If the clone is not on the computer yet, create it once. Step 1 does not apply to a new clone, because it has no local changes to push.

```powershell
New-Item -ItemType Directory -Force C:\Users\rpuge\repos | Out-Null
cd C:\Users\rpuge\repos
git clone https://github.com/rpugeda/able-publish.git
cd C:\Users\rpuge\repos\able-publish\_dev
.\Run-Able.bat
```

### Requirements and launchers

Python 3.13 with the `py` launcher is required. No console window stays open. Layer 1 and Layer 2 open on the built-in BREX files. Choose Layer 3 if you need it, then select Evaluate.

`Run-ABLE-Dev.cmd` is at the root of the clone, `C:\Users\rpuge\repos\able-publish`, not in `_dev`. From the clone root the command is `.\Run-ABLE-Dev.cmd`.

## Export the report

The evaluation logic model is `_dev/guides/ABLE_1.0.0_Logic_Model.pdf`. Every page is marked Application Version 1.0.0, Revision F, Release Date December 22, 2026. After a comparison, select Export. Only HTML is checked at first. Export writes only the formats that stay selected. When HTML is selected, Export writes those formats to the reports folder and opens the comparison HTML report and that folder. When HTML is not selected, Export opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and the reports folder. Each file and the folder open once. In light mode, Export results uses dark-mode accents and a 7pt navy border. In dark mode, it uses light-mode accents and a 7pt orange border. The Export results window stays above the other windows. Allow BREX changes? and How should ABLE apply corrections? use the same opposite accents and 7pt border. Every window and message box stays above the GUI while it is displayed. A PDF launched from ABLE stays above every other window, message box, and object. An ABLE HTML report may stay above that PDF. On screen the report launches at 90% zoom. It prints as an 11 in by 17 in landscape sheet. The window keeps the 17 by 11 ratio, so every report column and the session-result and paired-rules blocks stay visible. The window is centered when it fits. If the screen is wider than the report window, the window launches at the max height and stays anchored to the left limit. The report keeps a 1 in top and bottom margin and a 0.33 in left and right margin inside the window.

The HTML report is two files in the `reports` folder beside the program (`C:\Users\rpuge\repos\able-publish\_dev\source\reports` when you run from source, `C:\IPS\able\reports` when ABLE is installed):

- `Analytic-BREX-Layer-Evaluator_<layers>_<stamp>.html` is the comparison.
- The same name with `.findings.html` is the finding detail. When HTML is selected, Export opens it with the comparison page. **Finding detail** on the comparison page opens it again. **Expand** and **Collapse** open or close every finding. **BREX compared** returns to the comparison page.

The left header is a black rectangle. The eyebrow BREX LAYER EVALUATION is 8.5pt. The title Analytic BREX Layer Evaluator Report is 24pt. The two meta lines under the title are 9pt. The session result block follows the window light or dark mode. In light mode the block has a white background and lines 3, 4, and 6 are black. In dark mode the block has a black background and lines 3, 4, and 6 are white. The session result block text is right aligned at the right margin. Line 1 is SESSION RESULT, in Segoe UI at 18px, weight 600, letter spacing 5.5px, and `#E08A52`. SESSION RESULT is top aligned with the left header text. Line 2 is the Evaluation Session Result in Segoe UI at 22pt, bold and right aligned. In light mode, Optimized is `#0070C0`, Compliant is `#339933`, and Non-Compliant is `#C00000`. In dark mode, Optimized is `#40B0FF`, Compliant is `#66CC66`, and Non-Compliant is `#FF4040`. Line 3 is `Conformance Posture:` plus the posture word, in Consolas at 10pt. The label is regular, and the posture word is bold. Lines 4, 5, and 6 are Consolas at 9pt. The count values are bold. The words findings, errors, warnings, and aligned or single-layer stay regular. The error and warning values use the result color. The border is 2pt and follows the Evaluation Session Result. A full or partial conflict rolls up to Non-Compliant. The declared Layers words are Cohesive, Coherent, Overlapping, Permissive, Fragmented, and Fractured. **PDF** prints tabloid landscape (17 in by 11 in), saves that PDF beside the HTML file while ABLE is still open, and opens the PDF and the reports folder. Export also writes the PDF when Microsoft Edge or Google Chrome is installed, and leaves that PDF closed. Table headers are bold. Table body text is Geist at 9 pt.

## Command line

From `C:\Users\rpuge\repos\able-publish\_dev\source`:

```bat
cd C:\Users\rpuge\repos\able-publish\_dev\source
py -3.13 -B align_brex_cli.py compare --l1 builtin --l2 C:\path\to\L2.XML --l3 C:\path\to\L3.XML --format html
```

`--l1 builtin` is the shipped S1000D default. `--format` accepts `html`, `xlsx`, `csv`, and `json`. `--format` writes only the selected formats to the `reports` folder beside the program. When `html` is selected, the command opens the comparison HTML report and that folder. When HTML is not selected, the command opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and that folder. `--help` lists the rest of the options.

Exit code 1 means the comparison finished and findings are at or above the fail level. The report files are still written.

## Tests

From `C:\Users\rpuge\repos\able-publish\_dev\source`. The `tests` package is in that folder. A command started in `_dev` stops with `No module named 'tests'`.

```bat
cd C:\Users\rpuge\repos\able-publish\_dev\source
py -3.13 -B -m unittest discover -s tests -v
```

`test_html_spacing_tabloid_and_detail_controls` is on `Reports`. `test_tab_and_section_order_and_start_line_only` is on `RulesSheet`.

The longer books are `_dev\guides\ABLE_1.0.0_User_Guide.pdf` and `_dev\guides\ABLE_1.0.0_Developer_Guide.pdf`. The notes behind them are `_dev\docs\USER_GUIDE.md` and `_dev\docs\DEVELOPER_GUIDE.md`.
