"""Modal dialogs for the ABLE GUI: Filter findings (HANDOFF round 9 R8-3), Export results (screen 07),
and apply-authorization / apply-scope confirmation."""
import tkinter as tk

from .gui import rounded_rect
from .gui_model import visible_findings
from .session import RunError, open_reports, report_launch_paths, reports_dir, write_reports
from .theme import tokens


class ModalBase:
    def __init__(self, app, w, h):
        self.app = app
        self.t = app.t
        self.w, self.h = app.s(w), app.s(h)
        self.win = tk.Toplevel(app.root)
        self.win.withdraw()
        self.win.transient(app.root)
        self.win.overrideredirect(True)
        self.canvas = tk.Canvas(self.win, highlightthickness=0, bd=0, bg=self.t["surface"], width=int(self.w),
                                height=int(self.h))
        self.canvas.pack(fill="both", expand=True)
        app.root.update_idletasks()
        rx, ry = app.root.winfo_rootx(), app.root.winfo_rooty()
        rw, rh = app.root.winfo_width(), app.root.winfo_height()
        x = rx + int((rw - self.w) / 2)
        y = ry + int((rh - self.h) / 2)
        self.win.geometry(f"{int(self.w)}x{int(self.h)}+{x}+{y}")
        self.hits = []
        self.win.deiconify()
        self.win.grab_set()
        self.keep_on_top()
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.win.bind("<Escape>", lambda e: self.close())
        self.canvas.bind("<Button-1>", self.on_click)

    def keep_on_top(self):
        """Keep this window above the GUI and every other window while it is displayed."""
        try:
            self.win.attributes("-topmost", True)
        except tk.TclError:
            pass
        self.win.lift()

    def use_opposite_accents(self):
        """Light mode uses the dark palette, and dark mode uses the light palette."""
        self.t = tokens("dark" if self.app.theme == "light" else "light")
        self.border = "#1A253D" if self.app.theme == "light" else "#E08A52"
        self.canvas.configure(bg=self.t["surface"])

    def draw_accent_border(self):
        app, c = self.app, self.canvas
        border = max(1, int(round(app.s(7 * 96 / 72))))
        c.create_rectangle(0, 0, self.w, app.s(3), fill=self.t["primary"], outline=self.t["primary"])
        c.create_rectangle(border / 2, border / 2, self.w - border / 2, self.h - border / 2,
                           outline=self.border, width=border)

    def hit_at(self, x, y):
        for box, kind, payload in reversed(self.hits):
            x1, y1, x2, y2 = box
            if x1 <= x <= x2 and y1 <= y <= y2:
                return kind, payload
        return None

    def on_click(self, e):
        h = self.hit_at(e.x, e.y)
        if h:
            self.activate(*h)

    def close(self):
        try:
            self.win.grab_release()
        except tk.TclError:
            pass
        self.win.destroy()
        self.app.redraw()

    def button(self, x, y, label, kind, primary=False, min_w=0):
        app, t, c = self.app, self.t, self.canvas
        h = app.s(32)
        fnt = app.f("sans", 13, "bold" if primary else "normal")
        w = max(app.s(min_w), fnt.measure(label) + app.s(24))
        fill, ink, line = (t["primary"], t["primary_ink"], t["primary"]) if primary else (t["surface"], t["ink"], t["chip_line"])
        rounded_rect(c, x, y, x + w, y + h, app.s(6), fill=fill, outline=line)
        c.create_text(x + w / 2, y + h / 2, text=label, font=fnt, fill=ink)
        self.hits.append(((x, y, x + w, y + h), kind, None))
        return w


