# Analytic BREX Layer Evaluator — Guide Revision D

**Superseded by [REVISION_E.md](REVISION_E.md)** (December 11, 2026). Keep this file as the Revision D record. Do not rebuild the guides from it. Several statements below (theme hold keys, Layer 1 issue 001-00, synthetic Layer 2 and Layer 3, test counts 20/38, theme-switch tooltip) do not match the source that ships as Revision E.

**Application version:** 1.0.0  
**Guide revision:** D  
**Publication date:** December 7, 2026  

Historical source for the Revision D insert pages. At the time it was written, this insert controlled over the Revision B body. Revision E controls where the two disagree.

---

## Revision history row (both guides)

| Application version | Revision | Date | Change |
|---|---|---|---|
| 1.0.0 | D | December 7, 2026 | Corrected theme timing (~350 ms primary + field lag); title-band navy/orange hold during fade; **Use built-in** on Layers 1–3; removed false drag-and-drop load claim; documented Apply to BREX (Allow apply?, 30 min); tooltip/clamp and SNS inventory restated; GUI test count 20 / app tests 38. |

---

## Claim → evidence (verification matrix)

| Claim | Evidence |
|---|---|
| Window title `Analytic BREX Layer Evaluator (ABLE)`; header `ABLE` / `Version 1.0.0`; Issue 4.1.A chip | `gui.py` `APP_TITLE`, `HEADER_TITLE`, `VERSION_TEXT`; header draw |
| Theme crossfade ~350 ms primary, ~350 ms field lag; `animate=False` instant | `gui.py` `toggle_theme` (`primary_ms = 350.0`, `field_ms = 350.0`) |
| Title-band tokens (`header_bg`, `header_rule`, …) do **not** lerp; orange rule stays solid | `gui.py` `_THEME_HOLD_KEYS` |
| Tooltip wrap cap `min(420 design px, canvas−48)`; height ~40% of canvas; longest-line width | `gui.py` `show_tooltip` |
| Compare only `structureObjectRule`; notation / SNS / non-context counted in `Layer.other_kinds` | `engine/report.py` `rule_kinds`; `engine/loader.py` other-kinds branch |
| Empty Layers L1/L2/L3 show **Use built-in** + **Browse** when `builtin/L{n}-*.xml` exists | `gui.py` slot draw; `session.builtin_brex` / `demo_brex` |
| L1 builtin = S1000D default; L2/L3 builtin = synthetic demo with induced errors | `session.py` docstrings; empty-slot extras in `gui.py` |
| BREX files load by **Browse** (or CLI paths); **no** file drag-and-drop onto slots | No DnD handlers in `able/*.py`; empty hint is Browse-only |
| **Apply to BREX** writes change markup after **Allow apply?**; Yes lasts 30 minutes | `APPLY_AUTH_SECONDS`; `ensure_apply_auth`; `apply_markup_coa`; `brex_apply` |
| Built-in BREX paths are read-only for Apply | `brex_apply.py` reject message |
| Toolbar **Clear** resets filter/logs/results; slots stay loaded | `clear_filter_and_logs` |
| Export formats: HTML, XLSX, CSV, JSON (not PDF as a writer) | `session.FORMATS`; `ExportDialog` |
| `tests/test_gui.py` = 20 tests; `tests/test_app.py` = 38 tests | unittest method counts on 2026-12-07 |
| Packaged builtins: `L1-*.xml`, `L2-*.xml`, `L3-*.xml` under `builtin/` | `_dev/source/builtin`, package `builtin` |
| Guide rebuild: merge Rev D insert into frozen Rev B WeasyPrint body | `docs_pdf/build_guides.py` |

---

## User Guide — sections superseded by Revision D

### 2.4 Light and dark themes (replace Rev C wording)

The window opens in the light theme. Use the switch at the top right of the header, left of **Version 1.0.0**. The switch shows a sun with clouds in light and a moon with stars in dark. It has no text label; its tooltip is *Switch between the light and dark themes*. Select it, or Tab to it and press Enter or Space.

When you change themes, colors **crossfade for about 350 ms** on the main chrome, then secondary field colors finish a second ~350 ms lag (same timing constants as in `gui.py`). The **navy title bar (light theme) and the orange separation rule under the title band do not fade**: they stay solid through the transition and settle with the theme. Layout is the same in both themes. Theme choice is session-only; the next start opens in the light theme.

### 3.3 / 4.1 Layer slots and loading (replace “Layer 1 only” and drag-drop)

In Layers mode, each empty slot shows **Browse**. When the matching file exists under the app’s `builtin` folder:

- **Layer 1** — **Use built-in** loads the S1000D Issue 4.1 default BREX (first `L1-*.xml`; Issue 001-00 in the shipped set).
- **Layer 2** — **Use built-in** loads the synthetic program BREX (`L2-*.xml`) with induced demo errors.
- **Layer 3** — **Use built-in** loads the synthetic project BREX (`L3-*.xml`) with induced demo errors.

