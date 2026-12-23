"""GUI checks under a display (xvfb-run -a python -B -m unittest discover -s tests). Skipped without a display."""
import os
import sys
import time
import glob
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
os.environ["ABLE_WRITE_PDF"] = "0"
os.environ["ABLE_PDF_SERVER"] = "0"
os.environ["ABLE_EXPORT_LAUNCH"] = "0"
AK = APP / "tests" / "fixtures" / "answer-key"
IT = APP / "tests" / "fixtures" / "iterations"

try:
    import tkinter as tk
    _root = tk.Tk()
    _root.withdraw()
    HAVE_DISPLAY = True
except Exception:  # noqa: BLE001
    HAVE_DISPLAY = False
    _root = None


def settle(app, seconds=15):
    """Wait until a compare leaves the running state. The cap is wall-clock, not a fixed tick count,
    so a slow machine can finish and a fast one still returns on the first idle update."""
    deadline = time.time() + seconds
    while time.time() < deadline:
        _root.update()
        if app.state != "running":
            break
        time.sleep(0.05)
    _root.update()


def press_ctrl(widget, keysym):
    """Ctrl+key. event_generate('<Control-f>') does not set the Control modifier on Windows,
    so the window binding never runs and the filter field stays uncreated."""
    widget.event_generate("<KeyPress>", keysym=keysym, state=0x4)


def hold_rules_chord(app, elapsed=None):
    """Pointer on the rules button with Ctrl and Shift held. elapsed backdates the tip timer.

    A real pointer move or canvas leave on the desktop would clear that hover before the
    click. The chord checks keep the canvas from seeing those events until the window closes.
    """
    if not getattr(app, "_rules_test_pinned", False):
        app.canvas.unbind("<Motion>")
        app.canvas.unbind("<Leave>")
        app._rules_test_pinned = True
    app.hover = ("rules_sheet", None)
    app._rules_ctrl_keys.add("Control_L")
    app._rules_shift_keys.add("Shift_L")
    app._rules_armed_at = None
    app._sync_rules_chord()
    if elapsed is not None:
        app._rules_armed_at = time.monotonic() - elapsed
    app.root.update()


def compare_granted(app, allow=True):
    """Run Compare (no evaluation prompt). allow is kept for older call sites and ignored."""
    del allow
    app.compare()
    settle(app)