class FilterDialog(ModalBase):
    def __init__(self, app):
        super().__init__(app, 460, 276)
        self.var = tk.StringVar(value=app.contains)
        t = self.t
        self.entry = tk.Entry(self.win, textvariable=self.var, font=app.f("sans", 13), relief="flat",
                              highlightthickness=1, highlightbackground=t["chip_line"], highlightcolor=t["focus_ring"],
                              bg=t["surface"], fg=t["ink"], insertbackground=t["ink"])
        self.entry.place(x=app.s(24), y=app.s(78), width=self.w - app.s(48), height=app.s(34))
        self.var.trace_add("write", self._changed)
        self._after = None
        self.draw()
        self.entry.focus_set()
        self.entry.selection_range(0, "end")
        self.win.bind("<Tab>", lambda e: self._cycle(1))
        self.win.bind("<Shift-Tab>", lambda e: self._cycle(-1))
        self.order = ["entry", "clear", "close"]
        self.cur = "entry"

    def _cycle(self, d):
        widgets = {"entry": self.entry}
        i = self.order.index(self.cur)
        self.cur = self.order[(i + d) % len(self.order)]
        if self.cur == "entry":
            self.entry.focus_set()
        else:
            self.canvas.focus_set()
        self.draw()
        return "break"

    def _changed(self, *a):
        if self._after:
            self.win.after_cancel(self._after)
        self._after = self.win.after(150, self.apply)

    def apply(self):
        self._after = None
        self.app.contains = self.var.get()
        self.app.ensure_selection()
        self.app.redraw()
        self.draw()

    def draw(self):
        c, t, app = self.canvas, self.t, self.app
        c.delete("all")
        self.hits = []
        c.configure(bg=t["surface"])
        c.create_rectangle(0, 0, self.w, app.s(3), fill=t["primary"], outline=t["primary"])
        c.create_rectangle(0, 0, self.w - 1, self.h - 1, outline=t["line"])
        pad = app.s(24)
        c.create_text(pad, app.s(24), text="Filter findings", font=app.f("sans", 16, "bold"), fill=t["ink"], anchor="nw")
        c.create_text(pad, app.s(58), text="Contains", font=app.f("sans", 12, "bold"), fill=t["quiet"], anchor="nw")
        help_txt = ("Matches the finding ID, rule ID, objectPath and objectUse text. Not case-sensitive. The text is "
                    "literal; no wildcards. The filter applies as you type.")
        hid = c.create_text(pad, app.s(124), text=help_txt, font=app.f("sans", 12), fill=t["muted"], anchor="nw",
                            width=self.w - 2 * pad)
        hb = c.bbox(hid)
        txt = self.var.get()
        if txt:
            n = len(visible_findings(app.doc["findings"], app.category, app.pair, txt))
            c.create_text(pad, hb[3] + app.s(8), text=f"{n} of {len(app.doc['findings'])} findings match",
                          font=app.f("sans", 12), fill=t["ink"], anchor="nw")
        by = self.h - app.s(24) - app.s(32)
        cw = self.button(self.w - pad - app.s(80), by, "Close", "close", primary=True, min_w=80)
        self.button(self.w - pad - cw - app.s(8) - app.s(72), by, "Clear", "clear", min_w=72)

    def activate(self, kind, payload=None):
        if kind == "clear":
            self.var.set("")
            self.apply()
        elif kind == "close":
            self.close()