If the title row is too narrow, **Use built-in** moves to the hint row. Include checkboxes still control whether a loaded slot participates in Compare.

**Loading:** select **Browse** and choose a BREX data module (info code 022), or use **Use built-in** where offered. ABLE 1.0.0 does **not** load files by dragging them from File Explorer onto a slot. (Revision B/C body text that says otherwise is obsolete.)

### 5.2 Options — what is compared (unchanged fact)

ABLE compares only `structureObjectRule`. Counts of `notationRule`, `snsRules`, and `nonContextRule` appear in reports for inventory. They are not paired, classified, or given courses of action. There is no toggle for those kinds. Matching options on the checks row remain **Normalize XPath** and **Per rulesContext**.

### 6.x Detail pane — Apply to BREX (document)

When a course of action includes S1000D change markup, the detail pane offers **Apply to BREX** and **Copy XML**. The first Apply in a session opens **Allow apply?** (**Yes** / **No**). **Yes** authorizes further Applies for **30 minutes** or until the app closes. Compare never prompts for that permission. Built-in BREX files are read-only; Apply tells you to Browse to a working copy first. After a successful Apply the control shows **Applied**.

### 3.x Toolbar Clear

**Clear** resets the filter, category/pair chips context used for filtering, load warnings, and comparison results. Loaded BREX slots remain loaded. Clear does not revoke Apply authorization.

### 11.4 Tooltips (keep clamps; align with code)

ABLE does not connect to a platform screen reader. Clipped labels and findings rows show tooltips. A row tip is the finding ID, the objectPath, and one summary sentence. Tips wrap long paths at `/` and `@` (or hard-wrap), stay within about **420 design px** wide (and inside the window) and about **40%** of the window height, and never open as a full-window navy slab. Tips do not flicker on every move while the pointer stays on the same control. **Esc** hides a tooltip. Hover delay is about 500–600 ms; keyboard focus shows a tip immediately.

### 11.5 Long paths

Use the Input files block in the detail pane (**Copy path** / **Copy both**) for full paths. Row tooltips are a short hover aid.

---

## Developer Guide — sections superseded by Revision D

### Theme switching

`activate("theme")` → `toggle_theme(animate=True)`. Primary lerp uses `primary_ms = 350.0`; secondary chrome uses `_THEME_FIELD_KEYS` with `field_ms = 350.0`. `_THEME_HOLD_KEYS` keeps header bar / orange rule / header ink tokens at the **destination** theme immediately (no lerp). `self.theme` flips so switch art tracks the settle. `_cancel_theme_blend` uses a generation counter. Tests use `animate=False`.

### Tooltips

Balloon width = longest wrapped line (never `Font.measure` on a multiline string). `wrap_w = min(s(420), max(s(160), cw - s(48)))`; line cap from `ch * 0.40`. Helpers: `_wrap_words`, `_wrap_separators`, `_hard_wrap`. Tests: `test_tooltip_balloon_fits_wrapped_text`, `test_tooltip_balloon_clamps_long_xpath`.

### Builtins / Use built-in

- `session.builtin_brex()` — first `L1-*.xml` under `app_dir()/builtin`.
- `session.demo_brex("L2"|"L3")` — first matching `L2-*.xml` / `L3-*.xml`.
- Slot UI offers **Use built-in** for empty L1/L2/L3 when those resolvers return a path (`gui.py`).
- `Run-Able.ps1` / `.bat` sync `source\builtin\*` into `packaging\able_v1.0.0\builtin` before launching `Evaluate.exe`.

### Apply markup

`ensure_apply_auth` / `apply_markup_coa` / `brex_apply.apply_change_markup`. Dialog title **Allow apply?**. TTL `APPLY_AUTH_SECONDS = 30 * 60`. Tests: `test_apply_auth_prompt_once_and_ttl`, `test_compare_runs_without_permission_prompt`.

### Rule kinds

Loader only increments `Layer.other_kinds` for `notationRule`, `snsRules`, `nonContextRule`. Pairing/classification: `structureObjectRule` only.

### Tests (counts as of 2026-12-07)

- `tests/test_gui.py` — **20** tests (display required for most).
- `tests/test_app.py` — **38** tests.

### Guide toolchain

Editable notes: `_dev/docs/REVISION_D.md` (this file). Rebuild: `py -3.13 -B docs_pdf/build_guides.py` from `_dev`. Gate: `guides_expected.txt`.

---

## Explicit non-features (do not document as present)

| Item | Status |
|---|---|
| File drag-and-drop onto slots | Not implemented |
| VSIX / Visual Studio extension | Not in tree |
| PDF as an export writer | Not in `FORMATS` (HTML report can be printed to PDF by the user) |
| Rule-kind toggles for notation/SNS/non-context | Removed; footer shows structureObjectRule only |
| Per-slot Clear | Only toolbar Clear |
| Authenticode on Evaluate.exe | Not used; Ed25519 release manifest instead |
