# Analytic BREX Layer Evaluator — Guide Revision C (historical)

> **Superseded by [REVISION_D.md](REVISION_D.md)** (December 7, 2026). Keep this file for history only. Do not rebuild guides from it — several Rev C timings and slot claims were wrong relative to current `_dev/source`.

**Application version:** 1.0.0  
**Guide revision:** C  
**Publication date:** December 6, 2026  

This file was the editable source for the Revision C insert. The live rebuild path uses Revision D.

---

## Revision history row (both guides)

| Application version | Revision | Date | Change |
|---|---|---|---|
| 1.0.0 | C | December 6, 2026 | GUI polish: theme switch crossfades (~170 ms); hover tooltips wrap long objectPaths, clamp width/height, and no longer paint a full-window ink slab; text and separators snap to whole device pixels. Documented that `snsRules`, `notationRule`, and `nonContextRule` are inventoried only. Guide sources and a rebuild script live under `_dev/docs` and `_dev/docs_pdf`. |

---

## User Guide — sections to read with Revision C

### 2.4 Light and dark themes (update)

The window opens in the light theme. Use the switch at the top right of the header, left of **Version 1.0.0**, to change themes. The switch shows a sun with clouds in the light theme and a moon with stars in the dark theme. It has no text label; its tooltip reads *Switch between the light and dark themes*. Select it, or Tab to it and press Enter or Space.

When you change themes, the colors **crossfade** for about 170 ms instead of cutting in one frame. The work area layout is the same in both themes. The figures in this guide show the light theme; Figure 2-1 shows the dark theme. Theme choice is kept only for the session; the next start opens in the light theme.

### 3.9 Text size and sharpness (update)

All text uses Geist; paths, DMC codes, finding IDs, objectPaths and XML use Geist Mono. Sizes grow with Windows display scale and are drawn on **whole device pixels** so text and 1 px rules stay sharp at 125% and other fractional scales. Text that does not fit ends in an ellipsis; hover shows a compact tooltip, and the detail pane holds the full finding.

### 5.2 Options — rule kinds (unchanged fact, restated)

ABLE 1.0.0 **compares only** `structureObjectRule`. Counts of `notationRule`, `snsRules`, and `nonContextRule` appear in reports for inventory. They are **not** paired, classified, or given courses of action. There is no toggle for those kinds.

### 11.4 Screen readers and tooltips (update)

ABLE 1.0.0 does not connect the window to a platform screen reader. When a label is shortened, hovering it shows the full text in a tooltip (detail heading, slot hint or role). Hovering a findings row shows the finding ID, the objectPath, and **one summary sentence**. Tooltips:

- Wrap long, space-free objectPaths at `/` and `@`, or by character if needed.
- Stay within about 420 px wide and about 40% of the window height.
- Never open with a negative left edge that covers the findings table and detail pane in navy ink.
- Stay put while the pointer remains on the same control (they do not flicker on every mouse move).

Press **Esc** to hide a tooltip.

### 11.5 Long paths (clarified)

When a path is shortened in a slot or table cell, use the **Input files** block in the detail pane (with **Copy path**) for the full path. Row tooltips are a short hover aid, not a substitute for the detail pane.

---

## Developer Guide — sections to read with Revision C

### Module map (GUI)

- `gui.py` — single-canvas window; `toggle_theme`, `show_tooltip`, `line`, `text`, `redraw`.
- `theme.py` — `LIGHT` / `DARK` tokens, `blend` via `gui.blend_tokens`, DPI, fonts.
- `switch_art.py` — pre-rendered theme and check switch PNGs.

### Theme switching

`activate("theme")` calls `toggle_theme(animate=True)`. Colors lerp from the current token set to the target over six frames (~170 ms, ease-out). `self.theme` flips at the midpoint so switch art and the light-mode header bar track the fade. `toggle_theme(animate=False)` is the instant path used by tests. Cancel with `_cancel_theme_blend` (generation counter) so destroyed windows do not leave Tcl `after` callbacks.

### Tooltips (`show_tooltip` / `tooltip_text`)

Balloon width is the **longest wrapped line**, never `Font.measure` on a multiline string (that treated newlines as spaces and produced oversized balloons). Wrap width is capped; overlong tokens go through `_wrap_separators` and `_hard_wrap`. Height is capped. Row tips return `id · object` plus one summary sentence. Tests: `test_tooltip_balloon_fits_wrapped_text`, `test_tooltip_balloon_clamps_long_xpath`.

### Drawing sharpness

`text` and `line` round coordinates to whole pixels; `rounded_rect` and `dashed_rounded_rect` snap edges; stroke widths use `snap`. This keeps ClearType text and hairlines crisp at fractional DPI scales.

### Rule kinds

Loader counts `notationRule`, `snsRules`, and `nonContextRule` into `Layer.other_kinds` only. Pairing and classification run on `structureObjectRule` alone (`engine/loader.py`, `engine/pairing.py`, `engine/report.py`).

### Tests added or extended in Revision C

- `tests/test_gui.py` — tooltip width/height clamps; theme blend then settle; tearDown clears PhotoImage art and closed fonts so compare threads are not stalled.
