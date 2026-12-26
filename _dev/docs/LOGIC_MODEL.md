# Logic Model

Application Version 1.0.0. Revision F. Release Date December 22, 2026.

The repository PDF is `../guides/ABLE_1.0.0_Logic_Model.pdf`. The cover document type is Logic Model. The editable layout source is `../docs_pdf/logic_model.html`, printed by `../docs_pdf/build_logic_model.py`.


## 1. This revision

This is the evaluation logic model for Analytic BREX Layer Evaluator (ABLE). The cover is marked Application Version 1.0.0, Revision F, release date December 22, 2026. It states how the application classifies findings, ranks courses of action, and shows them. The session categories, the report card, the border, the report window, Export results, and the release date were checked against the source in this repository on December 22, 2026. The 2pt Evaluation Session Result border, the Segoe UI and Consolas session-result lines, and the Apply dialogs were checked on December 23, 2026.

The December 14, 2026 logic model traced an earlier tree and cited file and line numbers. Many of those lines have moved, especially in the window, the session runner, the loader, and the HTML writer. This model does not repeat those line numbers. It names the functions that were read. The December 18 fixture proof is kept as the recorded run of the seven-all and iterations fixtures. Where a fresh run was used as proof, the result is from this tree, not from that earlier host.

The User Guide and the Developer Guide read Application Version 1.0.0, Revision F, Release Date December 22, 2026 on the cover and on every interior page that carries a version or revision mark. Their current sentences describe the Evaluation Session Result, the BREX Chain Conformance Posture, the 2pt Evaluation Session Result border, the 90% report launch, and Export results. The Revision F history row in those books is dated December 22, 2026, and its change text still records the December 18 insert, including the test counts. The December 11 history row still records the Revision E insert.

This model does not describe an undocumented control. It covers the evaluation the window and the command line run, and the reports that export writes. A search of this repository found no Distribution D staging, packaging, or zip blocker for Layer 2 or Layer 3. No such blocker is recorded here.


## 2. What a run does

ABLE compares structure object rules in two or three S1000D Issue 4.1 BREX data modules. Other rule kinds are counted and are not compared. Layers mode compares layer pairs. Iterations mode compares two or three issues of one BREX.

The Layers primary button reads Evaluate. While a run is starting it reads Starting..., then Stop. The Iterations primary button reads Compare, then the same Starting... and Stop labels. Ctrl+Enter starts the run in either mode. The headline reads Loading BREX... while files are loading, then Evaluating... A loaded file that cannot be used produces the headline Evaluation did not run. After Stop, Layers says Select Evaluate to run again, and Iterations says Select Compare to run again. An empty Layers work area says Select Evaluate to run.

When the run has errors, the window headline still leads with the error count, for example 5 errors to resolve. When there is no error, the window and the command line show the session category. The report card shows the Evaluation Session Result on line 2 and `Conformance Posture:` plus the posture word on line 3. Cohesive is zero findings only. Section 3.1 is the map. The pairing method follows that map.

Normalize XPath and Per rulesContext default to on in the window. The command line has --no-normalize-xpath and has no switch for Per rulesContext, so a command-line run always keeps per-context pairing on. Loading a file into a window slot calls normalize_brex_file, which can rewrite the file's layout. The command line does not do that rewrite. Rewrapping can change the line numbers a later finding cites. Rule meaning is meant to stay the same.

The first Apply asks Allow BREX changes? with Allow and Deny. Allow then asks How should ABLE apply corrections? with Apply all now and Apply manually. Those message boxes match Export results and stay above the GUI. A PDF launched from ABLE stays above those message boxes. Allow lasts 30 minutes or until the application closes. Compare does not ask. If the target file is not writable, Apply says BREX file is not writable. Built-in files are not a special read-only class. A course of action with no markup has no Apply control. Copy XML remains available. This check read those dialogs and did not apply a change.


## 3. Decision order

classify() in engine/classify.py walks one order. The first match wins. A path relation of Other returns no finding.

