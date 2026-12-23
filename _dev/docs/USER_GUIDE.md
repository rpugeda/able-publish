# Analytic BREX Layer Evaluator — User Guide (editable notes)

The shipped PDF is `../guides/ABLE_1.0.0_User_Guide.pdf`. The cover identity card and the interior running marks read Application Version 1.0.0, Revision F, Release Date December 22, 2026. The cover does not carry the orange revision badge.

The book was edited in place on December 11, 2026 so every current page matches Revision E, and the current sentences were checked again on December 18, 2026. The export, report-window, PDF, session-result, and table-header sentences were checked again on December 20, 2026. The session card, the 2pt Evaluation Session Result border, the Calibri, Segoe UI, and Consolas session-result lines, the 90% launch, Export results, the Apply dialogs, and the category tables were checked on December 23, 2026. The cover date is December 22, 2026. Layers says Evaluate, the running headline is Evaluating, and a file that cannot be used says Evaluation did not run. Iterations still says Compare. Export writes two HTML files when HTML is selected. The evaluation logic model is `../guides/ABLE_1.0.0_Logic_Model.pdf`, and every page of that model carries the same three marks. The revision summary lists Version 1.0.0 and Rev A through Rev F. Rev F is the current revision. The Revision F history row is dated December 22, 2026, and its change text still records the December 18 insert. [`../docs_pdf/build_guides.py`](../docs_pdf/build_guides.py) does not splice pages back into the PDF. Claims are in [REVISION_F.md](REVISION_F.md). Dated history of earlier inserts is in [REVISION_D.md](REVISION_D.md).

Chapter 10 is what a person needs to run `Evaluate-cli.exe`. Apply to BREX writes change markup after Allow and Deny, then Apply all now or Apply manually. Those message boxes use the Export results accents and 7pt border, and every window and message box stays on top while it is displayed. Copy XML remains available. The Developer Guide does not repeat the command recipes.

## Run this build

`C:\Projects\ABLE\_dev` is not a git checkout, so `git pull` there cannot update it. The launcher in that folder is:

```powershell
cd C:\Projects\ABLE\_dev
.\Run-Able.bat
```

That runs the source already on disk. `Run-ABLE-Dev.cmd` is not in `_dev`. In PowerShell the command needs `.\` in front.

A clone of this repository is started the same way, from its `_dev` folder: `.\Run-Able.bat`. Python 3.13 with the `py` launcher is required. The command uses `pyw`, so no console window stays open. Layer 1 and Layer 2 open on the built-in BREX files.

`C:\IPS\able\Evaluate.exe` is the installed build. It does not include this HTML report until that executable is rebuilt on Windows.

After Evaluate, Export writes only the formats that stay selected. Only HTML is checked at first. When HTML is selected, Export writes those formats to the reports folder and opens the comparison HTML report and that folder. The findings page stays closed. When HTML is not selected, Export opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and the reports folder. Each open happens once. In light mode, Export results uses dark-mode accents and a 7pt border in the light-mode Evaluate navy `#1A253D`. In dark mode, it uses light-mode accents and a 7pt border in the dark-mode Evaluate orange `#E08A52`. The Export results window stays above the other windows. In light mode, Allow BREX changes? and How should ABLE apply corrections? use dark-mode accents and a 7pt border in `#1A253D`. In dark mode, they use light-mode accents and a 7pt border in `#E08A52`. Every window and message box stays above the GUI and the other windows while it is displayed. On screen the report launches at 90% zoom. It prints as an 11 in by 17 in landscape sheet. The window keeps the 17 by 11 ratio, so every report column and the session-result and paired-rules blocks stay visible. The window is centered when it fits. If the screen is wider than the report window, the window launches at the max height and stays anchored to the left limit. The report keeps a 1 in top and bottom margin and a 0.33 in left and right margin inside the window. A selected workbook is written in the evaluation template. The header has the PDF control. PDF is tabloid landscape, 17 in by 11 in, saved beside the HTML file, and the PDF and the reports folder open. The session result block uses the opposite of the window light or dark mode. Line 1 is SESSION RESULT, in Calibri at 9pt and `#E08A52`. Line 2 is the Evaluation Session Result in Segoe UI at 22pt: Optimal in `#0070C0`, Compliant in `#339933`, or Non-Compliant in `#B91C1C`. Line 3 is `Conformance Posture:` plus the posture word, in Consolas at 10pt. The label is regular, and the posture word is bold. Lines 4, 5, and 6 are Consolas at 9pt. The count values are bold. The words findings, errors, warnings, and aligned or single-layer stay regular. On the light block, lines 3, 4, and 6 are `#000000`, and the error and warning values are `#800000`. On the dark block, those lines are white, and the error and warning values are `#FF8A8A`. The border is 2pt and follows the Evaluation Session Result. Optimal is a light-blue feathered border with a blue band, white and silver hints, and gold rays. Compliant is a vibrant light-green border with a reddish-burnt-brown feather. Non-Compliant is a bright-red border with maroon and a small black accent, and the path is broken. A full or partial conflict rolls up to Non-Compliant. Table headers on the HTML report and on the PDF are bold. Finding detail, Expand, Collapse, and BREX compared stay on the report. The window headline still leads with the error count when there is an error.

The declared Layers posture words are Cohesive, Coherent, Overlapping, Permissive, Fragmented, and Fractured. Optimal applies only to Cohesive. Compliant applies to Coherent, Overlapping, and Permissive. Non-Compliant applies to Fragmented and Fractured. Cohesive is zero findings. Coherent is hardening or narrowing. Overlapping is a remaining overlap or duplicate. Permissive is a Layers path or boundary widening. Fragmented is loosening, or an Iterations change that is relaxed or removed. Fractured is a full or partial conflict. An Iterations change that is moved only is Disjointed and Non-Compliant. Normalized is defined and is not emitted. The session word is the worst finding. The logic model holds the pairing method and the source-of-truth argument.

Check the book:

```powershell
cd C:\Projects\ABLE\_dev
python -B docs_pdf\verify_rev_f_claims.py
```
