"""Analytic BREX Layer Evaluator (ABLE) 1.0.0 desktop window (tkinter, standard library only).

Drawn on one Canvas from the Design tokens (src/app.css) and the HANDOFF layout, so light and dark share geometry.
Window title: "Analytic BREX Layer Evaluator (ABLE)".
"""
import os
import sys
import re
import threading
import time
import tkinter as tk
from tkinter import filedialog

from .engine import loader
from .engine.report import Stopped
from .glyphs_tk import draw_glyph, glyph_key
from .gui_model import (CHIP_LABEL, CHIP_ORDER, ITER_CHIPS, SB_HOVER_MS, chip_counts, group_header, pair_counts,
                        scrollbar_ease, scrollbar_width, thumb_scroll, verdict_state, visible_findings)
from .reports.rules_sheet import build_rules_html, rules_sheet_name, rules_workbook_bytes, rules_xlsx_name
from .session import RunError, builtin_brex, demo_brex, open_reports, reports_dir, run_iterations, run_layers, write_reports

# Apply-authorization window after the user answers Allow (seconds). Cleared when the GUI closes.
APPLY_AUTH_SECONDS = 30 * 60
# Ignore Stop / Esc for this long after Evaluate starts so a double-click cannot abort during BREX load.
STOP_ARM_SECONDS = 1.0
from .theme import (Fonts, category_color, load_bundled_fonts, release_closed_fonts, tokens, display_scale,
                    apply_window_icon, apply_window_chrome, capture_window_photo, set_window_alpha,
                    client_screen_origin, _toplevel_hwnd, COVER_TITLE_PT, COVER_SUBTITLE_PT, COVER_GAP_PT,
                    GEIST_CAP_RATIO, rules_icon_path)
from . import theme_switch as TS

APP_TITLE = "Analytic BREX Layer Evaluator (ABLE)"
HEADER_TITLE = "ABLE"
HEADER_SUBTITLE = "Analytic BREX Layer Evaluator"
LAYER_ROLES = {"L1": "S1000D default", "L2": "Program BREX", "L3": "Project BREX"}
ITER_ROLES = {"A": "Oldest", "B": "Middle", "C": "Newest"}
LAYER_NAMES = {"L1": "Layer 1", "L2": "Layer 2", "L3": "Layer 3", "A": "Iteration A", "B": "Iteration B",
               "C": "Iteration C"}

# Entire GUI text was 2 px larger than the design sizes (4 December 2026); the refinement of
# 5 December 2026 makes every GUI font 2 pt (2 x 96 / 72 px) smaller than that, except the
# "ABLE" title, which keeps its size. Fonts.get applies the window scale after this delta.
FONT_PX_DELTA = 2 - 2 * 96.0 / 72.0
TITLE_PX_DELTA = 2
# 5 December 2026, 3:02 PM: panel body text (findings table and detail pane) is about 0.5 pt larger than the
# rest of the window; the subtitle is 2 pt smaller than before and sits 6 pt under the title (COVER_GAP_PT).
PANEL_PX_DELTA = 0.5 * 96.0 / 72.0
SUBTITLE_DELTA_PX = -2 * 96.0 / 72.0
# Initial window: 20 % larger than the earlier 1440 x 900, centered on the work area of the monitor it opens on.
BASE_WINDOW = (1440, 900)
WINDOW_GROW = 1.2
VERSION_TEXT = "Version 1.0.0"
# Rules button: Ctrl+Shift on the button shows the tip and starts this window.
# A click opens the page only from 1 second after the tip appears until 3 seconds.
RULES_OPEN_AFTER_S = 1.0
RULES_OPEN_BEFORE_S = 3.0