- Step 1W. Related paths, the lower path is broader, the flags match, and the value sets are equal: Widening.
- Step 1. Related paths, the flags match, and the value sets are equal, and the lower path is not broader: Overlap.
- Step 2. Equivalent paths, the flags match, and the value sets are equal: Duplicate. The same step number is also a full conflict when one flag is prohibited and the other is required.
- Step 3. The lower flag is a relaxation: Loosening.
- Step 3W. The lower path is broader and the lower values are inside the upper set: Widening. If a pattern makes containment undecided and the sets are not disjoint, the result is a partial conflict at step 8.
- Step 3H. The lower presence is stricter and the effective lower set is inside the upper set: Hardening.
- Step 4. The effective value sets are equal: Duplicate.
- Step 5. The lower set is inside the upper set: Narrowing.
- Step 6. The upper set is inside the lower set: Loosening. An additive lower rule is named in the reason.
- Undecided patterns that are not disjoint: partial conflict, step 8.
- Step 7. The sets are disjoint: full conflict.
- Step 8. The sets share values and neither is inside the other: partial conflict.

Loosening is stored with severity error. Its display label is Warning. The command-line default --fail-on error counts that finding as an error.


## 3.1 Session result rollup

The declared Layers posture words, from most desirable to least favorable, are Cohesive, Coherent, Overlapping, Permissive, Fragmented, and Fractured. Three Evaluation Session Results roll those words up: Optimized, Compliant, and Non-Compliant. The session word is one word for the whole run. It is the worst finding. The engine order, worst first, is Fractured, Fragmented, Disjointed, Permissive, Overlapping, Coherent, Cohesive. Disjointed remains an Iterations fact. Normalized is defined, and it is not a step on that scale, because ABLE does not emit it.

| Engine finding | Conformance Posture | Evaluation Session Result |
| --- | --- | --- |
| conflict, full or partial (Layers) | Fractured | Non-Compliant |
| loosening (Layers) | Fragmented | Non-Compliant |
| relaxed or removed (Iterations) | Fragmented | Non-Compliant |
| moved only (Iterations) | Disjointed | Non-Compliant |
| widening (Layers) | Permissive | Compliant |
| overlap or duplicate (Layers) | Overlapping | Compliant |
| hardening or narrowing (Layers); added or tightened (Iterations) | Coherent | Compliant |
| no finding | Cohesive | Optimized |
| redundancies already reconciled, with no duplicate or overlap finding left | Normalized | Compliant. Not emitted. |

| Evaluation Session Result | Applies to |
| --- | --- |
| Optimized | Cohesive |
| Compliant | Coherent, Overlapping, Permissive, and Normalized when that word is defined |
| Non-Compliant | Fragmented, Fractured, and Disjointed |

Figure of the engine order, worst at the top: Fractured (bright red), Fragmented, Disjointed, Permissive (yellow and orange), Overlapping (gray-green cleanup), Coherent, Cohesive (green, light green, light blue, and gray). The border of the session-result block, and of the paired-rules block, is the 2pt gradient of the Evaluation Session Result. Optimized is light blue with a blue band, white and silver hints, and gold rays. Compliant is vibrant light green with a reddish-burnt-brown feather. Non-Compliant is bright red with maroon and a 3% black accent, and the path is broken. There is no pink border. Any full or partial conflict rolls up to Non-Compliant.

Each paired rule is already classified by one total order in engine/classify.py. The session word is that worst finding, so fixing one layer (resolve a conflict, restore a loosened flag, prune a duplicate) is visible on the next run for that layer and for the L1-L2-L3 chain. Cohesive means zero findings across the compared structure-object rules. Coherent means only legitimate tightening. Overlapping means the chain still agrees but copies remain. Fractured means two layers cannot be satisfied together.