@unittest.skipUnless(HAVE_DISPLAY, "no display")
class Gui(unittest.TestCase):
    def setUp(self):
        from able.gui import AbleApp
        self.win = tk.Toplevel(_root)
        self.win.geometry("1440x900+0+0")
        self.app = AbleApp(self.win, theme="light")
        self.win.update()

    def tearDown(self):
        a = getattr(self, "app", None)
        if a is not None:
            a.hide_tooltip()
            for name in ("_theme_after", "_switch_idle_after", "_sb_after", "_filter_after",
                         "_tip_after", "_wheel_after", "_rules_sheet_after"):
                token = getattr(a, name, None)
                if token:
                    try:
                        a.root.after_cancel(token)
                    except tk.TclError:
                        pass
                    setattr(a, name, None)
            if getattr(a, "_rules_test_pinned", False):
                try:
                    a.canvas.bind("<Motion>", a.on_motion)
                    a.canvas.bind("<Leave>", a._on_canvas_leave)
                except tk.TclError:
                    pass
                a._rules_test_pinned = False
            # Drop PhotoImage refs on the main thread before destroy (avoids Tcl lock stalls in later compares).
            getattr(a, "_art", {}).clear()
            from able.theme import release_closed_fonts
            release_closed_fonts()
            try:
                self.win.update_idletasks()
            except Exception:
                pass
        self.win.destroy()

    def load(self):
        for k in ("L1", "L2", "L3"):
            self.app.load_slot(k, glob.glob(str(AK / f"{k}-*.XML"))[0])
        compare_granted(self.app)

    def test_title_and_results(self):
        self.assertEqual(self.win.title(), "Analytic BREX Layer Evaluator (ABLE)")
        self.load()
        self.assertEqual(self.app.state, "results")
        self.assertEqual(len(self.app.doc["findings"]), 8)

    def test_shortcuts(self):
        self.load()
        self.win.focus_force()
        self.app.canvas.focus_set()
        self.win.update()
        press_ctrl(self.win, "f")
        self.win.update()
        time.sleep(0.2)
        self.win.update()
        tops = [w for w in self.win.winfo_children() if isinstance(w, tk.Toplevel) and w.winfo_exists()]
        self.assertEqual(len(tops), 0, "Ctrl+F opens no pop-up (3:02 PM: filtering is inline in the bar)")
        ent = self.app.filter_entry
        self.assertIsNotNone(ent, "Ctrl+F puts the cursor in the Filter findings bar")
        self.assertIs(self.win.focus_get(), ent)
        ent.insert("end", "securityClassification")
        self.app._filter_apply()
        self.win.update()
        self.assertEqual(self.app.contains, "securityClassification", "typing filters inline")
        ent.event_generate("<Escape>")
        self.win.update()
        self.assertEqual(ent.get(), "", "Esc clears the filter text")
        self.assertEqual(self.app.contains, "")
        ent.event_generate("<Escape>")
        self.win.update()
        time.sleep(0.2)
        self.win.update()
        self.assertIsNot(self.win.focus_get(), ent, "a second Esc leaves the bar")
        self.win.focus_force()
        self.win.update()
        press_ctrl(self.win, "e")
        self.win.update()
        time.sleep(0.3)
        self.win.update()
        tops = [w for w in self.win.winfo_children() if isinstance(w, tk.Toplevel) and w.winfo_exists()]
        self.assertEqual(len(tops), 1, "Ctrl+E opens the Export dialog")

    def test_filters_combine(self):
        self.load()
        a = self.app
        a.category, a.pair, a.contains = "conflict", "L1-L3", "infoCode"
        ids = [f["id"] for f in a.visible()]
        self.assertEqual(ids, ["BA-0006"])

    def test_tab_order(self):
        self.load()
        order = []
        for _ in range(80):
            self.app.move_focus(1)
            fo = self.app.focus_id
            if fo in order:
                break
            order.append(fo)
        kinds = [o[0] for o in order]
        self.assertEqual(kinds.count("mode"), 1)
        self.assertEqual(kinds.count("chip"), 1)
        self.assertLess(order.index(("clear", None)), order.index(("export", None)))
        self.assertLess(order.index(("export", None)), order.index(("compare", None)))
        self.assertLess(kinds.index("pair"), kinds.index("groupby"))
        self.assertLess(kinds.index("table"), kinds.index("detail"))

    def test_dark_theme_and_iterations(self):
        a = self.app
        a.theme = "dark"
        a.set_mode("iterations")
        for k, fn in zip(("A", "B", "C"), ("A.XML", "B.XML", "C.XML")):
            a.load_slot(k, str(IT / fn))
        compare_granted(a)
        self.assertEqual(a.state, "results")
        self.assertEqual(a.group_by, "none")
        a.redraw()

    def test_day_night_switch_animates_with_panel_lag(self):
        """Header day/night switch: main GUI crossfades first, slot panels trail, no tooltip."""
        a = self.app
        self.win.geometry("1280x800+0+0")
        a.redraw()
        self.win.update()
        self.assertIn("theme", a.header_metrics)
        tw = a.header_metrics["theme"]
        self.assertAlmostEqual(tw[2] - tw[0], a.s(60), delta=2)
        self.assertIn(("theme", None), a.focus_order)
        self.assertIsNone(a.tooltip_text("theme"))
        self.assertEqual(a.accessible_name("theme"), "Switch to dark mode")
        a.activate("theme")
        self.assertEqual(a.theme, "dark")
        anim = a._theme_anim
        self.assertIsNotNone(anim, "toggle starts the transition instead of snapping")
        groups = {tr[4] for tr in anim["tracks"]}
        self.assertEqual(groups, {"main", "panel"}, "slot panels are on the delayed track")
        # Midway through the main fade the panels have not moved yet (they follow behind).
        # The header clip is sampled from linear time, so backdate the clock to the halfway point.
        anim["t0"] = time.perf_counter() - (anim["fade_ms"] * 0.5) / 1000.0
        a._apply_theme_frame(anim, 0.5, 0.0)
        panel = [tr for tr in anim["tracks"] if tr[4] == "panel"]
        main = [tr for tr in anim["tracks"] if tr[4] == "main"]
        self.assertTrue(panel and all(tr[5] == tr[2] for tr in panel))
        self.assertTrue(any(tr[5] not in (tr[2], tr[3]) for tr in main))
        self.assertAlmostEqual(anim["knob_u"], 0.5, delta=0.05)
        # A second click mid-transition reverses it from the colours on screen.
        a.activate("theme")
        self.assertEqual(a.theme, "light")
        self.assertIsNotNone(a._theme_anim)
        a._finish_theme_animation(a._theme_anim)
        self.assertEqual(a.theme, "light")
        a.activate("theme")
        anim = a._theme_anim
        a._finish_theme_animation(anim)
        self.assertIsNone(a._theme_anim)
        self.assertEqual(a.theme, "dark")
        self.assertEqual(a.accessible_name("theme"), "Switch to light mode")
        # Same sequence back to light.
        a.activate("theme")
        self.assertIsNotNone(a._theme_anim)
        a._finish_theme_animation(a._theme_anim)
        self.assertEqual(a.theme, "light")

    def test_log_scrollbars_drag_and_open_line(self):
        """Findings and corrections thumbs drag, and Open at line follows a later edit."""
        self.load()
        self.win.geometry("1000x560+0+0")
        self.win.update()
        a = self.app
        a.redraw()
        self.win.update()
        bars = [h for h in a.hits if h[1] == "scrollbar"]
        self.assertEqual(sorted(h[2] for h in bars), ["detail", "table"])

        class E:
            def __init__(self, x, y):
                self.x, self.y = x, y

        for which, attr in (("table", "table_scroll"), ("detail", "detail_scroll")):
            bar = next(h for h in a.hits if h[1] == "scrollbar" and h[2] == which)
            x = (bar[0][0] + bar[0][2]) / 2
            y = (bar[0][1] + bar[0][3]) / 2
            self.assertEqual(a.hit_at(x, y), ("scrollbar", which))
            a.on_click(E(x, y))
            drag = a._sb_drag
            self.assertEqual(drag["which"], which)
            a.on_split_drag(E(x, drag["track_top"] + drag["track_h"]))
            self.win.update()
            self.assertAlmostEqual(getattr(a, attr), drag["max_scroll"], delta=1.0)
            top = drag["track_top"]
            a.on_split_drag(E(x, top))
            self.win.update()
            self.assertEqual(getattr(a, attr), 0)
            a.on_split_release(E(x, top))
            self.assertIsNone(a._sb_drag)

        # Widening the thumb updates that rectangle in place and leaves a theme fade alone.
        a._theme_anim = {"sentinel": True}
        a._sync_sb_hover(("scrollbar", "detail"))
        pending = a._sb_after
        a._sb_t0 -= 1
        try:
            a._sb_anim_tick()
            self.assertTrue(a._theme_anim.get("sentinel"))
            geom = a._sb_geom["detail"]
            x1, _, x2, _ = a.canvas.coords(geom["item"])
            self.assertAlmostEqual(x2, geom["right"], delta=0.5)
            self.assertAlmostEqual(x2 - x1, geom["nominal"] * 2.5, delta=0.6)
            table = a._sb_geom["table"]
            tx1, _, tx2, _ = a.canvas.coords(table["item"])
            self.assertAlmostEqual(tx2 - tx1, table["nominal"], delta=0.6)
        finally:
            a._theme_anim = None
            if pending:
                try:
                    a.root.after_cancel(pending)
                except tk.TclError:
                    pass

        from able.open_at import correction_target, focus_line, launch_file
        import able.open_at as open_at
        finding = a.selected_finding()
        layer, line = correction_target(finding)
        rule = next(r for r in finding["rules"] if r.get("layer") == layer)
        excerpt_line = focus_line(rule)
        path = os.path.abspath(a.slots[layer].layer.path)
        a._apply_line_shift[path] = [(line, 5)]
        a.redraw()
        self.win.update()
        texts = [a.canvas.itemcget(i, "text") for i in a.canvas.find_all() if a.canvas.type(i) == "text"]
        self.assertIn(f"Open at line {line}", texts)
        a._apply_line_shift[path] = [(min(line, excerpt_line) - 1, 5)]
        a.redraw()
        self.win.update()
        texts = [a.canvas.itemcget(i, "text") for i in a.canvas.find_all() if a.canvas.type(i) == "text"]
        self.assertIn(f"Open at line {line + 5}", texts)
        self.assertIn(f"Open at line {excerpt_line + 5}", texts)
        calls = []
        open_at.launch_file = lambda p, n: calls.append((p, n)) or "noted"
        try:
            a.open_in_editor((layer, line))
        finally:
            open_at.launch_file = launch_file
        self.assertEqual(calls, [(path, line + 5)])

    def test_layers_and_iterations_slot_band_match(self):
        """Layer and Iteration slot panels share the same top and bottom edges."""
        a = self.app
        self.load()
        a.redraw()
        self.win.update()
        layers_band = a.slot_band
        a.set_mode("iterations")
        a.redraw()
        self.win.update()
        self.assertEqual(a.slot_band, layers_band)
        self.assertAlmostEqual(a.slot_band[1] - a.slot_band[0], a.s(100), delta=0.6)

    def test_export_dialog_writes_files(self):
        from able.gui_dialogs import ExportDialog
        self.load()
        d = ExportDialog(self.app)
        self.assertEqual(d.checked, {"html": True, "xlsx": False, "csv": False, "json": False})
        self.assertTrue(d.win.attributes("-topmost"))
        if self.app.theme == "light":
            self.assertEqual(d.border, "#1A253D")
            self.assertEqual(d.t["primary"], "#E08A52")
        else:
            self.assertEqual(d.border, "#E08A52")
            self.assertEqual(d.t["primary"], "#1A253D")
        from able.gui_dialogs import ChoiceDialog, FilterDialog
        filt = FilterDialog(self.app)
        self.assertTrue(filt.win.attributes("-topmost"))
        filt.close()
        allow = ChoiceDialog(self.app, "Allow BREX changes?", "Allow authorizes applies.", "Allow", "Deny")
        self.assertTrue(allow.win.attributes("-topmost"))
        self.assertEqual(allow.border, d.border)
        self.assertEqual(allow.t["primary"], d.t["primary"])
        allow.close()
        scope = ChoiceDialog(
            self.app, "How should ABLE apply corrections?", "Apply every available change markup.",
            "Apply all now", "Apply manually", note="NOTE: select Evaluate again.")
        self.assertTrue(scope.win.attributes("-topmost"))
        self.assertEqual(scope.border, d.border)
        self.assertEqual(scope.t["surface"], d.t["surface"])
        scope.close()
        with tempfile.TemporaryDirectory() as t:
            with patch("able.gui_dialogs.reports_dir", return_value=t):
                d.checked = {"html": True, "xlsx": True, "csv": True, "json": True}
                d.do_export()
            names = os.listdir(t)
            for ext in (".html", ".xlsx", ".csv", ".json"):
                self.assertTrue(any(n.endswith(ext) for n in names), ext)


    def test_iterations_stop_button(self):
        import able.gui as G
        a = self.app
        a.set_mode("iterations")
        for k, fn in zip(("A", "B", "C"), ("A.XML", "B.XML", "C.XML")):
            a.load_slot(k, str(IT / fn))
        real = G.run_iterations

        def slow(files, **kw):
            stop = kw.get("stop")
            for _ in range(200):
                if stop and stop():
                    raise G.Stopped(dict(done=1, total=6))
                time.sleep(0.01)
            return real(files, **kw)

        G.run_iterations = slow
        try:
            a.compare()
            _root.update()
            time.sleep(0.1)
            self.assertEqual(a.state, "running")
            a.compare()          # ignored until Stop is armed (double-click guard)
            self.assertEqual(a.state, "running")
            self.assertFalse(a.stop_requested)
            a._stop_arm_at = time.time() - 1
            a.compare()          # now Stop
            settle(a)
        finally:
            G.run_iterations = real
        self.assertEqual(a.state, "stopped")
        self.assertIsNone(a.doc)

    def test_compare_shows_running_feedback(self):
        """Evaluate clears prior results and paints Evaluating… / Stop before the worker finishes."""
        import able.gui as G
        a = self.app
        for k in ("L1", "L2", "L3"):
            a.load_slot(k, glob.glob(str(AK / f"{k}-*.XML"))[0])
        compare_granted(a)
        self.assertEqual(a.state, "results")
        self.assertIsNotNone(a.doc)
        real = G.run_layers

        def slow(files, **kw):
            time.sleep(0.35)
            return real(files, **kw)

        G.run_layers = slow
        try:
            a.compare()
            _root.update_idletasks()
            _root.update()
            self.assertEqual(a.state, "running")
            self.assertIsNone(a.doc)
            texts = [a.canvas.itemcget(i, "text") for i in a.canvas.find_all() if a.canvas.type(i) == "text"]
            self.assertTrue(
                any(t.startswith("Loading BREX") or t.startswith("Evaluating") for t in texts),
                texts[:30],
            )
            self.assertTrue("Stop" in texts or "Starting…" in texts, texts)
        finally:
            settle(a)
            G.run_layers = real
        self.assertEqual(a.state, "results")

    def test_detail_coa_early_is_default_and_opt_out(self):
        sv = APP / "tests" / "fixtures" / "seven-all"
        a = self.app
        self.assertTrue(a.detail_coa_early)
        self.win.geometry("1280x720+0+0")
        for k in ("L1", "L2", "L3"):
            a.load_slot(k, glob.glob(str(sv / f"{k}-*.XML"))[0])
        compare_granted(a)
        a.selected = "BA-0011"

        def tops():
            a.detail_scroll = 0
            a.redraw()
            self.win.update()
            c, db, out = a.canvas, a.detail_box, {}
            for it in c.find_all():
                if c.type(it) != "text":
                    continue
                b = c.bbox(it)
                txt = c.itemcget(it, "text")
                if b and b[0] >= db[0] - 2:
                    if txt == "Courses of action" and "coa" not in out:
                        out["coa"] = b[3]
                    if "Change markup" in txt and "mk" not in out:
                        out["mk"] = b[3]
            out["more"] = db[3] - 22
            return out

        after = tops()
        self.assertLessEqual(after["coa"], after["more"])
        self.assertLessEqual(after["mk"], after["more"])
        a.detail_coa_early = False
        before = tops()
        self.assertGreater(before["mk"], before["more"])

    def test_detail_header_ellipsis_tooltip_and_accessible_name(self):
        sv = APP / "tests" / "fixtures" / "seven-all"
        a = self.app
        self.win.geometry("1280x720+0+0")
        self.win.update()
        for k in ("L1", "L2", "L3"):
            a.load_slot(k, glob.glob(str(sv / f"{k}-*.XML"))[0])
        compare_granted(a)
        a.selected = "BA-0011"
        a.detail_scroll = 0
        a.detail_ratio = 0.35       # the divider now starts centered (3:02 PM); narrow the detail panel as a user would
        a.redraw()
        self.win.update()
        full, shown = a.detail_header_full, a.detail_header_shown
        self.assertTrue(full.startswith("BA-0011"))
        self.assertIn("Layer 2 silent on this rule", full)
        self.assertNotEqual(shown, full)
        self.assertTrue(shown.endswith("…"))
        self.assertNotIn("…", full)
        fnt = a.f("sans", 12)
        box = a.detail_header_box
        self.assertLessEqual(fnt.measure(shown), box[2] - box[0] + 1)
        self.assertGreater(fnt.measure(full), box[2] - box[0])
        self.assertEqual(a.accessible_name("detail_header"), full)
        self.assertEqual(a.tooltip_text("detail_header"), full)
        a.focus_id = ("detail_header", None)
        a.redraw()
        a._tooltip_on_focus()
        self.win.update()
        tips = [a.canvas.itemcget(it, "text") for it in a.canvas.find_withtag("tooltip") if a.canvas.type(it) == "text"]
        self.assertTrue(tips)
        self.assertEqual(tips[0], full)
        a.hide_tooltip()
        self.win.update()
        self.assertFalse(a.canvas.find_withtag("tooltip"))

    def test_tooltip_balloon_fits_wrapped_text(self):
        """Balloon width is the longest line, not Font.measure on the whole multiline string."""
        a = self.app
        long = ("Type to filter. Matches the finding ID, rule ID, objectPath and objectUse text; "
                "not case-sensitive, literal text, no wildcards. Esc clears.")
        a.show_tooltip(long, at=(40, 40), delay=0)
        self.win.update()
        tips = [it for it in a.canvas.find_withtag("tooltip")]
        self.assertTrue(tips)
        text_ids = [it for it in tips if a.canvas.type(it) == "text"]
        poly_ids = [it for it in tips if a.canvas.type(it) == "polygon"]
        self.assertTrue(text_ids and poly_ids)
        wrapped = a.canvas.itemcget(text_ids[0], "text")
        fnt = a.f("sans", 12)
        longest = max(fnt.measure(ln) for ln in wrapped.split("\n"))
        # Wrong measure (newlines as spaces) would be far wider than any single line.
        self.assertGreater(fnt.measure(wrapped), longest + a.s(40))
        bx1, by1, bx2, by2 = a.canvas.bbox(poly_ids[0])
        self.assertLessEqual(bx2 - bx1, longest + a.s(24) + 4)
        self.assertGreaterEqual(bx2 - bx1, longest)
        a.hide_tooltip()

    def test_tooltip_balloon_clamps_long_xpath(self):
        """Row tips with a space-free objectPath must not paint a full-window ink slab."""
        a = self.app
        xpath = ("BA-0001 · //dmodule/content/description/levelledPara/title/"
                 "dmRef/dmRefIdent/dmCode[@modelIdentCode and @systemDiffCode]")
        summary = ("Layer 3 widens the objectPath relative to Layer 2; review whether the broader "
                   "scope is intentional before accepting the child rule.")
        a.show_tooltip(f"{xpath}\n{summary}", at=(80, 200), delay=0)
        self.win.update()
        poly_ids = [it for it in a.canvas.find_withtag("tooltip") if a.canvas.type(it) == "polygon"]
        self.assertTrue(poly_ids)
        bx1, by1, bx2, by2 = a.canvas.bbox(poly_ids[0])
        self.assertLessEqual(bx2 - bx1, a.canvas.winfo_width() * 0.55)
        self.assertLessEqual(bx2 - bx1, a.s(420) + a.s(24) + 4)
        # Must stay a compact hover tip, not a slab covering the work area (screenshot regression).
        self.assertLessEqual(by2 - by1, a.canvas.winfo_height() * 0.45)
        self.assertGreaterEqual(bx1, -2)
        a.hide_tooltip()

    def test_empty_slot_layout_no_overlap_or_wrap(self):
        """Label and checkbox do not overlap; hints stay one line or are ellipsized with a tooltip."""
        a = self.app

        def overlap(b1, b2):
            if not b1 or not b2:
                return False
            return b1[0] < b2[2] and b1[2] > b2[0] and b1[1] < b2[3] and b1[3] > b2[1]

        def check(geom, scale):
            self.win.geometry(geom + "+0+0")
            a.fonts.scale = scale
            a.redraw()
            self.win.update()
            self.win.update_idletasks()
            a.redraw()
            self.win.update()
            self.assertGreaterEqual(self.win.winfo_width(), 1200, (geom, scale))
            for k in ("L1", "L2", "L3"):
                m = a.slot_metrics[k]
                self.assertFalse(overlap(m["checkbox"], m["label"]), (geom, scale, k, m["checkbox"], m["label"]))
                boxes = [m["checkbox"], m["label"], m["role"], m["pill"], *m["buttons"].values()]
                names = ["checkbox", "label", "role", "pill", *m["buttons"]]
                present = [(n, b) for n, b in zip(names, boxes) if b]
                for i, (n1, b1) in enumerate(present):
                    for n2, b2 in present[i + 1:]:
                        self.assertFalse(overlap(b1, b2), (geom, scale, k, n1, n2, b1, b2))
                for h in m["hints"]:
                    one_line = (h["box"][3] - h["box"][1]) <= a.f("sans", 12).metrics("linespace") + 3
                    ellipsized = h["shown"] != h["full"] and h["shown"].endswith("…")
                    self.assertTrue(one_line or ellipsized, (geom, scale, k, h))
                    if ellipsized:
                        self.assertEqual(a.tooltip_text("slot_hint", h["full"]), h["full"])
                        self.assertEqual(a.accessible_name("slot_hint", h["full"]), h["full"])
                    self.assertLessEqual(a.f("sans", 12).measure(h["shown"]), h["box"][2] - h["box"][0] + 2)
            # Empty Layers 1–3 offer Use built-in when _internal/builtin/L{n}-*.xml is present
            for k in ("L1", "L2", "L3"):
                self.assertIn("Use built-in", a.slot_metrics[k]["buttons"], (geom, scale, k))
            hm, tm = a.header_metrics, a.toolbar_metrics
            self.assertFalse(overlap(hm.get("issue"), hm.get("version")), (geom, scale, hm))
            self.assertIn("theme", hm)
            self.assertFalse(overlap(hm.get("theme"), hm.get("version")), (geom, scale, hm))
            self.assertFalse(overlap(hm.get("theme"), hm.get("issue")), (geom, scale, hm))
            self.assertFalse(overlap(tm.get("chips"), tm.get("filter")), (geom, scale, tm))
            for name, box in (tm.get("actions") or {}).items():
                self.assertFalse(overlap(tm.get("chips"), box), (geom, scale, name, tm))
                self.assertFalse(overlap(tm.get("filter"), box), (geom, scale, name, tm))

        check("1280x800", 1.0)
        check("1280x720", 1.0)
        check("1280x800", 1.25)
        a.fonts.scale = 1.0

    def test_header_follows_datum_cover_and_light_bar(self):
        """ABLE wordmark uses the DATUM cover proportions; light mode has the deep-navy header bar."""
        from able.theme import COVER_TITLE_PT, COVER_SUBTITLE_PT, COVER_GAP_PT, LIGHT
        a = self.app
        self.win.geometry("1280x800+0+0")
        a.redraw()
        self.win.update()
        texts = [a.canvas.itemcget(i, "text") for i in a.canvas.find_all() if a.canvas.type(i) == "text"]
        self.assertIn("ABLE", texts)
        self.assertIn("Analytic BREX Layer Evaluator", texts)
        self.assertEqual(self.win.title(), "Analytic BREX Layer Evaluator (ABLE)")
        hm = a.header_metrics
        tb, sb = hm["title"], hm["subtitle"]
        self.assertLessEqual(abs(tb[0] - sb[0]), 2, (tb, sb))
        gap = hm["subtitle_cap_top"] - hm["title_baseline"]
        self.assertAlmostEqual(gap, hm["gap_px"], delta=2, msg=(gap, hm["gap_px"]))
        self.assertAlmostEqual(hm["gap_px"], a.fonts.pt_to_px(COVER_GAP_PT), delta=0.6)
        self.assertAlmostEqual(hm["title_px"], COVER_TITLE_PT * 96.0 / 72.0, delta=0.6)
        self.assertAlmostEqual(hm["subtitle_px"], COVER_SUBTITLE_PT * 96.0 / 72.0, delta=0.6)
        self.assertGreaterEqual(hm["subtitle_width"], 100, hm)
        self.assertTrue(hm["on_bar"])
        self.assertGreaterEqual(hm["bar_h"], 48)
        # Light-mode bar is deep navy (the architect's required scheme); title ink is white.
        bars = [a.canvas.itemcget(i, "fill") for i in a.canvas.find_all()
                if a.canvas.type(i) == "rectangle" and a.canvas.itemcget(i, "fill")]
        self.assertIn(LIGHT["header_bg"].lower(), [x.lower() for x in bars], bars)
        title_ids = [i for i in a.canvas.find_all()
                     if a.canvas.type(i) == "text" and a.canvas.itemcget(i, "text") == "ABLE"]
        self.assertTrue(title_ids)
        self.assertEqual(a.canvas.itemcget(title_ids[0], "fill").lower(), LIGHT["header_title"].lower())
        # Navy bar must sit under the wordmark (regression: bar drawn after text hid "ABLE").
        bars = a.canvas.find_withtag("header_bar")
        self.assertTrue(bars)
        order = list(a.canvas.find_all())
        self.assertLess(order.index(bars[0]), order.index(title_ids[0]))
        fam = a.fonts.title.lower()
        self.assertTrue("geist" in fam or fam == a.fonts.sans.lower(), a.fonts.title)

    def test_architect_navy_orange_scheme(self):
        """Light: navy title bar + orange rule. Dark: no filled bar, but the orange/copper rule persists."""
        from able.theme import LIGHT, DARK
        self.assertEqual(LIGHT["header_bg"].upper(), "#1A253D")
        self.assertEqual(LIGHT["header_title"].upper(), "#FFFFFF")
        self.assertEqual(LIGHT["header_rule"].upper(), "#E0702A")
        self.assertEqual(LIGHT["focus_ring"].upper(), "#D2691E")
        self.assertEqual(LIGHT["primary"].upper(), "#1A253D")
        self.assertEqual(DARK["bg"].upper(), "#0C1119")
        self.assertEqual(DARK["header_bg"].upper(), DARK["bg"].upper())
        self.assertEqual(DARK["accent"].upper(), "#D0743C")
        self.assertEqual(DARK["header_rule"].upper(), "#D0743C")
        a = self.app
        self.win.geometry("1280x800+0+0")
        try:
            for theme, rule, expect_bar in (
                ("light", LIGHT["header_rule"], True),
                ("dark", DARK["header_rule"], False),
            ):
                a.theme = theme
                a.redraw()
                self.win.update()
                c = a.canvas
                h = a.header_metrics["bar_h"]
                rules = []
                for i in c.find_all():
                    if c.type(i) != "rectangle":
                        continue
                    x1, y1, x2, y2 = c.coords(i)
                    if x1 <= 0 and x2 >= self.win.winfo_width() - 1 and abs(y2 - h) < 1 and 0 < y2 - y1 <= 3:
                        rules.append(c.itemcget(i, "fill").lower())
                self.assertIn(rule.lower(), rules, (theme, rules))
                self.assertEqual(a.header_metrics["on_bar"], expect_bar, theme)
        finally:
            a.theme = "light"
            a.redraw()

    def test_palette_contrast_aa(self):
        """Chrome text pairs are at least 4.5:1 and chrome UI outlines and focus rings at least 3:1."""
        from able.theme import LIGHT, DARK

        def lum(hx):
            hx = hx.lstrip("#")
            def lin(v):
                v /= 255.0
                return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
            r, g, b = (lin(int(hx[i:i + 2], 16)) for i in (0, 2, 4))
            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        def cr(x, y):
            a_, b_ = sorted((lum(x), lum(y)), reverse=True)
            return (a_ + 0.05) / (b_ + 0.05)

        text_pairs = [("ink", "bg"), ("ink", "surface"), ("title", "bg"), ("muted", "bg"), ("muted", "surface"),
                      ("quiet", "surface"), ("quiet", "bg"), ("mono_ink", "surface"), ("link", "surface"),
                      ("primary_ink", "primary"), ("ink", "select"), ("primary", "surface"),
                      ("header_title", "header_bg"), ("header_ink", "header_bg"), ("header_muted", "header_bg"),
                      ("header_selected_ink", "header_selected"), ("disabled_ink", "disabled_fill")]
        ui_pairs = [("chip_line", "surface"), ("chip_line", "bg"), ("focus_ring", "bg"), ("focus_ring", "surface"),
                    ("select_bar", "select"), ("primary", "bg"), ("header_rule", "header_bg"),
                    ("header_chip_line", "header_bg"), ("header_focus", "header_bg")]
        for name, t in (("light", LIGHT), ("dark", DARK)):
            for fg, bg in text_pairs:
                self.assertGreaterEqual(cr(t[fg], t[bg]), 4.5, (name, fg, bg, round(cr(t[fg], t[bg]), 2)))
            for fg, bg in ui_pairs:
                self.assertGreaterEqual(cr(t[fg], t[bg]), 3.0, (name, fg, bg, round(cr(t[fg], t[bg]), 2)))

    def test_compare_runs_without_permission_prompt(self):
        from unittest.mock import patch
        for k in ("L1", "L2", "L3"):
            self.app.load_slot(k, glob.glob(str(AK / f"{k}-*.XML"))[0])
        with patch("able.gui_dialogs.ask_allow_deny") as ask:
            self.app.compare()
            settle(self.app)
        ask.assert_not_called()
        self.assertEqual(self.app.state, "results")
        self.assertIsNotNone(self.app.doc)

    def test_apply_auth_prompt_once_and_ttl(self):
        from unittest.mock import patch
        a = self.app
        with patch("able.gui_dialogs.ask_allow_deny", return_value=False) as allow:
            with patch("able.gui_dialogs.ask_apply_scope") as scope:
                self.assertFalse(a.ensure_apply_auth())
                allow.assert_called_once()
                scope.assert_not_called()
                self.assertIsNone(a.apply_auth_until)
                self.assertIsNone(a.apply_mode)
        with patch("able.gui_dialogs.ask_allow_deny", return_value=True) as allow:
            with patch("able.gui_dialogs.ask_apply_scope", return_value="manual") as scope:
                self.assertTrue(a.ensure_apply_auth())
                allow.assert_called_once()
                scope.assert_called_once()
                self.assertTrue(a.apply_authorized())
                self.assertEqual(a.apply_mode, "manual")
        with patch("able.gui_dialogs.ask_allow_deny") as allow:
            with patch("able.gui_dialogs.ask_apply_scope") as scope:
                self.assertTrue(a.ensure_apply_auth())
                allow.assert_not_called()
                scope.assert_not_called()
        # Expired grant asks again (Allow then scope).
        a.apply_auth_until = time.time() - 1
        with patch("able.gui_dialogs.ask_allow_deny", return_value=True) as allow:
            with patch("able.gui_dialogs.ask_apply_scope", return_value="all") as scope:
                self.assertTrue(a.ensure_apply_auth())
                allow.assert_called_once()
                scope.assert_called_once()
                self.assertTrue(a.apply_authorized())
                self.assertEqual(a.apply_mode, "all")

    def test_header_rule_stays_above_scrolled_table(self):
        """Orange title-band rule is the topmost item after a findings-table scroll."""
        self.load()
        a = self.app
        a.table_scroll = max(a.s(80), 80)
        a.redraw()
        self.win.update_idletasks()
        c = a.canvas
        rules = c.find_withtag("header_rule")
        self.assertTrue(rules)
        top = c.find_all()[-1]
        self.assertIn(top, rules)
        hb = (a.header_metrics or {}).get("bar_h")
        self.assertTrue(hb)
        bb = c.bbox(rules[0])
        self.assertIsNotNone(bb)
        self.assertGreaterEqual(bb[1], hb - a.s(4))
        self.assertLessEqual(bb[3], hb + 2)

    def test_detail_scroll_does_not_paint_coa_into_header(self):
        """Scrolled detail COA cards must not leave ink in the title band (dark or light)."""
        self.load()
        a = self.app
        self.win.geometry("1400x900+0+0")
        a.redraw()
        self.win.update()
        # Force a deep detail scroll so COA blocks would climb into the header without clipping.
        a.detail_scroll = max(a.s(400), 400)
        a.theme = "dark"
        a.redraw()
        self.win.update_idletasks()
        hb = (a.header_metrics or {}).get("bar_h") or 0
        c = a.canvas
        # Wordmark must still be present after the scroll cover + header redraw.
        texts = [c.itemcget(i, "text") for i in c.find_all() if c.type(i) == "text"]
        self.assertIn("ABLE", texts)
        # No detail COA chrome should sit inside the title band.
        leak = []
        for i in c.find_all():
            if c.type(i) != "text":
                continue
            t = c.itemcget(i, "text") or ""
            if "Recommended" in t or t.startswith("Change markup") or "c1|v" in t or "No change markup" in t:
                bb = c.bbox(i)
                if bb and bb[1] < hb - 2:
                    leak.append((t[:60], bb))
        self.assertEqual(leak, [])

    def test_clear_resets_filter_and_logs(self):
        self.load()
        a = self.app
        a.contains = "emphasis"
        a.category = "conflict"
        a.pair = "L1-L2"
        a.apply_status = "Applied something"
        self.assertTrue(a.load_warnings)
        a.activate("clear")
        self.assertEqual(a.contains, "")
        self.assertEqual(a.category, "all")
        self.assertEqual(a.pair, "all")
        self.assertEqual(a.load_warnings, [])
        self.assertEqual(a.apply_status, "")
        self.assertIsNone(a.doc)
        self.assertEqual(a.state, "empty")
        # Slots remain loaded.
        self.assertTrue(all(a.slots[k].layer is not None for k in ("L1", "L2", "L3")))

    def test_load_warnings_strip_in_results(self):
        sv = APP / "tests" / "fixtures" / "seven-all"
        for k in ("L1", "L2", "L3"):
            self.app.load_slot(k, glob.glob(str(sv / f"{k}-*.XML"))[0])
        compare_granted(self.app)
        self.assertEqual(self.app.state, "results")
        self.assertTrue(self.app.load_warnings)
        texts = [self.app.canvas.itemcget(i, "text") for i in self.app.canvas.find_all()
                 if self.app.canvas.type(i) == "text"]
        n = len(self.app.load_warnings)
        self.assertIn(f"Load warnings {n}", texts)
        footer = [x for x in texts if x in ("notationRule", "snsRules", "nonContextRule")]
        self.assertEqual(footer, [], "no rule-kind toggles for other kinds")
        self.assertNotIn("Pause animation", texts)
        self.assertNotIn("pause", [h[1] for h in self.app.hits])

    def _assert_rules_icon_drawn(self, app):
        """The footer button must draw the theme PNG, not the blank fallback square."""
        img, size = app._rules_art()
        self.assertIsNotNone(img, "rules button icon did not load")
        self.assertGreaterEqual(size, 16)
        hit = next(h[0] for h in app.hits if h[1] == "rules_sheet")
        kinds = [app.canvas.type(i) for i in app.canvas.find_overlapping(hit[0], hit[1], hit[2], hit[3])]
        self.assertIn("image", kinds)
        self.assertNotIn("polygon", kinds)

    def test_rules_sheet_button(self):
        """Footer rules button replaces the empty bottom-right corner and writes a rules file."""
        a = self.app
        self.win.geometry("1440x900+0+0")
        a.redraw()
        self.win.update()
        texts = [a.canvas.itemcget(i, "text") for i in a.canvas.find_all() if a.canvas.type(i) == "text"]
        self.assertNotIn("Pause animation", texts)
        self.assertIn(("rules_sheet", None), [(h[1], h[2]) for h in a.hits])
        self.assertIn(("rules_sheet", None), a.focus_order)
        tip = a.tooltip_text("rules_sheet")
        self.assertEqual(tip, "Open the loaded BREX rules as a page. The workbook is saved to the reports folder. Load at least two layers first.")
        ev = type("E", (), {"x": 20, "y": 20})()
        a.update_tooltip(ev, ("rules_sheet", None))
        self.win.update()
        self.assertFalse(a.canvas.find_withtag("tooltip"))
        self.assertIsNone(getattr(a, "_tip_after", None))
        hold_rules_chord(a)
        shown = [a.canvas.itemcget(it, "text") for it in a.canvas.find_withtag("tooltip") if a.canvas.type(it) == "text"]
        flat = " ".join(" ".join(t.split()) for t in shown)
        self.assertIn(" ".join(tip.split()), flat)
        started = a._rules_armed_at
        a._rules_key_down(type("E", (), {"keysym": "Control_L"})())
        self.assertEqual(a._rules_armed_at, started)
        a.hover = None
        a._sync_rules_chord()
        self.win.update()
        self.assertFalse(a.canvas.find_withtag("tooltip"))
        self.assertIsNone(a._rules_armed_at)
        hold_rules_chord(a)
        a._rules_key_up(type("E", (), {"keysym": "Shift_L"})())
        self.win.update()
        self.assertFalse(a.canvas.find_withtag("tooltip"))
        self.assertIsNone(a._rules_armed_at)
        a._rules_ctrl_keys.clear()
        a._rules_shift_keys.clear()
        a.hover = ("rules_sheet", None)
        a._rules_key_down(type("E", (), {"keysym": "Control_L"})())
        a._rules_key_down(type("E", (), {"keysym": "Control_R"})())
        a._rules_key_down(type("E", (), {"keysym": "Shift_R"})())
        self.assertIsNotNone(a._rules_armed_at)
        a._rules_key_up(type("E", (), {"keysym": "Control_L"})())
        self.assertIsNotNone(a._rules_armed_at)
        a._rules_key_up(type("E", (), {"keysym": "Control_R"})())
        self.win.update()
        self.assertFalse(a.canvas.find_withtag("tooltip"))
        self.assertIsNone(a._rules_armed_at)
        a._rules_ctrl_keys.clear()
        a._rules_shift_keys.clear()
        self.assertIn("<Key>", a.root.bind())
        self.assertIn("<KeyRelease>", a.root.bind())
        self.assertEqual(a.accessible_name("rules_sheet"), "Open loaded BREX rules")
        self.assertEqual(a._rules_icon_name, "rules_light.png")
        self._assert_rules_icon_drawn(a)
        a.activate("rules_sheet")
        self.assertIsNone(a.doc)
        self.assertFalse(a._rules_sheet_busy)

        for k in ("L1", "L2"):
            a.load_slot(k, glob.glob(str(AK / f"{k}-*.XML"))[0])
        self.assertEqual(a.tooltip_text("rules_sheet"), "Open the loaded BREX rules as a page. The workbook is saved to the reports folder.")
        a.theme = "dark"
        a.redraw()
        self.win.update()
        self.assertIn("rules_sheet", [h[1] for h in a.hits])
        self.assertEqual(a._rules_icon_name, "rules_dark.png")
        self._assert_rules_icon_drawn(a)
        hit = next(h[0] for h in a.hits if h[1] == "rules_sheet")
        width = a.canvas.winfo_width()
        height = a.canvas.winfo_height()
        self.assertGreater(hit[0], width * 0.5)
        self.assertLessEqual(hit[2], width - a.s(20))
        self.assertGreater(hit[1], height * 0.8)

        layers = []
        for k in ("L1", "L2"):
            sl = a.slots[k]
            layers.append(dict(layer=k, sha256=sl.layer.sha256, file=os.path.abspath(sl.layer.path),
                               dmc="", issue="001-00", issued="", marking=""))
        doc = dict(
            schema="able.findings/1.1",
            run=dict(
                generated="2026-12-17T12:00:00-08:00",
                mode="layers",
                revision="A",
                issue="S1000D Issue 4.1.A",
                options=dict(rule_kinds=["structureObjectRule"], normalize_xpath=True, per_rules_context=True),
                layers=layers,
                record=dict(record_hash="abc", canonicalization=""),
            ),
            findings=[dict(
                id="BA-0001", category="duplicate", conflict_scope=None, pair="L1-L2", l2_silent=False,
                severity="warning", governing_layer="L1", inheritance_path="L1 governs",
                violating_values=[], object="//a", stronger_rule="Equal", rationale="",
                summary="Layer 2 repeats the Layer 1 rule.",
                coa=[dict(rank=1, rating="c1|v3", complexity=1, value=3, recommended=False,
                          text="Delete the copy.", change_markup={})],
                rules=[
                    dict(layer="L1", brex_issue="001-00", rule_id="R1", source_line=101, object_path="//a",
                         allowed_object_flag="2", object_value=["x"], value_tailoring=["closed"], object_use="use",
                         excerpt=[dict(line=4242, text="EXCERPT-LINE-TEXT")]),
                    dict(layer="L2", brex_issue="002-00", rule_id="R2", source_line=202, object_path="//a",
                         allowed_object_flag="2", object_value=["x"], value_tailoring=["closed"], object_use="use",
                         excerpt=[dict(line=4242, text="EXCERPT-LINE-TEXT")]),
                ],
            )],
        )
        a.doc = doc
        a.state = "results"
        with tempfile.TemporaryDirectory() as tmp:
            with patch("able.gui.reports_dir", return_value=tmp), patch("able.gui.open_reports") as opened:
                a.activate("rules_sheet")
                self.assertIs(a.doc, doc)
                self.assertEqual(a.state, "results")
                self.assertEqual(list(Path(tmp).glob("*.rules.html")), [])
                self.assertEqual(list(Path(tmp).glob("*.rules.xlsx")), [])
                hold_rules_chord(a, elapsed=0.5)
                a.activate("rules_sheet")
                hold_rules_chord(a, elapsed=3.0)
                a.activate("rules_sheet")
                self.assertEqual(list(Path(tmp).glob("*.rules.html")), [])
                self.assertEqual(list(Path(tmp).glob("*.rules.xlsx")), [])
                self.assertEqual(opened.call_count, 0)
                hold_rules_chord(a, elapsed=1.5)
                a.activate("rules_sheet")
            self.assertEqual(opened.call_count, 1)
            launched = opened.call_args[0][0]
            self.assertEqual(len(launched), 1)
            self.assertTrue(launched[0].lower().endswith(".html"))
            written = list(Path(tmp).glob("*.rules.html"))
            books = list(Path(tmp).glob("*.rules.xlsx"))
            self.assertEqual(len(written), 1)
            self.assertEqual(len(books), 1)
            self.assertEqual(books[0].stem, written[0].stem)
            self.assertEqual(os.path.abspath(launched[0]), os.path.abspath(str(written[0])))
            text = written[0].read_text(encoding="utf-8")
            body = text.split("</style>", 1)[-1]
            self.assertIn("Line 101", body)
            self.assertNotIn("EXCERPT-LINE-TEXT", body)
            self.assertNotIn("4242", body)
            self.assertIn("Layer 3 is not loaded.", text)
            self.assertNotIn('id="panel-L2-L3"', text)
            self.assertIn('class="pdf"', text)
            self.assertIn(">Expand</button>", text)
            self.assertIn(">Collapse</button>", text)
            self.assertNotIn("Save or print this page to keep a copy.", text)
            self.assertEqual(list(Path(tmp).glob("*.pdf")), [])
        a.theme = "light"
        a.set_mode("iterations")
        self.assertNotIn("rules_sheet", [h[1] for h in a.hits])
        self.assertNotIn("Pause animation",
                         [a.canvas.itemcget(i, "text") for i in a.canvas.find_all() if a.canvas.type(i) == "text"])

        # Packaged one-folder layout keeps the PNG under _internal/icon, not beside the exe.
        a.set_mode("layers")
        with tempfile.TemporaryDirectory() as tmp:
            exe_dir = os.path.join(tmp, "pkg")
            internal_icon = os.path.join(exe_dir, "_internal", "icon")
            os.makedirs(internal_icon)
            for name in ("rules_light.png", "rules_dark.png"):
                src = APP / "icon" / name
                with open(src, "rb") as fh, open(os.path.join(internal_icon, name), "wb") as out:
                    out.write(fh.read())
            a._art.clear()
            held = []
            try:
                # The source copies would hide a miss of the packaged folder.
                for name in ("rules_light.png", "rules_dark.png"):
                    src = APP / "icon" / name
                    bak = src.with_name(name + ".hold")
                    src.rename(bak)
                    held.append((src, bak))
                with patch("able.theme.icon_search_dirs", return_value=[internal_icon]):
                    for theme, icon_name in (("light", "rules_light.png"), ("dark", "rules_dark.png")):
                        a.theme = theme
                        a.redraw()
                        self.win.update()
                        self.assertEqual(a._rules_icon_name, icon_name)
                        self._assert_rules_icon_drawn(a)
            finally:
                for src, bak in held:
                    if bak.exists() and not src.exists():
                        bak.rename(src)
            from able.theme import rules_icon_path
            exe = os.path.join(exe_dir, "Evaluate.exe")
            with patch.object(sys, "frozen", True, create=True), \
                 patch.object(sys, "_MEIPASS", os.path.join(exe_dir, "_internal"), create=True), \
                 patch.object(sys, "executable", exe):
                found = rules_icon_path("rules_dark.png")
            self.assertEqual(
                os.path.normcase(os.path.abspath(found)),
                os.path.normcase(os.path.abspath(os.path.join(internal_icon, "rules_dark.png"))),
            )

    def test_rules_sheet_compares_without_replacing_results(self):
        """A click with no current result compares off the UI thread and leaves the window empty."""
        a = self.app
        for k in ("L1", "L2"):
            a.load_slot(k, glob.glob(str(AK / f"{k}-*.XML"))[0])
        self.assertEqual(a.state, "empty")
        with tempfile.TemporaryDirectory() as tmp:
            with patch("able.gui.reports_dir", return_value=tmp):
                hold_rules_chord(a, elapsed=1.5)
                self.assertTrue(a._rules_launch_ready())
                a.activate("rules_sheet")
                deadline = time.time() + 20
                while time.time() < deadline and a._rules_sheet_busy:
                    self.win.update()
                    time.sleep(0.05)
                self.win.update()
                self.assertFalse(a._rules_sheet_busy)
                self.assertIsNone(a.doc)
                self.assertEqual(a.state, "empty")
                written = list(Path(tmp).glob("*.rules.html"))
                books = list(Path(tmp).glob("*.rules.xlsx"))
                self.assertEqual(len(written), 1)
                self.assertEqual(len(books), 1)
                text = written[0].read_text(encoding="utf-8")
                self.assertIn("Layer 1 and Layer 2", text)
                self.assertIn("Layer 3 is not loaded.", text)