def rounded_rect(c, x1, y1, x2, y2, r, **kw):
    """Rounded rectangle as a polygon with true circular corners of radius r (pills when r is half the height).
    Snapped to whole pixels so straight edges stay crisp at 125 % and other fractional scales."""
    import math
    x1, y1, x2, y2 = round(x1), round(y1), round(x2), round(y2)
    r = max(0.0, min(float(r), (x2 - x1) / 2, (y2 - y1) / 2))
    if r < 1:
        return c.create_polygon(x1, y1, x2, y1, x2, y2, x1, y2, **kw)
    n = max(3, int(r))
    pts = []
    for cx, cy, a0 in ((x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0), (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return c.create_polygon(pts, **kw)


def dashed_rounded_rect(c, x1, y1, x2, y2, r, color):
    """Dashed outline; coords snapped to whole pixels so 1 px strokes stay crisp at fractional DPI scales.

    Returns the canvas item ids so callers can tag them (e.g. theme_slot lag group).
    """
    x1, y1, x2, y2 = round(x1), round(y1), round(x2), round(y2)
    r = max(0, min(round(r), (x2 - x1) // 2, (y2 - y1) // 2))
    d = (4, 3)
    items = [
        c.create_line(x1 + r, y1, x2 - r, y1, fill=color, dash=d),
        c.create_line(x2, y1 + r, x2, y2 - r, fill=color, dash=d),
        c.create_line(x2 - r, y2, x1 + r, y2, fill=color, dash=d),
        c.create_line(x1, y2 - r, x1, y1 + r, fill=color, dash=d),
    ]
    for (cx, cy, st) in ((x1 + r, y1 + r, 90), (x2 - r, y1 + r, 0), (x2 - r, y2 - r, 270), (x1 + r, y2 - r, 180)):
        items.append(c.create_arc(cx - r, cy - r, cx + r, cy + r, start=st, extent=90,
                                  style="arc", outline=color, dash=d))
    return items


class Slot:
    def __init__(self, name):
        self.name = name
        self.path = None
        self.layer = None
        self.included = False
        self.error = None       # (code, message)

    @property
    def state(self):
        if self.error:
            return "error"
        if self.layer is None:
            return "empty"
        if not self.included:
            return "off"
        return "loaded"


class AbleApp:
    def __init__(self, root, theme="light", mode="layers"):
        self.root = root
        self.theme = theme
        self.mode = mode
        self.fonts = Fonts(root)
        # Per-monitor DPI: the process is DPI aware (enable_windows_dpi), so draw at the display scale of the
        # monitor the window opens on instead of letting Windows stretch a 96 dpi bitmap.
        self.fonts.scale = display_scale(root)
        # Route every size through Fonts.get (including width()) so layout tracks the bump.
        self._fonts_get = self.fonts.get

        self._panel_font = False

        def _get_plus(kind="sans", px=13, weight="normal", italic=False):
            if kind == "title":
                return self._fonts_get(kind, px + TITLE_PX_DELTA, weight, italic)
            d = FONT_PX_DELTA + (PANEL_PX_DELTA if self._panel_font else 0)
            return self._fonts_get(kind, px + d, weight, italic)

        self.fonts.get = _get_plus
        self.slots = {k: Slot(k) for k in ("L1", "L2", "L3", "A", "B", "C")}
        self.doc = None
        self.stats = None
        self.layer_objs = None
        self.load_warnings = []
        self.problems = []
        self.state = "empty"          # empty | running | results | problems | stopped
        self.stopped = None
        self.category = "all"
        self.pair = "all"
        self.contains = ""
        self.group_by = "category"
        self.selected = None
        self.focus_id = None
        self.hits = []                # (x1,y1,x2,y2, kind, payload)
        self.focus_order = []         # list of (kind, payload)
        self.lw_expanded = False
        self.exported = []
        self.detail_scroll = 0
        self.table_scroll = 0
        self.detail_content_h = 0
        # Courses of action sit after Recommended fix (Design 4:13 AM). ABLE_DETAIL_COA_EARLY=0 is an internal opt-out.
        self.detail_coa_early = os.environ.get("ABLE_DETAIL_COA_EARLY", "1") != "0"
        self.detail_header_full = ""
        self.detail_header_shown = ""
        self.detail_header_box = None
        self.slot_metrics = {}
        self.header_metrics = {}
        self.toolbar_metrics = {}
        self.markup_open = {}
        # (finding_id, coa_index) pairs already written into a BREX this results session.
        self.applied_coas = set()
        self._apply_line_shift = {}
        self.apply_status = ""   # short status line shown under the Apply control
        self.apply_status_key = None  # (finding_id, coa_index) for the latest apply message
        # Apply authorization: one Allow covers Applies for 30 minutes or until the GUI closes.
        # apply_mode is "all" (batch once at grant) or "manual" (each Apply to BREX separately).
        self.apply_auth_until = None
        self.apply_mode = None
        self.options = dict(normalize=True,
                            per_context=True)
        # Day/night switch transition state (able.theme_switch). _theme_anim is None at rest;
        # while it runs the live canvas items are recoloured in place, never fully redrawn.
        self._theme_anim = None
        self._theme_after = None
        self._theme_run = 0
        # S1KV-style idle loop for the header switch (cloud drift / star twinkle / meteors).
        self._switch_idle_after = None
        self._switch_idle_phase = 0
        self._switch_meteor = None  # {"seed", "t0", "dur"} while a streak is flying
        self._switch_meteor_quiet_until = 0.0
        self._switch_box = None     # last drawn track box (for hit-testing / idle redraw)
        self._switch_item = None
        self._switch_photo_name = None
        # Held while a theme crossfade is being set up so a redraw cannot restart the
        # idle plate and paint over the transition frames.
        self._suppress_switch_idle = False
        self._initial_transition_scheduled = False
        self.hover = None
        # Detail pane width as a fraction of the table+detail work area. None uses the
        # default (528 or 440 scaled px). Kept only in this session; ABLE has no settings store.
        self.detail_ratio = None
        self._split_dragging = None
        # Findings and corrections scrollbars. Hover widens the thumb in place (no redraw);
        # a press on the thumb drags it. Amount is 0 at the nominal width and 1 fully grown.
        self._sb_hover = {"table": 0.0, "detail": 0.0}
        self._sb_target = {"table": 0.0, "detail": 0.0}
        self._sb_from = {"table": 0.0, "detail": 0.0}
        self._sb_geom = {}
        self._sb_drag = None
        self._sb_after = None
        self._sb_t0 = 0.0
        self._sb_anim_target = None
        self.col_user = {}            # per mode: {column: width in design px} set by dragging a header divider
        self._wrap_cache = {}
        self._art = {}
        self._rules_sheet_busy = False
        self._rules_sheet_after = None
        self._rules_icon_name = None
        # Keys currently held for the rules-button chord. Left and right count separately.
        self._rules_ctrl_keys = set()
        self._rules_shift_keys = set()
        self._rules_armed_at = None
        self.filter_entry = None
        self._filter_focused = False
        self._filter_after = None
        self._filter_sync = False
        self.splitter_box = None
        self.elapsed_text = ""
        self._tip_key = None
        self._tip_shown = None
        self.open_note = ""
        self._open_note_for = None
        self._open_log_id = None
        # #region agent log
        try:
            from .open_at import debug_log
            debug_log("gui.py:AbleApp", "able build fingerprint", {
                "guiFile": __file__, "frozen": bool(getattr(sys, "frozen", False)),
            }, "H1")
        except Exception:
            pass
        # #endregion
        if os.environ.get("ABLE_DEBUG") == "1":
            root.title(APP_TITLE + " · debug")
        else:
            root.title(APP_TITLE)
        apply_window_icon(root)
        root.minsize(int(1280 * min(self.fonts.scale, 1.0)), int(720 * min(self.fonts.scale, 1.0)))
        self.canvas = tk.Canvas(root, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.configure(takefocus=1)
        self._bind()
        # Title bar follows the theme; applied after map so DWM has a real HWND.
        root.after(0, lambda: apply_window_chrome(root, self.theme == "dark"))

    # ------------------------------------------------------------------ helpers
    @property
    def t(self):
        return tokens(self.theme)

    def s(self, px):
        return px * self.fonts.scale

    def snap(self, px):
        """Map a design-px length to a whole device-pixel stroke width (min 1)."""
        return max(1, int(round(self.s(px))))

    def f(self, kind="sans", px=13, weight="normal", italic=False):
        return self.fonts.get(kind, px, weight, italic)

    def slot_keys(self):
        return ("L1", "L2", "L3") if self.mode == "layers" else ("A", "B", "C")

    def add_hit(self, box, kind, payload=None, focusable=True):
        self.hits.append((box, kind, payload))
        if focusable and (kind, payload) not in self.focus_order:
            self.focus_order.append((kind, payload))

    def text(self, x, y, s, font, fill, anchor="nw", width=None):
        # Whole-pixel anchors keep ClearType / canvas text from looking soft at 125 % DPI.
        kw = dict(text=s, font=font, fill=fill, anchor=anchor)
        if width:
            kw["width"] = width
        return self.canvas.create_text(round(x), round(y), **kw)

    def line(self, *coords, **kw):
        """1 px (or scaled) stroke on whole-pixel coordinates for sharp separators and rules."""
        pts = [round(v) for v in coords]
        if "width" in kw:
            kw = dict(kw)
            kw["width"] = max(1, int(round(kw["width"])))
        return self.canvas.create_line(*pts, **kw)

    def text_h(self, item):
        b = self.canvas.bbox(item)
        return (b[3] - b[1]) if b else 0

    def focus_ring(self, box, offset=2, r=6, color=None):
        if box is None:
            return
        o = self.s(offset)
        x1, y1, x2, y2 = box
        rounded_rect(self.canvas, x1 - o, y1 - o, x2 + o, y2 + o, self.s(r) + o, fill="",
                     outline=color or self.t["focus_ring"], width=2)

    def is_focused(self, kind, payload=None):
        return self.focus_id == (kind, payload)

    # ------------------------------------------------------------------ drawing
    def redraw(self):
        # A fresh redraw (resize, scroll, results, ...) supersedes any running theme
        # transition: cancel it and paint the target theme directly, with no mid-state.
        if getattr(self, "_theme_anim", None) is not None:
            self._cancel_theme_animation()
        c = self.canvas
        c.delete("all")
        # Full wipe removes any tooltip glyphs; drop tip state so the next hover can show again.
        if getattr(self, "_tip_after", None):
            try:
                self.root.after_cancel(self._tip_after)
            except tk.TclError:
                pass
            self._tip_after = None
        self._tip_key = None
        self._tip_shown = None
        self.hits = []
        self.focus_order = []
        self._sb_geom = {}
        t = self.t
        W = c.winfo_width()
        H = c.winfo_height()
        c.configure(bg=t["bg"])
        y = self.draw_header(W)
        header_bottom = y
        y = self.draw_slots(W, y)
        y = self.draw_load_warnings(W, y)
        y = self.draw_toolbar(W, y)
        y = self.draw_verdict(W, y)
        foot_h = self.s(40)
        self.draw_work(W, y, H - foot_h)
        self.draw_footer(W, H - foot_h, H)
        self.normalize_focus_order()
        if getattr(self, "_redraw_top", False):
            # Scrolled table/detail ink was blanked above the cards (including the title band).
            # Redraw header + chrome on top. draw_header paints the navy bar under the wordmark.
            self._redraw_top = False
            y = self.draw_header(W)
            y = self.draw_slots(W, y)
            y = self.draw_load_warnings(W, y)
            y = self.draw_toolbar(W, y)
            self.draw_verdict(W, y)
        # Orange separation rule above any scrolled findings that crossed the title-band edge.
        self._ensure_header_rule_on_top(W)

    def draw_header(self, W):
        c, t = self.canvas, self.t
        pad_x = self.s(24)
        pad_y = self.s(12)
        x = pad_x
        # Navy filled title bar in light mode. Dark drops the fill but always keeps the orange
        # separation rule under the title band.
        on_bar = self.theme == "light"
        title_px = COVER_TITLE_PT * 96.0 / 72.0
        sub_px = COVER_SUBTITLE_PT * 96.0 / 72.0
        tf = self.f("title", title_px, self.fonts.title_weight, False)
        sf = self.f("sans", sub_px + SUBTITLE_DELTA_PX, "normal", False)
        title_s = HEADER_TITLE
        subtitle_s = HEADER_SUBTITLE
        title_w = tf.measure(title_s)
        sub_w = sf.measure(subtitle_s)
        gap = self.fonts.pt_to_px(COVER_GAP_PT)
        title_c = t["header_title"] if on_bar else t["title"]
        sub_c = t["header_ink"] if on_bar else t["ink"]
        muted_c = t["header_muted"] if on_bar else t["muted"]
        chip_line = t["header_chip_line"] if on_bar else t["accent"]
        focus_c = t["header_focus"] if on_bar else t["focus_ring"]

        # Optical placement: the subtitle cap top sits COVER_GAP_PT under the title baseline, and the bar
        # is sized around the inked wordmark (title cap top to subtitle baseline) with equal padding.
        t_asc = tf.metrics("ascent")
        s_asc = sf.metrics("ascent")
        def _cap(fnt, fam):
            size = int(fnt.cget("size"))
            em = -size if size < 0 else size * 96.0 / 72.0 * self.fonts.scale
            return (GEIST_CAP_RATIO if "geist" in fam.lower() else 0.70) * em
        t_cap = _cap(tf, self.fonts.title)
        s_cap = _cap(sf, self.fonts.sans)
        ink_pad = self.s(20)
        band_top = 0
        ink_top = band_top + ink_pad
        title_y = round(ink_top - (t_asc - t_cap))
        # Measure the wordmark first (same geometry as before), then paint the navy bar *under* the ink.
        title_base = title_y + t_asc
        sub_y = round(title_base + gap - (s_asc - s_cap))
        def _em(fnt):
            size = int(fnt.cget("size"))
            return -size if size < 0 else size * 96.0 / 72.0 * self.fonts.scale
        sx_off = 0
        if "geist" in self.fonts.title.lower() and "geist" in self.fonts.sans.lower():
            sx_off = round(0.019 * _em(tf) - 0.020 * _em(sf))
        sub_base = sub_y + s_asc
        # Subtitle bbox height ≈ ascent+descent; use font metrics so we can size the bar before drawing ink.
        s_desc = sf.metrics("descent")
        brand_bottom = sub_y + s_asc + s_desc
        brand_w = max(title_w, sub_w)
        h = max(self.s(48), round(sub_base + ink_pad - band_top))
        rule_h = max(1, int(round(self.s(2))))
        if on_bar:
            # Navy fill must sit behind the wordmark (drawing it after the text hid "ABLE" in light mode).
            c.create_rectangle(0, 0, W, h, fill=t["header_bg"], outline="", width=0, tags="header_bar")
        # Orange rule: placeholder now; `_ensure_header_rule_on_top` re-pins it after the full redraw.
        c.create_rectangle(0, h - rule_h, W, h, fill=t["header_rule"], outline="", width=0, tags="header_rule")
        tid = self.text(x, title_y, title_s, tf, title_c, anchor="nw")
        tb = c.bbox(tid)
        sid = self.text(x + sx_off, sub_y, subtitle_s, sf, sub_c, anchor="nw")
        sb = c.bbox(sid)
        brand_bottom = sb[3]
        mid = band_top + h / 2

        sx = x + brand_w + self.s(32)
        seg_h = self.s(32)
        sy = mid - seg_h / 2
        seg_colors = None
        if on_bar:
            seg_colors = dict(track=t["header_track"], line="", surface=t["header_selected"],
                              chip_line="", ink=t["header_selected_ink"], muted=t["header_ink"],
                              focus=focus_c)
        mode_w = self.segment(sx, sy, [("layers", "Layers"), ("iterations", "Iterations")], self.mode, "mode",
                              seg_h, colors=seg_colors)
        bw = self.fonts.width("Issue 4.1.A", "sans", 12) + self.s(16)
        mode_end = sx
        for key, lab in (("layers", "Layers"), ("iterations", "Iterations")):
            mode_end += self.fonts.width(lab, "sans", 13) + self.s(28) + self.s(3)
        bx = mode_end + self.s(16)
        bh = self.s(22)
        by = mid - bh / 2
        chip_fill = t["header_track"] if on_bar else t["track"]
        rounded_rect(c, bx, by, bx + bw, by + bh, self.s(4), fill=chip_fill, outline="")
        self.text(bx + bw / 2, by + bh / 2, "Issue 4.1.A", self.f("sans", 12), muted_c, anchor="center")
        rx = W - self.s(24)
        ver = VERSION_TEXT
        vw = self.fonts.width(ver, "sans", 12)
        self.text(rx, mid, ver, self.f("sans", 12), muted_c, anchor="e")
        # Day/night switch (the S1KV switch from the reference clip), left of the version.
        theme_box = self.draw_theme_switch(rx - vw - self.s(14), mid)
        self.header_metrics = dict(
            theme=theme_box,
            issue=(bx, by, bx + bw, by + bh),
            version=(rx - vw, 0, rx, h),
            version_text=ver,
            title=tb,
            subtitle=sb,
            mode=(sx, sy, mode_end, sy + seg_h),
            title_width=title_w,
            subtitle_width=sub_w,
            title_family=self.fonts.title,
            subtitle_family=self.fonts.sans,
            title_px=title_px,
            subtitle_px=sub_px,
            gap_px=gap,
            title_baseline=title_base,
            title_cap_top=title_base - t_cap,
            subtitle_cap_top=sub_y + s_asc - s_cap,
            subtitle_baseline=sub_base,
            bar_h=h,
            on_bar=on_bar,
        )
        return max(h, brand_bottom + self.s(10))

    def _ensure_header_rule_on_top(self, W=None):
        """Repaint the orange title-band rule as the topmost canvas item so scrolled findings cannot cover it."""
        hm = getattr(self, "header_metrics", None) or {}
        h = hm.get("bar_h")
        if not h:
            return
        c, t = self.canvas, self.t
        if W is None:
            W = c.winfo_width()
        rule_h = max(1, int(round(self.s(2))))
        c.delete("header_rule")
        c.create_rectangle(0, h - rule_h, W, h, fill=t["header_rule"], outline="", width=0, tags="header_rule")

    # ------------------------------------------------------------------ day/night switch
    def _theme_switch_key(self, u, direction="fwd"):
        """Art key for knob position u (0 = sun/day, 1 = moon/night), S1KV fwd/rev curves."""
        from . import theme_switch_art as A
        sc = min(A.SCALES, key=lambda v: (abs(v - self.fonts.scale), -v))
        idx = TS.switch_frame(u, A.FRAMES_N)
        return f"{direction}:{idx}@{sc:g}", sc, idx

    def _theme_switch_image(self, u, direction="fwd"):
        """Pre-rendered switch frame for knob position u (0 = sun/day, 1 = moon/night)."""
        from . import theme_switch_art as A
        art_key, _sc, _idx = self._theme_switch_key(u, direction)
        cache_key = f"ts:{art_key}"
        img = self._art.get(cache_key)
        if img is None:
            try:
                img = tk.PhotoImage(master=self.root, data=A.FRAMES[art_key], format="png")
            except (tk.TclError, KeyError):
                img = None
            self._art[cache_key] = img
        m, tw, th, iw, ih = A.META[art_key]
        return img, m, round(tw), round(th), round(iw), round(ih)

    def _switch_plate(self, art_key):
        """Cached PhotoImage for one pre-rendered switch plate, or None."""
        from . import theme_switch_art as A
        cache_key = f"ts:{art_key}"
        if cache_key not in self._art:
            try:
                img = tk.PhotoImage(master=self.root, data=A.FRAMES[art_key], format="png")
            except (tk.TclError, KeyError):
                img = None
            self._art[cache_key] = img
        img = self._art[cache_key]
        meta = A.META.get(art_key)
        if meta is None:
            return None
        m, tw, th, iw, ih = meta
        return img, m, round(tw), round(th), round(iw), round(ih)

    def _theme_switch_idle_image(self, phase=0):
        """Rest plate for the open theme. Dark phases twinkle; light phases are one plate."""
        from . import theme_switch_art as A
        sc = min(A.SCALES, key=lambda v: (abs(v - self.fonts.scale), -v))
        # Light plates were baked identical so a phase cycle cannot drift the clouds.
        if self.theme != "dark":
            phase = 0
        else:
            phase = int(phase) % A.IDLE_PHASES
        art_key = f"idle:{self.theme}:{phase}@{sc:g}"
        plate = self._switch_plate(art_key)
        if plate is None:
            # Fall back to the phase-0 plate so a missing phase cannot drop the switch.
            plate = self._switch_plate(f"idle:{self.theme}:0@{sc:g}")
        if plate is None:
            raise KeyError(art_key)
        return plate

    def _meteor_plate(self, seed, step):
        from . import theme_switch_art as A
        sc = min(A.SCALES, key=lambda v: (abs(v - self.fonts.scale), -v))
        step = max(0, min(A.METEOR_STEPS - 1, int(step)))
        seed = int(seed) % A.METEOR_SEEDS
        return self._switch_plate(f"meteor:{seed}:{step}@{sc:g}")

    def _check_blend_image(self, state, idx):
        """Baked light->dark blend frame for a footer check switch (idx 0 = light, 24 = dark)."""
        from . import theme_switch_art as A
        sc = min(A.SCALES, key=lambda v: (abs(v - self.fonts.scale), -v))
        key = f"chk{state}{idx}@{sc:g}"
        img = self._art.get(key)
        if img is None:
            try:
                img = tk.PhotoImage(master=self.root, data=A.CHECK_FRAMES[f"check_{state}:{idx}@{sc:g}"],
                                    format="png")
            except (tk.TclError, KeyError):
                img = None
            self._art[key] = img
        return img

    def _switch_knob_u(self):
        """Current knob position: animated while a transition runs, else the theme at rest."""
        anim = getattr(self, "_theme_anim", None)
        if anim is not None:
            return anim.get("knob_u", anim["knob_to"])
        return 1.0 if self.theme == "dark" else 0.0

    def draw_theme_switch(self, track_right, mid):
        """Draw the day/night switch with its track's right edge at track_right. Returns the hit box."""
        c, t = self.canvas, self.t
        anim = getattr(self, "_theme_anim", None)
        if anim is None:
            img, m, tw, th, iw, ih = self._theme_switch_idle_image()
            u = 1.0 if self.theme == "dark" else 0.0
        else:
            u = self._switch_knob_u()
            direction = "fwd" if anim["dst"] == "dark" else "rev"
            # During a reverse mid-flight, knob_to < knob_from means heading toward light.
            if anim["knob_to"] < anim["knob_from"]:
                direction = "rev"
            elif anim["knob_to"] > anim["knob_from"]:
                direction = "fwd"
            img, m, tw, th, iw, ih = self._theme_switch_image(u, direction)
        track = (round(track_right - tw), round(mid - th / 2), round(track_right), round(mid + th / 2))
        self._switch_box = track
        if img is not None:
            self._switch_item = c.create_image(
                round(track_right - iw + m), round(mid - ih / 2), image=img, anchor="nw",
                tags="theme_switch")
            self._switch_photo_name = str(img)
        else:
            self._switch_photo_name = None
            # Fallback if Tk cannot read the PNG art: a plain capsule and knob in the same geometry.
            x1, y1, x2, y2 = track
            fill = TS.blend_hex("#5F7F98", "#2E2F66", u) or t["track"]
            rounded_rect(c, x1, y1, x2, y2, th / 2, fill=fill, outline="")
            kr = th * 0.42
            kx = x1 + th / 2 + u * max(0.0, tw - th)
            c.create_oval(kx - kr, mid - kr, kx + kr, mid + kr,
                          fill=TS.blend_hex("#FFD83D", "#E0E1E4", u) or t["surface"], outline="")
            self._switch_item = None
        self.add_hit((track[0] - self.s(2), track[1] - self.s(2), track[2] + self.s(2), track[3] + self.s(2)),
                     "theme")
        if self.is_focused("theme"):
            self.focus_ring(track, r=th / 2)
        self._ensure_switch_idle()
        return track

    def _canvas_snapshot(self):
        """Ordered snapshot of the live canvas: type, tags, colours and (for images) image name."""
        c = self.canvas
        out = []
        for item in c.find_all():
            rec = {"item": item, "type": c.type(item), "tags": c.gettags(item), "coords": c.coords(item)}
            for opt in ("fill", "outline"):
                try:
                    rec[opt] = c.itemcget(item, opt)
                except tk.TclError:
                    rec[opt] = None
            if rec["type"] == "image":
                try:
                    rec["image"] = c.itemcget(item, "image")
                except tk.TclError:
                    rec["image"] = None
            out.append(rec)
        return out

    def _pair_theme_items(self, src_main, dst_main):
        """Pair src/dst canvas items for in-place recolour.

        Prefer a strict zip when types align. If a few slots diverge (hover/focus residue),
        keep same-type pairs and skip the rest so a single stray item cannot abort the fade.
        Returns (pairs, None) or (None, mismatch_info).
        """
        if len(src_main) == len(dst_main) and all(a["type"] == b["type"] for a, b in zip(src_main, dst_main)):
            return list(zip(src_main, dst_main)), None
        # Same length but a type drift mid-list: pair only matching positions.
        if len(src_main) == len(dst_main):
            pairs, skips = [], []
            for i, (a, b) in enumerate(zip(src_main, dst_main)):
                if a["type"] == b["type"]:
                    pairs.append((a, b))
                else:
                    skips.append({"i": i, "src": a["type"], "dst": b["type"],
                                  "srcTags": list(a["tags"])[:4], "dstTags": list(b["tags"])[:4]})
            if pairs and len(skips) <= max(2, len(src_main) // 20):
                return pairs, {"soft": True, "skips": skips[:6]}
            return None, {"soft": False, "skips": skips[:8], "srcN": len(src_main), "dstN": len(dst_main)}
        # Length mismatch: report first extra/missing type for the log.
        n = min(len(src_main), len(dst_main))
        drift = None
        for i in range(n):
            if src_main[i]["type"] != dst_main[i]["type"]:
                drift = {"i": i, "src": src_main[i]["type"], "dst": dst_main[i]["type"],
                         "srcTags": list(src_main[i]["tags"])[:4], "dstTags": list(dst_main[i]["tags"])[:4]}
                break
        return None, {"soft": False, "srcN": len(src_main), "dstN": len(dst_main), "drift": drift}

    def _clear_switch_fx(self):
        """Remove canvas-drawn star/meteor overlays on the day/night switch."""
        try:
            self.canvas.delete("switch_fx")
        except tk.TclError:
            pass

    def schedule_initial_transition(self):
        """After the window is on screen, animate into the theme it opened with.

        The first paint used to drop the resting plate in place. A later click runs
        toggle_theme; this schedules that same crossfade once the map has settled.
        """
        if self._initial_transition_scheduled:
            return
        self._initial_transition_scheduled = True
        self.root.after(30, self.begin_initial_transition)

    def begin_initial_transition(self):
        """Crossfade from the theme now on screen into the other one.

        main() shows the opposite of the opening theme first, so this single
        toggle is the animation into the theme the app actually uses.
        """
        if getattr(self, "_theme_anim", None) is not None:
            return
        if not self.canvas.winfo_ismapped():
            self.root.after(30, self.begin_initial_transition)
            return
        self.hover = None
        self.toggle_theme()

    def toggle_theme(self):
        """Animate the whole GUI between light and dark (able.theme_switch timing).

        Everything except the Layer 1/2/3 (or Iteration A/B/C) slot cards crossfades first;
        each whole card (surface, ink, Browse, …) follows slightly behind. The day/night knob
        slides and morphs in step with the main fade. Colours are interpolated on the live
        canvas items (clock-based, no full redraw per frame). A click mid-transition reverses
        from the colours currently on screen.
        """
        self.hide_tooltip()
        from .open_at import debug_log
        if getattr(self, "_theme_anim", None) is not None:
            self._reverse_theme_animation()
            return
        # A redraw inside this setup must not restart the idle plate over the frames.
        self._suppress_switch_idle = True
        src, dst = self.theme, ("dark" if self.theme == "light" else "light")
        # #region agent log
        debug_log("gui.py:toggle_theme", "theme click", {
            "from": src, "to": dst, "title": self.root.title(),
            "runId": getattr(self, "_theme_run_id", "post-fix"),
        }, "N1")
        # #endregion
        # Freeze idle art (no shooting star mid-toggle), same quiet window as S1KV.
        self._stop_switch_idle()
        self._switch_meteor = None
        self._meteor_next = None
        self._switch_meteor_quiet_until = time.perf_counter() + TS.METEOR_QUIET_MS / 1000.0
        self._clear_switch_fx()
        t_setup0 = time.perf_counter()
        # Clean src geometry (idle overlays / hover must not diverge the item list).
        self.hover = None
        self.redraw()
        try:
            self.root.update_idletasks()
        except tk.TclError:
            pass
        src_snap = self._canvas_snapshot()
        src_tokens, dst_tokens = tokens(src), tokens(dst)
        # Cover the live window so the destination redraw cannot flash before frame 0.
        ov = None
        snap = capture_window_photo(self.root)
        if snap is not None:
            try:
                ov = tk.Toplevel(self.root)
                ov.overrideredirect(True)
                ov.attributes("-topmost", True)
                ox, oy = client_screen_origin(self.root)
                if ox is None:
                    ox, oy = self.root.winfo_rootx(), self.root.winfo_rooty()
                ov.geometry(f"{snap.width()}x{snap.height()}+{ox}+{oy}")
                lbl = tk.Label(ov, image=snap, borderwidth=0, highlightthickness=0)
                lbl.place(x=0, y=0)
                self._theme_setup_img = snap
                ov.update_idletasks()
                set_window_alpha(_toplevel_hwnd(ov), 255)
                ov.update()
            except tk.TclError:
                ov = None
        # The one item that exists in only one theme: the filled light-mode title bar.
        src_bar = next((r for r in src_snap if "header_bar" in r["tags"]), None)
        src_main = [r for r in src_snap if "header_bar" not in r["tags"] and "switch_fx" not in r["tags"]]
        self.theme = dst
        self.redraw()
        dst_snap = self._canvas_snapshot()
        dst_bar = next((r for r in dst_snap if "header_bar" in r["tags"]), None)
        dst_main = [r for r in dst_snap if "header_bar" not in r["tags"] and "switch_fx" not in r["tags"]]
        pairs, mismatch_info = self._pair_theme_items(src_main, dst_main)
        if pairs is None:
            # Geometry diverged between themes: snap rather than glitch.
            if ov is not None:
                try:
                    ov.destroy()
                except tk.TclError:
                    pass
            self._theme_setup_img = None
            self._suppress_switch_idle = False
            apply_window_chrome(self.root, dst == "dark")
            # #region agent log
            debug_log("gui.py:toggle_theme", "theme done", {
                "mode": "snap-mismatch", "theme": dst,
                "srcN": len(src_main), "dstN": len(dst_main),
                "mismatch": mismatch_info,
                "runId": getattr(self, "_theme_run_id", "post-fix"),
            }, "N2")
            # #endregion
            self._ensure_switch_idle()
            return
        c = self.canvas
        tracks, swaps = [], []
        switch_item = None

        def add_track(item, opt, start_hex, end_hex, group):
            pa, pb = TS.parse_hex(start_hex), TS.parse_hex(end_hex)
            if pa is not None and pb is not None and pa != pb:
                tracks.append([item, opt, pa, pb, group, None])

        for srec, drec in pairs:
            item = drec["item"]
            if "theme_switch" in drec["tags"]:
                switch_item = item
                continue
            if drec["type"] == "image":
                if srec.get("image") and drec.get("image") and srec["image"] != drec["image"]:
                    # Footer check switches step through baked light->dark blends (no mid-fade pop);
                    # any other themed image swaps at the fade midpoint.
                    check = None
                    for art_key, art_img in self._art.items():
                        if art_img is not None and str(art_img) == srec["image"] and art_key.startswith("check_"):
                            check = "on" if "_on@" in art_key else "off"
                            break
                    swaps.append({"item": item, "src": srec["image"], "dst": drec["image"],
                                  "applied": None, "check": check, "idx": -1})
                continue
            # Layer/Iteration slot panels trail one beat; the rest of the GUI fades first.
            group = "panel" if "theme_slot" in drec["tags"] else "main"
            for opt in ("fill", "outline"):
                if srec.get(opt) and drec.get(opt) and srec[opt] != drec[opt]:
                    add_track(item, opt, srec[opt], drec[opt], group)
        if dst_bar is not None:
            # Dark -> light: the navy bar fades in from the dark ground it covers.
            add_track(dst_bar["item"], "fill", src_tokens["bg"], dst_bar.get("fill"), "main")
        fade_bar = None
        if src_bar is not None and dst_bar is None:
            # Light -> dark: keep a stand-in bar that fades to the dark ground, under all ink.
            x1, y1, x2, y2 = [round(v) for v in src_bar["coords"]]
            fade_bar = c.create_rectangle(x1, y1, x2, y2, fill=src_bar.get("fill") or src_tokens["header_bg"],
                                          outline="", width=0)
            c.tag_lower(fade_bar)
            add_track(fade_bar, "fill", src_tokens["header_bg"], dst_tokens["bg"], "main")
        entry = {}
        for key_name, opt in (("surface", "bg"), ("ink", "fg"), ("ink", "insertbackground"),
                              ("select", "selectbackground"), ("ink", "selectforeground")):
            pa, pb = TS.parse_hex(src_tokens[key_name]), TS.parse_hex(dst_tokens[key_name])
            if pa is not None and pb is not None:
                entry[opt] = (pa, pb)
        self._theme_run += 1
        anim = {
            "run": self._theme_run, "src": src, "dst": dst, "tracks": tracks, "swaps": swaps,
            "t0": time.perf_counter(), "fade_ms": TS.THEME_FADE_MS, "panel_delay_ms": TS.PANEL_DELAY_MS,
            "panel_fade_ms": TS.PANEL_FADE_MS,
            "bg": (TS.parse_hex(src_tokens["bg"]), TS.parse_hex(dst_tokens["bg"])), "bg_cur": None,
            "entry": entry,
            "knob_from": 0.0 if src == "light" else 1.0, "knob_to": 1.0 if dst == "dark" else 0.0,
            "knob_u": 0.0 if src == "light" else 1.0,
            "switch_item": switch_item, "switch_idx": None,
            "last_main": -1.0, "last_panel": -1.0,
        }
        self._theme_anim = anim
        self._preload_header_switch("fwd" if anim["knob_to"] > anim["knob_from"] else "rev")
        self._apply_theme_frame(anim, 0.0, 0.0)
        if ov is not None:
            try:
                ov.destroy()
            except tk.TclError:
                pass
        self._theme_setup_img = None
        setup_ms = round((time.perf_counter() - t_setup0) * 1000.0, 1)
        # #region agent log
        debug_log("gui.py:toggle_theme", "theme start", {
            "from": src, "to": dst, "setupMs": setup_ms,
            "tracks": len(tracks), "swaps": len(swaps),
            "panelTracks": sum(1 for tr in tracks if tr[4] == "panel"),
            "mainTracks": sum(1 for tr in tracks if tr[4] == "main"),
            "fadeMs": TS.THEME_FADE_MS, "panelDelayMs": TS.PANEL_DELAY_MS,
            "panelFadeMs": TS.PANEL_FADE_MS, "mode": "theme-switch",
            "lagGroup": "theme_slot",
            "runId": getattr(self, "_theme_run_id", "post-fix"),
        }, "N1")
        # #endregion
        self._theme_after = self.root.after(TS.FRAME_MS, lambda: self._theme_tick(anim["run"]))

    def _reverse_theme_animation(self):
        """Reverse a running transition from the colours currently on screen."""
        old = self._theme_anim
        if self._theme_after:
            try:
                self.root.after_cancel(self._theme_after)
            except tk.TclError:
                pass
            self._theme_after = None
        elapsed = (time.perf_counter() - old["t0"]) * 1000.0
        mu = TS.ease_in_out(elapsed / old["fade_ms"]) if old["fade_ms"] else 1.0
        tracks = []
        for item, opt, start, end, group, last in old["tracks"]:
            cur = last if last is not None else start
            tracks.append([item, opt, cur, start, group, None])
        entry = {}
        for opt, (pa, pb) in old["entry"].items():
            entry[opt] = (TS.blend_rgb(pa, pb, mu), pa)
        self._theme_run += 1
        frac = max(0.2, mu)
        anim = {
            "run": self._theme_run, "src": old["dst"], "dst": old["src"], "tracks": tracks,
            "swaps": [dict(sw, src=sw["dst"], dst=sw["src"], applied=None, idx=-1) for sw in old["swaps"]],
            "t0": time.perf_counter(), "fade_ms": TS.THEME_FADE_MS * frac,
            "panel_delay_ms": TS.PANEL_DELAY_MS, "panel_fade_ms": TS.PANEL_FADE_MS * frac,
            "bg": (old["bg_cur"] or old["bg"][0], old["bg"][0]), "bg_cur": old["bg_cur"],
            "entry": entry,
            "knob_from": old.get("knob_u", old["knob_from"]), "knob_to": old["knob_from"],
            "knob_u": old.get("knob_u", old["knob_from"]),
            "switch_item": old["switch_item"], "switch_idx": old["switch_idx"],
            "last_main": -1.0, "last_panel": -1.0,
        }
        self.theme = anim["dst"]
        self._theme_anim = anim
        self._preload_header_switch("fwd" if anim["knob_to"] > anim["knob_from"] else "rev")
        self._apply_theme_frame(anim, 0.0, 0.0)
        self._theme_after = self.root.after(TS.FRAME_MS, lambda: self._theme_tick(anim["run"]))

    def _apply_theme_frame(self, anim, main_u, panel_u):
        """Paint one transition frame by recolouring live items. Colours only; no geometry moves."""
        c = self.canvas
        if main_u != anim["last_main"] or panel_u != anim["last_panel"]:
            pending = {}
            for track in anim["tracks"]:
                item, opt, start, end, group, last = track
                rgb = TS.blend_rgb(start, end, panel_u if group == "panel" else main_u)
                if rgb != last:
                    track[5] = rgb
                    pending.setdefault(item, {})[opt] = TS.to_hex(rgb)
            for item, kw in pending.items():
                try:
                    c.itemconfigure(item, **kw)
                except tk.TclError:
                    pass
            anim["last_main"], anim["last_panel"] = main_u, panel_u
            bg = TS.blend_rgb(anim["bg"][0], anim["bg"][1], main_u)
            if bg != anim["bg_cur"]:
                anim["bg_cur"] = bg
                try:
                    c.configure(bg=TS.to_hex(bg))
                except tk.TclError:
                    pass
            if self.filter_entry is not None and anim["entry"]:
                try:
                    self.filter_entry.configure(
                        **{opt: TS.to_hex(TS.blend_rgb(pa, pb, main_u))
                           for opt, (pa, pb) in anim["entry"].items()})
                except tk.TclError:
                    pass
            want_dst = main_u >= 0.5
            for swap in anim["swaps"]:
                if swap["check"]:
                    from . import theme_switch_art as _A
                    dark_u = main_u if anim["dst"] == "dark" else 1.0 - main_u
                    cidx = int(round(TS.switch_frame(dark_u, _A.FRAMES_N) / 2.0)) * 2
                    if cidx != swap["idx"]:
                        swap["idx"] = cidx
                        img = self._check_blend_image(swap["check"], cidx)
                        if img is not None:
                            try:
                                c.itemconfigure(swap["item"], image=img)
                            except tk.TclError:
                                pass
                elif swap["applied"] is not want_dst:
                    swap["applied"] = want_dst
                    try:
                        c.itemconfigure(swap["item"], image=swap["dst"] if want_dst else swap["src"])
                    except tk.TclError:
                        pass
        # Frames already ease the knob and the night fill. Sample them from linear
        # clip time so that ease runs once, in step with the GUI fade.
        elapsed = (time.perf_counter() - anim["t0"]) * 1000.0
        knob_u = TS.header_switch_u(anim["knob_from"], anim["knob_to"], elapsed, anim["fade_ms"])
        anim["knob_u"] = knob_u
        direction = "fwd" if anim["knob_to"] > anim["knob_from"] else "rev"
        img, _m, _tw, _th, _iw, _ih = self._theme_switch_image(knob_u, direction)
        from . import theme_switch_art as A
        idx = TS.switch_frame(knob_u, A.FRAMES_N)
        switch_tag = f"{direction}:{idx}"
        if img is not None and anim["switch_item"] is not None and switch_tag != anim["switch_idx"]:
            anim["switch_idx"] = switch_tag
            try:
                c.itemconfigure(anim["switch_item"], image=img)
            except tk.TclError:
                pass

    def _preload_header_switch(self, direction):
        """Decode this scale's header frames before the first tick, so the clip does not hitch."""
        from . import theme_switch_art as A
        sc = min(A.SCALES, key=lambda v: (abs(v - self.fonts.scale), -v))
        for i in range(A.FRAMES_N):
            self._switch_plate(f"{direction}:{i}@{sc:g}")

    def _theme_tick(self, run):
        anim = getattr(self, "_theme_anim", None)
        if anim is None or anim["run"] != run:
            return
        from .open_at import debug_log
        t_draw = time.perf_counter()
        elapsed = (time.perf_counter() - anim["t0"]) * 1000.0
        main_u = TS.ease_in_out(elapsed / anim["fade_ms"]) if anim["fade_ms"] else 1.0
        panel_u = TS.ease_in_out((elapsed - anim["panel_delay_ms"]) / anim["panel_fade_ms"]) \
            if anim["panel_fade_ms"] else 1.0
        self._apply_theme_frame(anim, main_u, panel_u)
        # #region agent log
        n = getattr(anim, "_log_i", 0) if False else anim.setdefault("_log_i", 0)
        anim["_log_i"] = n + 1
        if n % 4 == 0:
            debug_log("gui.py:_theme_tick", "theme frame", {
                "elapsedMs": round(elapsed), "mainU": round(main_u, 4), "panelU": round(panel_u, 4),
                "drawMs": round((time.perf_counter() - t_draw) * 1000, 2),
                "runId": getattr(self, "_theme_run_id", "post-fix"),
            }, "N3")
        # #endregion
        if elapsed >= anim["panel_delay_ms"] + anim["panel_fade_ms"] and main_u >= 1.0 and panel_u >= 1.0:
            self._finish_theme_animation(anim)
            return
        self._theme_after = self.root.after(TS.FRAME_MS, lambda: self._theme_tick(run))

    def _finish_theme_animation(self, anim):
        from .open_at import debug_log
        self._theme_anim = None
        self._theme_after = None
        self.theme = anim["dst"]
        t0 = time.perf_counter()
        # Repaint once at the exact target colours/geometry (invisible: identical to the last frame).
        self.redraw()
        chrome_ok = apply_window_chrome(self.root, anim["dst"] == "dark")
        # S1KV: after the toggle, first meteor in 1.5–5 s when landing on dark.
        self._switch_meteor = None
        self._switch_meteor_quiet_until = time.perf_counter() + TS.METEOR_QUIET_MS / 1000.0
        if anim["dst"] == "dark":
            self._meteor_next = self._switch_meteor_quiet_until + TS.between(
                TS.METEOR_FIRST_LO, TS.METEOR_FIRST_HI)
        else:
            self._meteor_next = None
        self._suppress_switch_idle = False
        self._ensure_switch_idle()
        # #region agent log
        debug_log("gui.py:_finish_theme_animation", "theme done", {
            "elapsedMs": round((time.perf_counter() - anim["t0"]) * 1000),
            "finishRedrawMs": round((time.perf_counter() - t0) * 1000, 2),
            "theme": anim["dst"], "chromeOk": chrome_ok, "mode": "theme-switch",
            "ease": "cubic-bezier(0.4,0,0.2,1)",
            "runId": getattr(self, "_theme_run_id", "post-fix"),
        }, "N4")
        # #endregion

    def _stop_switch_idle(self):
        if self._switch_idle_after:
            try:
                self.root.after_cancel(self._switch_idle_after)
            except tk.TclError:
                pass
            self._switch_idle_after = None

    def _ensure_switch_idle(self):
        """Keep the S1KV idle loop running (twinkle / cloud drift / randomized meteors)."""
        if (getattr(self, "_suppress_switch_idle", False)
                or getattr(self, "_theme_anim", None) is not None):
            self._stop_switch_idle()
            return
        if self._switch_idle_after is not None:
            return
        self._switch_idle_after = self.root.after(TS.IDLE_MS, self._switch_idle_tick)

    def _switch_idle_tick(self):
        self._switch_idle_after = None
        if getattr(self, "_theme_anim", None) is not None:
            return
        from .open_at import debug_log
        self._switch_idle_phase = (self._switch_idle_phase + 1) % 1024
        # Meteor schedule (dark only), matching S1KV app.js fireMeteor / scheduleMeteor.
        now = time.perf_counter()
        if self.theme == "dark":
            met = self._switch_meteor
            if met is not None and (now - met["t0"]) >= met["dur"]:
                self._switch_meteor = None
                met = None
            if met is None and now >= self._switch_meteor_quiet_until:
                # First gap after toggle uses the short window; later gaps are 4–11 s.
                # We fire when the phase modulo lands in a sparse bucket, seeded by time.
                # Deterministic-enough: use remaining quiet + random plan via seed from phase.
                if not hasattr(self, "_meteor_next"):
                    self._meteor_next = now + TS.between(TS.METEOR_FIRST_LO, TS.METEOR_FIRST_HI)
                if now >= self._meteor_next:
                    seed = int(now * 1000) % TS.METEOR_SEEDS
                    plan = TS.meteor_plan(seed)
                    self._switch_meteor = {"seed": seed, "t0": now, "dur": plan["mdur"]}
                    self._meteor_next = now + plan["mdur"] + TS.between(TS.METEOR_LO, TS.METEOR_HI)
                    # #region agent log
                    debug_log("gui.py:_switch_idle_tick", "meteor fire", {
                        "seed": seed, "dur": plan["mdur"], "theme": self.theme,
                        "runId": getattr(self, "_theme_run_id", "post-fix"),
                    }, "M1")
                    # #endregion
        else:
            self._switch_meteor = None
            self._meteor_next = None
        # Swap the live PhotoImage without a full redraw. Skip when the plate did not
        # change: reconfiguring the same image every tick invalidates the whole canvas.
        item = self._switch_item
        if item is not None:
            plate = None
            met = self._switch_meteor if self.theme == "dark" else None
            if met is not None:
                dur = met.get("dur") or 1.0
                t = min(1.0, max(0.0, (now - met["t0"]) / dur))
                step = int(round(t * (TS.METEOR_STEPS - 1)))
                plate = self._meteor_plate(met["seed"], step)
            if plate is None:
                # ~3 ticks per twinkle step (90 ms → about 270 ms) so stars do not strobe.
                phase = (self._switch_idle_phase // 3) % 10
                try:
                    plate = self._theme_switch_idle_image(phase)
                except KeyError:
                    plate = None
            img = plate[0] if plate else None
            if img is not None:
                name = str(img)
                if name != self._switch_photo_name:
                    try:
                        self.canvas.itemconfigure(item, image=img)
                        self._switch_photo_name = name
                    except tk.TclError:
                        self._switch_item = None
                        self._switch_photo_name = None
        self._ensure_switch_idle()

    def _cancel_theme_animation(self):
        """Snap out of a running transition (a redraw is about to repaint the target theme)."""
        self._theme_run += 1
        if getattr(self, "_theme_after", None):
            try:
                self.root.after_cancel(self._theme_after)
            except tk.TclError:
                pass
            self._theme_after = None
        self._theme_anim = None
        self._suppress_switch_idle = False

    def _purge_canvas_above(self, x1, x2, y_top):
        """Delete canvas items whose ink sits in [x1,x2] x [0,y_top) — scrolled panel overflow into chrome."""
        c = self.canvas
        for i in c.find_overlapping(x1, 0, x2, max(0, y_top - 1)):
            tags = set(c.gettags(i))
            if tags & {"header_bar", "header_rule"}:
                continue
            bb = c.bbox(i)
            if not bb:
                continue
            # Keep items that mostly belong below the chrome (only a sliver overlaps the cut line).
            if bb[1] >= y_top:
                continue
            if bb[3] > y_top and (bb[3] - y_top) > (y_top - bb[1]):
                continue
            try:
                c.delete(i)
            except tk.TclError:
                pass

    def _segment_width(self, items, value, counts=None, glyphs=None):
        pad = self.s(3)
        total = pad * 2
        for key, lab in items:
            w = self.fonts.width(lab, "sans", 13, "bold" if key == value else "normal") + self.s(28)
            if glyphs and key in glyphs:
                w += self.s(16)
            if counts is not None and key in counts:
                w += self.s(6) + self.fonts.width(str(counts[key]), "sans", 13, "bold")
            total += w
        return total

    def _switch_art(self, name):
        """PhotoImage for footer check switches (able.switch_art)."""
        from . import switch_art as A
        sc = min(A.SCALES, key=lambda v: (abs(v - self.fonts.scale), -v))
        key = f"{name}@{sc:g}"
        m, tw, th, iw, ih = A.META[key]
        img = self._art.get(key)
        if img is None:
            try:
                img = tk.PhotoImage(master=self.root, data=A.ART[key], format="png")
            except tk.TclError:
                img = None
            self._art[key] = img
        return img, m, round(tw), round(th)

    def segment(self, x, y, items, value, kind, h, counts=None, glyphs=None, disabled=False, colors=None):
        """Segmented control. items: [(key,label)]. Returns end x."""
        c, t = self.canvas, self.t
        pal = colors or {}
        track = pal.get("track", t["track"])
        line = pal.get("line", t["line"])
        surface = pal.get("surface", t["surface"])
        chip_line = pal.get("chip_line", t["chip_line"])
        on_ink = pal.get("ink", t["ink"])
        off_ink = pal.get("muted", t["muted"])
        focus_c = pal.get("focus")
        pad = self.s(3)
        widths = []
        for key, lab in items:
            w = self.fonts.width(lab, "sans", 13, "bold" if key == value else "normal") + self.s(28)
            if glyphs and key in glyphs:
                w += self.s(16)
            if counts is not None and key in counts:
                w += self.s(6) + self.fonts.width(str(counts[key]), "sans", 13, "bold")
            widths.append(w)
        total = sum(widths) + pad * 2
        rounded_rect(c, x, y, x + total, y + h, self.s(6), fill=track, outline=line)
        cx = x + pad
        for (key, lab), w in zip(items, widths):
            on = key == value
            if on:
                # selected: raised surface with a hairline edge (S1KV chip); the header passes its own outline color
                rounded_rect(c, cx, y + pad, cx + w, y + h - pad, self.s(4), fill=surface,
                             outline=pal.get("chip_line", t["chip_line"] if self.theme == "dark" else t["line"]))
            tx = cx + self.s(14)
            if glyphs and key in glyphs:
                col = category_color(t, glyphs[key]) if not disabled else t["disabled_ink"]
                draw_glyph(c, glyphs[key], tx, y + h / 2 - self.s(5), self.s(10), col, bg=surface if on else track)
                tx += self.s(16)
            ink = t["disabled_ink"] if disabled else (on_ink if on else off_ink)
            self.text(tx, y + h / 2, lab, self.f("sans", 13, "bold" if on else "normal"), ink, anchor="w")
            if counts is not None and key in counts:
                lw = self.fonts.width(lab, "sans", 13, "bold" if on else "normal")
                self.text(tx + lw + self.s(6), y + h / 2, str(counts[key]), self.f("sans", 13, "bold"), ink, anchor="w")
            if not disabled:
                self.add_hit((cx, y, cx + w, y + h), kind, key)
                if self.is_focused(kind, key):
                    self.focus_ring((cx, y + pad, cx + w, y + h - pad), r=4, color=focus_c)
            cx += w
        return x + total

    # ------------------------------------------------------------------ slots
    def button(self, x, y, label, kind, payload=None, primary=False, disabled=False, h=32, min_w=0, small=False):
        c, t = self.canvas, self.t
        h = self.s(h)
        fs = 12 if small else 13
        fnt = self.f("sans", fs, "bold" if primary else "normal")
        w = max(self.s(min_w), self.fonts.width(label, "sans", fs, "bold" if primary else "normal") + self.s(24))
        if disabled:
            fill, ink, line = t["disabled_fill"], t["disabled_ink"], t["line"]
        elif primary:
            fill, ink, line = t["primary"], t["primary_ink"], t["primary"]
        else:
            fill, ink, line = t["surface"], t["ink"], t["chip_line"]
            if self.hover == (kind, payload):
                fill = t["track"]
        poly = rounded_rect(c, x, y, x + w, y + h, self.s(6), fill=fill, outline=line)
        tid = self.text(x + w / 2, y + h / 2, label, fnt, ink, anchor="center")
        if not disabled:
            self.add_hit((x, y, x + w, y + h), kind, payload)
            if self.is_focused(kind, payload):
                self.focus_ring((x, y, x + w, y + h))
        return w

    def checkbox(self, x, y, on, size=16):
        c, t = self.canvas, self.t
        s = self.s(size)
        if on:
            rounded_rect(c, x, y, x + s, y + s, self.s(3), fill=t["primary"], outline=t["primary"])
            self.line(x + s * 0.25, y + s * 0.52, x + s * 0.44, y + s * 0.72, x + s * 0.76, y + s * 0.3,
                      fill=t["primary_ink"], width=max(2, self.snap(1.8)), capstyle="round", joinstyle="round")
        else:
            rounded_rect(c, x, y, x + s, y + s, self.s(3), fill=t["surface"], outline=t["chip_line"])
        return s

    def draw_slots(self, W, y):
        c, t = self.canvas, self.t
        y += self.s(16)
        keys = self.slot_keys()
        # Same outer band in Layers and Iterations: top and bottom edges stay aligned when
        # switching modes. Compact only tightens internal padding once slots are loaded.
        compact = all(self.slots[k].state in ("loaded", "off") for k in keys if self.slots[k].layer is not None) and \
            any(self.slots[k].layer is not None for k in keys) and \
            all(self.slots[k].state != "error" for k in keys)
        if any(self.slots[k].state == "error" for k in keys):
            h = self.s(128)
        else:
            h = self.s(100)
        gutter = self.s(24)
        gap = self.s(16)
        w = (W - 2 * gutter - 2 * gap) / 3
        for i, k in enumerate(keys):
            x = gutter + i * (w + gap)
            self.draw_slot(self.slots[k], x, y, w, h, compact)
        self.slot_band = (y, y + h)
        return y + h

    def draw_slot(self, slot, x, y, w, h, compact):
        c, t = self.canvas, self.t
        st = slot.state
        k = slot.name
        is_iter = self.mode == "iterations"
        roles = ITER_ROLES if is_iter else LAYER_ROLES
        border = {"loaded": t["primary"], "error": t["conflict"]}.get(st, t["line"])
        # Everything drawn for this card (surface, ink, Browse, …) is tagged theme_slot so the
        # whole panel trails the main GUI fade — not just the Browse button.
        _slot_before = c.find_all()[-1] if c.find_all() else 0
        if st == "empty":
            rounded_rect(c, x, y, x + w, y + h, self.s(8), fill=t["surface"], outline="")
            dashed_rounded_rect(c, x, y, x + w, y + h, self.s(8), t["chip_line"])
        else:
            rounded_rect(c, x, y, x + w, y + h, self.s(8), fill=t["surface"], outline=t["line"])
        if st == "error":
            c.create_rectangle(x + 1, y + self.s(6), x + self.s(3), y + h - self.s(6), fill=border, outline=border)
        self.add_hit((x, y, x + w, y + h), "slot", k)
        if self.is_focused("slot", k):
            self.focus_ring((x, y, x + w, y + h), r=8)
        pad = self.s(16)
        ty = y + (self.s(8) if compact else self.s(12))
        cb_y = ty + self.s(2)
        cbs = self.checkbox(x + pad, cb_y, slot.included and slot.layer is not None)
        cb_box = (x + pad, cb_y, x + pad + cbs, cb_y + cbs)
        self.add_hit(cb_box, "include", k)
        if self.is_focused("include", k):
            self.focus_ring(cb_box, r=3)
        nx = x + pad + cbs + self.s(8)
        name = LAYER_NAMES[k]
        mid = ty + cbs / 2
        it_name = self.text(nx, mid, name, self.f("sans", 13, "bold"), t["ink"], anchor="w")
        nw = self.fonts.width(name, "sans", 13, "bold")
        name_box = c.bbox(it_name) or (nx, ty, nx + nw, ty + cbs)
        # Place role/pill from the actual ink box. Tk's text bbox is wider than
        # Font.measure, and the +2 px font bump made "Layer 1" overlap the role
        # at the 1280 px minimum width when nx+nw was used.
        name_right = name_box[2]
        role_full = roles[k]
        if is_iter and k == "C":
            role_full = "Optional"
        # pill
        pill_txt = {"loaded": "Loaded", "empty": "Empty", "off": "Not included", "error": "Can't use"}[st]
        pill_col = {"loaded": t["primary"], "error": t["conflict"]}.get(st, t["muted"])
        pw = self.fonts.width(pill_txt, "sans", 12, "bold") + self.s(20)
        # buttons: keep Use built-in on the title row when it fits; otherwise move it to the hint row
        bh = 24
        gap_b = self.s(8)
        def _btn_w(lab):
            return self.fonts.width(lab, "sans", 12) + self.s(24)
        title_btns = ["Browse"]
        overflow_btn = None  # Use built-in moved to hint row when the title row is tight
        if k == "L1" and st == "empty" and not is_iter and builtin_brex():
            title_btns = ["Use built-in", "Browse"]
        elif k in ("L2", "L3") and st == "empty" and not is_iter and demo_brex(k):
            title_btns = ["Use built-in", "Browse"]

        def _right_w(btns):
            return sum(_btn_w(lab) for lab in btns) + gap_b * max(0, len(btns) - 1) + pad

        def _avail(btns):
            return (x + w - _right_w(btns)) - name_right

        role_gap, pill_gap = self.s(6), self.s(10)
        if _avail(title_btns) < pill_gap + pw + role_gap + self.fonts.width(roles[k], "sans", 12) \
                and "Use built-in" in title_btns:
            title_btns = [b for b in title_btns if b != "Use built-in"]
            overflow_btn = "Use built-in"
        avail = _avail(title_btns)
        show_pill = avail >= pw
        role_avail = avail - ((pill_gap + pw) if show_pill else 0) - role_gap
        role_shown = ""
        if role_avail > self.s(16):
            role_w = self.fonts.width(role_full, "sans", 12)
            role_shown = role_full if role_w <= role_avail else self._clip(role_full, role_avail, "sans", 12)
            if role_shown in ("", "…"):
                role_shown = ""
        # draw role, pill, then buttons from the right
        rx = name_right + role_gap
        role_box = None
        if role_shown:
            it_role = self.text(rx, mid + self.s(1), role_shown, self.f("sans", 12), t["muted"], anchor="w")
            role_box = c.bbox(it_role)
            if role_shown != role_full:
                self.add_hit(role_box, "slot_role", role_full, focusable=False)
        pill_box = None
        if show_pill:
            px = (rx + self.fonts.width(role_shown, "sans", 12) + pill_gap) if role_shown else (name_right + pill_gap)
            py1, py2 = mid - self.s(11), mid + self.s(11)
            rounded_rect(c, px, py1, px + pw, py2, self.s(11), fill="", outline=pill_col)
            self.text(px + pw / 2, mid, pill_txt, self.f("sans", 12, "bold"), pill_col, anchor="center")
            pill_box = (px, py1, px + pw, py2)
        bx = x + w - pad
        button_boxes = {}
        _btn_kind = {"Browse": "browse", "Use built-in": "builtin"}
        for lab in reversed(title_btns):
            bw = _btn_w(lab)
            kind = _btn_kind.get(lab, "browse")
            self.button(bx - bw, ty - self.s(2), lab, kind, k, h=bh, small=True)
            button_boxes[lab] = (bx - bw, ty - self.s(2), bx, ty - self.s(2) + self.s(bh))
            bx = bx - bw - gap_b
        metrics = dict(checkbox=cb_box, label=name_box, role=role_box, role_full=role_full, role_shown=role_shown,
                       pill=pill_box, buttons=button_boxes, hints=[])
        # second row
        ry = ty + cbs + self.s(8 if compact else 12)
        if st in ("loaded", "off"):
            L = slot.layer
            mf = self.f("mono", 12)
            dmc = self._clip(L.dmc, w - 2 * pad, "mono", 12)
            self.text(x + pad, ry, dmc, mf, t["mono_ink"])
            dw = self.fonts.width(dmc, "mono", 12)
            meta_x = x + pad + dw + self.s(10)
            n = len(L.rules)
            meta = f"Issue {L.issue} · {n} rules"
            if meta_x + self.fonts.width(meta, "sans", 12) <= x + w - pad:
                self.text(meta_x, ry + self.s(1), meta, self.f("sans", 12), t["muted"])
        elif st == "error":
            code, msg = slot.error
            pth = self.short_path(slot.path or "", w - 2 * pad)
            self.text(x + pad, ry, self._clip(pth, w - 2 * pad, "mono", 12), self.f("mono", 12), t["mono_ink"])
            body = msg.replace("error: " + k + ": ", "") if msg else ""
            if body:
                body = body[:1].upper() + body[1:]
            body_top = ry + self.s(18)
            avail_h = (y + h - self.s(10)) - body_top
            max_lines = max(1, int(avail_h // self.s(16)))
            shown = self._fit_lines(body, w - 2 * pad, max_lines, "sans", 12)
            itb = self.text(x + pad, body_top, shown, self.f("sans", 12), t["conflict"], width=w - 2 * pad)
            if shown != body:
                box = c.bbox(itb) or (x + pad, body_top, x + w - pad, y + h - self.s(8))
                self.add_hit(box, "slot_hint", body, focusable=False)
        else:
            if is_iter and k == "C":
                msg = "Add a third issue of the same BREX."
            elif is_iter:
                msg = "Browse to an issue of the BREX data module (info code 022)."
            else:
                msg = "Browse to a BREX data module (info code 022)."
            ry = self._slot_hint_line(x + pad, ry, w - 2 * pad, msg, t["muted"], metrics)
            extra = None
            if k == "L1" and not is_iter:
                if builtin_brex():
                    extra = "Built-in: S1000D Issue 4.1 default BREX (Layer 1 baseline)."
            elif k in ("L2", "L3") and not is_iter and demo_brex(k):
                role = "program" if k == "L2" else "project"
                extra = f"Built-in: {role} BREX baseline for this layer."
            elif not is_iter:
                extra = "Optional. Leave empty to compare the other two."
            if extra or overflow_btn:
                hx = x + pad
                if overflow_btn:
                    bw2 = _btn_w(overflow_btn)
                    self.button(hx, ry - self.s(2), overflow_btn, _btn_kind[overflow_btn], k, h=bh, small=True)
                    button_boxes[overflow_btn] = (hx, ry - self.s(2), hx + bw2, ry - self.s(2) + self.s(bh))
                    hx = hx + bw2 + gap_b
                if extra:
                    self._slot_hint_line(hx, ry, (x + w - pad) - hx, extra, t["quiet"], metrics)
        self.slot_metrics[k] = metrics
        for item in c.find_all():
            if item > _slot_before:
                try:
                    c.addtag_withtag("theme_slot", item)
                except tk.TclError:
                    pass

    def _slot_hint_line(self, x, y, avail, full, fill, metrics):
        """One-line hint: clip with U+2026 when it would wrap, and keep the full text for the tooltip."""
        fnt = self.f("sans", 12)
        shown = full if fnt.measure(full) <= avail else self._clip(full, avail, "sans", 12)
        it = self.text(x, y, shown, fnt, fill)
        box = self.canvas.bbox(it) or (x, y, x + fnt.measure(shown), y + fnt.metrics("linespace"))
        entry = dict(box=box, full=full, shown=shown)
        metrics["hints"].append(entry)
        if shown != full:
            self.add_hit(box, "slot_hint", full, focusable=False)
        return y + max(fnt.metrics("linespace"), self.s(18))

    @staticmethod
    def short_path(p, max_px=400):
        return p

    def draw_load_warnings(self, W, y):
        if not self.load_warnings or self.mode == "iterations":
            return y
        c, t = self.canvas, self.t
        y += self.s(12)
        x1, x2 = self.s(24), W - self.s(24)
        n = len(self.load_warnings)
        shown = self.load_warnings if self.lw_expanded else self.load_warnings[:1]
        line_h = self.s(24)
        pad_v = self.s(9)
        h = 2 * pad_v + line_h * len(shown)
        # calm notice: tinted surface, hairline border, 3 px accent bar on the left (S1KV notice pattern)
        rounded_rect(c, x1, y, x2, y + h, self.s(6), fill=t["warn_tint"], outline=t["line"])
        c.create_rectangle(x1 + 1, y + self.s(6), x1 + self.s(4), y + h - self.s(6), fill=t["warn_ink"], outline="")
        title = f"Load warnings {n}"
        ty = y + pad_v + line_h / 2
        self.text(x1 + self.s(16), ty, title, self.f("sans", 13, "bold"), t["warn_ink"], anchor="w")
        tx = x1 + self.s(16) + self.fonts.width(title, "sans", 13, "bold") + self.s(16)
        for i, w in enumerate(shown):
            yy = y + pad_v + line_h * i + line_h / 2
            code = w.get("code", "")
            self.text(tx, yy, code, self.f("sans", 13, "bold"), t["warn_ink"], anchor="w")
            cw = self.fonts.width(code, "sans", 13, "bold")
            msg = w["message"].replace("warning: ", "")
            if msg.startswith(code):
                msg = msg[len(code):].lstrip(": ")
            for pre in ("L1: ", "L2: ", "L3: "):
                if msg.startswith(pre):
                    msg = f"{LAYER_NAMES.get(pre[:2], pre[:2])}: " + msg[len(pre):]
            msg_x = tx + cw + self.s(8)
            right = x2 - self.s(16)
            if n > 1:
                link_w = self.fonts.width("Show less" if self.lw_expanded else f"Show all ({n})", "sans", 13, "bold")
                right = x2 - self.s(24) - link_w
            shown_msg = self._clip(msg, max(self.s(40), right - msg_x), "sans", 13)
            self.text(msg_x, yy, shown_msg, self.f("sans", 13), t["ink"], anchor="w")
        if n > 1:
            lab = "Show less" if self.lw_expanded else f"Show all ({n})"
            self.text(x2 - self.s(16), ty, lab, self.f("sans", 13, "bold"), t["link"], anchor="e")
            lw = self.fonts.width(lab, "sans", 13, "bold")
            self.add_hit((x2 - self.s(16) - lw, y, x2, y + h), "lw_toggle")
            if self.is_focused("lw_toggle"):
                self.focus_ring((x2 - self.s(20) - lw, y + self.s(4), x2 - self.s(12), y + h - self.s(4)))
        return y + h

    # ------------------------------------------------------------------ toolbar
    def chips(self):
        return ITER_CHIPS if self.mode == "iterations" else CHIP_ORDER

    def draw_toolbar(self, W, y):
        c, t = self.canvas, self.t
        y += self.s(16)
        h = self.s(32)
        x = self.s(24)
        findings = self.doc["findings"] if self.doc else []
        counts = chip_counts(findings, self.pair, self.contains) if self.doc else {"all": 0}
        items = [("all", "All")] + [(k, k.capitalize()) for k in self.chips()]
        glyphs = {k: k for k in self.chips()}
        can_export = self.state in ("results", "stopped") and self.doc is not None
        if self.state == "running":
            compare_lab = "Stop" if time.time() >= getattr(self, "_stop_arm_at", 0) else "Starting…"
        else:
            # Layers mode launches Evaluate; Iterations mode launches Compare.
            compare_lab = "Compare" if self.mode == "iterations" else "Evaluate"
        action_labs = [("compare", compare_lab, True),
                       ("export", "Export…", False), ("clear", "Clear", False)]
        def _aw(lab, prim):
            return max(self.s(96) if prim else 0, self.fonts.width(lab, "sans", 13, "bold" if prim else "normal") + self.s(24))
        actions_w = sum(_aw(lab, prim) for _, lab, prim in action_labs) + self.s(8) * (len(action_labs) - 1)
        fw_want = self.s(220)
        gutter = self.s(24)
        end = self.segment(x, y, items, self.category, "chip", h, counts=counts if self.doc else None, glyphs=glyphs,
                           disabled=not self.doc)
        # Stay on one row when a usable filter field still fits between the chips and the actions.
        room = (W - gutter - actions_w - self.s(8)) - (end + self.s(8))
        one_row = room >= self.s(96)
        fw = min(fw_want, room) if one_row else min(fw_want, max(self.s(120), W - 2 * gutter - actions_w - self.s(8)))
        n_match = len(visible_findings(findings, self.category, self.pair, self.contains))
        if self.contains:
            flab = f"Filter ({n_match} of {len(findings)})"
            ink = t["primary"]
        else:
            flab = "Filter rules" if self.mode == "iterations" else "Filter findings"
            ink = t["quiet"]
        fy = y if one_row else y + h + self.s(8)
        # one row: the filter field sits 8 px left of the actions, so the gap to Clear matches the button gaps
        fx = (W - gutter - actions_w - self.s(8) - fw) if one_row else x
        editing = bool(self.doc) and (self._filter_focused or bool(self.contains))
        rounded_rect(c, fx, fy, fx + fw, fy + h, self.s(6),
                     fill=t["surface"] if self.doc else t["disabled_fill"],
                     outline=t["focus_ring"] if (self.doc and self._filter_focused) else t["chip_line"])
        # The filter is typed straight into this field (no dialog). The Entry is placed over the drawn box only
        # while it has focus or holds text; otherwise the box shows its placeholder.
        n_match_s = f"{n_match} of {len(findings)}" if (self.doc and self.contains) else ""
        cnt_w = (self.fonts.width(n_match_s, "sans", 12) + self.s(10)) if n_match_s else 0
        if editing:
            e = self._filter_widget()
            if not self._filter_sync and self.filter_var.get() != self.contains and not self._filter_after:
                self._filter_sync = True
                self.filter_var.set(self.contains)
                self._filter_sync = False
            e.configure(bg=t["surface"], fg=t["ink"], insertbackground=t["ink"], font=self.f("sans", 13),
                        selectbackground=t["select"], selectforeground=t["ink"])
            ih = self.f("sans", 13).metrics("linespace") + self.s(4)
            e.place(in_=c, x=round(fx + self.s(10)), y=round(fy + (h - ih) / 2), width=max(10, round(fw - self.s(20) - cnt_w)),
                    height=round(ih))
            e.lift()
            if n_match_s:
                self.text(fx + fw - self.s(10), fy + h / 2, n_match_s,
                          self.f("sans", 12), t["muted"], anchor="e")
        else:
            if self.filter_entry is not None:
                self.filter_entry.place_forget()
            self.text(
                fx + self.s(10), fy + h / 2,
                self._clip(flab if not self.contains else "Filter findings", fw - self.s(20), "sans", 13),
                self.f("sans", 13), (t["quiet"] if self.doc else t["disabled_ink"]), anchor="w")
        if self.doc:
            self.add_hit((fx, fy, fx + fw, fy + h), "filter")
            if self.is_focused("filter") and not self._filter_focused:
                self.focus_ring((fx, fy, fx + fw, fy + h))
        rx = W - gutter
        ay = fy
        action_boxes = {}
        for kind, lab, prim in action_labs:
            w = _aw(lab, prim)
            dis = False
            if kind == "export":
                dis = not can_export
            if kind == "compare":
                dis = self.state != "running" and len(self.included_slots()) < 2
            self.button(rx - w, ay, lab, kind, primary=prim, disabled=dis, h=32)
            action_boxes[kind] = (rx - w, ay, rx, ay + h)
            rx -= w + self.s(8)
        self.toolbar_metrics = dict(chips=(x, y, end, y + h), filter=(fx, fy, fx + fw, fy + h), actions=action_boxes,
                                    wrapped=not one_row)
        return (fy + h) if not one_row else (y + h)

    def included_slots(self):
        return [self.slots[k] for k in self.slot_keys() if self.slots[k].layer is not None and self.slots[k].included]

    # ------------------------------------------------------------------ verdict
    def draw_verdict(self, W, y):
        c, t = self.canvas, self.t
        if self.state == "empty" and not self.problems:
            return y
        y += self.s(12)
        run = self.doc["run"] if self.doc else None
        if run is not None and self.stats:
            run["_rules_compared"] = sum(v.get("rules", 0) for v in self.stats.values())
        status, head, summary, col = verdict_state(self.state, self.mode, self.doc, self.problems, self.stopped)
        if self.state == "running":
            elapsed = max(0.0, time.time() - getattr(self, "_compare_t0", time.time()))
            phase = (getattr(self, "_compare_progress", None) or {}).get("phase") or "loading"
            if phase == "loading":
                head = "Loading BREX…"
                status = f"Loading · {elapsed:.1f} s. Large BREX files can take several seconds before pairs begin."
            else:
                head = "Evaluating…"
                status = f"Evaluating · {elapsed:.1f} s. You can stop once the button reads Stop; nothing is written until you export."
            summary = ""
            col = "ink"
        x = self.s(24)
        # one verdict band: accent bar, headline, and a single meta line (run status · counts)
        color = {"conflict": t["conflict"], "couldnt": t["couldnt"], "amber": t["amber"]}.get(col, t["ink"])
        band_h = self.s(60)
        x1, x2 = self.s(24), W - self.s(24)
        tx = x1 + self.s(18)
        meta = " · ".join(p for p in (status.rstrip("."), summary) if p)
        extra = 0
        pair_spec = None
        if self.doc and self.mode == "layers" and self.state in ("results", "stopped"):
            pc = pair_counts(self.doc["findings"])
            items = [("all", "All"), ("L1-L2", "1↔2"), ("L1-L3", "1↔3 †"), ("L2-L3", "2↔3")]
            counts = {"all": len(self.doc["findings"])}
            counts.update(pc)
            seg_h = self.s(32)
            gb_items = [("none", "None"), ("category", "Category"), ("object", "Object")]
            gbw = self.segment_width(gb_items, self.group_by)
            gl = self.fonts.width("Group by", "sans", 12)
            pw = self.segment_width(items, self.pair, counts)
            pl = self.fonts.width("Pair", "sans", 13)
            controls_w = pl + self.s(10) + pw + self.s(24) + gl + self.s(10) + gbw
            ctrl_left = x2 - self.s(16) - controls_w
            head_w = self.fonts.width(head, "sans", 22, "bold")
            if tx + head_w + self.s(16) > ctrl_left:
                extra = self.s(40)
            pair_spec = (items, counts, seg_h, gb_items, gbw, gl, pw, pl, ctrl_left)
            # roomy two-row band (controls on the headline row, full-width meta below) unless the window is at its
            # minimum height, where the work area keeps those 18 px and the meta line shares the row with the controls
            if not extra and c.winfo_height() >= self.s(760):
                band_h = self.s(72)
        rounded_rect(c, x1, y, x2, y + band_h + extra, self.s(8), fill=t["surface"], outline=t["line"])
        c.create_rectangle(x1 + 1, y + self.s(10), x1 + self.s(5), y + band_h + extra - self.s(10), fill=color, outline="")
        self.text(tx, y + self.s(8), head, self.f("sans", 22, "bold"), color)
        if meta:
            avail = (x2 - tx - self.s(16))
            tall = bool(pair_spec) and extra == 0 and band_h > self.s(60)
            if pair_spec and extra == 0 and not tall:
                avail = max(self.s(40), pair_spec[-1] - tx - self.s(16))
            meta_y = y + self.s(46) if tall else y + self.s(38)
            shown = self._clip(meta, avail, "sans", 13)
            self.text(tx, meta_y, shown, self.f("sans", 13), t["muted"])
        if pair_spec:
            items, counts, seg_h, gb_items, gbw, gl, pw, pl, ctrl_left = pair_spec
            if extra:
                y3 = y + band_h + extra / 2
            elif band_h > self.s(60):
                y3 = y + self.s(8) + self.f("sans", 22, "bold").metrics("linespace") / 2 + self.s(6)
            else:
                y3 = y + band_h / 2 + self.s(6)
            gx = x2 - self.s(16) - gbw
            self.text(gx - self.s(10), y3 - self.s(6), "Group by", self.f("sans", 13), t["muted"], anchor="e")
            self.segment(gx, y3 - self.s(6) - seg_h / 2, gb_items, self.group_by, "groupby", seg_h)
            px = gx - gl - self.s(24) - pw
            self.segment(px, y3 - self.s(6) - seg_h / 2, items, self.pair, "pair", seg_h, counts=counts)
            self.text(px - self.s(10), y3 - self.s(6), "Pair", self.f("sans", 13), t["muted"], anchor="e")
        return y + band_h + extra

    def segment_width(self, items, value, counts=None):
        pad = self.s(3)
        total = pad * 2
        for key, lab in items:
            w = self.fonts.width(lab, "sans", 13, "bold" if key == value else "normal") + self.s(28)
            if counts is not None and key in counts:
                w += self.s(6) + self.fonts.width(str(counts[key]), "sans", 13, "bold")
            total += w
        return total

    # ------------------------------------------------------------------ work area
    def _split_metrics(self, W):
        """Gutter, gap, table+detail width, and minimum pane widths (scaled px)."""
        gutter = self.s(24)
        gap = self.s(16)
        available = W - 2 * gutter - gap
        min_detail = self.s(320)
        min_table = self.s(300)
        if available < 2:
            available = 2
        if min_detail + min_table > available:
            tot = min_detail + min_table
            min_detail = max(1, available * min_detail / tot)
            min_table = max(1, available - min_detail)
        return gutter, gap, available, min_table, min_detail

    def default_detail_width(self, W):
        gutter, gap, available, min_table, min_detail = self._split_metrics(W)
        # the divider starts in the middle of the table + detail area (5 December 2026); drag or arrow keys move it
        dw = available / 2
        return min(max(dw, min_detail), max(min_detail, available - min_table))

    def current_detail_width(self, W):
        gutter, gap, available, min_table, min_detail = self._split_metrics(W)
        if self.detail_ratio is None:
            dw = self.default_detail_width(W)
        else:
            dw = self.detail_ratio * available
        return min(max(dw, min_detail), max(min_detail, available - min_table))

    def _apply_split_x(self, x):
        W = self.canvas.winfo_width()
        gutter, gap, available, min_table, min_detail = self._split_metrics(W)
        dw = (W - gutter) - gap - (x - gap / 2)
        dw = min(max(dw, min_detail), max(min_detail, available - min_table))
        self.detail_ratio = (dw / available) if available else None

    def _nudge_split(self, direction):
        W = self.canvas.winfo_width()
        gutter, gap, available, min_table, min_detail = self._split_metrics(W)
        dw = self.current_detail_width(W) + direction * self.s(16)
        dw = min(max(dw, min_detail), max(min_detail, available - min_table))
        self.detail_ratio = (dw / available) if available else None

    def draw_splitter(self, box, active=False):
        """Subtle vertical grip in the gap between the findings table and the detail pane."""
        c, t = self.canvas, self.t
        x1, y1, x2, y2 = box
        mid = (x1 + x2) / 2
        gh = self.s(36)
        gw = max(2, int(round(self.s(4))))
        cy = (y1 + y2) / 2
        fill = t["muted"] if (active or self.is_focused("splitter")) else t["line"]
        rounded_rect(c, mid - gw / 2, cy - gh / 2, mid + gw / 2, cy + gh / 2, self.s(2),
                     fill=fill, outline="")
        if self.is_focused("splitter"):
            self.focus_ring((mid - gw / 2 - self.s(2), cy - gh / 2 - self.s(2),
                             mid + gw / 2 + self.s(2), cy + gh / 2 + self.s(2)), r=4)

    def draw_work(self, W, y, bottom):
        c, t = self.canvas, self.t
        y += self.s(16)
        gutter = self.s(24)
        if self.problems:
            self._panel_font = True
            try:
                self.draw_problem_table(gutter, y, W - gutter, bottom)
            finally:
                self._panel_font = False
            return
        if self.state == "running":
            self.draw_running_work(W, y, bottom)
            return
        if self.doc is None and self.state == "stopped":
            self.draw_stopped_work(W, y, bottom)
            return
        if self.doc is None:
            self.draw_empty_work(W, y, bottom)
            return
        if self.mode == "iterations" and self.doc is not None:
            y = self.draw_timeline(gutter, y, W - gutter) + self.s(16)
        gutter, gap, available, min_table, min_detail = self._split_metrics(W)
        dw = self.current_detail_width(W)
        tx2 = W - gutter - dw - gap
        rounded_rect(c, gutter, y, tx2, bottom - self.s(8), self.s(8), fill=t["surface"], outline=t["line"])
        rounded_rect(c, tx2 + gap, y, W - gutter, bottom - self.s(8), self.s(8), fill=t["surface"], outline=t["line"])
        self.table_box = (gutter, y, tx2, bottom - self.s(8))
        self.detail_box = (tx2 + gap, y, W - gutter, bottom - self.s(8))
        self.splitter_box = (tx2, y, tx2 + gap, bottom - self.s(8))
        self._panel_font = True
        try:
            self.draw_table(self.table_box)
            self.draw_detail(self.detail_box)
        finally:
            self._panel_font = False
        hover_split = bool(self.hover and self.hover[0] == "splitter")
        self.draw_splitter(self.splitter_box, active=hover_split or self._split_dragging is True)
        self.add_hit(self.splitter_box, "splitter", None)

    def draw_timeline(self, x1, y, x2):
        """Iterations timeline card (HANDOFF section 1: 64 high): A -> B -> C with rule counts and deltas."""
        c, t = self.canvas, self.t
        h = self.s(64)
        rounded_rect(c, x1, y, x2, y + h, self.s(8), fill=t["surface"], outline=t["line"])
        layers = self.doc["run"].get("layers", [])
        n = len(layers)
        if not n:
            return y + h
        stats = self.stats or {}
        mid = y + h / 2
        pad = self.s(20)
        blocks = []
        for L in layers:
            nm = L["layer"]
            head = f"{nm} · {L.get('issue', '')}"
            date = L.get("issued", "")
            rules = stats.get(nm, {}).get("rules")
            if rules is None:
                rules = L.get("rules", 0)
            w1 = self.fonts.width(head, "sans", 13, "bold") + self.s(8) + self.fonts.width(date, "sans", 12)
            w2 = self.fonts.width(f"{rules} rules", "sans", 12)
            blocks.append((nm, head, date, f"{rules} rules", self.s(18) + max(w1, w2)))
        total_nodes = sum(b[4] for b in blocks)
        gap = ((x2 - x1) - 2 * pad - total_nodes) / max(1, n - 1) if n > 1 else 0
        x = x1 + pad
        spans = []
        for nm, head, date, rules_txt, bw in blocks:
            r = self.s(5)
            newest = nm == layers[-1]["layer"]
            c.create_oval(x, mid - r, x + 2 * r, mid + r, fill=t["primary"] if newest else t["surface"],
                          outline=t["primary"], width=2)
            tx = x + 2 * r + self.s(8)
            self.text(tx, mid - self.s(9), head, self.f("sans", 13, "bold"), t["ink"], anchor="w")
            hw = self.fonts.width(head, "sans", 13, "bold")
            self.text(tx + hw + self.s(8), mid - self.s(8), date, self.f("sans", 12), t["muted"], anchor="w")
            self.text(tx, mid + self.s(10), rules_txt, self.f("sans", 12), t["muted"], anchor="w")
            spans.append((x, x + bw))
            x += bw + gap
        order = [("added", "+"), ("removed", "-"), ("tightened", ""), ("relaxed", ""), ("moved", "")]
        for i in range(n - 1):
            a, b = layers[i]["layer"], layers[i + 1]["layer"]
            lx1 = spans[i][1] + self.s(12)
            lx2 = spans[i + 1][0] - self.s(12)
            self.line(lx1, mid, lx2, mid, fill=t["chip_line"], width=self.snap(2))
            cats = []
            for f in self.doc["findings"]:
                steps = f.get("step_changes")
                if steps:
                    for sc in steps:
                        if sc["step"] == f"{a}-{b}" and sc["change_types"]:
                            cats.append(sc["change_types"][0])
                elif (f.get("pair") or "") == f"{a}-{b}":
                    cats.append(f["category"])
            parts = []
            for cat, sign in order:
                k = sum(1 for d in cats if d == cat)
                if k:
                    parts.append((f"{sign}{k} {cat}", cat, f"{sign}{k}"))
            if not parts:
                parts = [("no changes", None, "no changes")]
            room = max(0, lx2 - lx1)
            pill_pad, pill_gap = self.s(16), self.s(6)
            widths = [self.fonts.width(p, "sans", 12, "bold") + pill_pad for p, _, _ in parts]
            total_w = sum(widths) + pill_gap * (len(parts) - 1)
            compact = False
            if total_w > room:
                # compact form: category glyph + count ("+1", "-1", "1"); the full wording is in the chips and table
                compact = True
                parts = [(short, cat, short) for _, cat, short in parts]
                widths = [self.fonts.width(p, "sans", 12, "bold") + pill_pad + (self.s(14) if cat else 0)
                          for p, cat, _ in parts]
                total_w = sum(widths) + pill_gap * (len(parts) - 1)
            px = (lx1 + lx2) / 2 - total_w / 2
            for (ptxt, cat, _short), w in zip(parts, widths):
                if px + w > lx2 + self.s(1):
                    break
                col = category_color(t, cat) if cat else t["muted"]
                rounded_rect(c, px, mid - self.s(11), px + w, mid + self.s(11), self.s(11), fill=t["surface"],
                             outline=t["chip_line"])
                if compact and cat:
                    draw_glyph(c, cat, px + self.s(8), mid - self.s(5), self.s(10), col, bg=t["surface"])
                    self.text(px + self.s(22) + (w - self.s(22) - self.s(8)) / 2, mid, ptxt, self.f("sans", 12, "bold"),
                              col, anchor="center")
                else:
                    self.text(px + w / 2, mid, ptxt, self.f("sans", 12, "bold"), col, anchor="center")
                px += w + pill_gap
        return y + h

    def draw_empty_work(self, W, y, bottom):
        t = self.t
        if self.mode == "iterations":
            lines = [("Choose two or three issues of the same BREX", 18, "bold", t["ink"]),
                     ("Load two issues of one BREX data module into the Iteration slots and tick Include. A third issue is optional.", 13, "normal", t["muted"]),
                     ("A ↔ B  ·  B ↔ C", 13, "normal", t["ink"]),
                     ("Finds added, removed, tightened, relaxed and moved rules between issues.", 13, "normal", t["muted"]),
                     ("Select Compare to run the comparison. Tab moves through every control.", 13, "normal", t["muted"])]
        else:
            lines = [("Choose two or more BREX layers", 18, "bold", t["ink"]),
                     ("Load a BREX data module into at least two slots and tick Include. Any combination compares:", 13, "normal", t["muted"]),
                     ("1 ↔ 2  ·  1 ↔ 3  ·  2 ↔ 3  ·  1 ↔ 2 ↔ 3", 13, "normal", t["ink"]),
                     ("Finds conflicts, loosening, widening, hardening, narrowing, overlaps and duplicates. A lower layer may define or add to an upper rule, never override it. Each finding names the governing layer and lists rated courses of action.", 13, "normal", t["muted"]),
                     ("Select Evaluate to run. You choose CSV, XLSX, HTML or JSON after. Tab moves through every control.", 13, "normal", t["muted"])]
        self._centered_card_lines(W, y, bottom, lines)

    def draw_running_work(self, W, y, bottom):
        """Keep the work area as a quiet surface while running; progress lives in the verdict under the title."""
        t = self.t
        launch = "Compare" if self.mode == "iterations" else "Evaluate"
        stop_hint = (
            f"Progress is shown under the title. Stop arms in a moment — wait for the button to read Stop if you need to cancel."
            if time.time() < getattr(self, "_stop_arm_at", 0)
            else "Progress is shown under the title. Select Stop to cancel. Nothing is written until you export."
        )
        # No Loading/Evaluating/elapsed copy here — that duplicates the header verdict band.
        lines = [
            ("Results will appear here when the run finishes.", 18, "bold", t["ink"]),
            (stop_hint, 13, "normal", t["muted"]),
            (f"After it finishes, use Export… or run {launch} again.", 13, "normal", t["muted"]),
        ]
        self._centered_card_lines(W, y, bottom, lines)

    def draw_stopped_work(self, W, y, bottom):
        t = self.t
        st = self.stopped or {}
        pair_word = "issue pairs" if self.mode == "iterations" else "layer pairs"
        again = "Select Compare to run again." if self.mode == "iterations" else "Select Evaluate to run again."
        lines = [("Stopped. Partial results not kept", 18, "bold", t["amber"]),
                 (f"The run was stopped after {st.get('elapsed', '0.0 s')}. "
                  f"{st.get('done', 0)} of {st.get('total', 0)} {pair_word} had finished.", 13, "normal", t["ink"]),
                 (again, 13, "normal", t["muted"])]
        self._centered_card_lines(W, y, bottom, lines)

    def _centered_card_lines(self, W, y, bottom, lines):
        """Empty and stopped states: one surface card filling the work area (as S1KV), message block centered in it,
        each paragraph centered line by line."""
        c, t = self.canvas, self.t
        x1, x2, y2 = self.s(24), W - self.s(24), bottom - self.s(8)
        rounded_rect(c, x1, y, x2, y2, self.s(8), fill=t["surface"], outline=t["line"])
        wrap = min(self.s(820), (x2 - x1) - self.s(96))
        ids, total = [], 0
        for i, (s_, px, wt, col) in enumerate(lines):
            it = c.create_text(round(W / 2), 0, text=s_, font=self.f("sans", px, wt), fill=col, anchor="n", width=wrap,
                               justify="center")
            h_ = self.text_h(it)
            gap_ = self.s(14) if i == 0 else self.s(8)
            ids.append((it, h_, gap_))
            total += h_ + (gap_ if i < len(lines) - 1 else 0)
        yy = max(y + self.s(24), (y + y2) / 2 - total / 2)
        for it, h_, gap_ in ids:
            c.move(it, 0, yy)
            yy += h_ + gap_

    def draw_problem_table(self, x1, y, x2, bottom):
        c, t = self.canvas, self.t
        rounded_rect(c, x1, y, x2, bottom - self.s(8), self.s(8), fill=t["surface"], outline=t["line"])
        cols = [("Layer", 0.18), ("Problem", 0.24), ("Where", 0.26), ("What to do", 0.32)]
        hh = self.s(32)
        c.create_rectangle(x1 + 1, y + 1, x2 - 1, y + hh, fill=t["track"], outline="")
        inner = x2 - x1 - self.s(24)
        cx = x1 + self.s(12)
        xs, ws = [], []
        for name, frac in cols:
            xs.append(cx)
            ws.append(inner * frac)
            self.text(cx, y + hh / 2, name, self.f("sans", 12, "bold"), t["quiet"], anchor="w")
            cx += inner * frac
        ry = y + hh
        for p in self.problems:
            vals = [p["layer"], p["problem"], p["where"], p["todo"]]
            wrapped = [self._fit_lines(v, max(self.s(40), w - self.s(8)), 3, "sans", 13) for v, w in zip(vals, ws)]
            lines = max(1, max(t_.count("\n") + 1 for t_ in wrapped))
            rh = max(self.s(44), self.s(10) + lines * self.s(20))
            for vx, v, w in zip(xs, wrapped, ws):
                self.text(vx, ry + self.s(8), v, self.f("sans", 13), t["ink"], width=w - self.s(8))
            ry += rh
            self.line(x1, ry, x2, ry, fill=t["line_soft"])

    # ------------------------------------------------------------------ table
    TABLE_COLS = [("Category", 132), ("Finding", 64), ("Layers", 48), ("Object", 180), ("Governing", 56), ("COA", 76)]
    ITER_COLS = [("Change", 112), ("Object", 188), ("A", 84), ("B", 84), ("C", 84), ("COA", 76)]

    def visible(self):
        if not self.doc:
            return []
        return visible_findings(self.doc["findings"], self.category, self.pair, self.contains)

    def _col_content_width(self, name):
        """Widest text drawn in a fixed column (header label included), so no column is narrower than its content."""
        from .gui_model import row_label
        W = self.fonts.width
        best = W(name + (" ↑" if name in ("Category", "Change") else ""), "sans", 12, "bold")
        rows = [f for f in (self.doc or {}).get("findings", [])]
        for f in rows:
            if name in ("Category", "Change"):
                # glyph (16) + the 6 px inner margin _change_label_lines keeps, so the label is never cut by one glyph
                best = max(best, self.s(22) + W(row_label(f), "sans", 13) + 1)
            elif name == "Finding":
                best = max(best, W(f["id"], "mono", 12))
            elif name == "Layers":
                best = max(best, W(self._pair_cell(f), "sans", 13))
            elif name == "Governing":
                best = max(best, W(f.get("governing_layer", "") or "", "mono", 12))
            elif name == "COA":
                if f.get("coa"):
                    top = f["coa"][0]
                    wdt = W(top["rating"], "mono", 12, "bold")
                    if len(f["coa"]) >= 2:
                        wdt += self.s(4) + W(f"+{len(f['coa']) - 1}", "sans", 12)
                    best = max(best, wdt)
            elif name in ("A", "B", "C"):
                dot = self.s(12) if self._changed_cells(f)["cell"].get(name) else 0
                best = max(best, dot + W(self._issue_cell(f, name), "mono", 12))
            elif name == "Object":
                # the objectPath may wrap to 2 lines after / or @, never inside a name
                dot = self.s(12) if self.mode == "iterations" and self._changed_cells(f)["objectPath"] else 0
                best = max(best, dot + W(f.get("object", "") or "", "mono", 12))
        return best

    # Default caps (design px) for a column's one-line content width; wider content wraps inside the column.
    COL_CAP = {"Category": 190, "Change": 170, "Object": 340, "A": 210, "B": 210, "C": 210}
    LAST_MIN = 220

    def _col_floor(self, name):
        base = max(self.s(40), self.fonts.width(name, "sans", 12, "bold") + self.s(6))
        if name in ("Category", "Change"):         # the longest one-word label plus its glyph never splits
            words = ("Narrowing", "Tightened", "Loosening", "Hardening", "Duplicate", "Conflict", "Removed")
            base = max(base, max(self.fonts.width(w_, "sans", 13) for w_ in words) + self.s(20))
        elif name == "Object":
            base = max(base, self.s(120))
        elif name == "Finding":                    # a finding id never splits
            ids = [f.get("id", "") for f in ((self.doc or {}).get("findings") or [])] or ["BA-0000"]
            base = max(base, max(self.fonts.width(i, "mono", 12) for i in ids) + self.s(2))
        elif name in ("A", "B", "C"):              # "absent" or "flag 2" with its change dot fits on one line
            base = max(base, self.fonts.width("absent", "mono", 12) + self.s(14))
        elif name in ("COA", "Layers"):
            base = max(base, self.fonts.width("c1|v5", "mono", 12) + self.s(4))
        return base

    def table_columns(self, x1, x2):
        """Columns for the findings table. Each fixed column starts at its one-line content width (capped, so the
        Summary/Note column keeps room) or at the width the user dragged it to; the last column takes the rest.
        Nothing is clipped: cells word-wrap inside their column and rows grow to fit (5 December 2026)."""
        cols = self.ITER_COLS if self.mode == "iterations" else self.TABLE_COLS
        last = "Note" if self.mode == "iterations" else "Summary"
        pad = self.s(10)
        gap = self.s(14)
        avail = (x2 - x1) - 2 * pad - gap * len(cols)
        user = self.col_user.get(self.mode, {})
        widths, fixed = [], []
        for n, spec in cols:
            if n in user:
                widths.append(max(self._col_floor(n), self.s(user[n])))
                fixed.append(True)
                continue
            need = self._col_content_width(n) if self.doc else self.s(spec)
            cap = self.s(self.COL_CAP.get(n, 10 ** 4))
            widths.append(max(self._col_floor(n), min(need + self.s(2), cap)))
            fixed.append(False)
        last_min = min(self.s(self.LAST_MIN), max(self.s(80), avail * 0.3))
        over = sum(widths) + last_min - avail
        # Shrink in stages: first down to soft floors (the object path keeps room for a readable path segment,
        # values and labels keep a short phrase), then to the hard floor (header width), auto columns first.
        soft = {"Object": 240, "A": 120, "B": 120, "C": 120, "Category": 104, "Change": 104}
        for pass_fixed, hard in ((False, False), (True, False), (False, True), (True, True)):
            if over <= 0:
                break
            idx = [i for i in range(len(cols)) if fixed[i] == pass_fixed]
            fl = {i: self._col_floor(cols[i][0]) if hard else
                  max(self._col_floor(cols[i][0]), min(widths[i], self.s(soft.get(cols[i][0], 0)))) for i in idx}
            slack = {i: max(0, widths[i] - fl[i]) for i in idx}
            tot = sum(slack.values())
            if tot > 0:
                take = min(over, tot)
                for i in idx:
                    widths[i] -= slack[i] * take / tot
                over -= take
        out = []
        cx = x1 + pad
        for (name, _), w in zip(cols, widths):
            out.append((name, cx, cx + w))
            cx += w + gap
        out.append((last, cx, max(cx + self.s(40), x2 - pad)))
        self._table_wrap = False
        self._col_gap = gap
        return out

    def _wrap_cell(self, text, w, kind="sans", px=13, weight="normal", code=False):
        """Lines of text that each fit width w. Prose breaks at spaces; code (paths, values) breaks before / and @ and after | ·
        and spaces. A piece wider than the column is split between characters, so nothing is ever clipped."""
        text = "" if text is None else str(text)
        key = (text, int(w), kind, px, weight, code, self._panel_font, self.fonts.scale)
        hit = self._wrap_cache.get(key)
        if hit is not None:
            return hit
        W = lambda s_: self.fonts.width(s_, kind, px, weight)
        w = max(w, self.s(8))
        if code:
            toks = re.findall(r"[/@]*[^/@|\u00b7 ]+[|\u00b7 ]*|[/@|\u00b7 ]+", text) or [text]
        else:
            toks = re.findall(r"\S+\s*", text) or [text]
        lines, cur = [], ""
        for tk_ in toks:
            if not cur or W((cur + tk_).rstrip()) <= w:
                if not cur and W(tk_.rstrip()) > w:
                    piece = ""
                    for ch in tk_:
                        if piece and W(piece + ch) > w:
                            lines.append(piece)
                            piece = ch
                        else:
                            piece += ch
                    cur = piece
                else:
                    cur += tk_
            else:
                lines.append(cur.rstrip())
                cur = ""
                if W(tk_.rstrip()) > w:
                    piece = ""
                    for ch in tk_:
                        if piece and W(piece + ch) > w:
                            lines.append(piece)
                            piece = ch
                        else:
                            piece += ch
                    cur = piece
                else:
                    cur = tk_
        if cur or not lines:
            lines.append(cur.rstrip())
        if len(self._wrap_cache) > 20000:
            self._wrap_cache.clear()
        self._wrap_cache[key] = lines
        return lines

    def _row_cells(self, f, cols):
        """Per column: (x, width, lines, kind, px, weight, ink, dot) for one findings row."""
        from .gui_model import row_label
        t = self.t
        out = []
        changed = self._changed_cells(f) if self.mode == "iterations" else None
        for name, cx, ce in cols:
            w = ce - cx
            if name in ("Category", "Change"):
                out.append((name, cx, w, self._wrap_cell(row_label(f), w - self.s(16), "sans", 13), "sans", 13,
                            "normal", t["ink"], False))
            elif name == "Finding":
                out.append((name, cx, w, self._wrap_cell(f["id"], w, "mono", 12, code=True), "mono", 12, "normal",
                            t["mono_ink"], False))
            elif name == "Layers":
                out.append((name, cx, w, self._wrap_cell(self._pair_cell(f), w, "sans", 13), "sans", 13, "normal",
                            t["ink"], False))
            elif name == "Object":
                dot = bool(changed and changed["objectPath"])
                ww = w - (self.s(12) if dot else 0)
                out.append((name, cx, w, self._wrap_cell(f.get("object", "") or "", ww, "mono", 12, code=True), "mono",
                            12, "normal", t["mono_ink"], dot))
            elif name == "Governing":
                out.append((name, cx, w, self._wrap_cell(f.get("governing_layer", "") or "", w, "mono", 12, code=True),
                            "mono", 12, "normal", t["mono_ink"], False))
            elif name in ("A", "B", "C"):
                dot = bool(changed and changed["cell"].get(name))
                ww = w - (self.s(12) if dot else 0)
                out.append((name, cx, w, self._wrap_cell(self._issue_cell(f, name), ww, "mono", 12, code=True), "mono",
                            12, "normal", t["mono_ink"], dot))
            elif name == "COA":
                n_lines = 1
                if f.get("coa") and len(f["coa"]) >= 2:
                    top = f["coa"][0]
                    rec = top.get("recommended")
                    need = self.fonts.width(top["rating"], "mono", 12, "bold" if rec else "normal") + self.s(4) + \
                        self.fonts.width(f"+{len(f['coa']) - 1}", "sans", 12)
                    n_lines = 1 if need <= w else 2
                out.append((name, cx, w, [""] * n_lines, "mono", 12, "normal", t["mono_ink"], False))
            else:
                out.append((name, cx, w, self._wrap_cell(f.get("summary", "") or "", w, "sans", 13), "sans", 13,
                            "normal", t["ink"], False))
        return out

    def _lh(self, kind, px, weight="normal"):
        return self.f(kind, px, weight).metrics("linespace")

    def _row_height(self, f, cols):
        vpad = self.s(10)
        hmax = 0
        for name, cx, w, lines, kind, px, weight, ink, dot in self._row_cells(f, cols):
            hmax = max(hmax, len(lines) * self._lh(kind, px, weight))
        return max(self.s(40), hmax + 2 * vpad)

    def grouped_rows(self):
        vis = self.visible()
        rows = []
        chips = self.chips()
        if self.group_by == "category":
            for cat in chips:
                fs = [f for f in vis if f["category"] == cat]
                if not fs and (self.category not in ("all", cat)):
                    continue
                if not fs and self.contains:
                    continue
                rows.append(("group", cat, len(fs)))
                rows += [("row", f, None) for f in fs]
        elif self.group_by == "object":
            objs = []
            for f in vis:
                if f["object"] not in objs:
                    objs.append(f["object"])
            for o in objs:
                fs = [f for f in vis if f["object"] == o]
                rows.append(("ogroup", o, len(fs)))
                rows += [("row", f, None) for f in fs]
        else:
            rows = [("row", f, None) for f in vis]
        return rows

    def _paint_table_column_header(self, x1, y1, x2, hh, cols):
        """Sticky findings header (and dividers). Redrawn after rows so scroll cannot paint over it."""
        c, t = self.canvas, self.t
        c.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y1 + hh, fill=t["surface"], outline="")
        gap_ = getattr(self, "_col_gap", self.s(14))
        self.col_dividers = []
        for hi_, (name, cx, right) in enumerate(cols):
            if hi_ < len(cols) - 1:
                dx = round(right + gap_ / 2)
                hot = self.hover == ("coldiv", name) or (isinstance(self._split_dragging, tuple)
                                                          and self._split_dragging[1] == name)
                self.line(dx, y1 + self.s(8), dx, y1 + hh - self.s(8), fill=t["muted"] if hot else t["line"],
                          width=2 if hot else 1)
                self.add_hit((dx - self.s(5), y1, dx + self.s(5), y1 + hh), "coldiv", name, focusable=False)
                self.col_dividers.append((name, dx))
            if self.mode == "iterations" and name in ("A", "B", "C") and self.doc:
                iss = {L["layer"]: L.get("issue", "") for L in self.doc["run"].get("layers", [])}
                cand = f"{name} · {iss[name]}" if iss.get(name) else name
                name_shown = cand if self.fonts.width(cand, "sans", 12, "bold") <= max(self.s(16), right - cx) else name
            else:
                name_shown = name
            lab = name_shown + (" ↑" if name in ("Category", "Change") and self.group_by == "category" else "")
            self.text(cx, y1 + hh / 2, lab, self.f("sans", 12, "bold"), t["quiet"], anchor="w")
        self.line(x1, y1 + hh, x2, y1 + hh, fill=t["line"])

    def draw_table(self, box):
        c, t = self.canvas, self.t
        x1, y1, x2, y2 = box
        card_top = y1
        cols = self.table_columns(x1, x2)
        self._last_cols = cols
        hh = self.s(32)
        # filter chip above header
        if self.contains:
            fh = self.s(30)
            lab = f"Filter: {self.contains}  ×"
            lw = self.fonts.width(lab, "sans", 12) + self.s(16)
            rounded_rect(c, x1 + self.s(8), y1 + self.s(6), x1 + self.s(8) + lw, y1 + self.s(6) + self.s(24), self.s(12),
                         fill=t["select"], outline=t["chip_line"])
            self.text(x1 + self.s(16), y1 + self.s(18), lab, self.f("sans", 12), t["primary"], anchor="w")
            self.add_hit((x1 + self.s(8), y1 + self.s(6), x1 + self.s(8) + lw, y1 + self.s(30)), "clear_filter")
            n = len(self.visible())
            self.text(x1 + self.s(16) + lw + self.s(8), y1 + self.s(18),
                      f"Showing {n} of {len(self.doc['findings'])} findings", self.f("sans", 12), t["muted"], anchor="w")
            y1 = y1 + fh
        hdr_y = y1
        self._paint_table_column_header(x1, hdr_y, x2, hh, cols)
        foot_h = self.s(32)
        body_top = y1 + hh
        body_bot = y2 - foot_h
        rows = self.grouped_rows()
        self.table_rows_geom = []
        self.add_hit(box, "table", None)
        # scrolling
        grp_h = self.s(32)
        heights = []
        for r in rows:
            if r[0] == "row":
                heights.append(self._row_height(r[1], cols))
            elif r[0] == "group":
                heights.append(self._group_height(r[1], r[2], x1, x2))
            else:
                lines = self._wrap_cell(r[1], (x2 - x1) - self.s(24), "mono", 12, "bold", code=True)
                heights.append(max(grp_h, len(lines) * self._lh("mono", 12, "bold") + self.s(12)))
        total = sum(heights)
        max_scroll = max(0, total - (body_bot - body_top))
        self.table_scroll = min(max(0, self.table_scroll), max_scroll)
        c.save = None
        yy = body_top - self.table_scroll
        vis = self.visible()
        if self.contains and not vis:
            msg = f"No findings match “{self.contains}”"
            self.text((x1 + x2) / 2, (body_top + body_bot) / 2 - self.s(20), msg, self.f("sans", 14, "bold"), t["ink"],
                      anchor="center")
            bw = self.fonts.width("Clear filter", "sans", 13) + self.s(24)
            self.button((x1 + x2) / 2 - bw / 2, (body_top + body_bot) / 2, "Clear filter", "clear_filter")
        for (kind, obj, n), h in zip(rows, heights):
            if yy + h >= body_top and yy <= body_bot:
                if kind == "group":
                    self.draw_group_header(obj, n, x1, yy, x2, h, body_top, body_bot)
                elif kind == "ogroup":
                    c.create_rectangle(x1 + 1, max(yy, body_top), x2 - 1, min(yy + h, body_bot), fill=t["track"], outline="")
                    lines = self._wrap_cell(obj, (x2 - x1) - self.s(24), "mono", 12, "bold", code=True)
                    mid = yy + h / 2
                    if body_top <= mid <= body_bot:
                        self.text(x1 + self.s(12), mid, "\n".join(lines), self.f("mono", 12, "bold"), t["ink"],
                                  anchor="w")
                else:
                    self.draw_row(obj, cols, x1, yy, x2, h, body_top, body_bot)
            yy += h
        # Sticky header on top of any scrolled row ink that crossed into it.
        self._paint_table_column_header(x1, hdr_y, x2, hh, cols)
        if self.contains and card_top < hdr_y:
            # filter chip strip (also sticky above the column header)
            c.create_rectangle(x1 + 1, card_top + 1, x2 - 1, hdr_y, fill=t["surface"], outline="")
            lab = f"Filter: {self.contains}  ×"
            lw = self.fonts.width(lab, "sans", 12) + self.s(16)
            rounded_rect(c, x1 + self.s(8), card_top + self.s(6), x1 + self.s(8) + lw, card_top + self.s(6) + self.s(24),
                         self.s(12), fill=t["select"], outline=t["chip_line"])
            self.text(x1 + self.s(16), card_top + self.s(18), lab, self.f("sans", 12), t["primary"], anchor="w")
            self.add_hit((x1 + self.s(8), card_top + self.s(6), x1 + self.s(8) + lw, card_top + self.s(30)), "clear_filter")
            n = len(self.visible())
            self.text(x1 + self.s(16) + lw + self.s(8), card_top + self.s(18),
                      f"Showing {n} of {len(self.doc['findings'])} findings", self.f("sans", 12), t["muted"], anchor="w")
        # footer legend: cover any row or group header that ran into the footer strip
        rr = self.s(8)
        c.create_rectangle(x1 + 1, body_bot, x2 - 1, y2 - rr, fill=t["surface"], outline="")
        c.create_rectangle(x1 + rr, y2 - rr, x2 - rr, y2 - 1, fill=t["surface"], outline="")
        fy = y2 - foot_h / 2
        self.line(x1, y2 - foot_h, x2, y2 - foot_h, fill=t["line"])
        leg = "Legend · COA c1|v5 +1 : recommended rating and 1 more course of action · †: Layer 1 ↔ Layer 3, Layer 2 silent"
        leg_short = "Legend · COA c1|v5 +1: recommended +1 more · †: L1 ↔ L3, L2 silent"
        if self.mode == "iterations":
            leg = "Legend · COA c1|v5 +1 : recommended rating and 1 more course of action · Changed cells: • marks the issue where the change happened"
        hint = "↑↓ to move · Enter for detail"
        hw_ = self.fonts.width(hint, "sans", 12)
        leg_avail = (x2 - self.s(12) - hw_ - self.s(16)) - (x1 + self.s(12))
        if self.fonts.width(leg, "sans", 12) > leg_avail:
            leg = ("Legend · COA c1|v5 +1: recommended +1 more · • changed cell" if self.mode == "iterations"
                   else leg_short)
        self.text(x1 + self.s(12), fy, self._clip(leg, leg_avail, "sans", 12),
                  self.f("sans", 12), t["muted"], anchor="w")
        self.text(x2 - self.s(12), fy, hint, self.f("sans", 12), t["muted"], anchor="e")
        if total > (body_bot - body_top):
            frac = (body_bot - body_top) / total
            sh = (body_bot - body_top) * frac
            sy = body_top + (body_bot - body_top - sh) * (self.table_scroll / max_scroll if max_scroll else 0)
            self._paint_log_thumb("table", x2, sy, sh, body_top, body_bot, max_scroll, 5)
        # Cover scrolled ink that left the findings card (full height above the card, including title band).
        if self.table_scroll > 0:
            self._purge_canvas_above(x1, x2, card_top)
            c.create_rectangle(x1, 0, x2, card_top, fill=t["bg"], outline="")
            self._redraw_top = True
        W_all, H_all = c.winfo_width(), c.winfo_height()
        c.create_rectangle(0, card_top, x1, y2, fill=t["bg"], outline="")
        # Only the splitter gap — do not paint over the detail card drawn beside this panel.
        gap_right = self.detail_box[0] if getattr(self, "detail_box", None) else x2
        if gap_right > x2:
            c.create_rectangle(x2, card_top, gap_right, y2, fill=t["bg"], outline="")
        c.create_rectangle(0, y2, W_all, H_all, fill=t["bg"], outline="")

    def _group_lines(self, cat, n, x1, x2):
        lab, text, cnt = group_header(cat, n)
        lw = self.fonts.width(lab, "sans", 12, "bold")
        cw = self.fonts.width(cnt, "sans", 12)
        avail = (x2 - self.s(12)) - (x1 + self.s(28) + lw + self.s(8))
        # meaning text wraps under itself; the count follows the last line when it fits, else gets its own line
        lines = self._wrap_cell(text, max(self.s(60), avail), "sans", 12)
        return lab, lines, cnt, lw, cw, avail

    def _group_height(self, cat, n, x1, x2):
        lab, lines, cnt, lw, cw, avail = self._group_lines(cat, n, x1, x2)
        extra = 1 if self.fonts.width(lines[-1], "sans", 12) + self.s(16) + cw > avail else 0
        return max(self.s(32), (len(lines) + extra) * self._lh("sans", 12) + self.s(14))

    def draw_group_header(self, cat, n, x1, yy, x2, h, top, bot):
        c, t = self.canvas, self.t
        col = category_color(t, cat)
        y_top = max(yy, top)
        y_bot = min(yy + h, bot)
        c.create_rectangle(x1 + 1, y_top, x2 - 1, y_bot, fill=t["bg"], outline="")
        lh = self._lh("sans", 12)
        mid = yy + self.s(7) + lh / 2
        if top <= mid <= bot:
            draw_glyph(c, cat if cat != "conflict" else "conflict_full", x1 + self.s(12), mid - self.s(5), self.s(10), col,
                       bg=t["bg"])
            lab, lines, cnt, lw, cw, avail = self._group_lines(cat, n, x1, x2)
            self.text(x1 + self.s(28), mid, lab, self.f("sans", 12, "bold"), col, anchor="w")
            tx = x1 + self.s(28) + lw + self.s(8)
            ly = mid
            for ln in lines:
                if top <= ly and ly + lh * 0.6 <= bot:
                    self.text(tx, ly, ln, self.f("sans", 12), t["muted"], anchor="w")
                ly += lh
            last_w = self.fonts.width(lines[-1], "sans", 12)
            if last_w + self.s(16) + cw <= avail:
                if top <= ly - lh and (ly - lh) + lh * 0.6 <= bot:
                    self.text(tx + last_w + self.s(16), ly - lh, cnt, self.f("sans", 12), t["quiet"], anchor="w")
            elif top <= ly and ly + lh * 0.6 <= bot:
                self.text(tx, ly, cnt, self.f("sans", 12), t["quiet"], anchor="w")

    def _pair_cell(self, f):
        p = (f.get("pair") or "").replace("L", "").replace("-", "↔")
        return p + (" †" if f.get("l2_silent") else "")

    def draw_row(self, f, cols, x1, yy, x2, h, top, bot):
        c, t = self.canvas, self.t
        sel = self.selected == f["id"]
        vpad = self.s(10)
        first_lh = self._lh("sans", 13)
        mid = yy + vpad + first_lh / 2
        y_top = max(yy, top)
        y_bot = min(yy + h, bot)
        if sel:
            c.create_rectangle(x1 + 1, y_top, x2 - 1, y_bot, fill=t["select"], outline="")
            c.create_rectangle(x1 + 1, y_top, x1 + self.s(3), y_bot, fill=t["select_bar"], outline="")
        elif self.hover == ("row", f["id"]):
            c.create_rectangle(x1 + 1, y_top, x2 - 1, y_bot, fill=t["track"], outline="")
        ly_ = round(min(yy + h, bot))
        self.line(x1, ly_, x2, ly_, fill=t["line_soft"])
        self.table_rows_geom.append((f["id"], yy, yy + h))
        self.add_hit((x1, y_top, x2, y_bot), "row", f["id"], focusable=False)
        gk = glyph_key(f)
        col = category_color(t, f["category"])
        for name, cx, w, lines, kind, px, weight, ink, dot in self._row_cells(f, cols):
            fnt = self.f(kind, px, weight)
            lh = fnt.metrics("linespace")
            tx = cx
            in_band = top <= mid <= bot
            if name in ("Category", "Change"):
                if in_band:
                    draw_glyph(c, gk, cx, mid - self.s(5), self.s(10), col, bg=t["select"] if sel else t["surface"])
                tx = cx + self.s(16)
            if name == "COA":
                if in_band:
                    self.draw_coa_cell(f, cx, mid, w)
                continue
            if dot:
                if in_band:
                    self._changed_dot(cx, mid)
                tx = cx + self.s(12)
            # each line is drawn on its own baseline so the first line of every cell shares one row line
            ly = yy + vpad + (first_lh - lh) / 2
            for ln in lines:
                # Strict vertical clip: do not paint into the sticky header or footer strips.
                if top <= ly and ly + lh * 0.6 <= bot:
                    self.text(tx, ly, ln, fnt, ink, anchor="nw")
                ly += lh
        if self.is_focused("table") and sel:
            c.create_rectangle(x1 + 2, y_top + 1, x2 - 2, y_bot - 1, outline=t["focus_ring"], width=2)

    def _wrapped_summary_lines(self, f, w):
        s_ = f.get("summary", "") or ""
        if not s_:
            return []
        return self._wrap_words(s_, w, w, "sans", 13)

    def _changed_cells(self, f):
        """Iterations (UG 8.4): which issue cells changed, per field. Returns {"objectPath": {issue: True},
        "cell": {issue: True}}. The newer issue of each step that changed carries the dot."""
        order = ["A", "B", "C"]
        cells = {r["layer"]: r for r in f.get("rules", [])}
        out = {"objectPath": {}, "cell": {}}
        for a, b in zip(order, order[1:]):
            ra, rb = cells.get(a), cells.get(b)
            if rb is None:
                continue
            if ra is None:
                out["cell"][b] = True          # rule added in b
                continue
            if (ra.get("object_path") or "").strip() != (rb.get("object_path") or "").strip():
                out["objectPath"][b] = True
            va = "|".join(ra.get("object_value") or [])
            vb = "|".join(rb.get("object_value") or [])
            if ra.get("allowed_object_flag") != rb.get("allowed_object_flag") or va != vb:
                out["cell"][b] = True
        # removed: the rule is absent in the newer issue; mark the first issue where it is absent
        present = [n for n in order if n in cells]
        if present and "removed" in (f.get("change_types") or [f.get("category")]):
            last = present[-1]
            nxt = order[order.index(last) + 1] if order.index(last) + 1 < len(order) else None
            if nxt and nxt in [L["layer"] for L in (self.doc or {}).get("run", {}).get("layers", [])]:
                out["cell"][nxt] = True
        return out

    def _changed_dot(self, x, mid):
        r = self.s(3)
        self.canvas.create_oval(x, mid - r, x + 2 * r, mid + r, fill=self.t["ink"], outline="")

    def _issue_cell(self, f, name):
        for r in f["rules"]:
            if r["layer"] == name:
                vals = "|".join(r.get("object_value") or [])
                return f"flag {r['allowed_object_flag']}" + (f" · {vals}" if vals else "")
        return "absent"

    def _change_label_lines(self, f, w):
        """Change/Category label, wrapped at "; " between issue steps when the column is too narrow for one line
        (up to 3 lines), clipped with "..." only if a single step label is still too wide."""
        from .gui_model import row_label
        lab = row_label(f)
        W = lambda t: self.fonts.width(t, "sans", 13)
        if W(lab) <= w:
            return [lab]
        parts = lab.split("; ")
        if len(parts) > 1:
            lines, cur = [], parts[0]
            for p in parts[1:]:
                if W(cur + "; " + p) <= w:
                    cur += "; " + p
                else:
                    lines.append(cur + ";")
                    cur = p
            lines.append(cur)
            if len(lines) <= 3 and all(W(ln) <= w for ln in lines):
                return lines
        return [self._clip(lab, w, "sans", 13)]

    def row_label_clipped(self, f):
        from .gui_model import row_label
        return row_label(f)

    def _clip(self, s, w, kind, px, weight="normal"):
        if self.fonts.width(s, kind, px, weight) <= w:
            return s
        ell = "…"
        while s and self.fonts.width(s + ell, kind, px, weight) > w:
            s = s[:-1]
        return s + ell

    def _two_line(self, x, yy, w, h, s):
        txt = self._fit_lines(s, w - self.s(8), 2, "sans", 13)
        self.text(x, yy + h / 2, txt, self.f("sans", 13), self.t["ink"], anchor="w")

    def _mono_two_line(self, x, mid, w, s):
        """objectPath in the table: mono, up to 2 lines, breaking only after / or @ (never mid-name)."""
        txt = self._wrap_separators(s, w, "mono", 12)
        lines = [self._clip(ln, w, "mono", 12) for ln in txt.split("\n")]
        txt = "\n".join(lines)
        if len(lines) > 2:
            txt = self._clip(lines[0] + lines[1], w, "mono", 12)
            lines = [lines[0], self._clip("".join(lines[1:]), w, "mono", 12)]
            txt = "\n".join(lines)
        self.text(x, mid, txt, self.f("mono", 12), self.t["mono_ink"], anchor="w")

    def _fit_lines(self, s, w, max_lines, kind="sans", px=12.5, weight="normal"):
        """Word-wrap s to at most max_lines lines of width w; add an ellipsis when text is cut."""
        lines, cur = [], ""
        for wd in s.split():
            trial = (cur + " " + wd).strip()
            if self.fonts.width(trial, kind, px, weight) <= w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        if len(lines) <= max_lines:
            return "\n".join(lines)
        kept = lines[:max_lines]
        last = kept[-1]
        while last and self.fonts.width(last + "…", kind, px, weight) > w:
            last = last[:-1]
        kept[-1] = last.rstrip() + "…"
        return "\n".join(kept)

    def draw_coa_cell(self, f, x, mid, w=None):
        t = self.t
        if not f["coa"]:
            return
        top = f["coa"][0]
        multi = len(f["coa"]) >= 2
        rec = top.get("recommended") and multi
        self.text(x, mid, top["rating"], self.f("mono", 12, "bold" if rec else "normal"),
                  t["rec"] if rec else t["mono_ink"], anchor="w")
        if multi:
            rw = self.fonts.width(top["rating"], "mono", 12, "bold" if rec else "normal")
            more = f"+{len(f['coa']) - 1}"
            if w is not None and rw + self.s(4) + self.fonts.width(more, "sans", 12) > w:
                self.text(x, mid + self._lh("mono", 12), more, self.f("sans", 12), t["muted"], anchor="w")
            else:
                self.text(x + rw + self.s(4), mid, more, self.f("sans", 12), t["muted"], anchor="w")

    # ------------------------------------------------------------------ detail pane
    def selected_finding(self):
        if not self.doc:
            return None
        vis = self.visible()
        for f in vis:
            if f["id"] == self.selected:
                return f
        return vis[0] if vis else None

    def draw_detail(self, box):
        c, t = self.canvas, self.t
        x1, y1, x2, y2 = box
        cue_h = self.s(22)
        pad = self.s(12)
        self.add_hit(box, "detail", None)
        f = self.selected_finding()
        vis = self.visible()
        if self.contains and not vis:
            self.text((x1 + x2) / 2, (y1 + y2) / 2 - self.s(20), f"No findings match “{self.contains}”",
                      self.f("sans", 14, "bold"), t["ink"], anchor="center")
            bw = self.fonts.width("Clear filter", "sans", 13) + self.s(24)
            self.button((x1 + x2) / 2 - bw / 2, (y1 + y2) / 2, "Clear filter", "clear_filter")
            return
        if f is None:
            self.text((x1 + x2) / 2, (y1 + y2) / 2, "Select a finding to see both rules", self.f("sans", 13), t["muted"],
                      anchor="center")
            return
        inner_bot = y2 - cue_h
        # everything in the scrolling area is drawn offset by -detail_scroll, clipped by covering rectangles
        view_h0 = (y2 - cue_h) - y1
        if getattr(self, "detail_content_h", 0):
            self.detail_scroll = max(0, min(self.detail_scroll, self.detail_content_h - view_h0))
        y = y1 + pad - self.detail_scroll
        x = x1 + pad
        w = x2 - x1 - 2 * pad
        start_y = y
        y = self.detail_content(f, x, y, w)
        self.detail_content_h = (y + self.detail_scroll) - (y1 + pad) + pad
        # clip: cover overflow with surface-colored rectangles (top strip above pad, bottom cue strip)
        c.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y1 + pad - 1, fill=t["surface"], outline="")
        W_all, H_all = c.winfo_width(), c.winfo_height()
        rr = self.s(8)
        # bottom cue strip inside the card (keep the rounded bottom corners)
        c.create_rectangle(x1 + 1, inner_bot, x2 - 1, y2 - rr, fill=t["surface"], outline="")
        c.create_rectangle(x1 + rr, y2 - rr, x2 - rr, y2, fill=t["surface"], outline="")
        # everything below and beside the card (left gap/splitter, right gutter, window bottom)
        c.create_rectangle(0, y2, W_all, H_all, fill=t["bg"], outline="")
        c.create_rectangle(x2, y1, W_all, y2, fill=t["bg"], outline="")
        left_edge = self.table_box[2] if getattr(self, "table_box", None) else 0
        c.create_rectangle(left_edge, y1, x1, y2, fill=t["bg"], outline="")
        # Scrolled detail ink above the card (including the title band). Dark theme has no opaque
        # header fill, so COA cards were painting over ABLE / Version. Delete overflow
        # items in this column, then blank and let redraw repaint the chrome.
        if self.detail_scroll > 0:
            self._purge_canvas_above(x1, W_all, y1)
            c.create_rectangle(x1, 0, W_all, y1, fill=t["bg"], outline="")
            self._redraw_top = True
        # scroll indicator 6 px
        view_h = inner_bot - y1
        if self.detail_content_h > view_h:
            frac = view_h / self.detail_content_h
            sh = max(self.s(24), view_h * frac)
            maxs = self.detail_content_h - view_h
            self.detail_scroll = min(self.detail_scroll, maxs)
            sy = y1 + (view_h - sh) * (self.detail_scroll / maxs)
            self._paint_log_thumb("detail", x2, sy, sh, y1, inner_bot, maxs, 6)
            if self.detail_scroll < maxs - 1:
                self.line(x1 + 1, inner_bot, x2 - 1, inner_bot, fill=t["line"])
                self.text(x2 - pad, inner_bot + cue_h / 2, "More below ↓", self.f("sans", 12), t["muted"], anchor="e")
        if self.is_focused("detail"):
            c.create_rectangle(x1 + 2, y1 + 2, x2 - 2, y2 - 2, outline=t["focus_ring"], width=2)
        rounded_rect  # noqa: keep reference

    def _rule_values(self, r):
        vals = r.get("object_value") or []
        return " · ".join(vals) if vals else "any value"

    def detail_content(self, f, x, y, w):
        c, t = self.canvas, self.t
        from .gui_model import row_label
        gk = glyph_key(f)
        col = category_color(t, f["category"])
        # pill row
        lab = row_label(f)
        pw = self.fonts.width(lab, "sans", 12, "bold") + self.s(30)
        ph = self.s(22)
        tint = t.get(("conflict" if f["category"] == "conflict" else f["category"]) + "_tint", t["overlap_tint"])
        pill_ink = t["conflict_ink"] if f["category"] == "conflict" else col
        rounded_rect(c, x, y, x + pw, y + ph, ph / 2, fill=tint, outline="")
        draw_glyph(c, gk, x + self.s(8), y + ph / 2 - self.s(5), self.s(10), col, bg=tint)
        self.text(x + self.s(22), y + ph / 2, lab, self.f("sans", 12, "bold"), pill_ink, anchor="w")
        from .open_at import correction_target, debug_log
        opened = correction_target(f)
        link_w = 0
        if opened:
            olayer, oline = opened
            shown = self._shown_open_line(olayer, oline)
            olab = f"Open at line {shown}" if shown else "Open in editor"
            link_w = self.fonts.width(olab, "sans", 12, "bold") + self.s(12)
            self.text(x + w, y + ph / 2, olab, self.f("sans", 12, "bold"), t["link"], anchor="e")
            link_box = (x + w - link_w, y, x + w, y + ph)
            self.add_hit(link_box, "open_editor", (olayer, oline))
            if self.is_focused("open_editor", (olayer, oline)):
                self.focus_ring(link_box, r=4)
            if getattr(self, "_open_log_id", None) != f["id"]:
                self._open_log_id = f["id"]
                db = getattr(self, "detail_box", None)
                # #region agent log
                debug_log("gui.py:detail_content", "header open link", {
                    "finding": f["id"], "layer": olayer, "line": oline,
                    "linkTop": round(link_box[1]), "linkBottom": round(link_box[3]),
                    "detailTop": None if not db else round(db[1]),
                    "detailBottom": None if not db else round(db[3]),
                    "visible": bool(db and link_box[1] >= db[1] and link_box[3] <= db[3] - self.s(22)),
                }, "H1")
                # #endregion
        pair = (f.get("pair") or "").replace("-", " ↔ ")
        if self.mode == "iterations":
            pair_txt = pair.replace("A", "Iteration A").replace("B", "Iteration B").replace("C", "Iteration C")
        else:
            names = {"L1": "Layer 1", "L2": "Layer 2", "L3": "Layer 3"}
            a, b = (f.get("pair") or "-").split("-")
            pair_txt = f"{names.get(a, a)} ↔ {names.get(b, b)}" + (", Layer 2 silent on this rule" if f.get("l2_silent") else "")
        sev = f.get("severity_label") or ""
        idl = f"{f['id']} · {pair_txt}" + (f" · {sev}" if sev else "")
        hx = x + pw + self.s(8)
        avail = max(0, (x + w) - hx - link_w)
        fnt = self.f("sans", 12)
        shown = idl
        if fnt.measure(idl) > avail:
            ell = "…"
            shown = idl
            while shown and fnt.measure(shown + ell) > avail:
                shown = shown[:-1]
            shown = shown.rstrip() + ell
        self.text(hx, y + ph / 2, shown, fnt, t["muted"], anchor="w")
        self.detail_header_full = idl
        self.detail_header_shown = shown
        self.detail_header_box = (hx, y, x + w - link_w, y + ph)
        self.add_hit(self.detail_header_box, "detail_header", None, focusable=True)
        if self.is_focused("detail_header"):
            self.focus_ring(self.detail_header_box, r=4)
        if getattr(self, "_open_note_for", None) == f["id"] and getattr(self, "open_note", ""):
            ny = y + ph + self.s(4)
            itn = self.text(x, ny, self.open_note, self.f("sans", 12), t["conflict"], width=w)
            y = ny + self.text_h(itn) + self.s(6)
        else:
            y += ph + self.s(6)
        if f.get("direction_type"):
            from .reports.common import MEANING
            it = self.text(x, y, "", self.f("sans", 12), t["ink"])
            c.delete(it)
            dt = f["direction_type"]
            self.text(x, y, dt, self.f("sans", 12, "bold"), t["ink"])
            dw = self.fonts.width(dt, "sans", 12, "bold")
            self.text(x + dw, y, " · " + MEANING.get(f["category"], ""), self.f("sans", 12), t["muted"])
            y += max(self.s(18), self.f("sans", 12, "bold").metrics("linespace")) + (self.s(8) if self.canvas.winfo_height() >= self.s(760) else self.s(2))
        if f.get("recommended_fix"):
            y = self.detail_recommended_fix(f, x, y, w)
        # Courses of action right after Recommended fix (Design 4:13 AM). Spacing is unchanged.
        early_coas = getattr(self, "detail_coa_early", True)
        if early_coas:
            y = self.detail_coas(f, x, y, w)
        it = self.text(x, y, f.get("summary", ""), self.f("sans", 15, "bold"), t["ink"], width=w)
        y += self.text_h(it) + self.s(6)
        # governing box
        y = self.detail_governing(f, x, y, w)
        # side by side rules
        y = self.detail_rules(f, x, y, w)
        ev = f.get("l2_silent_evidence")
        if ev:
            y = self.detail_l2_evidence(f, ev, x, y, w)
        if not early_coas:
            y = self.detail_coas(f, x, y, w)
        y = self.detail_excerpt(f, x, y, w)
        y = self.detail_inputs(x, y, w)
        y = self.detail_diff(f, x, y, w)
        return y

    def _wrap_separators(self, v, w, kind, px):
        """Wrap mono code text (objectPaths, values) to width w.
        Breaks go after a separator (/ @ space or the middle dot), never before one, so no line is only "//@" or "·".
        A single name that is still too wide breaks before an inner capital (camelCase). Words are never split
        elsewhere; a piece that still does not fit is returned as is (callers clip with an ellipsis if needed)."""
        import re
        W = lambda s_: self.fonts.width(s_, kind, px)
        if W(v) <= w:
            return v
        tokens = re.findall(r"[/ @\u00b7]*[^/ @\u00b7]+[/ @\u00b7]*", v)
        lines, cur = [], ""
        for tk_ in tokens:
            if cur and W(cur + tk_) > w:
                lines.append(cur)
                cur = tk_
            else:
                cur += tk_
        if cur:
            lines.append(cur)
        out = []
        for ln in lines:
            while W(ln) > w:
                cuts = [m.start() for m in re.finditer(r"(?<=[a-z0-9])(?=[A-Z])", ln)]
                cuts = [i for i in cuts if 0 < i < len(ln)]
                fit = [i for i in cuts if W(ln[:i]) <= w]
                # prefer the longest piece that fits; if none fits (line narrower than one camelCase word),
                # take the first camelCase break anyway rather than let the text run into the next card
                pick = fit[-1] if fit else (cuts[0] if cuts else None)
                if pick is None:
                    break
                out.append(ln[:pick])
                ln = ln[pick:]
            out.append(ln)
        return "\n".join(out)

    def _rule_label_width(self, want, inner):
        longest = max(self.fonts.width(k, "sans", 12) for k in ("objectPath", "objectValue", "valueTailoring", "objectUse"))
        return (longest + self.s(10)) / self.fonts.scale

    def _kv_block(self, x, y, w, rows, label_w=110, mono_values=True, stack_long=False):
        """Label/value grid: labels in a fixed left column (sans, quiet), values aligned in the right column.
        kind "m"/"p"/"s": code tokens in Geist Mono; "t": prose in Geist.
        stack_long: when a code value cannot fit beside its label, even wrapped only after / @ or spaces, the label
        goes on its own line and the value uses the full width below it (never overflows the card)."""
        t = self.t
        lw = self.s(label_w)
        lab_f = self.f("sans", 12)
        lh = self.s(22)
        for k, v, kind in rows:
            mono = kind in ("m", "p", "s") and mono_values
            vk, vpx = ("mono", 12) if mono else ("sans", 12.5)
            if mono:
                vs = self._wrap_separators(v, w - lw, vk, vpx)
                too_wide = any(self.fonts.width(ln, vk, vpx) > w - lw for ln in vs.split("\n"))
                # also stack when the full card width shows the value on fewer lines than the value column
                if stack_long and not too_wide and self.fonts.width(v, vk, vpx) <= w:
                    too_wide = len(vs.split("\n")) > 1
                if stack_long and too_wide:
                    self.text(x, y, k, lab_f, t["quiet"])
                    y += lh
                    vs = self._wrap_separators(v, w, vk, vpx)
                    it = self.text(x, y, vs, self.f(vk, vpx), t["mono_ink"])
                    y += max(self.text_h(it), lh) + self.s(4)
                    continue
                self.text(x, y, k, lab_f, t["quiet"])
                it = self.text(x + lw, y, vs, self.f(vk, vpx), t["mono_ink"])
            else:
                if stack_long and self.fonts.width(v, vk, vpx) > w - lw and w - lw < self.s(140):
                    # narrow card: label on its own line, prose value across the full width below
                    self.text(x, y, k, lab_f, t["quiet"])
                    y += lh
                    it = self.text(x, y, v, self.f(vk, vpx), t["ink"], width=w)
                else:
                    self.text(x, y, k, lab_f, t["quiet"])
                    it = self.text(x + lw, y, v, self.f(vk, vpx), t["ink"], width=w - lw)
            y += max(self.text_h(it), lh) + self.s(4)
        return y

    def _wrap_words(self, text, width_first, width_rest, kind="sans", px=12):
        """Greedy word wrap; the first line may have a different width (label beside it).
        A single token wider than the line (typical objectPath) is broken on / @ or by measure."""
        lines, cur, avail = [], "", width_first
        for wd in text.split(" "):
            cand = wd if not cur else cur + " " + wd
            if cur and self.fonts.width(cand, kind, px) > avail:
                lines.append(cur)
                cur, avail = wd, width_rest
            else:
                cur = cand
        if cur:
            lines.append(cur)
        out = []
        for i, ln in enumerate(lines or [""]):
            limit = width_first if i == 0 and not out else width_rest
            if self.fonts.width(ln, kind, px) <= limit:
                out.append(ln)
                continue
            broken = self._wrap_separators(ln, limit, kind, px).split("\n")
            for piece in broken:
                if self.fonts.width(piece, kind, px) <= limit:
                    out.append(piece)
                else:
                    out.extend(self._hard_wrap(piece, limit, kind, px))
        return out or [""]

    def _hard_wrap(self, text, w, kind="sans", px=12):
        """Last-resort wrap: split by character measure so a balloon can never exceed w."""
        if w <= 0:
            return [text]
        out, cur = [], ""
        for ch in text:
            if cur and self.fonts.width(cur + ch, kind, px) > w:
                out.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            out.append(cur)
        return out or [""]

    def detail_recommended_fix(self, f, x, y, w):
        """Recommended fix line, clamped to 2 lines with a Show more / Show less link (keyboard reachable)."""
        t = self.t
        lw = (self.fonts.width("Recommended fix", "sans", 13, "bold") + self.fonts.width("·", "sans", 13)
              + 2 * self.s(5))
        lines = self._wrap_words(f["recommended_fix"], w - lw, w, "sans", 13)
        key = f["id"]
        expanded = key in getattr(self, "fix_expanded", set())
        clamped = len(lines) > 2 and not expanded
        shown = lines[:2] if clamped else lines
        lh = self.s(21)
        link_lab = "Show less" if expanded else "Show more"
        linkw = self.fonts.width(link_lab, "sans", 13, "bold")
        if clamped:
            words = shown[1].split(" ")
            while len(words) > 1 and self.fonts.width(" ".join(words) + "…", "sans", 13) + self.s(8) + linkw > w:
                words.pop()
            shown[1] = " ".join(words) + "…"
        yy = y
        for i, ln in enumerate(shown):
            if i == 0:
                # canvas text drops leading/trailing spaces, so place the separator and the text by measured widths
                lab_w = self.fonts.width("Recommended fix", "sans", 13, "bold")
                sep_w = self.fonts.width("·", "sans", 13)
                gap_ = self.s(5)
                lw = lab_w + gap_ + sep_w + gap_
                self.text(x, yy, "Recommended fix", self.f("sans", 13, "bold"), t["ink"])
                self.text(x + lab_w + gap_, yy, "·", self.f("sans", 13), t["quiet"])
                self.text(x + lw, yy, ln, self.f("sans", 13), t["ink"])
            else:
                self.text(x, yy, ln, self.f("sans", 13), t["ink"])
            yy += lh
        if len(lines) > 2:
            last = shown[-1]
            lx = (x + lw if len(shown) == 1 else x) + self.fonts.width(last, "sans", 13) + self.s(8)
            ly = yy - lh
            if lx + linkw > x + w and not clamped:
                ly = yy
                lx = x
                yy += lh
            it = self.text(lx, ly, link_lab, self.f("sans", 13, "bold"), t["link"])
            b = self.canvas.bbox(it)
            self.line(b[0], b[3] - 1, b[2], b[3] - 1, fill=t["link"])
            self.add_hit((b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2), "fix_toggle", key)
            if self.is_focused("fix_toggle", key):
                self.canvas.create_rectangle(b[0] - 3, b[1] - 2, b[2] + 3, b[3] + 2, outline=t["focus_ring"], width=2)
        return yy + self.s(8)

    def detail_governing(self, f, x, y, w):
        c, t = self.canvas, self.t
        rows = []
        if self.mode == "iterations":
            rows.append(("Older issue", f.get("inheritance_path", ""), "t"))
        else:
            rows.append(("Governing layer", f.get("inheritance_path", ""), "t"))
        s = f.get("stronger_rule")
        if s == "Equal":
            st = "Equal"
        elif isinstance(s, dict):
            st = LAYER_NAMES.get(s.get("layer"), s.get("layer", ""))
        else:
            st = ""
        if st:
            rows.append(("Stronger rule", (st + " · " if st != "Equal" else "") + (f.get("rationale", "")), "t"))
        if f.get("violating_values"):
            b = (f.get("pair") or "-").split("-")[1]
            rows.append(("Violating values", " · ".join(f["violating_values"]) + f"   added by {LAYER_NAMES.get(b, b)}, beyond the upper layer", "m"))
        y0 = y
        yy = self._kv_block(x + self.s(10), y + self.s(8), w - self.s(20), rows, 110)
        yy += self.s(6)
        rounded_rect(c, x, y0, x + w, yy, self.s(6), fill="", outline=t["line"])
        c.tag_lower(c.find_all()[-1])
        return yy + self.s(8)

    def _rule_card_min_width(self, r):
        """Narrowest card in which the objectPath and the longest label still read well side by side."""
        lw = self.fonts.width("valueTailoring", "sans", 12) + self.s(10)
        return lw + self.fonts.width(r.get("object_path", "") or "", "mono", 12) + 2 * self.s(8)

    def detail_rules(self, f, x, y, w):
        rules = f["rules"]
        n = max(1, len(rules))
        gap = self.s(8)
        cw = (w - gap * (n - 1)) / n
        if n >= 3 and any(cw < self._rule_card_min_width(r) for r in rules):
            # too narrow side by side (for example three iterations at 1280): stack the rule cards full width
            yy = y
            for r in rules:
                yy = self._detail_rules_grid(dict(f, rules=[r]), x, yy, w, strong_src=f) + self.s(8)
            return yy
        return self._detail_rules_grid(f, x, y, w)

    def _detail_rules_grid(self, f, x, y, w, strong_src=None):
        c, t = self.canvas, self.t
        rules = f["rules"]
        n = max(1, len(rules))
        gap = self.s(8)
        cw = (w - gap * (n - 1)) / n
        y0 = y
        bottoms = []
        s = (strong_src or f).get("stronger_rule")
        strong_layer = s.get("layer") if isinstance(s, dict) else None
        # all cards share one header height: if any card must wrap its header, every card uses two header lines
        two_line_head = False
        for r in rules:
            role_ = LAYER_ROLES.get(r["layer"], "") if self.mode == "layers" else ""
            full_ = LAYER_NAMES.get(r['layer'], r['layer']) + (" · " + role_ if role_ else "")
            extra_ = f"line {r['source_line']}" + (" · Governs" if r["layer"] == strong_layer else "")
            if (self.fonts.width(full_, "sans", 12, "bold") + self.s(8) + self.fonts.width(extra_, "sans", 12)
                    > cw - 2 * self.s(8)):
                two_line_head = True
        for i, r in enumerate(rules):
            cx = x + i * (cw + gap)
            pad = self.s(8)
            yy = y + pad
            role = LAYER_ROLES.get(r["layer"], "") if self.mode == "layers" else ""
            head = LAYER_NAMES.get(r['layer'], r['layer'])
            extra = f"line {r['source_line']}" + (" · Governs" if r["layer"] == strong_layer else "")
            avail = cw - 2 * pad
            full = head + (" · " + role if role else "")
            hw_full = self.fonts.width(full, "sans", 12, "bold")
            ew = self.fonts.width(extra, "sans", 12)
            if not two_line_head:
                self.text(cx + pad, yy, full, self.f("sans", 12, "bold"), t["ink"])
                self.text(cx + pad + hw_full + self.s(8), yy, extra, self.f("sans", 12), t["quiet"])
                yy += self.s(22)
            elif hw_full + self.s(8) + ew <= avail:
                # this card fits on one line, but a sibling wraps: put line/Governs on the second line, right-aligned
                self.text(cx + pad, yy, full, self.f("sans", 12, "bold"), t["ink"])
                yy += self.s(21)
                self.text(cx + pad, yy, extra, self.f("sans", 12), t["quiet"])
                yy += self.s(22)
            else:
                # narrow card: "Layer 1 · S1000D default" on the first line (clipped if needed), line/Governs under it
                self.text(cx + pad, yy, self._clip(full, avail, "sans", 12, "bold"), self.f("sans", 12, "bold"), t["ink"])
                yy += self.s(21)
                self.text(cx + pad, yy, extra, self.f("sans", 12), t["quiet"])
                yy += self.s(22)
            rows = [("objectPath", f"{r['object_path']}    flag {r['allowed_object_flag']}", "m"),
                    ("objectValue", self._rule_values(r), "m")]
            if r.get("value_tailoring"):
                rows.append(("valueTailoring", " · ".join(r["value_tailoring"]), "m"))
            rows.append(("objectUse", r.get("object_use", ""), "t"))
            lw_lbl = 86
            if n >= 3:
                lw_lbl = 62
            inner = cw - 2 * pad
            # shared label column for both cards, wide enough for the longest label but never more than 40% of the card
            lw_lbl = self._rule_label_width(lw_lbl, inner)
            rows2 = []
            for k, v, kind in rows:
                if k == "objectPath" and "    flag " in v:
                    path_, flag_ = v.split("    flag ")
                    rows2.append(("objectPath", path_, "m"))
                    rows2.append(("flag", flag_, "m"))
                else:
                    rows2.append((k, v, kind))
            yy = self._kv_block(cx + pad, yy, inner, rows2, lw_lbl, stack_long=True)
            bottoms.append(yy + pad)
        yb = max(bottoms)
        for i, r in enumerate(rules):
            cx = x + i * (cw + gap)
            item = rounded_rect(c, cx, y0, cx + cw, yb, self.s(6), fill="", outline=t["line"])
            c.tag_lower(item)
        return yb + self.s(8)

    def detail_l2_evidence(self, f, ev, x, y, w):
        c, t = self.canvas, self.t
        y0 = y
        self.text(x + self.s(10), y + self.s(8), "Layer 2 silent: evidence", self.f("sans", 12, "bold"), t["ink"])
        rel = ev.get("related_l2_rules") or []
        msg = (f"Searched all {ev.get('l2_rules_searched', 0)} Layer 2 rules (issue {ev.get('l2_issue', '')}) for {f['object']}: "
               f"0 equivalent rules. " + (f"Related Layer 2 rules: {', '.join(rel)}." if rel else "No related Layer 2 rule.") +
               " Layer 3 is compared directly with Layer 1.")
        it = self.text(x + self.s(10), y + self.s(28), msg, self.f("sans", 12), t["muted"], width=w - self.s(20))
        yb = y + self.s(28) + self.text_h(it) + self.s(8)
        item = rounded_rect(c, x, y0, x + w, yb, self.s(6), fill="", outline=t["chip_line"], dash=(4, 3))
        c.tag_lower(item)
        return yb + self.s(8)

    def detail_coas(self, f, x, y, w):
        c, t = self.canvas, self.t
        self.text(x, y, "Courses of action", self.f("sans", 12, "bold"), t["ink"])
        hw = self.fonts.width("Courses of action", "sans", 12, "bold")
        self.text(x + hw + self.s(8), y + self.s(1), "c = complexity 1 to 5 · v = value 1 to 5", self.f("sans", 12), t["quiet"])
        y += self.s(22)
        multi = len(f["coa"]) >= 2
        for ci, coa in enumerate(f["coa"]):
            rec = coa.get("recommended") and multi
            y0 = y
            pad = self.s(8)
            self.text(x + pad, y + pad, str(coa["rank"]), self.f("sans", 12), t["muted"])
            rx = x + pad + self.s(18)
            self.text(rx, y + pad, coa["rating"], self.f("mono", 12, "bold" if rec else "normal"),
                      t["rec"] if rec else t["mono_ink"])
            tx = rx + self.s(52)
            tag = "Recommended"
            tw = self.fonts.width(tag, "sans", 12, "bold") + self.s(16)
            it = self.text(tx, y + pad - self.s(1), coa["text"], self.f("sans", 13, "bold" if rec else "normal"),
                           t["rec"] if rec else t["ink"], width=w - (tx - x) - pad - ((tw + self.s(10)) if rec else 0))
            if rec:
                lh0 = self.f("sans", 13).metrics("linespace")
                py1 = y + pad - self.s(1) + lh0 / 2 - self.s(11)
                rounded_rect(c, x + w - pad - tw, py1, x + w - pad, py1 + self.s(22), self.s(11),
                             fill="", outline=t["rec"])
                self.text(x + w - pad - tw / 2, py1 + self.s(11), tag, self.f("sans", 12, "bold"), t["rec"], anchor="center")
            yy = y + pad + self.text_h(it) + self.s(6)
            yy = self.detail_markup(f, ci, coa, x + pad, yy, w - 2 * pad)
            yb = yy + pad
            item = rounded_rect(c, x, y0, x + w, yb, self.s(6), fill="", outline=t["rec"] if rec else t["line"])
            if rec:
                c.create_rectangle(x + 1, y0 + self.s(6), x + self.s(4), yb - self.s(6), fill=t["rec"], outline=t["rec"])
            c.tag_lower(item)
            y = yb + self.s(6)
        return y + self.s(4)

    def detail_markup(self, f, ci, coa, x, y, w):
        c, t = self.canvas, self.t
        cm = coa.get("change_markup") or {}
        key = (f["id"], ci)
        multi = len(f["coa"]) >= 2
        default_open = bool(coa.get("recommended") and multi) or (len(f["coa"]) == 1)
        is_open = self.markup_open.get(key, default_open)
        if not cm.get("markup_snippet"):
            itn = self.text(x, y, "Change markup · " + (cm.get("note") or "No change markup"), self.f("sans", 12), t["muted"], width=w)
            return y + max(self.s(18), self.text_h(itn)) + self.s(2)
        applied = key in self.applied_coas
        caret = "▾" if is_open else "▸"
        head = f"{caret}  Change markup  {cm.get('rfu_id')} · {cm.get('urt')} · {cm.get('change_type')}"
        cp = "Copy XML"
        ap = "Applied" if applied else "Apply to BREX"
        cw0 = self.fonts.width(cp, "sans", 12, "bold")
        aw0 = self.fonts.width(ap, "sans", 12, "bold")
        actions_w = cw0 + self.s(14) + aw0
        head = self._clip(head, max(self.s(40), w - actions_w - self.s(16)), "sans", 12, "bold")
        self.text(x, y, head, self.f("sans", 12, "bold"), t["ink"])
        hw = self.fonts.width(head, "sans", 12, "bold")
        tx0 = x + hw + self.s(12)
        tgt_room = (x + w - actions_w - self.s(16)) - tx0
        if tgt_room >= self.s(72):
            tgt = self._clip(f"target {cm.get('target_dm')}", tgt_room, "mono", 12)
            self.text(tx0, y, tgt, self.f("mono", 12), t["muted"])
        self.add_hit((x, y - self.s(2), x + hw, y + self.s(16)), "markup_toggle", key)
        if self.is_focused("markup_toggle", key):
            self.focus_ring((x - 2, y - self.s(2), x + hw + 2, y + self.s(16)), offset=1, r=3)
        # Right-side actions: Apply to BREX, then Copy XML
        self.text(x + w, y, cp, self.f("sans", 12, "bold"), t["link"], anchor="ne")
        self.add_hit((x + w - cw0, y - self.s(2), x + w, y + self.s(16)), "copy_xml", key)
        ax2 = x + w - cw0 - self.s(14)
        # Applied stays green and bold so the state change is obvious next to Copy XML.
        self.text(ax2, y, ap, self.f("sans", 12, "bold"), t["rec"] if applied else t["link"], anchor="ne")
        if not applied:
            self.add_hit((ax2 - aw0, y - self.s(2), ax2, y + self.s(16)), "apply_markup", key)
            if self.is_focused("apply_markup", key):
                self.focus_ring((ax2 - aw0 - 2, y - self.s(2), ax2 + 2, y + self.s(16)), offset=1, r=3)
        y += self.s(18)
        # Status under this COA (success or error), not buried at the bottom of the detail pane.
        status_for = getattr(self, "apply_status_key", None) == key and self.apply_status
        if applied or status_for:
            msg = self.apply_status if status_for else "Applied to the target BREX."
            ok = applied and (not status_for or msg.startswith("Applied"))
            it_st = self.text(x, y, msg, self.f("sans", 12, "bold"), t["rec"] if ok else t["conflict"], width=w)
            y += max(self.s(16), self.text_h(it_st)) + self.s(4)
        if is_open:
            lines = cm["markup_snippet"].split("\n")
            lh = self.s(19)
            bh = lh * len(lines) + self.s(12)
            rounded_rect(c, x, y, x + w, y + bh, self.s(4), fill=t["bg"], outline=t["line_soft"])
            for i, ln in enumerate(lines):
                ln2 = ln
                avail = w - self.s(16)
                if self.fonts.width(ln2, "mono", 12) > avail:
                    ln2 = self._clip(ln2, avail, "mono", 12)
                self.text(x + self.s(8), y + self.s(6) + i * lh, ln2, self.f("mono", 12), t["mono_ink"])
            y += bh
        return y

    def detail_excerpt(self, f, x, y, w):
        c, t = self.canvas, self.t
        self.text(x, y, "XML excerpt", self.f("sans", 12, "bold"), t["ink"])
        hw = self.fonts.width("XML excerpt", "sans", 12, "bold")
        tx = x + hw + self.s(10)
        sel = self.excerpt_tab.get(f["id"]) if hasattr(self, "excerpt_tab") else None
        names = [r["layer"] for r in f["rules"]]
        if sel not in names:
            sel = names[0]
        for n in names:
            lab = LAYER_NAMES.get(n, n)
            on = n == sel
            lw = self.fonts.width(lab, "sans", 12, "bold" if on else "normal") + self.s(16)
            if on:
                rounded_rect(c, tx, y - self.s(3), tx + lw, y + self.s(19), self.s(4), fill=t["select"], outline=t["chip_line"])
            self.text(tx + lw / 2, y + self.s(7), lab, self.f("sans", 12, "bold" if on else "normal"),
                      t["ink"] if on else t["muted"], anchor="center")
            self.add_hit((tx, y - self.s(3), tx + lw, y + self.s(19)), "excerpt_tab", (f["id"], n))
            tx += lw + self.s(4)
        r = next(rr for rr in f["rules"] if rr["layer"] == sel)
        from .open_at import focus_line
        eline = focus_line(r)
        shown = self._shown_open_line(sel, eline)
        elab = f"Open at line {shown}" if shown else "Open in editor"
        self.text(x + w, y, elab, self.f("sans", 12, "bold"), t["link"], anchor="ne")
        ow = self.fonts.width(elab, "sans", 12, "bold")
        self.add_hit((x + w - ow, y - self.s(3), x + w, y + self.s(19)), "open_editor", (sel, eline))
        y += self.s(22)
        ex = r.get("excerpt") or []
        lh = self.s(19)
        bh = lh * len(ex) + self.s(12)
        rounded_rect(c, x, y, x + w, y + bh, self.s(4), fill=t["bg"], outline=t["line_soft"])
        for i, e in enumerate(ex):
            yy = y + self.s(6) + i * lh
            self.text(x + self.s(8), yy, f"{e['line']:>5}", self.f("mono", 12), t["quiet"])
            self.text(x + self.s(48), yy, e["text"], self.f("mono", 12, "bold" if e.get("focus") else "normal"), t["mono_ink"])
        return y + bh + self.s(8)

    def detail_inputs(self, x, y, w):
        c, t = self.canvas, self.t
        self.text(x, y, "Input files", self.f("sans", 12, "bold"), t["ink"])
        y += self.s(22)
        for k in self.slot_keys():
            sl = self.slots[k]
            if sl.layer is None:
                continue
            self.text(x, y, f"{LAYER_NAMES[k]} file", self.f("sans", 12), t["quiet"])
            p = os.path.abspath(sl.layer.path)
            self.text(x + self.s(100), y, self._clip(p, w - self.s(170), "mono", 12), self.f("mono", 12), t["mono_ink"])
            self.text(x + w, y, "Copy path", self.f("sans", 12, "bold"), t["link"], anchor="ne")
            cw = self.fonts.width("Copy path", "sans", 12, "bold")
            self.add_hit((x + w - cw, y - self.s(2), x + w, y + self.s(16)), "copy_path", k)
            y += self.s(18)
        return y + self.s(6)

    def detail_diff(self, f, x, y, w):
        c, t = self.canvas, self.t
        xd = f.get("xpath_diff") or {}
        if not xd:
            return y
        import difflib
        self.text(x, y, "objectPath difference", self.f("sans", 12, "bold"), t["ink"])
        self.text(x + w, y, "Copy both", self.f("sans", 12, "bold"), t["link"], anchor="ne")
        cw = self.fonts.width("Copy both", "sans", 12, "bold")
        self.add_hit((x + w - cw, y - self.s(2), x + w, y + self.s(16)), "copy_both", f["id"])
        y += self.s(22)
        a, b = xd.get("a", ""), xd.get("b", "")
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        la = f["rules"][0]["layer"]
        lb = f["rules"][-1]["layer"]
        for name, which in ((la, "a"), (lb, "b")):
            self.text(x, y, name, self.f("mono", 12), t["quiet"])
            cx = x + self.s(28)
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == "equal":
                    seg = a[i1:i2]
                    self.text(cx, y, seg, self.f("mono", 12), t["mono_ink"])
                    cx += self.fonts.width(seg, "mono", 12)
                    continue
                seg = a[i1:i2] if which == "a" else b[j1:j2]
                if not seg:
                    continue
                sw = self.fonts.width(seg, "mono", 12)
                if which == "a":
                    c.create_rectangle(cx, y - self.s(2), cx + sw, y + self.s(15), fill=t["diff_del_bg"], outline="")
                    self.text(cx, y, seg, self.f("mono", 12), t["diff_del_ink"])
                    self.line(cx, y + self.s(7), cx + sw, y + self.s(7), fill=t["diff_del_ink"])
                else:
                    c.create_rectangle(cx, y - self.s(2), cx + sw, y + self.s(15), fill=t["diff_ins_bg"], outline="")
                    self.text(cx, y, seg, self.f("mono", 12), t["diff_ins_ink"])
                    self.line(cx, y + self.s(15), cx + sw, y + self.s(15), fill=t["diff_ins_ink"])
                cx += sw
            y += self.s(20)
        return y

    # ------------------------------------------------------------------ footer
    def draw_footer(self, W, y1, y2):
        c, t = self.canvas, self.t
        self.line(0, y1, W, y1, fill=t["line"])
        mid = (y1 + y2) / 2
        x = self.s(24)
        # Design 3:34 AM: the engine compares structureObjectRule only, so the rule-kind toggles (which did nothing)
        # are removed for 1.0.0. Only the Matching toggles remain.
        self.text(x, mid, "Rule kind", self.f("sans", 12, "bold"), t["muted"], anchor="w")
        x += self.fonts.width("Rule kind", "sans", 12, "bold") + self.s(8)
        self.text(x, mid, "structureObjectRule", self.f("mono", 12), t["ink"], anchor="w")
        x += self.fonts.width("structureObjectRule", "mono", 12) + self.s(18)
        self.line(x, mid - self.s(10), x, mid + self.s(10), fill=t["chip_line"])
        x += self.s(18)
        self.text(x, mid, "Matching", self.f("sans", 12, "bold"), t["muted"], anchor="w")
        x += self.fonts.width("Matching", "sans", 12, "bold") + self.s(14)
        for key, lab in (("normalize", "Normalize XPath"), ("per_context", "Per rulesContext")):
            x = self.toggle(x, mid, key, lab)
        self._draw_rules_button(W, mid)

    def toggle(self, x, mid, key, lab):
        """S1KV 3.0.2 footer switch: small capsule, navy (copper in dark) when on, hairline rim and grey knob when off."""
        c, t = self.canvas, self.t
        on = self.options[key]
        img, _m, w, h = self._switch_art(f"check_{self.theme}_{'on' if on else 'off'}")
        y0 = round(mid - h / 2)
        x = round(x)
        if img is not None:
            c.create_image(x, y0, image=img, anchor="nw")
        else:
            rounded_rect(c, x, y0, x + w, y0 + h, h / 2, fill=t["primary"] if on else t["chip_line"], outline="")
        self.text(x + w + self.s(6), mid, lab, self.f("sans", 12), t["ink"] if on else t["muted"], anchor="w")
        lw = self.fonts.width(lab, "sans", 12)
        self.add_hit((x - self.s(2), mid - self.s(12), x + w + self.s(6) + lw + self.s(2), mid + self.s(12)), "toggle", key)
        if self.is_focused("toggle", key):
            self.focus_ring((x - self.s(4), mid - self.s(13), x + w + self.s(10) + lw, mid + self.s(13)), r=6)
        return x + w + self.s(6) + lw + self.s(20)

    def _rules_icon_step(self):
        """Integer subsample of the 256px icon so it stays about 32px and inside the footer."""
        foot = self.s(40)
        target = min(self.s(32), max(self.s(16), foot - self.s(8)))
        n = max(1, int(round(256 / max(target, 1))))
        limit = foot - self.s(4)
        while n < 64 and (256 / n) > limit:
            n += 1
        return n

    def _rules_art(self):
        """PhotoImage for the footer rules button. Kept on self._art so Tk does not drop it."""
        self._rules_icon_name = "rules_dark.png" if self.theme == "dark" else "rules_light.png"
        n = self._rules_icon_step()
        key = f"rules_{self.theme}@{n}"
        img = self._art.get(key)
        if img is None and key not in self._art:
            path = rules_icon_path(self._rules_icon_name)
            try:
                master_key = f"rules_master_{self.theme}"
                master = self._art.get(master_key)
                if master is None:
                    master = tk.PhotoImage(master=self.root, file=path, format="png")
                    self._art[master_key] = master
                img = master if n == 1 else master.subsample(n, n)
            except tk.TclError:
                img = None
            self._art[key] = img
        elif img is None:
            img = self._art.get(key)
        if img is None:
            return None, round(self.s(32))
        return img, img.width()

    def _draw_rules_button(self, W, mid):
        """Layers mode only. Iterations slots are issues of one BREX, not the three-layer stack."""
        if self.mode != "layers":
            return
        c, t = self.canvas, self.t
        img, size = self._rules_art()
        x2 = W - self.s(24)
        x1 = round(x2 - size)
        y0 = round(mid - size / 2)
        if img is not None:
            c.create_image(x1, y0, image=img, anchor="nw")
        else:
            rounded_rect(c, x1, y0, x1 + size, y0 + size, self.s(6), fill=t["primary"], outline="")
        box = (x1, y0, x1 + size, y0 + size)
        self.add_hit(box, "rules_sheet")
        # First hit wins, so a Matching switch that overlaps this corner does not take the click.
        self.hits.insert(0, self.hits.pop())
        if self.is_focused("rules_sheet"):
            self.focus_ring(box, r=8)

    def _paint_log_thumb(self, which, x2, sy, sh, track_top, track_bot, max_scroll, nominal_px):
        """Findings or corrections thumb. Nominal width and right inset stay; hover grows left."""
        c, t = self.canvas, self.t
        right = x2 - self.s(3)
        nominal = self.s(nominal_px)
        width = scrollbar_width(nominal, self._sb_hover.get(which, 0.0))
        item = c.create_rectangle(right - width, sy, right, sy + sh, fill=t["chip_line"], outline="",
                                  tags=("log_scrollbar", which))
        hit_w = scrollbar_width(nominal, 1.0)
        self.add_hit((right - hit_w, sy, right, sy + sh), "scrollbar", which, focusable=False)
        self._sb_geom[which] = {
            "item": item, "right": right, "sy": sy, "sh": sh, "nominal": nominal,
            "track_top": track_top, "track_h": track_bot - track_top,
            "thumb_h": sh, "max_scroll": max_scroll,
        }

    def _retint_scrollbars(self):
        """Move the thumb rectangles only. A full redraw would cancel a theme transition."""
        for which, geom in list(self._sb_geom.items()):
            item = geom.get("item")
            if item is None:
                continue
            width = scrollbar_width(geom["nominal"], self._sb_hover.get(which, 0.0))
            right = geom["right"]
            try:
                self.canvas.coords(item, right - width, geom["sy"], right, geom["sy"] + geom["sh"])
            except tk.TclError:
                pass

    def _kick_sb_anim(self):
        target = (self._sb_target.get("table", 0.0), self._sb_target.get("detail", 0.0))
        if target == self._sb_anim_target:
            return
        self._sb_anim_target = target
        keys = ("table", "detail")
        if all(abs(self._sb_hover.get(k, 0.0) - self._sb_target.get(k, 0.0)) < 0.001 for k in keys):
            for k in keys:
                self._sb_hover[k] = self._sb_target[k]
            return
        self._sb_from = {k: self._sb_hover.get(k, 0.0) for k in keys}
        self._sb_t0 = time.perf_counter()
        if self._sb_after is None:
            self._sb_after = self.root.after(16, self._sb_anim_tick)

    def _sb_anim_tick(self):
        self._sb_after = None
        elapsed = (time.perf_counter() - self._sb_t0) * 1000.0
        u = scrollbar_ease(min(1.0, elapsed / SB_HOVER_MS))
        for key in ("table", "detail"):
            start = self._sb_from.get(key, 0.0)
            end = self._sb_target.get(key, 0.0)
            self._sb_hover[key] = start + (end - start) * u
        self._retint_scrollbars()
        if u < 1.0:
            self._sb_after = self.root.after(16, self._sb_anim_tick)

    def _sync_sb_hover(self, h):
        if self._sb_drag:
            which = self._sb_drag.get("which")
        else:
            which = h[1] if h and h[0] == "scrollbar" else None
        self._sb_target["table"] = 1.0 if which == "table" else 0.0
        self._sb_target["detail"] = 1.0 if which == "detail" else 0.0
        self._kick_sb_anim()

    def _on_canvas_leave(self, _e):
        self.hover = None
        self._rules_armed_at = None
        self.hide_tooltip()
        if self._sb_drag:
            return
        self._sb_target["table"] = 0.0
        self._sb_target["detail"] = 0.0
        self._kick_sb_anim()

    def _apply_sb_drag(self, pointer_y):
        drag = self._sb_drag
        if not drag:
            return
        pos = thumb_scroll(pointer_y, drag["grab"], drag["track_top"], drag["track_h"],
                           drag["thumb_h"], drag["max_scroll"])
        if drag["which"] == "detail":
            self.detail_scroll = pos
        else:
            self.table_scroll = pos
        self._schedule_wheel_redraw()

    def _shown_open_line(self, layer, line):
        """Open-at line after this session's applies. The stored finding line stays original."""
        from .brex_apply import shift_line
        sl = self.slots.get(layer)
        if not line or not sl or not sl.layer:
            return line or 0
        events = self._apply_line_shift.get(os.path.abspath(sl.layer.path), ())
        return shift_line(line, events)

    def _record_apply_shifts(self, path, line_events):
        from .brex_apply import original_of_current
        folded = list(self._apply_line_shift.get(path, []))
        for ev in line_events or []:
            try:
                delta = int(ev.get("delta") or 0)
            except (TypeError, ValueError, AttributeError):
                continue
            if not delta:
                continue
            folded.append((original_of_current(ev.get("threshold"), folded), delta))
        self._apply_line_shift[path] = folded

    # ------------------------------------------------------------------ events
    def _bind(self):
        c = self.canvas
        c.bind("<Configure>", lambda e: self.redraw())
        c.bind("<Button-1>", self.on_click)
        c.bind("<B1-Motion>", self.on_split_drag)
        c.bind("<ButtonRelease-1>", self.on_split_release)
        c.bind("<Double-Button-1>", self.on_double)
        c.bind("<Motion>", self.on_motion)
        c.bind("<Leave>", self._on_canvas_leave)
        c.bind("<MouseWheel>", self.on_wheel)
        c.bind("<Button-4>", lambda e: self.on_wheel(e, 1))
        c.bind("<Button-5>", lambda e: self.on_wheel(e, -1))
        r = self.root
        r.bind("<Control-o>", lambda e: self.browse_focused_slot())
        r.bind("<Control-O>", lambda e: self.browse_focused_slot())
        r.bind("<Control-Return>", lambda e: self.compare())
        r.bind("<Control-e>", lambda e: self.open_export())
        r.bind("<Control-E>", lambda e: self.open_export())
        r.bind("<Control-f>", lambda e: self.open_filter())
        r.bind("<Control-F>", lambda e: self.open_filter())
        r.bind("<Escape>", lambda e: self.on_escape())
        r.bind("<Tab>", lambda e: self.move_focus(1))
        r.bind("<Shift-Tab>", lambda e: self.move_focus(-1))
        r.bind("<F6>", lambda e: self.cycle_region())
        r.bind("<KeyPress>", self._rules_key_down, add="+")
        r.bind("<KeyRelease>", self._rules_key_up, add="+")
        for k in ("<Up>", "<Down>", "<Left>", "<Right>", "<Home>", "<End>", "<Prior>", "<Next>", "<Return>", "<space>"):
            r.bind(k, self.on_key)

    def hit_at(self, x, y):
        def inside(box):
            x1, y1, x2, y2 = box
            return x1 <= x <= x2 and y1 <= y <= y2

        # The thumb's gutter overlaps row and detail hits. It wins so the bar can be grabbed.
        for box, kind, payload in self.hits:
            if kind == "scrollbar" and inside(box):
                return (kind, payload)
        found = None
        for box, kind, payload in self.hits:
            if kind == "scrollbar":
                continue
            if inside(box):
                found = (kind, payload)
                if kind not in ("slot", "table", "detail"):
                    return found
        return found

    def _drag_column(self, x):
        _, name, x0, w0 = self._split_dragging
        w = max(self._col_floor(name), self.s(w0) + (x - x0)) / max(self.fonts.scale, 0.01)
        self.col_user.setdefault(self.mode, {})[name] = w

    def on_motion(self, e):
        if self._sb_drag:
            self.canvas.configure(cursor="sb_v_double_arrow")
            return
        if isinstance(self._split_dragging, tuple):
            self._drag_column(e.x)
            self.canvas.configure(cursor="sb_h_double_arrow")
            self.redraw()
            return
        if self._split_dragging:
            self._apply_split_x(e.x)
            self.canvas.configure(cursor="sb_h_double_arrow")
            self.redraw()
            return
        h = self.hit_at(e.x, e.y)
        self._sync_sb_hover(h)
        prev = self.hover
        if h != prev:
            self.hover = h
            if h and h[0] == "scrollbar":
                self.canvas.configure(cursor="sb_v_double_arrow")
            elif h and h[0] in ("splitter", "coldiv"):
                self.canvas.configure(cursor="sb_h_double_arrow")
            else:
                self.canvas.configure(cursor="hand2" if h and h[0] in (
                    "browse", "builtin", "compare", "export", "clear", "filter", "chip", "pair", "groupby",
                    "mode", "theme", "row", "toggle", "include", "lw_toggle", "markup_toggle", "copy_xml",
                    "apply_markup", "copy_path", "copy_both", "excerpt_tab", "open_editor", "clear_filter",
                    "fix_toggle", "rules_sheet") else
                    ("xterm" if h and h[0] == "filter" else ""))
            self.update_tooltip(e, h)
            self._sync_rules_chord()
            if (h and h[0] in ("splitter", "coldiv")) or (prev and prev[0] in ("splitter", "coldiv")):
                self.redraw()

    TOOLTIPS = {
        "splitter": "Drag to resize. Double-click to reset.",
        "coldiv": "Drag to resize the column. Double-click to reset.",
        "filter": ("Type to filter. Matches the finding ID, rule ID, objectPath and objectUse text; not case-sensitive, "
                   "literal text, no wildcards. Esc clears."),
        "apply_markup": ("Write this course of action’s S1000D change markup into the target BREX. "
                         "The first Apply asks Allow or Deny, then whether to apply all now or each manually."),
        "compare": ("Layers: Evaluate the included BREX. Iterations: Compare the included issues. "
                    "While a run is in progress this control becomes Stop "
                    "(after a short start delay so a double-click cannot abort the load)."),
        "clear": "Clear the filter and the run logs (findings, load warnings, and apply status). Slots stay loaded.",
        "builtin": "Load the built-in BREX for this layer.",
        "open_editor": "Open the BREX that this finding would change, with the cursor on the finding's line.",
    }

    def accessible_name(self, kind, payload=None):
        """Name a screen reader should use. The detail header always uses the full, unclipped line."""
        if kind == "theme":
            # A name for assistive tech / keyboard focus only; the switch has no mouse-over tooltip.
            return "Switch to light mode" if self.theme == "dark" else "Switch to dark mode"
        if kind == "rules_sheet":
            return "Open loaded BREX rules"
        if kind == "detail_header":
            return self.detail_header_full or ""
        if kind in ("slot_hint", "slot_role"):
            return payload or ""
        if kind in self.TOOLTIPS:
            return self.TOOLTIPS[kind]
        return None

    def tooltip_text(self, kind, payload=None):
        """Full text the tooltip would show, or None when no tooltip is needed."""
        if kind == "theme":
            return None   # the day/night switch never shows a mouse-over tooltip
        if kind == "rules_sheet":
            tip = "Open the loaded BREX rules as a page. The workbook is saved to the reports folder."
            if len(self.included_slots()) < 2:
                tip += " Load at least two layers first."
            return tip
        if kind == "detail_header":
            if self.detail_header_full and self.detail_header_shown != self.detail_header_full:
                return self.detail_header_full
            return None
        if kind in ("slot_hint", "slot_role"):
            return payload or None
        if kind in self.TOOLTIPS:
            return self.TOOLTIPS[kind]
        if kind == "row" and self.doc:
            f = next((x for x in self.doc["findings"] if x["id"] == payload), None)
            if f:
                # One summary sentence is enough for hover; the detail pane holds the full text.
                summary = (f.get("summary") or "").strip()
                if summary:
                    summary = summary.split(". ")[0].rstrip(".") + "."
                return f"{f['id']} · {f['object']}" + (f"\n{summary}" if summary else "")
        return None

    def hide_tooltip(self):
        if getattr(self, "_tip_after", None):
            try:
                self.root.after_cancel(self._tip_after)
            except tk.TclError:
                pass
            self._tip_after = None
        self.canvas.delete("tooltip")
        self._tip_key = None
        self._tip_shown = None

    def show_tooltip(self, txt, at=None, delay=0, key=None):
        """Draw a tooltip. delay 0 is immediate (keyboard focus); 500–600 ms is the usual hover delay.
        The rules button shows its tip from the Ctrl+Shift chord, not from this hover delay.
        Balloon width is the longest wrapped line (Font.measure on a multiline string treats
        newlines as spaces and produced oversized balloons)."""
        if not txt:
            self.hide_tooltip()
            return
        # Same tip already visible: leave it; avoid hide/reshow thrash on every mouse move.
        if key is not None and self._tip_shown == key and self.canvas.find_withtag("tooltip"):
            return
        # Pending the same tip: keep the original timer (do not reset the hover delay).
        if delay and key is not None and self._tip_key == key and getattr(self, "_tip_after", None):
            return
        if getattr(self, "_tip_after", None):
            try:
                self.root.after_cancel(self._tip_after)
            except tk.TclError:
                pass
            self._tip_after = None
        self.canvas.delete("tooltip")
        self._tip_shown = None
        self._tip_key = key
        c = self.canvas
        tip_at = at

        def show():
            self._tip_after = None
            t = self.t
            fnt = self.f("sans", 12)
            pad_x, pad_y = self.s(8), self.s(6)
            # Cap wrap well below the window. Space-free objectPaths used to measure as one huge line,
            # pushing x negative and painting an ink slab over the findings/detail pane (the red-box bug).
            cw = max(self.s(200), c.winfo_width())
            ch = max(self.s(200), c.winfo_height())
            wrap_w = min(self.s(420), max(self.s(160), cw - self.s(48)))
            wrapped = "\n".join(line for ln in txt.split("\n")
                                for line in self._wrap_words(ln, wrap_w, wrap_w, "sans", 12))
            lines = wrapped.split("\n") or [""]
            ls = fnt.metrics("linespace")
            max_lines = max(4, int((ch * 0.40 - 2 * pad_y) / max(ls, 1)))
            if len(lines) > max_lines:
                lines = lines[:max_lines]
                if lines[-1].endswith("…"):
                    pass
                else:
                    lines[-1] = (lines[-1][:-1] + "…") if lines[-1] else "…"
                wrapped = "\n".join(lines)
            tw = max((fnt.measure(line) for line in lines), default=0)
            # Hard cap to wrap width: never let a single overlong measure reopen a full-window balloon.
            box_w = min(tw + 2 * pad_x, wrap_w + 2 * pad_x, cw - self.s(16))
            if tip_at is not None:
                x, y = tip_at[0], tip_at[1]
            else:
                x, y = self.s(12), self.s(18)
            x = min(max(self.s(8), x), max(self.s(8), cw - box_w - self.s(8)))
            th = len(lines) * ls + 2 * pad_y
            if y + th > ch - self.s(8):
                y = max(self.s(8), y - th - self.s(8))
            x, y = round(x), round(y)
            rounded_rect(c, x, y, x + box_w, y + th, self.s(4), fill=t["ink"], outline="", tags="tooltip")
            c.create_text(round(x + pad_x), round(y + pad_y), text=wrapped, font=fnt,
                          fill=t["surface"], anchor="nw", width=round(wrap_w), tags="tooltip")
            c.tag_raise("tooltip")
            self._tip_shown = key

        if delay:
            self._tip_after = self.root.after(delay, show)
        else:
            show()

    def _rules_key_down(self, e):
        name = getattr(e, "keysym", "") or ""
        if name in ("Control_L", "Control_R", "Control"):
            self._rules_ctrl_keys.add(name)
        elif name in ("Shift_L", "Shift_R", "Shift"):
            self._rules_shift_keys.add(name)
        else:
            return
        self._sync_rules_chord()

    def _rules_key_up(self, e):
        name = getattr(e, "keysym", "") or ""
        if name in ("Control_L", "Control_R"):
            self._rules_ctrl_keys.discard(name)
        elif name == "Control":
            self._rules_ctrl_keys.clear()
        elif name in ("Shift_L", "Shift_R"):
            self._rules_shift_keys.discard(name)
        elif name == "Shift":
            self._rules_shift_keys.clear()
        else:
            return
        self._sync_rules_chord()

    def _rules_chord_held(self):
        return bool(self._rules_ctrl_keys) and bool(self._rules_shift_keys)

    def _rules_pointer_on(self):
        return bool(self.hover) and self.hover[0] == "rules_sheet"

    def _sync_rules_chord(self):
        """Show the rules tip while Ctrl and Shift are held on the button.

        The timer starts when the tip appears. Key repeat does not start it again.
        Leaving the button, or releasing either key, hides the tip and clears the timer.
        """
        if self._rules_pointer_on() and self._rules_chord_held():
            if self._rules_armed_at is None:
                self._rules_armed_at = time.monotonic()
                self._show_rules_tip()
            return
        self._clear_rules_chord()

    def _clear_rules_chord(self):
        self._rules_armed_at = None
        key = self._tip_shown or self._tip_key
        if key and key[0] == "rules_sheet":
            self.hide_tooltip()

    def _show_rules_tip(self):
        txt = self.tooltip_text("rules_sheet")
        hit = next((box for box, kind, _payload in self.hits if kind == "rules_sheet"), None)
        at = (hit[0], hit[1]) if hit else None
        self.show_tooltip(txt, at=at, delay=0, key=("rules_sheet", None, txt))

    def _rules_launch_ready(self):
        """The tip is visible and the click falls from 1 second after it appeared until 3 seconds."""
        if self._rules_armed_at is None or not self._rules_pointer_on() or not self._rules_chord_held():
            return False
        if not self.canvas.find_withtag("tooltip"):
            return False
        elapsed = time.monotonic() - self._rules_armed_at
        return RULES_OPEN_AFTER_S <= elapsed < RULES_OPEN_BEFORE_S

    def update_tooltip(self, e, h):
        """Small tooltip after a short hover on controls that carry one (ellipsized detail header)."""
        kind, payload = (h or (None, None))[0], (h or (None, None))[1] if h and len(h) > 1 else None
        txt0 = self.tooltip_text(kind, payload)
        if not txt0:
            self.hide_tooltip()
            return
        if kind == "rules_sheet":
            # Hover does not show this tip. The chord shows it, and a later hide must not clear that tip.
            key = self._tip_shown or self._tip_key
            if not key or key[0] != "rules_sheet":
                self.hide_tooltip()
            return
        elif kind == "detail_header":
            delay = 500
        else:
            delay = 600
        at = (e.x + self.s(12), e.y + self.s(18)) if e is not None else None
        if kind == "detail_header" and self.detail_header_box:
            box = self.detail_header_box
            at = (box[0], box[3] + self.s(4))
        tip_key = (kind, payload if not isinstance(payload, (list, dict)) else id(payload), txt0)
        self.show_tooltip(txt0, at=at, delay=delay, key=tip_key)

    def _tooltip_on_focus(self):
        fid = self.focus_id
        if not fid:
            return
        kind = fid[0]
        if kind in ("detail_header", "detail"):
            txt = self.tooltip_text("detail_header")
            if txt and self.detail_header_box:
                box = self.detail_header_box
                self.show_tooltip(txt, at=(box[0], box[3] + self.s(4)), delay=0)

    def on_split_drag(self, e):
        if self._sb_drag:
            self._apply_sb_drag(e.y)
            self.canvas.configure(cursor="sb_v_double_arrow")
            return
        if not self._split_dragging:
            return
        if isinstance(self._split_dragging, tuple):
            self._drag_column(e.x)
            self.redraw()
            return
        self._apply_split_x(e.x)
        self.canvas.configure(cursor="sb_h_double_arrow")
        self.redraw()

    def on_split_release(self, e):
        if self._sb_drag:
            self._apply_sb_drag(e.y)
            self._sb_drag = None
            h = self.hit_at(e.x, e.y)
            self._sync_sb_hover(h)
            self.canvas.configure(cursor="sb_v_double_arrow" if h and h[0] == "scrollbar" else "")
            return
        if not self._split_dragging:
            return
        if isinstance(self._split_dragging, tuple):
            self._drag_column(e.x)
            self._split_dragging = None
            self.redraw()
            return
        self._apply_split_x(e.x)
        self._split_dragging = None
        still = self.hit_at(e.x, e.y)
        self.canvas.configure(cursor="sb_h_double_arrow" if still and still[0] == "splitter" else "")
        self.redraw()

    def on_double(self, e):
        h = self.hit_at(e.x, e.y)
        if h and h[0] == "coldiv":
            self._split_dragging = None
            self.col_user.get(self.mode, {}).pop(h[1], None)
            self.redraw()
            return "break"
        if not h or h[0] != "splitter":
            return
        self._split_dragging = None
        self.detail_ratio = None
        self.canvas.configure(cursor="sb_h_double_arrow")
        self.redraw()
        return "break"

    def on_click(self, e):
        self.canvas.focus_set()
        h = self.hit_at(e.x, e.y)
        if not h:
            return
        kind, payload = h
        if kind == "coldiv":
            cols = {n: (a, b) for n, a, b in getattr(self, "_last_cols", [])}
            a, b = cols.get(payload, (0, 0))
            self.hide_tooltip()
            self._split_dragging = ("col", payload, e.x, (b - a) / max(self.fonts.scale, 0.01))
            self.canvas.configure(cursor="sb_h_double_arrow")
            return
        if kind == "splitter":
            self.focus_id = ("splitter", None)
            self.hide_tooltip()
            self._split_dragging = True
            self._apply_split_x(e.x)
            self.canvas.configure(cursor="sb_h_double_arrow")
            self.redraw()
            return
        if kind == "scrollbar":
            geom = self._sb_geom.get(payload) or {}
            self._sb_drag = {
                "which": payload,
                "grab": e.y - geom.get("sy", e.y),
                "track_top": geom.get("track_top", e.y),
                "track_h": geom.get("track_h", 1),
                "thumb_h": geom.get("thumb_h", 1),
                "max_scroll": geom.get("max_scroll", 0),
            }
            self._sb_target["table"] = 1.0 if payload == "table" else 0.0
            self._sb_target["detail"] = 1.0 if payload == "detail" else 0.0
            self._kick_sb_anim()
            self.canvas.configure(cursor="sb_v_double_arrow")
            return
        if (kind, payload) in self.focus_order or kind in ("row", "table", "detail"):
            if kind == "row":
                self.focus_id = ("table", None)
            elif kind in ("table", "detail"):
                self.focus_id = (kind, None)
            else:
                self.focus_id = (kind, payload)
        self.activate(kind, payload)

    def activate(self, kind, payload=None):
        if kind == "theme":
            self.toggle_theme()
            return
        if kind == "mode":
            self.set_mode(payload)
        elif kind == "browse":
            self.browse(payload)
        elif kind == "builtin":
            b = builtin_brex() if payload == "L1" else demo_brex(payload)
            if b:
                self.load_slot(payload, b)
        elif kind == "include":
            sl = self.slots[payload]
            if sl.layer is not None:
                sl.included = not sl.included
                self.reset_results()
        elif kind == "chip":
            self.category = payload
            self.ensure_selection()
        elif kind == "pair":
            self.pair = payload
            self.ensure_selection()
        elif kind == "groupby":
            self.group_by = payload
        elif kind == "filter":
            self.focus_filter()
            return
        elif kind == "clear":
            self.clear_filter_and_logs()
        elif kind == "clear_filter":
            self.contains = ""
        elif kind == "export":
            self.open_export()
            return
        elif kind == "rules_sheet":
            if self._rules_launch_ready():
                self.open_rules_sheet()
            return
        elif kind == "compare":
            self.compare()
            return
        elif kind == "row":
            self.selected = payload
        elif kind == "lw_toggle":
            self.lw_expanded = not self.lw_expanded
        elif kind == "fix_toggle":
            ex = getattr(self, "fix_expanded", None)
            if ex is None:
                ex = self.fix_expanded = set()
            if payload in ex:
                ex.discard(payload)
            else:
                ex.add(payload)
        elif kind == "markup_toggle":
            f = self.selected_finding()
            multi = f and len(f["coa"]) >= 2
            default_open = bool(f and ((f["coa"][payload[1]].get("recommended") and multi) or len(f["coa"]) == 1))
            self.markup_open[payload] = not self.markup_open.get(payload, default_open)
        elif kind == "copy_xml":
            f = self.selected_finding()
            cm = f["coa"][payload[1]].get("change_markup") or {}
            self.copy(cm.get("markup_snippet") or "")
        elif kind == "apply_markup":
            self.apply_markup_coa(payload)
            return
        elif kind == "copy_path":
            sl = self.slots[payload]
            self.copy(os.path.abspath(sl.layer.path) if sl.layer else "")
        elif kind == "copy_both":
            f = self.selected_finding()
            xd = f.get("xpath_diff") or {}
            self.copy(f"{xd.get('a', '')}\n{xd.get('b', '')}")
        elif kind == "excerpt_tab":
            self.excerpt_tab = getattr(self, "excerpt_tab", {})
            self.excerpt_tab[payload[0]] = payload[1]
        elif kind == "open_editor":
            self.open_in_editor(payload)
            self.redraw()
            return
        elif kind == "toggle":
            self.options[payload] = not self.options[payload]
        self.redraw()

    def copy(self, s):
        self.root.clipboard_clear()
        self.root.clipboard_append(s or "")

    def program_layer_for_standards(self):
        """Program BREX layer that defines referential id patterns (L2 in Layers mode)."""
        if self.mode == "layers":
            sl = self.slots.get("L2")
            if sl and sl.layer:
                return sl.layer
            return None
        for k in ("B", "A", "C"):
            sl = self.slots.get(k)
            if sl and sl.layer:
                return sl.layer
        return None

    def apply_authorized(self):
        """True while a prior Allow is still within the 30-minute window."""
        until = self.apply_auth_until
        return until is not None and time.time() < until

    def ensure_apply_auth(self):
        """Prompt once when Apply is not authorized.

        First dialog: Deny / Allow. Allow opens a follow-on scope dialog (apply all now vs manually).
        Authorization lasts 30 minutes or until the GUI closes.
        """
        if self.apply_authorized():
            return True
        from .gui_dialogs import ask_allow_deny, ask_apply_scope
        ok = ask_allow_deny(
            self,
            "Allow BREX changes?",
            "ABLE can write S1000D change markup into your BREX data modules for this evaluation "
            "session. Allow authorizes applies for 30 minutes or until you close the app. "
            "Deny leaves your files unchanged.",
        )
        if ok is not True:
            self.apply_auth_until = None
            self.apply_mode = None
            return False
        scope = ask_apply_scope(self)
        if scope not in ("all", "manual"):
            self.apply_auth_until = None
            self.apply_mode = None
            return False
        self.apply_auth_until = time.time() + APPLY_AUTH_SECONDS
        self.apply_mode = scope
        return True

    def clear_filter_and_logs(self):
        """Toolbar Clear: reset the filter box and clear run logs / results (slots stay loaded)."""
        self.contains = ""
        self.category = "all"
        self.pair = "all"
        if getattr(self, "filter_var", None) is not None:
            self._filter_sync = True
            try:
                self.filter_var.set("")
            finally:
                self._filter_sync = False
        self.load_warnings = []
        self.apply_status = ""
        self.apply_status_key = None
        self.problems = []
        self.doc = None
        self.state = "empty"
        self.stopped = None
        self.selected = None
        self.exported = []
        self.applied_coas = set()
        self._apply_line_shift = {}
        self.lw_expanded = False
        self.open_note = ""
        self._open_note_for = None
        # Apply auth is time-based; Clear does not revoke it.

    def apply_markup_coa(self, key):
        """Drill into a finding COA and write its BREX change markup into the target DM.

        First Apply prompts Allow/Deny, then apply-all vs manual. Compare does not ask.
        """
        fresh = not self.apply_authorized()
        if not self.ensure_apply_auth():
            self.apply_status_key = key
            self.apply_status = "Apply cancelled — change markup was not written."
            self.redraw()
            return

        if fresh and self.apply_mode == "all":
            # Batch once at grant time; later Applies in the same auth window are manual.
            self.apply_mode = "manual"
            self._apply_all_markups(status_key=key)
            return

        self._apply_one_markup(key)

    def _iter_applyable_coa_keys(self, recommended_only=False):
        """Yield (finding_id, coa_index) for COAs that still have writable change markup.

        recommended_only keeps the recommended course when a finding has several, and the
        only course when none is flagged recommended.
        """
        for f in (self.doc or {}).get("findings") or []:
            coas = f.get("coa") or []
            has_rec = any(c.get("recommended") for c in coas)
            for ci, coa in enumerate(coas):
                if recommended_only and has_rec and not coa.get("recommended"):
                    continue
                key = (f["id"], ci)
                if key in self.applied_coas:
                    continue
                cm = coa.get("change_markup") or {}
                if cm.get("markup_snippet"):
                    yield key, f, ci, coa

    def _coa_open_line(self, finding, coa):
        """Open-at line of the rule this course of action writes."""
        from .open_at import focus_line, markup_rule
        rule = markup_rule(finding, coa)
        return focus_line(rule) if rule else 0

    def _apply_all_markups(self, status_key=None):
        """Apply each recommended correction, highest Open-at line first.

        Each write takes the next rfu-NNNN after the last id already in that target file
        and puts that id on the line the correction changes.
        """
        rows = []
        for key, f, ci, coa in self._iter_applyable_coa_keys(recommended_only=True):
            rows.append((self._coa_open_line(f, coa), f.get("id") or "", key, f, ci, coa))
        rows.sort(key=lambda r: (r[0], r[1]), reverse=True)
        keys = [(r[2], r[3], r[4], r[5]) for r in rows]
        if not keys:
            self.apply_status_key = status_key
            self.apply_status = "No change markup left to apply. Select Evaluate if you need another round."
            self.redraw()
            return
        ok = fail = 0
        last_msg = ""
        for key, _f, _ci, _coa in keys:
            msg = self._apply_one_markup(key, redraw=False)
            if msg and msg.startswith("Applied "):
                ok += 1
            else:
                fail += 1
            if msg:
                last_msg = msg
        self.apply_status_key = status_key or (keys[0][0] if keys else None)
        if ok and not fail:
            self.apply_status = (
                f"Applied {ok} correction{'s' if ok != 1 else ''}. "
                "Select Evaluate to re-evaluate — another round may still be needed."
            )
        elif ok:
            self.apply_status = (
                f"Applied {ok}, {fail} skipped or failed. "
                "Select Evaluate to re-evaluate — another round may still be needed."
            )
        else:
            self.apply_status = last_msg or "No corrections were applied."
        self.redraw()

    def _apply_one_markup(self, key, redraw=True):
        """Write one COA’s change markup. Returns the status message (or None if nothing to do)."""
        from .brex_apply import ApplyError, apply_change_markup, resolve_target_path

        def _status(msg):
            self.apply_status_key = key
            self.apply_status = msg
            return msg

        fid, ci = key
        f = self.selected_finding()
        if not f or f.get("id") != fid:
            f = next((x for x in (self.doc or {}).get("findings") or [] if x["id"] == fid), None)
        if not f or ci >= len(f.get("coa") or []):
            return None
        if key in self.applied_coas:
            return None
        coa = f["coa"][ci]
        cm = coa.get("change_markup") or {}
        if not cm.get("markup_snippet"):
            msg = _status("This course of action has no change markup to apply.")
            if redraw:
                self.redraw()
            return msg
        try:
            path, layer_name = resolve_target_path(f, cm, slots=self.slots, layer_objs=self.layer_objs)
        except ApplyError as e:
            msg = _status(e.message)
            if redraw:
                self.redraw()
            return msg

        try:
            from .brex_apply import shift_line, target_rule_info
            abs_path = os.path.abspath(path)
            events = list(self._apply_line_shift.get(abs_path, []))
            info = target_rule_info(f, cm) or {}
            try:
                source = int(info.get("source_line") or 0)
            except (TypeError, ValueError):
                source = 0
            # This finding only. A file-wide total would move a line that sits above the edit.
            shift = (shift_line(source, events) - source) if source else 0
            result = apply_change_markup(path, cm, finding=f, backup=True,
                                         program_layer=self.program_layer_for_standards(),
                                         line_shift=shift)
            self._record_apply_shifts(os.path.abspath(result["path"]), result.get("line_events"))
        except ApplyError as e:
            msg = _status(e.message)
            if redraw:
                self.redraw()
            return msg

        self.applied_coas.add(key)
        # Reload the edited slot so excerpts and a follow-up Compare see the new markup.
        slot_key = layer_name if layer_name in self.slots else None
        if slot_key is None:
            for k, sl in self.slots.items():
                if sl.path and os.path.abspath(sl.path) == os.path.abspath(result["path"]):
                    slot_key = k
                    break
        if slot_key:
            sl = self.slots[slot_key]
            try:
                sl.layer = loader.load_layer(slot_key, result["path"])
                sl.path = result["path"]
                sl.error = None
                if self.layer_objs is not None:
                    self.layer_objs[slot_key] = sl.layer
            except loader.InputError as e:
                msg = _status(e.message)
                if redraw:
                    self.redraw()
                return msg

        msg = _status(
            f"Applied {result['rfu_id']} to {os.path.basename(result['path'])}. "
            "Select Evaluate to re-evaluate."
        )
        if redraw:
            self.redraw()
        return msg

    def open_in_editor(self, payload):
        from .open_at import debug_log, focus_line, launch_file
        f = self.selected_finding()
        if isinstance(payload, (tuple, list)) and payload:
            layer = payload[0]
            try:
                line = int(payload[1] if len(payload) > 1 else 0)
            except (TypeError, ValueError):
                line = 0
        else:
            layer = payload
            line = 0
        if not line and f:
            rule = next((r for r in f.get("rules") or [] if r.get("layer") == layer), None)
            line = focus_line(rule)
        sl = self.slots.get(layer)
        # #region agent log
        debug_log("gui.py:open_in_editor", "click open", {
            "payload": list(payload) if isinstance(payload, (tuple, list)) else payload,
            "layer": layer, "line": line, "finding": None if not f else f.get("id"),
            "hasSlot": bool(sl and sl.layer),
            "path": (os.path.abspath(sl.layer.path) if sl and sl.layer else ""),
        }, "H2")
        # #endregion
        if not sl or not sl.layer:
            return
        p = os.path.abspath(sl.layer.path)
        if line:
            from .brex_apply import shift_line
            line = shift_line(line, self._apply_line_shift.get(p, ()))
        self.open_note = launch_file(p, line)
        self._open_note_for = f["id"] if f else None

    # ------------------------------------------------------------------ slots actions
    def browse(self, k):
        try:
            was_topmost = bool(self.root.attributes("-topmost"))
        except tk.TclError:
            was_topmost = False
        try:
            self.root.attributes("-topmost", True)
            self.root.lift()
            p = filedialog.askopenfilename(parent=self.root, title=f"Select the {LAYER_NAMES[k]} BREX data module",
                                           filetypes=[("BREX data module", "*.xml *.XML"), ("All files", "*.*")])
        finally:
            try:
                self.root.attributes("-topmost", was_topmost)
            except tk.TclError:
                pass
        if p:
            self.load_slot(k, p)

    def browse_focused_slot(self):
        if self.focus_id and self.focus_id[0] in ("slot", "browse", "include") and self.focus_id[1]:
            self.browse(self.focus_id[1])
        else:
            for k in self.slot_keys():
                if self.slots[k].layer is None:
                    self.browse(k)
                    return
            self.browse(self.slot_keys()[0])

    def load_slot(self, k, path):
        sl = self.slots[k]
        sl.path = path
        sl.error = None
        # Evaluation (L1–L3 / project BREX) and every iteration slot: unwrap / de-indent on load.
        try:
            from .brex_normalize import normalize_brex_file, NormalizeError
            normalize_brex_file(path)
        except NormalizeError:
            # Leave bytes untouched when normalize cannot produce well-formed XML; load reports the fault.
            pass
        except OSError:
            pass
        try:
            sl.layer = loader.load_layer(k, path)
            sl.included = True
        except loader.InputError as e:
            sl.layer = None
            sl.error = (e.code, e.message)
        self.reset_results()

    def reset_results(self):
        self.doc = None
        self.state = "empty"
        self.problems = []
        self.stopped = None
        self.selected = None
        self.exported = []
        self.applied_coas = set()
        self._apply_line_shift = {}
        self.apply_status = ""
        self.apply_status_key = None
        self.load_warnings = []
        # Keep apply_auth_until: authorization is time-based until GUI close, not per Compare.
        self.redraw()

    def set_mode(self, mode):
        if mode == self.mode:
            return
        self.mode = mode
        self.group_by = "none" if mode == "iterations" else "category"
        self.category = "all"
        self.pair = "all"
        self.contains = ""
        self.reset_results()

    # ------------------------------------------------------------------ compare
    def compare(self):
        if self.state == "running":
            # Double-click on Evaluate used to arm Stop immediately and abort during BREX load (0 of N pairs).
            if time.time() < getattr(self, "_stop_arm_at", 0):
                return
            self.stop_requested = True
            return
        self.problems = []
        for k in self.slot_keys():
            sl = self.slots[k]
            if sl.error:
                self.problems.append(self._problem(k, sl))
        if self.problems:
            self.state = "problems"
            self.doc = None
            self.redraw()
            return
        inc = self.included_slots()
        if len(inc) < 2:
            return
        # Evaluate runs without a permission prompt; Apply asks once (30 min / until close).
        self._start_compare({s.name: s.path for s in inc})

    def _start_compare(self, files):
        self.state = "running"
        self.stop_requested = False
        self._stop_arm_at = time.time() + STOP_ARM_SECONDS
        self.applied_coas = set()
        self._apply_line_shift = {}
        self.apply_status = ""
        self.apply_status_key = None
        # Drop prior results immediately so the UI cannot look idle or stuck on the last run.
        self.doc = None
        self.stats = None
        self.layer_objs = None
        self.selected = None
        self.stopped = None
        self.load_warnings = []
        self.table_scroll = 0
        self.detail_scroll = 0
        self._compare_t0 = time.time()
        self._running_paint_at = 0.0
        # Shared with the worker thread (simple dict; GUI only reads phase for status text).
        self._compare_progress = {"phase": "loading"}
        self.redraw()
        # Flush Loading… / Starting… before the worker runs; otherwise Tk may not paint until results arrive.
        try:
            self.root.update_idletasks()
            self.canvas.update_idletasks()
        except tk.TclError:
            pass
        result = {}
        progress = self._compare_progress

        def work():
            try:
                if self.mode == "iterations":
                    result["ok"] = run_iterations(files, normalize=self.options["normalize"],
                                                  per_context=self.options["per_context"],
                                                  stop=lambda: self.stop_requested,
                                                  progress=progress)
                else:
                    result["ok"] = run_layers(files, normalize=self.options["normalize"],
                                              per_context=self.options["per_context"],
                                              stop=lambda: self.stop_requested,
                                              progress=progress)
            except Stopped as e:
                result["stopped"] = e.args[0] if e.args else dict(done=0, total=0)
            except RunError as e:
                result["err"] = e
            except Exception as e:  # internal
                result["err"] = RunError("ABLE-E070", f"error: internal error: {e}", 70)

        th = threading.Thread(target=work, daemon=True)
        th.start()
        self._poll(th, result)

    def _poll(self, th, result):
        release_closed_fonts()
        if th.is_alive():
            now = time.time()
            # Refresh Evaluating… elapsed about once per second (not every poll — avoids churn).
            if now - getattr(self, "_running_paint_at", 0) >= 1.0:
                self._running_paint_at = now
                self.redraw()
            self.root.after(50, lambda: self._poll(th, result))
            return
        if "stopped" in result or self.stop_requested:
            info = result.get("stopped") or dict(done=0, total=0)
            self.state = "stopped"
            self.stopped = dict(elapsed=f"{time.time() - self._compare_t0:.1f} s", done=info.get("done", 0),
                                total=info.get("total", 0))
            self.doc = None
            self.redraw()
            return
        if "err" in result:
            e = result["err"]
            self.problems = [dict(layer="", problem=e.message, where="", todo="Check the input files and try again.")]
            self.state = "problems"
            self.doc = None
        else:
            doc, warns, stats, layers = result["ok"]
            self.doc, self.load_warnings, self.stats, self.layer_objs = doc, warns, stats, layers
            self.state = "results"
            self.selected = doc["findings"][0]["id"] if doc["findings"] else None
            self.detail_scroll = 0
            self.detail_content_h = 0
        self.redraw()

    def _problem(self, k, sl):
        code, msg = sl.error
        m = msg.replace(f"error: {k}: ", "")
        todo = {"ABLE-E001": "Check the file path, then select the file again.",
                "ABLE-E002": "Close the open element, save, then select Evaluate again.",
                "ABLE-E003": f"Use the Issue 4.1 {LAYER_ROLES.get(k, 'BREX')}, or convert it first.",
                "ABLE-E004": "Select an S1000D BREX data module (info code 022)."}.get(code, "")
        where = {"ABLE-E002": m.split("at ")[-1] if " at " in m else "",
                 "ABLE-E003": "dmodule/@xsi:noNamespaceSchemaLocation"}.get(code, os.path.basename(sl.path or ""))
        return dict(layer=f"{LAYER_NAMES[k]} · {LAYER_ROLES.get(k, ITER_ROLES.get(k, ''))}", problem=m[:1].upper() + m[1:],
                    where=where, todo=todo)

    # ------------------------------------------------------------------ filter and selection
    def ensure_selection(self):
        vis = self.visible()
        if not any(f["id"] == self.selected for f in vis):
            self.selected = vis[0]["id"] if vis else None
        self.detail_scroll = 0

    def move_selection(self, delta=None, to=None):
        vis = self.visible()
        if not vis:
            return
        ids = [f["id"] for f in vis]
        i = ids.index(self.selected) if self.selected in ids else 0
        if to == "home":
            i = 0
        elif to == "end":
            i = len(ids) - 1
        elif delta:
            i = min(max(0, i + delta), len(ids) - 1)
        self.selected = ids[i]
        self.detail_scroll = 0
        self.scroll_row_into_view(ids[i])
        self.redraw()

    def scroll_row_into_view(self, fid):
        if not hasattr(self, "table_rows_geom") or not hasattr(self, "table_box"):
            return
        x1, y1, x2, y2 = self.table_box
        for rid, top, bot in self.table_rows_geom:
            if rid == fid:
                if top < y1 + self.s(64):
                    self.table_scroll -= (y1 + self.s(64) - top)
                elif bot > y2 - self.s(32):
                    self.table_scroll += bot - (y2 - self.s(32))

    # ------------------------------------------------------------------ keyboard
    def move_focus(self, d):
        order = self.focus_order
        if not order:
            return "break"
        if self.focus_id in order:
            i = (order.index(self.focus_id) + d) % len(order)
        else:
            i = 0 if d > 0 else len(order) - 1
        self.focus_id = order[i]
        if self.focus_id == ("filter", None):
            self.focus_filter()
            return "break"
        if self._filter_focused:
            self._filter_focused = False
            self.canvas.focus_set()
        self.redraw()
        self._tooltip_on_focus()
        return "break"

    def normalize_focus_order(self):
        """HANDOFF section 6 tab order. Each segment (mode, chips, Pair, Group by) is one tab stop with a roving
        selection; toolbar actions run Clear, Export, Compare; Pair comes before Group by."""
        seen = set()
        order = []
        roving = {"mode": self.mode, "chip": self.category, "pair": self.pair, "groupby": self.group_by}
        groups = {}
        for o in self.focus_order:
            if o[0] in roving:
                groups.setdefault(o[0], []).append(o)
        for o in self.focus_order:
            if o[0] in roving:
                if o[0] in seen:
                    continue
                seen.add(o[0])
                sel = (o[0], roving[o[0]])
                if self.focus_id and self.focus_id[0] == o[0] and self.focus_id in groups[o[0]]:
                    sel = self.focus_id
                elif sel not in groups[o[0]]:
                    sel = groups[o[0]][0]
                order.append(sel)
            else:
                order.append(o)
        def move_before(a, b):
            if a in order and b in order and order.index(a) > order.index(b):
                order.remove(a)
                order.insert(order.index(b), a)
        acts = [o for o in order if o[0] in ("clear", "export", "compare")]
        if len(acts) == 3:
            want = sorted(acts, key=lambda o: ["clear", "export", "compare"].index(o[0]))
            idx = [i for i, o in enumerate(order) if o[0] in ("clear", "export", "compare")]
            for i, o in zip(idx, want):
                order[i] = o
        pairs = [o for o in order if o[0] == "pair"]
        gbs = [o for o in order if o[0] == "groupby"]
        if pairs and gbs and order.index(pairs[0]) > order.index(gbs[0]):
            for g in gbs:
                order.remove(g)
            i = order.index(pairs[0]) + 1
            order[i:i] = gbs
        self.focus_order = order

    REGIONS = ["slot", "toolbar", "table", "detail", "footer"]

    def cycle_region(self):
        cur = None
        if self.focus_id:
            k = self.focus_id[0]
            cur = {"slot": "slot", "browse": "slot", "include": "slot", "builtin": "slot", "chip": "toolbar",
                   "filter": "toolbar", "clear": "toolbar", "export": "toolbar", "compare": "toolbar", "table": "table",
                   "detail": "detail", "splitter": "table", "toggle": "footer", "rules_sheet": "footer"}.get(k)
        i = (self.REGIONS.index(cur) + 1) % len(self.REGIONS) if cur in self.REGIONS else 0
        for j in range(len(self.REGIONS)):
            reg = self.REGIONS[(i + j) % len(self.REGIONS)]
            if reg in ("table", "detail") and self.doc:
                self.focus_id = (reg, None)
                break
            cand = [o for o in self.focus_order if self._region_of(o[0]) == reg]
            if cand:
                self.focus_id = cand[0]
                break
        self.redraw()
        return "break"

    @staticmethod
    def _region_of(kind):
        return {"slot": "slot", "browse": "slot", "include": "slot", "builtin": "slot", "chip": "toolbar",
                "filter": "toolbar", "clear": "toolbar", "export": "toolbar", "compare": "toolbar", "table": "table",
                "detail": "detail", "splitter": "table", "toggle": "footer", "rules_sheet": "footer"}.get(kind)

    def on_key(self, e):
        if self.filter_entry is not None and getattr(e, "widget", None) is self.filter_entry:
            return None       # typing in the filter field: keys belong to the field
        ks = e.keysym
        fid = self.focus_id
        k = fid[0] if fid else None
        if k in ("chip", "pair", "groupby", "mode") and ks in ("Left", "Right", "Home", "End"):
            group = [o for o in self.focus_order if o[0] == k]
            keys = [o[1] for o in group]
            cur = keys.index(fid[1]) if fid[1] in keys else 0
            if ks == "Home":
                cur = 0
            elif ks == "End":
                cur = len(keys) - 1
            else:
                cur = (cur + (1 if ks == "Right" else -1)) % len(keys)
            self.focus_id = (k, keys[cur])
            self.activate(k, keys[cur])
            return "break"
        if k == "splitter":
            if ks in ("Left", "Right"):
                self._nudge_split(-1 if ks == "Left" else 1)
                self.redraw()
            return "break"
        if k == "table":
            if ks in ("Up", "Down"):
                self.move_selection(-1 if ks == "Up" else 1)
            elif ks in ("Prior", "Next"):
                self.move_selection(-5 if ks == "Prior" else 5)
            elif ks == "Home":
                self.move_selection(to="home")
            elif ks == "End":
                self.move_selection(to="end")
            elif ks == "Return":
                self.focus_id = ("detail", None)
                self.redraw()
            return "break"
        if k == "detail":
            step = {"Up": -40, "Down": 40}.get(ks)
            if step:
                self.detail_scroll = max(0, self.detail_scroll + self.s(step))
            elif ks in ("Prior", "Next", "space"):
                page = (self.detail_box[3] - self.detail_box[1]) - self.s(60) if hasattr(self, "detail_box") else 400
                self.detail_scroll = max(0, self.detail_scroll + (page if ks != "Prior" else -page))
            elif ks == "Home":
                self.detail_scroll = 0
            elif ks == "End":
                self.detail_scroll = 10 ** 6
            elif ks == "Escape":
                self.focus_id = ("table", None)
            self.redraw()
            return "break"
        if ks in ("Return", "space") and fid:
            if fid in self.focus_order:
                self.activate(fid[0], fid[1])
            return "break"
        return None

    def on_wheel(self, e, direction=None):
        d = direction if direction is not None else (1 if e.delta > 0 else -1)
        self.hide_tooltip()
        if hasattr(self, "detail_box"):
            x1, y1, x2, y2 = self.detail_box
            if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                self.detail_scroll = max(0, self.detail_scroll - d * self.s(40))
                self._schedule_wheel_redraw()
                return
        self.table_scroll = max(0, self.table_scroll - d * self.s(40))
        self._schedule_wheel_redraw()

    def _schedule_wheel_redraw(self):
        """Coalesce bursty wheel events so scroll does not stack full-canvas redraws."""
        self._wheel_dirty = True
        if getattr(self, "_wheel_after", None):
            return
        self._wheel_after = self.root.after(16, self._flush_wheel_redraw)

    def _flush_wheel_redraw(self):
        self._wheel_after = None
        if not getattr(self, "_wheel_dirty", False):
            return
        self._wheel_dirty = False
        self.redraw()

    def on_escape(self):
        self.hide_tooltip()
        if self.state == "running" and time.time() >= getattr(self, "_stop_arm_at", 0):
            self.stop_requested = True

    # ------------------------------------------------------------------ dialogs
    def open_filter(self):
        """Ctrl+F: put the cursor in the Filter findings field (filtering is typed inline; there is no dialog)."""
        self.focus_filter()

    def _filter_widget(self):
        if self.filter_entry is None:
            self.filter_var = tk.StringVar(master=self.root, value=self.contains)
            e = tk.Entry(self.canvas, textvariable=self.filter_var, relief="flat", bd=0, highlightthickness=0)
            self.filter_var.trace_add("write", self._filter_changed)
            e.bind("<Escape>", self._filter_escape)
            e.bind("<FocusIn>", self._filter_focus_in)
            e.bind("<FocusOut>", self._filter_focus_out)
            e.bind("<Tab>", lambda ev: self.move_focus(1))
            e.bind("<Shift-Tab>", lambda ev: self.move_focus(-1))
            e.bind("<ISO_Left_Tab>", lambda ev: self.move_focus(-1))
            e.bind("<Return>", lambda ev: (self._filter_apply(), "break")[1])
            e.bind("<Down>", lambda ev: (self._filter_to_table(), "break")[1])
            self.filter_entry = e
        return self.filter_entry

    def focus_filter(self):
        if not self.doc:
            return
        e = self._filter_widget()
        self.focus_id = ("filter", None)
        self._filter_focused = True
        self.redraw()
        e.focus_set()
        e.icursor("end")

    def _filter_focus_in(self, ev=None):
        if not self._filter_focused:
            self._filter_focused = True
            self.focus_id = ("filter", None)
            self.root.after_idle(self.redraw)

    def _filter_focus_out(self, ev=None):
        if self._filter_focused:
            self._filter_focused = False
            self.root.after_idle(self.redraw)

    def _filter_changed(self, *a):
        if self._filter_sync:
            return
        if self._filter_after:
            self.root.after_cancel(self._filter_after)
        self._filter_after = self.root.after(120, self._filter_apply)

    def _filter_apply(self):
        if self._filter_after:
            self.root.after_cancel(self._filter_after)
        self._filter_after = None
        if self.filter_entry is None:
            return
        v = self.filter_var.get()
        if v != self.contains:
            self.contains = v
            self.table_scroll = 0
            self.ensure_selection()
            self.redraw()

    def _filter_escape(self, ev=None):
        if self.filter_var.get():
            self._filter_sync = True
            self.filter_var.set("")
            self._filter_sync = False
            self.contains = ""
            self.ensure_selection()
            self.redraw()
        else:
            self._filter_focused = False
            self.canvas.focus_set()
            self.redraw()
        return "break"

    def _filter_to_table(self):
        self._filter_apply()
        self._filter_focused = False
        self.focus_id = ("table", None)
        self.canvas.focus_set()
        self.redraw()

    def open_export(self):
        if self.state not in ("results", "stopped") or not self.doc:
            return
        from .gui_dialogs import ExportDialog
        ExportDialog(self)

    def _rules_doc_if_current(self):
        """The on-screen Layers result when it still matches the included files and Matching options."""
        doc = self.doc
        if not doc or self.mode != "layers" or self.state != "results":
            return None
        run = doc.get("run") or {}
        if run.get("mode") != "layers":
            return None
        opts = run.get("options") or {}
        if bool(opts.get("normalize_xpath")) != bool(self.options.get("normalize")):
            return None
        if bool(opts.get("per_rules_context")) != bool(self.options.get("per_context")):
            return None
        inc = {s.name: s.layer for s in self.included_slots() if s.layer is not None}
        recorded = {}
        for layer in run.get("layers") or []:
            name = layer.get("layer")
            if name:
                recorded[name] = layer
        if set(inc) != set(recorded):
            return None
        for name, layer in inc.items():
            rec = recorded[name]
            if rec.get("sha256") != getattr(layer, "sha256", None):
                return None
            if os.path.abspath(rec.get("file") or "") != os.path.abspath(getattr(layer, "path", "") or ""):
                return None
        return doc

    def _rules_out_dir(self):
        return reports_dir()

    def _write_and_open_rules(self, doc, layer_objs=None):
        """Write the rules HTML and the workbook in the reports folder. Open the page.

        Excel is not started. Findings on screen stay as they are.
        """
        out_dir = self._rules_out_dir()
        os.makedirs(out_dir, exist_ok=True)
        pdf_post = pdf_token = None
        if os.environ.get("ABLE_PDF_SERVER", "1") != "0":
            from .reports.pdf_server import register_directory
            port, pdf_token = register_directory(out_dir)
            pdf_post = f"http://127.0.0.1:{port}/pdf"
        html_path = os.path.join(out_dir, rules_sheet_name(doc))
        xlsx_path = os.path.join(out_dir, rules_xlsx_name(doc))
        with open(html_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(build_rules_html(doc, pdf_post=pdf_post, pdf_token=pdf_token, theme=getattr(self, "theme", "light")))
        with open(xlsx_path, "wb") as fh:
            fh.write(rules_workbook_bytes(doc, layer_objs=layer_objs))
        from .reports.pdf_print import save_html_pdf
        save_html_pdf(html_path)
        open_reports([html_path])
        return html_path

    def open_rules_sheet(self):
        """Open a reader-friendly copy of the loaded BREX rules. Leaves Evaluate's state alone."""
        if self.mode != "layers" or self.state == "running" or self._rules_sheet_busy:
            return
        if len(self.included_slots()) < 2:
            return
        doc = self._rules_doc_if_current()
        if doc is not None:
            try:
                self._write_and_open_rules(doc, self.layer_objs)
            except OSError:
                return
            return
        files = {s.name: s.path for s in self.included_slots()}
        normalize = self.options["normalize"]
        per_context = self.options["per_context"]
        result = {}

        def work():
            try:
                result["ok"] = run_layers(files, normalize=normalize, per_context=per_context)
            except RunError as e:
                result["err"] = e
            except Exception as e:  # noqa: BLE001 - keep the window as it is
                result["err"] = e

        self._rules_sheet_busy = True
        th = threading.Thread(target=work, daemon=True)
        th.start()
        self._poll_rules_sheet(th, result)

    def _poll_rules_sheet(self, th, result):
        self._rules_sheet_after = None
        try:
            alive = bool(self.root.winfo_exists())
        except tk.TclError:
            alive = False
        if not alive:
            self._rules_sheet_busy = False
            return
        if th.is_alive():
            self._rules_sheet_after = self.root.after(50, lambda: self._poll_rules_sheet(th, result))
            return
        self._rules_sheet_busy = False
        if "ok" not in result:
            return
        try:
            self._write_and_open_rules(result["ok"][0], result["ok"][3])
        except (OSError, tk.TclError):
            return