Fractured is a conflict, full or partial. Fragmented is loosening, or an iterations change that is relaxed or removed. It is not the word ABLE uses for every error or every warning. Disjointed is an iterations change that is moved only. An iterations row that is moved and also relaxed is Fragmented, because it is not moved only. An iterations row that is moved and also tightened is Coherent, because it is not moved only. An iterations conflict or loosening is stored as relaxed, so that finding is Fragmented. An iterations widening is stored as moved. Permissive is a Layers path or boundary widening. A flag relaxation is Loosening and Fragmented. A remaining duplicate is Overlapping. It is cleanup, not Normalized.

Desirable declared words are Cohesive and Coherent. Cohesive means zero findings. It is not a proof that every possible coverage gap was searched. Coherent means hardening or narrowing. A weakening override is Loosening and Fragmented.

Advice and neutral words are Overlapping and Permissive. These are the states where the layers stay free of conflicts and of rule erosion, while the run surfaces remaining identical or overlapping constraints, or a wider path or boundary. Overlapping is overlap and duplicate. ABLE keeps no reconciliation record, so a remaining duplicate stays Overlapping and Compliant. Permissive is widening.

Unfavorable words are Fragmented and Fractured. Fragmented is weakening or bypass that the engine detects: Layers loosening, or iterations relaxed or removed. Layers mode does not detect coverage gaps. Fractured is a full or partial conflict. Disjointed stays outside the six declared Layers words. It is the Iterations moved-only result, and it rolls up to Non-Compliant.

Optimized is Cohesive only. Compliant is Coherent, Normalized, Overlapping, and Permissive. Non-Compliant is Disjointed, Fragmented, and Fractured. The session result block text is right aligned at the right margin. The report card line 1 is SESSION RESULT, in Segoe UI at 18px, weight 600, letter spacing 5.5px, and #E08A52. SESSION RESULT is top aligned with the left header text. Line 2 is the Evaluation Session Result in Segoe UI at 22pt, bold and right aligned. In light mode, Optimized is #0070C0, Compliant is #339933, and Non-Compliant is #C00000. In dark mode, Optimized is #40B0FF, Compliant is #66CC66, and Non-Compliant is #FF4040. Line 3 is Conformance Posture plus the posture word, in Consolas at 10pt. The label is regular, and the posture word is bold. Lines 4, 5, and 6 are Consolas at 9pt. The count values are bold. The session result block follows the window light or dark mode. In light mode the block has a white background and lines 3, 4, and 6 are black. In dark mode the block has a black background and lines 3, 4, and 6 are white. The error and warning values use the result color. When any finding is an error, the window and the command line still lead with the error count. When there is no error, they show the session category.

The paired-rules block uses the opposite of the GUI light or dark mode. Line 2 keeps the result color on the session card and on the paired-rules block. On the paired-rules block, except the posture word, text is white when the block is dark and black when the block is light. The border is 2pt and follows the Evaluation Session Result. On screen the report launches at 90% zoom. The window keeps the 17 by 11 ratio. It is centered when it fits. If the screen is wider than the report window, the window launches at the max height and stays anchored to the left limit.

Two records are not implemented. A per-finding mark for intentional versus oversight, on hardening or narrowing, and on a warning the user says was by design. Without that record those findings stay Coherent, or they stay the category the engine detected. They do not become Cohesive. A recorded risk acceptance when the user completes a recommended course of action that has no XML change. That course is a review only, or a change request to a higher layer.

### Category analysis

The declared model is two levels. Six posture words describe the chain. Three Evaluation Session Results roll those words up. The rollup matches the posture bands. Optimized applies only to Cohesive. Compliant applies to Coherent, Overlapping, and Permissive. Non-Compliant applies to Fragmented and Fractured. The posture list runs from most desirable to least favorable, which matches a worst-finding session word.

The attached definitions and the engine differ in a few places, and this model follows the engine:

- Permissive is a Layers path or boundary widening. A lower flag relaxation is Loosening, and the session word is Fragmented.
- Fragmented and Cohesive in the attachment mention gaps and missing coverage. Layers mode does not detect coverage gaps. Cohesive means zero findings.
- Compliant in the attachment mentions reconciled duplicates. ABLE keeps no reconciliation record. A remaining duplicate is Overlapping and Compliant.
- Coherent in the attachment mentions explicit overrides. A weakening override is Loosening and Fragmented. Hardening and narrowing are the Coherent findings.
- The six-word list omits Disjointed and Normalized. Current code still emits Disjointed for an Iterations change that is moved only. Normalized stays defined and unemitted.