class ExportDialog(ModalBase):
    FORMATS = [("html", "HTML report", ".html", "Readable report: summary, pair matrix, findings with side-by-side rules, excerpts, COAs and the run record. The PDF button saves that PDF beside the HTML, then opens the PDF and the reports folder. Export writes only the selected formats. When HTML is selected, Export opens the comparison HTML report and the reports folder."),
               ("xlsx", "XLSX workbook", ".xlsx", "Summary, Findings, COA, Rules and Run sheets in the evaluation workbook template. When HTML is not selected and XLSX is selected, Export opens the workbook and the reports folder."),
               ("csv", "CSV", ".csv", "One row per finding, UTF-8 with BOM. COAs in one cell, separated by semicolons. When HTML and XLSX are not selected and CSV is selected, Export opens the CSV and the reports folder."),
               ("json", "JSON", ".json", "Machine-readable, schema able.findings/1.1. COAs as an array. When HTML, XLSX, and CSV are not selected and JSON is selected, Export opens the JSON and the reports folder.")]

    @classmethod
    def card_height(cls, app, width_px):
        """Format card height (scaled px) that fits the longest wrapped description in a card width_px wide."""
        cw = (width_px - 2 * app.s(24) - app.s(12)) / 2
        lh = app.f("sans", 12).metrics("linespace")
        n = max(len(app._wrap_words(d, cw - app.s(48), cw - app.s(48), "sans", 12)) for *_, d in cls.FORMATS)
        return max(app.s(96), app.s(36) + n * lh + app.s(16))

    def __init__(self, app):
        # base 680 high with 120 px cards; the dialog follows the card height (two rows), so smaller type
        # (December 5, 2026) gives a shorter dialog instead of empty space above the buttons
        extra = (self.card_height(app, app.s(640)) - app.s(120)) * 2 / max(app.fonts.scale, 0.01)
        super().__init__(app, 640, min(700, 680 + extra))
        self.checked = {"html": True, "xlsx": False, "csv": False, "json": False}
        self.scope = "all"
        self.include_aligned = False
        self.out_dir = reports_dir()
        self.message = ""
        self.use_opposite_accents()
        self.draw()
        self.win.focus_set()

    def draw(self):
        c, t, app = self.canvas, self.t, self.app
        c.delete("all")
        self.hits = []
        c.configure(bg=t["surface"])
        self.draw_accent_border()
        pad = app.s(24)
        c.create_text(pad, pad, text="Export results", font=app.f("sans", 16, "bold"), fill=t["ink"], anchor="nw")
        c.create_text(pad, pad + app.s(26), text="Choose one or more formats. Nothing is written until you select Export.",
                      font=app.f("sans", 12), fill=t["muted"], anchor="nw")
        # 2 x 2 format cards
        gap = app.s(12)
        cw = (self.w - 2 * pad - gap) / 2
        ch = self.card_height(app, self.w)
        top = pad + app.s(58)
        for i, (key, name, ext, desc) in enumerate(self.FORMATS):
            x = pad + (i % 2) * (cw + gap)
            y = top + (i // 2) * (ch + gap)
            on = self.checked[key]
            rounded_rect(c, x, y, x + cw, y + ch, app.s(8), fill=t["select"] if on else t["surface"],
                         outline=t["primary"] if on else t["chip_line"])
            app.checkbox = app.checkbox
            self._checkbox(x + app.s(12), y + app.s(12), on)
            c.create_text(x + app.s(36), y + app.s(11), text=name, font=app.f("sans", 13, "bold"), fill=t["ink"], anchor="nw")
            nw = app.f("sans", 13, "bold").measure(name)
            c.create_text(x + app.s(36) + nw + app.s(6), y + app.s(13), text=ext, font=app.f("mono", 12), fill=t["muted"],
                          anchor="nw")
            c.create_text(x + app.s(36), y + app.s(36), text=desc, font=app.f("sans", 12), fill=t["muted"], anchor="nw",
                          width=cw - app.s(48))
            self.hits.append(((x, y, x + cw, y + ch), "format", key))
        y = top + 2 * (ch + gap) + app.s(4)
        c.create_text(pad, y, text="Scope", font=app.f("sans", 12, "bold"), fill=t["quiet"], anchor="nw")
        y += app.s(22)
        total = len(app.doc["findings"])
        shown = len(app.visible())
        for key, lab in (("all", f"All findings   {total}"),
                         ("view", f"Current view: {self._view_label()}   {shown}")):
            on = self.scope == key
            r = app.s(7)
            c.create_oval(pad, y, pad + 2 * r, y + 2 * r, outline=t["primary"] if on else t["chip_line"], width=1.5)
            if on:
                c.create_oval(pad + r / 2 + 1, y + r / 2 + 1, pad + 2 * r - r / 2 - 1, y + 2 * r - r / 2 - 1,
                              fill=t["primary"], outline=t["primary"])
            c.create_text(pad + 2 * r + app.s(8), y + r, text=lab, font=app.f("sans", 12), fill=t["ink"], anchor="w")
            self.hits.append(((pad, y, pad + app.s(300), y + 2 * r), "scope", key))
            y += app.s(24)
        n_al = len((app.doc.get("run") or {}).get("aligned_rules") or [])
        if n_al or (app.doc.get("run") or {}).get("aligned_or_single"):
            n_al = n_al or (app.doc.get("run") or {}).get("aligned_or_single", 0)
            y += app.s(6)
            self._checkbox(pad, y, self.include_aligned)
            lab = f"Also list the {n_al} aligned and single-layer rules"
            c.create_text(pad + app.s(24), y + app.s(8), text=lab, font=app.f("sans", 12), fill=t["ink"], anchor="w")
            self.hits.append(((pad, y - app.s(2), pad + app.s(24) + app.f("sans", 12).measure(lab) + app.s(4),
                               y + app.s(18)), "include_aligned", None))
            y += app.s(22)
        y += app.s(10)
        c.create_text(pad, y, text="Output folder", font=app.f("sans", 12, "bold"), fill=t["quiet"], anchor="nw")
        y += app.s(20)
        rounded_rect(c, pad, y, self.w - pad, y + app.s(32), app.s(6), fill=t["surface"], outline=t["chip_line"])
        c.create_text(pad + app.s(10), y + app.s(16), text=self.out_dir, font=app.f("mono", 12), fill=t["mono_ink"], anchor="w")
        y += app.s(40)
        n = sum(1 for v in self.checked.values() if v)
        names = []
        from .reports.common import export_name
        for key, *_ in self.FORMATS:
            if self.checked[key]:
                names.append(export_name(app.doc, ext=key))
                if key == "html":
                    names.append(export_name(app.doc, ext="findings.html"))
        c.create_text(pad, y, text="\n".join(names), font=app.f("mono", 12), fill=t["muted"], anchor="nw")
        if self.message:
            c.create_text(pad, self.h - app.s(70), text=self.message, font=app.f("sans", 12), fill=t["conflict"], anchor="nw",
                          width=self.w - 2 * pad)
        by = self.h - pad - app.s(32)
        ew = app.f("sans", 13, "bold").measure(f"Export {n} file{'s' if n != 1 else ''}") + app.s(24)
        self.button(self.w - pad - ew, by, f"Export {n} file{'s' if n != 1 else ''}", "export", primary=True)
        cw2 = app.f("sans", 13).measure("Cancel") + app.s(24)
        self.button(self.w - pad - ew - app.s(8) - cw2, by, "Cancel", "cancel")

    def _checkbox(self, x, y, on):
        app, t, c = self.app, self.t, self.canvas
        s = app.s(16)
        if on:
            rounded_rect(c, x, y, x + s, y + s, app.s(3), fill=t["primary"], outline=t["primary"])
            c.create_line(x + s * 0.25, y + s * 0.52, x + s * 0.44, y + s * 0.72, x + s * 0.76, y + s * 0.3,
                          fill=t["primary_ink"], width=1.8)
        else:
            rounded_rect(c, x, y, x + s, y + s, app.s(3), fill=t["surface"], outline=t["chip_line"])

    def _view_label(self):
        app = self.app
        parts = []
        if app.category != "all":
            parts.append(app.category.capitalize())
        if app.pair != "all":
            parts.append(app.pair.replace("L", "").replace("-", "↔"))
        if app.contains:
            parts.append(f"“{app.contains}”")
        return ", ".join(parts) if parts else "All"

    def activate(self, kind, payload=None):
        if kind == "format":
            self.checked[payload] = not self.checked[payload]
        elif kind == "scope":
            self.scope = payload
        elif kind == "include_aligned":
            self.include_aligned = not self.include_aligned
        elif kind == "cancel":
            self.close()
            return
        elif kind == "export":
            self.do_export()
            return
        self.draw()

    def do_export(self):
        app = self.app
        formats = [k for k, *_ in self.FORMATS if self.checked[k]]
        if not formats:
            self.message = "Select at least one format."
            self.draw()
            return
        doc = app.doc
        if self.scope == "view":
            import copy
            doc = copy.deepcopy(app.doc)
            doc["findings"] = app.visible()
        try:
            written = write_reports(doc, reports_dir(), formats, app.stats, include_aligned=self.include_aligned,
                                    layer_objs=getattr(app, "layer_objs", None), theme=getattr(app, "theme", "light"))
        except RunError as e:
            self.message = e.message
            self.draw()
            return
        app.export_dir = reports_dir()
        app.exported = written
        open_reports(report_launch_paths(written, formats))
        self.close()


class ChoiceDialog(ModalBase):
    """Two discrete action buttons (no sliding switch). result is primary True, secondary False, or None."""

    def __init__(self, app, title, message, primary_label, secondary_label, note=None,
                 width=480, height=200):
        pad = app.s(24)
        wrap = app.s(width) - 2 * pad
        body = message if not note else message + "\n\n" + note
        lines = app._wrap_words(body, wrap, wrap, "sans", 13)
        lh = app.f("sans", 13).metrics("linespace")
        note_extra = app.s(8) if note else 0
        need = (app.s(24) + app.s(28) + app.s(12) + max(1, len(lines)) * lh + note_extra
                + app.s(24) + app.s(32) + app.s(24))
        super().__init__(app, width, max(height, need / max(app.fonts.scale, 0.01)))
        self.title = title
        self.message = message
        self.note = note
        self.primary_label = primary_label
        self.secondary_label = secondary_label
        self.result = None
        self.use_opposite_accents()
        self.draw()
        self.win.focus_set()
        self.win.bind("<Return>", lambda e: self.activate("primary"))
        self.win.bind("<Escape>", lambda e: self.activate("dismiss"))

    def draw(self):
        c, t, app = self.canvas, self.t, self.app
        c.delete("all")
        self.hits = []
        c.configure(bg=t["surface"])
        self.draw_accent_border()
        pad = app.s(24)
        c.create_text(pad, pad, text=self.title, font=app.f("sans", 16, "bold"), fill=t["ink"], anchor="nw")
        y = pad + app.s(28)
        c.create_text(pad, y, text=self.message, font=app.f("sans", 13), fill=t["muted"],
                      anchor="nw", width=self.w - 2 * pad)
        # Approximate message block height for the NOTE placement.
        wrap = self.w - 2 * pad
        msg_lines = app._wrap_words(self.message, wrap, wrap, "sans", 13)
        lh = app.f("sans", 13).metrics("linespace")
        y = y + max(1, len(msg_lines)) * lh + app.s(10)
        if self.note:
            c.create_text(pad, y, text=self.note, font=app.f("sans", 12), fill=t["quiet"],
                          anchor="nw", width=self.w - 2 * pad)
        by = self.h - pad - app.s(32)
        # Layout must use the same width as button() (max of min_w and label + pad),
        # or short labels like Allow/Deny overlap when min_w wins.
        min_bw = 88
        gap = app.s(12)
        pw = max(app.s(min_bw), app.f("sans", 13, "bold").measure(self.primary_label) + app.s(24))
        sw = max(app.s(min_bw), app.f("sans", 13).measure(self.secondary_label) + app.s(24))
        self.button(self.w - pad - pw, by, self.primary_label, "primary", primary=True, min_w=min_bw)
        self.button(self.w - pad - pw - gap - sw, by, self.secondary_label, "secondary", min_w=min_bw)

    def activate(self, kind, payload=None):
        if kind == "primary":
            self.result = True
            self.close()
        elif kind == "secondary":
            self.result = False
            self.close()
        elif kind == "dismiss":
            self.result = None
            self.close()

    def close(self):
        try:
            self.win.grab_release()
        except tk.TclError:
            pass
        self.win.destroy()
        # Do not force a parent redraw here; callers decide after reading result.


# Back-compat alias used by older tests / call sites.
YesNoDialog = ChoiceDialog


def ask_choice(app, title, message, primary_label, secondary_label, note=None):
    """Modal two-button choice. Returns True (primary), False (secondary), or None (dismissed)."""
    dlg = ChoiceDialog(app, title, message, primary_label, secondary_label, note=note)
    app.root.wait_window(dlg.win)
    app.redraw()
    return dlg.result


def ask_yes_no(app, title, message, yes_label="Yes", no_label="No"):
    """Modal Yes/No (legacy). Returns True, False, or None if the dialog was dismissed."""
    return ask_choice(app, title, message, primary_label=yes_label, secondary_label=no_label)


def ask_allow_deny(app, title, message):
    """Permission box with Deny (secondary) and Allow (primary). Returns True, False, or None."""
    return ask_choice(app, title, message, primary_label="Allow", secondary_label="Deny")


def ask_apply_scope(app):
    """After Allow: choose batch vs manual. Returns 'all', 'manual', or None if dismissed."""
    result = ask_choice(
        app,
        "How should ABLE apply corrections?",
        "Apply every available change markup from this evaluation now, or apply each correction "
        "yourself from the detail pane when you are ready.",
        primary_label="Apply all now",
        secondary_label="Apply manually",
        note="NOTE: It may take more than one round to apply corrections. After a batch or a series "
             "of manual applies, select Evaluate again — remaining or newly revealed findings can "
             "still need markup.",
    )
    if result is True:
        return "all"
    if result is False:
        return "manual"
    return None