class ThemeSwitchHelpers(unittest.TestCase):
    def test_blend_ease_and_panel_lag(self):
        from able import theme_switch as TS
        self.assertEqual(TS.blend_hex("#000000", "#FFFFFF", 0.5), "#808080")
        self.assertEqual(TS.blend_hex("#000000", "#FFFFFF", 0.0), "#000000")
        self.assertIsNone(TS.blend_hex("", "#FFFFFF", 0.5))
        self.assertEqual(TS.ease_in_out(0.0), 0.0)
        self.assertEqual(TS.ease_in_out(1.0), 1.0)
        self.assertLess(TS.ease_in_out(0.25), 0.25)
        self.assertGreater(TS.ease_in_out(0.75), 0.75)
        # Panels start after the main fade and finish after it, at both ends of the timeline.
        self.assertEqual(TS.panel_progress(0), 0.0)
        self.assertEqual(TS.panel_progress(TS.PANEL_DELAY_MS), 0.0)
        self.assertLess(TS.panel_progress(TS.THEME_FADE_MS / 2), TS.main_progress(TS.THEME_FADE_MS / 2))
        self.assertEqual(TS.main_progress(TS.THEME_FADE_MS), 1.0)
        self.assertEqual(TS.panel_progress(TS.total_ms()), 1.0)
        self.assertEqual(TS.switch_frame(0.0, 25), 0)
        self.assertEqual(TS.switch_frame(1.0, 25), 24)
        self.assertEqual(TS.switch_frame(0.5, 25), 12)
        # Header frames already contain the ease, so the clip clock stays linear.
        quarter = TS.header_switch_u(0.0, 1.0, TS.THEME_FADE_MS * 0.25, TS.THEME_FADE_MS)
        self.assertAlmostEqual(quarter, 0.25, places=3)
        self.assertGreater(quarter, TS.ease_in_out(0.25))
        self.assertAlmostEqual(TS.header_switch_u(1.0, 0.0, TS.THEME_FADE_MS, TS.THEME_FADE_MS), 0.0)


if __name__ == "__main__":
    unittest.main()