The six words are useful because they separate a clean chain, legitimate tightening, cleanup, advisory widening, rule erosion, and contradiction. The three-word rollup gives a governance gate. Worst-wins keeps one session word, so a worse finding cannot hide behind a better one.

### Recommendations

- Keep the six declared Layers words and the three rollup results.
- Keep Permissive as path or boundary widening. A flag relaxation stays Fragmented.
- Keep Fragmented as weakening or bypass that the engine detects. Do not claim gap detection that Layers mode does not perform.
- Keep Cohesive as zero findings across the compared structure-object rules.
- Keep Compliant so remaining identical or overlapping constraints stay Compliant, without claiming a reconciliation record.
- Keep Disjointed as an Iterations fact until a later change retires it.
- Keep Normalized defined and unemitted.

### Pairing a session with one category

This is the method that pairs one evaluation session with one session word. It uses the classifier order in section 3 and the map above. It does not score the run again.

Take each finding the session already produced. In Layers, that finding is the category where engine/classify.py stopped. The order is a total order, so one paired rule receives one category: conflict, loosening, widening, hardening, narrowing, overlap, or duplicate. In Iterations, the finding is the stored change type. Added and tightened pair with Coherent. Removed and relaxed pair with Fragmented. Moved only pairs with Disjointed. A row stored as moved and relaxed is not moved only, so it pairs with Fragmented. A row stored as moved and tightened is not moved only, so it pairs with Coherent. An iterations conflict or loosening is stored as relaxed, so it pairs with Fragmented. An iterations widening is stored as moved. If that row is moved only, it pairs with Disjointed, not with Permissive. Permissive is a Layers widening.

Look the finding up in the table above. The lookup returns one posture word. Do not blend words, and do not let the stored severity choose the word. Severity still drives the exit code and the error-count headline. After every finding has one word, keep the worst word on the order in the figure above. That word is the session category. The Evaluation Session Result is the rollup of that word. A run with no findings pairs with Cohesive and Optimized. Normalized is the word for redundancies already reconciled, with no duplicate or overlap finding left. The engine keeps no reconciliation record, so the lookup never returns Normalized, and ABLE does not emit it.

The session-result block and the paired-rules block use the Evaluation Session Result for the border. A full or partial conflict rolls up to Non-Compliant, and that block uses the broken Non-Compliant border.

That worst-finding rule is an acceptable source of truth for one BREX layer. The layer's paired rules are already classified, and the session word is only the worst of those findings. The same files produce the same word. Fixing the layer changes the next run. Resolve a conflict, restore a loosened flag, or prune a duplicate, and the finding that held the word is gone or replaced. The next pairing uses the findings that remain. A worse finding cannot stay hidden, because a worse finding would have been the word.

The same rule is reliable for the three-layer chain. Layers mode pairs L1-L2, L2-L3, and L1-L3 with that one classifier and that one order. The session word is the worst finding among those pairs. It is not a separate score for the chain. A repair on one layer shows on the next run for that pair, and it shows for the chain, because the chain keeps the same worst finding. Quality improves layer by layer, then as one chain, because Cohesive, Coherent, Overlapping, Permissive, Fragmented, and Fractured each name a different next action. Cohesive means zero findings. Coherent means only legitimate tightening. Overlapping means the chain still agrees but copies remain. Permissive means a path or boundary is wider than the governing rule. Fragmented means a detected weakening. Fractured means two layers cannot be satisfied together.

The method does not record that a hardening or a narrowing was intentional, or that a warning was by design. Without that record the finding stays Coherent, or it stays the category the engine detected. It does not become Cohesive. The method does not record a risk acceptance when the user completes a recommended course of action that has no XML change. That course is a review only, or a change request to a higher layer. Those two records are not implemented.


## 4. Courses of action

coa_templates() and build_coas() in engine/report.py build the list. Each template is a sentence plus a complexity and a value. The sort is value descending, then complexity ascending, then template order. The rating is c{complexity}|v{value}.

Recommended is set only on rank 1, and only when the finding has two or more courses of action. Hardening, Narrowing, and Duplicate have one course of action, so recommended stays false. A partial conflict recommends removing the values the lower layer adds (c1|v5) over a change request to the upper owner (c4|v2). A full conflict recommends changing the lower rule (c2|v5) over deleting it (c1|v4). Widening recommends the review that changes nothing (c1|v3) over narrowing the path (c2|v3), because the values are equal and the complexity is lower.

Iterations does not use that sort. _coa() sets rank 1 on every course of action. When there are two or more, the first in template order is marked recommended. Only a relaxed change has two. Both cards show rank 1. Only the restore course of action gets change markup.

attach_markup() in markup.py fills the change markup after the courses of action exist. A review-only action stores a note instead of markup. The findings document also carries recommended_fix, a fixed sentence per category. That sentence is not a course of action: it has no rating and no markup.

The run-record field revision is the string F, written by compare_layers(). The same run record stores Application Version 1.0.0 and Release Date December 22, 2026. Those three values match the application.


## 5. How results are shown

Export offers HTML, XLSX, CSV, and JSON. Only HTML is checked when the dialog opens, so the button reads Export 1 file. The count is the number of selected formats. The preview names the comparison page and the findings page. Nothing is written until Export. Every selected format is written to the reports folder beside the program. In light mode, Export results uses dark-mode accents and a 7pt border in the light-mode Evaluate navy #1A253D. In dark mode, it uses light-mode accents and a 7pt border in the dark-mode Evaluate orange #E08A52. The Export results window stays above the other windows. In light mode, Allow BREX changes? and How should ABLE apply corrections? use dark-mode accents and a 7pt border in the light-mode Evaluate navy #1A253D. In dark mode, they use light-mode accents and a 7pt border in the dark-mode Evaluate orange #E08A52. Every window and message box stays above the GUI while it is displayed. A PDF launched from ABLE stays above every other window, message box, and object. An ABLE HTML report may stay above that PDF.

write_reports() writes only the selected formats. When HTML is selected, the two HTML files are the comparison report and the findings report. When Edge or Chrome can print, a PDF is saved beside each HTML file and is left closed. ABLE_WRITE_PDF=0 skips that PDF. The print style is @page{size:17in 11in;margin:0.5in}. The evaluation session report prints as an 11 in by 17 in landscape sheet. When HTML is selected, Export opens the comparison HTML report and the reports folder. The findings page stays closed. When HTML is not selected, Export opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and the reports folder. Export PDFs stay closed. Each path opens once. On screen the report launches at 90% zoom. The window keeps the 17 by 11 ratio, so every report column and the session-result and paired-rules blocks stay visible. The window is centered when it fits. If the screen is wider than the report window, the window launches at the max height and stays anchored to the left limit. On screen the report has a 1 in top and bottom margin and a 0.33 in left and right margin. The PDF button saves the PDF beside the HTML file and opens the PDF and the reports folder. The session result block follows the window light or dark mode. In light mode the block has a white background and lines 3, 4, and 6 are black. In dark mode the block has a black background and lines 3, 4, and 6 are white. The paired-rules block uses the opposite of the GUI light or dark mode. The session result block text is right aligned at the right margin. Line 1 is SESSION RESULT, in Segoe UI at 18px, weight 600, letter spacing 5.5px, and #E08A52. SESSION RESULT is top aligned with the left header text. Line 2 is the Evaluation Session Result. Line 3 is Conformance Posture plus the posture word. Line 2 keeps the result color on the session card and on the paired-rules block. On the paired-rules block, except the posture word, text is white when the block is dark and black when the block is light. The border is 2pt and follows the Evaluation Session Result. There is no pink border. Table headers on the HTML reports and on the PDF are bold.

The comparison page eyebrow is BREX layer evaluation, in 8.5pt. The title is Analytic BREX Layer Evaluator Report, in 24pt. The two meta lines under the title are 9pt. The left header is a black panel with a blue frame. The first meta line names the generated time, the version, and the compared layers. The second meta line names the S1000D issue and the compared rule count. Labels are white. The date and time, version, layer names, issue number, compared count, and compared are cyan. The findings page has Expand and Collapse. A recommended course of action is bold italic #065F46, with a Recommended tag. The legend still says bold italic green means the recommended course of action. On screen the Current Layering Integrity Tableau left header is a black banner. The eyebrow is BREX LAYERING ASSESSMENT REPORT in cyan. The title is white. Labels are white. The generated time and the loaded layer names are cyan. Print and PDF use a printer-friendly left header with a white background and dark text.

The evaluation workbook is written from template_able.xlsx with zipfile and the standard library. It does not use openpyxl. The sheets are Summary, Findings, COA, Rules, and Run. Findings and Rules freeze the header row. The COA sheet freezes the header row and the first column. All three have an autofilter. Recommended styling on the findings sheet is applied when a finding has more than one course of action.

The CSV finding rows have 47 columns and a UTF-8 byte order mark. The file ends with the run record, including Application Version, Revision, and Release Date. A CSV export also writes two companions: the run record and the findings JSON. Values that start with =, +, -, or @ are guarded so a spreadsheet does not treat them as formulas.

The JSON document uses schema able.findings/1.1, and the run record is the last member. The record hash is the SHA-256 of the canonical run object, without its record member, plus the findings. Generated time, duration, and absolute file paths are inside that object, so a fresh run of the same BREX files does not reproduce an older hash. The stored sample file keeps a stable hash until its findings change. That sample hash is 129416039b9ef3a6bf9208ef977f5f05cb3fb0378b38aadcfee782c737bddfc1.


## 6. Proof from this tree

On December 18, 2026 the current engine ran the seven-all fixture (three layers) and the iterations fixture A, B, and C. Python 3.12 called session.run_layers and session.run_iterations. The seven-all run had 9, 6, and 6 structure object rules, 14 findings, 6 ABLE-W001 load warnings, and 2 aligned or single-layer rules. Pair counts were 7 on L1-L2, 3 on L2-L3, and 4 on L1-L3 where Layer 2 is silent. Five findings are stored as errors, so the headline is 5 errors to resolve. The session word is Fractured, because the run includes a full or partial conflict. The Evaluation Session Result is Non-Compliant.

The 14 findings, in engine order:

| ID | Category | Step | Severity | Scope | Courses of action |
| --- | --- | --- | --- | --- | --- |
| BA-0001 | Conflict | 8 | error | partial | c1|v5 recommended, c4|v2 |
| BA-0002 | Narrowing | 5 | info |  | c1|v1, not recommended |
| BA-0003 | Duplicate | 2 | warning |  | c1|v3, not recommended |
| BA-0004 | Hardening | 3H | info |  | c1|v1, not recommended |
| BA-0005 | Duplicate | 2 | warning |  | c1|v3, not recommended |
| BA-0006 | Widening | 1W | warning |  | c1|v3 recommended, c2|v3 |
| BA-0007 | Hardening | 3H | info |  | c1|v1, not recommended |
| BA-0008 | Loosening | 3 | error |  | c1|v5 recommended, c4|v3 |
| BA-0009 | Loosening | 3 | error |  | c1|v5 recommended, c4|v3 |
| BA-0010 | Duplicate | 2 | warning |  | c1|v3, not recommended |
| BA-0011 | Conflict | 8 | error | partial | c1|v5 recommended, c4|v2 |
| BA-0012 | Conflict | 7 | error | full | c2|v5 recommended, c1|v4 |
| BA-0013 | Overlap | 1 | warning |  | c1|v4 recommended, c2|v3 |
| BA-0014 | Duplicate | 2 | warning |  | c1|v3, not recommended |

The same run's rule identifiers and source lines match the December 14 proof for this fixture, including BA-0001 on S1-AK-002 at line 55 and R-AK-001 at line 48. The first load warning is S1-AK-001 at line 48.

Iterations A-B-C produced four findings. Both courses of action on IT-0002 have rank 1, and the first is recommended. The session word is Fragmented, because a relaxed change and a removed change are present. The moved change is Disjointed only on a run with no worse finding. The tightened change is Coherent.

| ID | Change | Severity | Courses of action |
| --- | --- | --- | --- |
| IT-0001 | tightened | info | c1|v1 rank 1, not recommended |
| IT-0002 | relaxed | warning | c1|v5 rank 1 recommended; c2|v4 rank 1 |
| IT-0003 | removed | warning | c1|v4 rank 1, not recommended |
| IT-0004 | moved | info | c1|v3 rank 1, not recommended |

A fresh seven-all record hash from this machine was 72a10cd6a98da9aacc8afe6e1608c9d26a2ed6d35b798e69ef773f3a98e54496 at 2026-12-18 21:17 Pacific, duration 0.006 seconds, with paths under this checkout. A later run of the same files produces a different hash. Neither replaces the sample hash above.

test_gui.py has 28 functions named test_. test_app.py has 55. The counts were taken from the definitions on December 18, 2026. This documentation pass did not add a test function. Some tests still fail their own content checks for reasons that predate this documentation pass.


## 7. What this check did not re-run

The December 14 logic model, section 11.4, used GB- sample files that are not in this repository. Those rows were not re-run. The code paths they exercised are still present: Normalize XPath can be turned off, Per rulesContext can be turned off in the window, an additive lower rule is still named in the step 6 reason, and undecided patterns still become a partial conflict at step 8.

No course of action was applied to a BREX file during this check. The fifteen one-case fixtures under tests/fixtures/seven were not each launched again as separate processes. The seven-all document above is the combined run of that set, and its fourteen findings are the proof recorded here. ABLE does not record that a hardening or a narrowing was intentional, and it does not record a risk acceptance for a course of action that does not change the XML. Those findings do not become Cohesive. Layers mode does not emit Disjointed, and ABLE does not emit Normalized.

Figure 7-1 in the User Guide and Figure 5-1 are earlier window pictures. Each is marked for reference because the current window can differ. The captions state the current button and the current export.


## 8. Where the other books stand

The December 18 revision-history row still records the export behavior checked that day: page-height placement, a PDF saved beside each HTML file and left closed, and the evaluation workbook opening its folder. The current User Guide and Developer Guide sentences describe the report behavior on this tree: HTML opens with the reports folder only when HTML is selected, the report launches at 90% zoom, the window keeps the 17 by 11 ratio, the PDF button opens the PDF and the reports folder, a PDF launched from ABLE stays above every other window, message box, and object, an ABLE HTML report may stay above that PDF, and table headers are bold. Those guides now carry the Evaluation Session Result, the BREX Chain Conformance Posture, the pairing rule, the 2pt Evaluation Session Result border, and the Export results styling. The map, the category analysis, the recommendations, and the source-of-truth argument are in this model. The Layers button still says Evaluate, the running headline is Evaluating, and the can't-use headline is Evaluation did not run. Iterations still says Compare. The Developer Guide records 28 and 55 test functions and the sample hash in section 6 of this model.

The orientation briefing, the user-guide briefing, and the S1000D alignment overview now use that same export and PDF-button behavior. The guides ship in the zip rather than beside the programs, and Apply uses Allow and Deny. The logic model stays in the repository and stays out of the package, the setup, C:\IPS\able, and pugeda.guides_able_v1.0.0.zip.

The editable notes are _dev/docs/USER_GUIDE.md, _dev/docs/DEVELOPER_GUIDE.md, and _dev/docs/REVISION_F.md. This file's editable source is _dev/docs/LOGIC_MODEL.md.
