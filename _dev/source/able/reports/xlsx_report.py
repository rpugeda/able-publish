"""XLSX report writer. Sheets: Summary, Findings, COA, Rules, Run.

Column widths, freezes, fills, and the stylesheet come from a workbook template.
Evaluation export uses template_able.xlsx. The rules button uses template_able2.xlsx.
Cell text is written here. A printed page header and footer carry the highest marking.
"""
import io
import os
import re
import sys
import zipfile
from types import SimpleNamespace
from xml.sax.saxutils import escape

from .common import (APP, APP_REVISION, APP_VERSION, DISPLAY_LABEL, RELEASE_DATE, TILES, TILE_LABEL, generated_text,
                     guard, layer_word, recommended_coa, side, stronger_text, tile_counts)

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
RNS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


# Excel rejects a cell longer than this and offers to repair the workbook.
_CELL_LIMIT = 32767


def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2


def _excel_text(v):
    """Cell text Excel will store. Over-long markup is cut, not left for Excel to repair."""
    s = guard(v)
    if _utf16_len(s) <= _CELL_LIMIT:
        return s
    note = " [truncated]"
    budget = _CELL_LIMIT - _utf16_len(note)
    lo, hi = 0, len(s)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if _utf16_len(s[:mid]) <= budget:
            lo = mid
        else:
            hi = mid - 1
    return s[:lo] + note


def x(s):
    s = "" if s is None else str(s)
    s = "".join(ch for ch in s if ch in "\t\n\r" or (ord(ch) >= 0x20 and ord(ch) not in (0xFFFE, 0xFFFF)))
    return escape(s)


def col_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


# style ids
S_DEFAULT, S_TITLE, S_SUB, S_HDR, S_CAT_CONF, S_BODY, S_LOOSEN, S_WIDEN, S_HARDEN, S_NARROW, S_GREY, S_TOTAL, \
    S_MONO, S_ITALIC_MUTED, S_BOLD, S_REC_MONO, S_REC, S_WRAP, S_MONO_WRAP, S_NUM, S_ERROR_SEV, S_LABEL = range(22)

CAT_CELL_STYLE = {"Conflict, full": S_CAT_CONF, "Conflict, partial": S_CAT_CONF, "Loosening": S_LOOSEN,
                  "Widening": S_WIDEN, "Hardening": S_HARDEN, "Narrowing": S_NARROW, "Overlap": S_GREY,
                  "Duplicate": S_GREY}


def cat_display(f):
    if f["category"] == "conflict":
        return "Conflict, " + (f.get("conflict_scope") or "full")
    if f.get("change_types"):
        return "; ".join(c.capitalize() for c in f["change_types"])
    return f["category"].capitalize()


class Sheet:
    def __init__(self, name):
        self.name = name
        self.rows = {}        # r -> list of (col, value, style, numeric, formula)
        self.cols = []
        self.freeze = None
        self.show_grid = True
        self.autofilter = None
        self.cf = []
        self.heights = {}
        self.max_col = 1
        self.max_row = 1

    def set(self, r, c, value, style=S_BODY, numeric=False, formula=None):
        self.rows.setdefault(r, []).append((c, value, style, numeric, formula))
        self.max_col = max(self.max_col, c)
        self.max_row = max(self.max_row, r)

    def xml(self, marking):
        out = [f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet {NS} {RNS}>',
               '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>',
               f'<dimension ref="A1:{col_letter(self.max_col)}{self.max_row}"/>',
               '<sheetViews><sheetView workbookViewId="0"' + ('' if self.show_grid else ' showGridLines="0"') + '>']
        if self.freeze:
            xs, ys = self.freeze
            if xs and ys:
                pane = (f'xSplit="{xs}" ySplit="{ys}" topLeftCell="{col_letter(xs + 1)}{ys + 1}" '
                        'activePane="bottomRight"')
            elif ys:
                pane = f'ySplit="{ys}" topLeftCell="A{ys + 1}" activePane="bottomLeft"'
            else:
                pane = f'xSplit="{xs}" topLeftCell="{col_letter(xs + 1)}1" activePane="topRight"'
            out.append(f'<pane {pane} state="frozen"/>')
        out.append('</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>')
        if self.cols:
            parts = []
            for min_c, max_c, width, style, best in self.cols:
                extra = f' style="{style}"' if style is not None else ""
                if best:
                    extra += ' bestFit="1"'
                parts.append(f'<col min="{min_c}" max="{max_c}" width="{width}"{extra} customWidth="1"/>')
            out.append("<cols>" + "".join(parts) + "</cols>")
        out.append("<sheetData>")
        for r in sorted(self.rows):
            h = f' ht="{self.heights[r]}" customHeight="1"' if r in self.heights else ""
            out.append(f'<row r="{r}"{h}>')
            for c, v, st, num, formula in sorted(self.rows[r], key=lambda t: t[0]):
                ref = f"{col_letter(c)}{r}"
                if formula:
                    out.append(f'<c r="{ref}" s="{st}"><f>{x(formula)}</f><v>{v}</v></c>')
                elif num:
                    out.append(f'<c r="{ref}" s="{st}"><v>{v}</v></c>')
                else:
                    text = _excel_text(v)
                    sp = ' xml:space="preserve"' if (not text or text != text.strip() or "\n" in text) else ""
                    out.append(f'<c r="{ref}" s="{st}" t="inlineStr"><is><t{sp}>{x(text)}</t></is></c>')
            out.append("</row>")
        out.append("</sheetData>")
        if self.autofilter:
            out.append(f'<autoFilter ref="{self.autofilter}"/>')
        for cf in self.cf:
            out.append(cf)
        out.append('<pageMargins left="0.75" right="0.75" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>')
        out.append('<pageSetup orientation="landscape" fitToHeight="0"/>')
        m = x(marking or "")
        out.append('<headerFooter>'
                   f'<oddHeader>&amp;L{APP} &#183; Report&amp;C&amp;B{m}</oddHeader>'
                   f'<oddFooter>&amp;L{APP} &#183; Report&amp;C&amp;B{m}&amp;RPage &amp;P of &amp;N</oddFooter>'
                   '</headerFooter>')
        out.append("</worksheet>")
        return "".join(out)


def _j(xs, sep=" | "):
    return sep.join(xs or [])


def _pair_disp(f):
    p = (f.get("pair") or "").replace("-", "↔")
    return p + (" (L2 silent)" if f.get("l2_silent") else "")


def summary_sheet(doc):
    run = doc["run"]
    s = Sheet("Summary")
    s.cols = [(i, i, w, None, False) for i, w in enumerate((26, 18, 10, 4, 22, 10), 1)]
    s.heights[1] = 21
    s.set(1, 1, APP, S_TITLE)
    s.set(2, 1, f"Application Version {APP_VERSION} · Revision {run.get('revision') or APP_REVISION} · "
                f"Release Date {run.get('release_date') or RELEASE_DATE} · {run.get('issue', '')} · "
                f"generated {generated_text(run)}", S_SUB)
    it = run.get("mode") == "iterations"
    counts = tile_counts(doc)
    s.set(4, 1, "Change type" if it else "Category", S_HDR)
    s.set(4, 2, "Severity" if it else "Display label", S_HDR)
    s.set(4, 3, "Findings" if not it else "Rules", S_HDR)
    s.heights[4] = 30
    r = 5
    keys = list(counts)
    for k in keys:
        lab = TILE_LABEL.get(k, k.capitalize()) if not it else k.capitalize()
        disp = DISPLAY_LABEL.get(k, "")
        if it:
            disp = {"added": "Info", "removed": "Warning", "tightened": "Info", "relaxed": "Warning",
                    "moved": "Info"}[k]
        s.set(r, 1, lab.replace(" · ", ", "), CAT_CELL_STYLE.get(lab.replace(" · ", ", "), S_BODY))
        s.set(r, 2, disp, S_BODY)
        s.set(r, 3, counts.get(k, 0), 13, numeric=True)
        r += 1
    s.set(r, 1, "Total", S_TOTAL)
    s.set(r, 2, "", S_TOTAL)
    s.set(r, 3, sum(counts.values()), S_TOTAL, formula=f"SUM(C5:C{r - 1})")
    r += 2
    s.set(r, 1, "Step" if it else "Layer pair", S_HDR)
    s.set(r, 2, "Changed rules" if it else "Findings", S_HDR)
    s.heights[r] = 30
    r += 1
    for k, v in run.get("pairs", {}).items():
        s.set(r, 1, k.replace("-", " ↔ ") if not it else k.replace("-", " to "), S_MONO)
        s.set(r, 2, v, 13, numeric=True)
        r += 1
    r += 1
    s.set(r, 1, "COA legend", 14)
    r += 1
    for line in ("c#|v#: c = complexity 1 to 5 (5 most complex), v = value added 1 to 5 (5 most value).",
                 "Bold italic green = recommended COA (marked only when a finding has two or more COAs).",
                 "Layer precedence: a lower layer may define or add to an upper rule, never override it."):
        s.set(r, 1, line, S_SUB)
        r += 1
    return s


FIND_COLS = ["ID", "Category", "Severity", "Pair", "Governing layer", "Inheritance path", "Violating values", "Object",
             "objectPath A", "objectPath B", "Flag A", "Flag B", "objectValue A", "objectValue B", "valueTailoring A",
             "valueTailoring B", "objectUse A", "objectUse B", "Rule ID A", "Rule ID B", "Line A", "Line B",
             "Stronger rule", "Why stronger", "Finding", "COAs", "Recommended COA rating", "Recommended COA", "All COAs"]
# Column records from the template. objectUse A and objectUse B (16 and 17) keep Excel's default width.
FIND_W = [(1, 1, 9.44140625, 24, True), (2, 2, 14.33203125, 24, True), (3, 3, 12.5546875, 24, True),
          (4, 4, 15.5546875, 24, True), (5, 5, 19.44140625, 24, True), (6, 6, 19.6640625, 24, True),
          (7, 7, 52.21875, 21, False), (8, 10, 56.44140625, 21, False), (11, 11, 8.6640625, 24, True),
          (12, 12, 8.77734375, 24, True), (13, 13, 56.44140625, 21, False), (14, 15, 60.5546875, 21, False),
          (18, 18, 58.44140625, 21, False), (19, 19, 13.44140625, 24, True), (20, 20, 11.33203125, 24, True),
          (21, 21, 8.6640625, 24, True), (22, 22, 8.77734375, 24, True), (23, 23, 14.88671875, 24, True),
          (24, 25, 58.6640625, 21, False), (26, 26, 10.88671875, 24, True), (27, 27, 29.44140625, 24, True),
          (28, 29, 46.33203125, 21, False)]
FIND_HEAD = [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 22, 22, 15, 15, 15, 15, 15, 15, 22, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15]
FIND_CELL = [23, 84, 25, 23, 25, 25, 19, 18, 18, 18, 23, 23, 18, 18, 18, 18, 19, 19, 23, 23, 23, 23, 25, 19, 19, 25, 23, 19, 19]
FIND_CAT = {"Conflict, full": 82, "Conflict, partial": 82, "Loosening": 86, "Widening": 85, "Hardening": 83,
            "Narrowing": 81, "Overlap": 84, "Duplicate": 84}


def findings_sheet(doc, layout=None):
    lay = layout or SimpleNamespace(
        find_w=FIND_W, find_head=FIND_HEAD, find_cell=FIND_CELL, find_cat=FIND_CAT,
        find_error=28, find_rec_rating=26, find_rec_text=20,
        find_cf=[("Conflict, full", 16), ("Conflict, partial", 15), ("Loosening", 14), ("Widening", 13),
                 ("Hardening", 12), ("Narrowing", 11), ("Overlap", 10), ("Duplicate", 9)],
        find_error_dxf=8)
    s = Sheet("Findings")
    s.cols = lay.find_w
    for i, h in enumerate(FIND_COLS, 1):
        s.set(1, i, h, lay.find_head[i - 1])
    r = 2
    for f in doc["findings"]:
        a = side(f, 0) or {}
        b = side(f, -1) or {}
        rec = recommended_coa(f) or {}
        multi = len(f["coa"]) >= 2
        allc = "\n".join(f"{c['rating']}  {c['text']}" + ("  (Recommended)" if c.get("recommended") and multi else "")
                         for c in f["coa"])
        vals = [f["id"], cat_display(f), f["severity"].capitalize(), _pair_disp(f), f.get("governing_layer", ""),
                f.get("inheritance_path", ""), _j(f.get("violating_values")), f.get("object", ""),
                a.get("object_path", ""), b.get("object_path", ""), a.get("allowed_object_flag", ""),
                b.get("allowed_object_flag", ""), _j(a.get("object_value")) or ("any value" if a else ""),
                _j(b.get("object_value")) or ("any value" if b else ""), _j(a.get("value_tailoring")),
                _j(b.get("value_tailoring")), a.get("object_use", ""), b.get("object_use", ""), a.get("rule_id", ""),
                b.get("rule_id", ""), a.get("source_line", ""), b.get("source_line", ""), stronger_text(f),
                f.get("rationale", ""), f.get("summary", ""), len(f["coa"]), rec.get("rating", ""), rec.get("text", ""),
                allc]
        for i, v in enumerate(vals, 1):
            st = lay.find_cell[i - 1]
            if i == 2:
                st = lay.find_cat.get(v, st)
            elif i == 3 and f["severity"] == "error":
                st = lay.find_error
            elif i == 27 and rec.get("recommended") and multi:
                st = lay.find_rec_rating
            elif i == 28 and rec.get("recommended") and multi:
                st = lay.find_rec_text
            s.set(r, i, v, st, numeric=(i == 26))
        r += 1
    last = max(r - 1, 2)
    s.freeze = (0, 1)
    s.autofilter = f"A1:{col_letter(len(FIND_COLS))}{last}"
    cf = [f'<conditionalFormatting sqref="B2:B{last}">']
    for i, (lab, dxf) in enumerate(lay.find_cf, 1):
        cf.append(f'<cfRule type="expression" priority="{i}" dxfId="{dxf}"><formula>$B2="{lab}"</formula></cfRule>')
    cf.append("</conditionalFormatting>")
    cf.append(f'<conditionalFormatting sqref="C2:C{last}"><cfRule type="expression" priority="9" dxfId="{lay.find_error_dxf}">'
              f'<formula>$C2="Error"</formula></cfRule></conditionalFormatting>')
    s.cf = cf
    return s


COA_COLS = ["Finding ID", "Category", "Rank", "Rating", "Complexity", "Value", "Recommended", "Course of action",
            "rfu ID", "urt", "changeType", "Target BREX DM", "reasonForUpdate text", "Change markup snippet (XML)"]
COA_W = [(1, 1, 14.21875, 27, True), (2, 2, 14.33203125, 24, True), (3, 3, 10.33203125, 24, True),
         (4, 4, 11.5546875, 24, True), (5, 5, 15.6640625, 24, True), (6, 6, 10.6640625, 24, True),
         (7, 7, 18.88671875, 24, True), (8, 8, 50.6640625, 27, False), (9, 9, 10.6640625, 24, True),
         (10, 10, 8.44140625, 24, True), (11, 11, 16.5546875, 24, True), (12, 12, 40.88671875, 21, True),
         (13, 13, 59.44140625, 27, True), (14, 14, 59.21875, 32, False)]
COA_CAT = {"Conflict, full": 76, "Conflict, partial": 76, "Loosening": 80, "Widening": 79, "Hardening": 77,
           "Narrowing": 75, "Overlap": 78, "Duplicate": 78}


def coa_sheet(doc, layout=None):
    lay = layout or SimpleNamespace(
        coa_w=COA_W, coa_cat=COA_CAT, coa_head=(48, 44, 45), coa_id=49, coa_rank=34, coa_error_rank=37,
        coa_rating=35, coa_text=42, coa_target=36, coa_reason=42, coa_markup=46, coa_cat_default=78,
        coa_freeze=(1, 1),
        coa_cf=[(2, 7, "Conflict, partial"), (3, 6, "Loosening"), (4, 5, "Widening"), (6, 4, "Narrowing"),
                (7, 3, "Overlap"), (8, 2, "Duplicate")],
        coa_true_dxf=1)
    s = Sheet("COA")
    s.cols = lay.coa_w
    s.show_grid = False
    n = len(COA_COLS)
    first, mid, last_st = lay.coa_head
    for i, h in enumerate(COA_COLS, 1):
        st = first if i == 1 else (last_st if i == n else mid)
        s.set(1, i, h, st)
    r = 2
    for f in doc["findings"]:
        multi = len(f["coa"]) >= 2
        for c in f["coa"]:
            cm = c.get("change_markup") or {}
            rec = bool(c.get("recommended") and multi)
            vals = [f["id"], cat_display(f), c["rank"], c["rating"], c["complexity"], c["value"],
                    "TRUE" if rec else "FALSE", c["text"], cm.get("rfu_id") or "none", cm.get("urt") or "none",
                    cm.get("change_type") or "none", cm.get("target_dm") or "none",
                    cm.get("rfu_text") or (cm.get("note") or "none"), cm.get("markup_snippet") or "none"]
            cells = [lay.coa_id, lay.coa_cat.get(cat_display(f), lay.coa_cat_default),
                     lay.coa_error_rank if f["severity"] == "error" else lay.coa_rank,
                     lay.coa_rating, lay.coa_rank, lay.coa_rank, lay.coa_rank,
                     lay.coa_text, lay.coa_rating, lay.coa_rating, lay.coa_rating,
                     lay.coa_target, lay.coa_reason, lay.coa_markup]
            for i, v in enumerate(vals, 1):
                s.set(r, i, v, cells[i - 1], numeric=i in (3, 5, 6))
            r += 1
    last = max(r - 1, 2)
    s.freeze = lay.coa_freeze
    s.autofilter = f"A1:{col_letter(len(COA_COLS))}{last}"
    cf = [f'<conditionalFormatting sqref="A2:N{last}">']
    for priority, dxf, lab in lay.coa_cf:
        cf.append(f'<cfRule type="expression" priority="{priority}" dxfId="{dxf}"><formula>$B2="{lab}"</formula></cfRule>')
    cf.append(f'<cfRule type="expression" priority="10" dxfId="{lay.coa_true_dxf}"><formula>$G2="TRUE"</formula></cfRule>')
    cf.append("</conditionalFormatting>")
    s.cf = cf
    return s


RULE_COLS = ["Layer", "Rule ID", "Kind", "rulesContext", "objectPath", "Flag", "objectValue", "valueTailoring",
             "objectUse", "Line", "Status", "Finding IDs"]
RULE_W = [(1, 1, 10.77734375, 62, True), (2, 2, 13.109375, 52, True), (3, 3, 19.6640625, 52, True),
          (4, 4, 17.21875, 52, True), (5, 5, 44.6640625, 52, False), (6, 6, 9.5546875, 62, True),
          (7, 9, 48.21875, 52, False), (10, 10, 9.5546875, 62, True), (11, 11, 11.5546875, 62, True),
          (12, 12, 25.6640625, 52, False)]
RULE_CELL = [66, 67, 68, 67, 67, 35, 67, 67, 68, 35, 34, 69]


def _rules_row(s, r, rr, status, ids, rule_cell):
    vals = [rr["layer"], rr.get("rule_id", ""), rr.get("rule_kind", ""), rr.get("rules_context", ""),
            rr.get("object_path", ""), rr.get("allowed_object_flag", ""),
            _j(rr.get("object_value")) or "any value", _j(rr.get("value_tailoring")), rr.get("object_use", ""),
            rr.get("source_line", ""), status, ", ".join(ids)]
    for i, v in enumerate(vals, 1):
        s.set(r, i, v, rule_cell[i - 1], numeric=(i == 10))
    return r + 1


def rules_sheet(doc, layer_objs, include_aligned=False, layout=None):
    lay = layout or SimpleNamespace(rule_w=RULE_W, rule_cell=RULE_CELL, rule_head=(63, 64, 65))
    s = Sheet("Rules")
    s.cols = lay.rule_w
    s.show_grid = False
    n = len(RULE_COLS)
    first, mid, last_st = lay.rule_head
    for i, h in enumerate(RULE_COLS, 1):
        st = first if i == 1 else (last_st if i == n else mid)
        s.set(1, i, h, st)
    in_find = {}
    for f in doc["findings"]:
        for rr in f["rules"]:
            in_find.setdefault((rr["layer"], rr["rule_id"], rr["source_line"]), []).append(f["id"])
    r = 2
    for name in sorted(layer_objs or {}):
        L = layer_objs[name]
        for rule in L.rules:
            ids = in_find.get((name, rule.rule_id, rule.source_line), [])
            status = "In finding" if ids else ("Aligned" if len(layer_objs) > 1 else f"Only in {name}")
            vals = [name, rule.rule_id, rule.kind, rule.rules_context, rule.object_path, rule.flag,
                    _j([v[0] for v in rule.values]) or "any value", _j(rule.tailoring), rule.object_use,
                    rule.source_line, status, ", ".join(ids)]
            for i, v in enumerate(vals, 1):
                s.set(r, i, v, lay.rule_cell[i - 1], numeric=(i == 10))
            r += 1
    if not layer_objs:
        # no loaded layer objects (export from a stored document): rebuild the Rules rows from the document
        listed = set()
        for f in doc["findings"]:
            for rr in f["rules"]:
                key = (rr["layer"], rr["rule_id"], rr["source_line"])
                if key in listed:
                    continue
                listed.add(key)
                ids = in_find.get(key, [])
                r = _rules_row(s, r, rr, "In finding", ids, lay.rule_cell)
        if include_aligned:
            for rr in doc["run"].get("aligned_rules") or []:
                r = _rules_row(s, r, rr, rr.get("status", ""), [], lay.rule_cell)
    last = max(r - 1, 2)
    s.freeze = (0, 1)
    s.autofilter = f"A1:{col_letter(len(RULE_COLS))}{last}"
    return s


def run_sheet(doc, layout=None):
    lay = layout or SimpleNamespace(
        run_w=[(1, 1, 29.88671875, 53, True), (2, 2, 196.77734375, 54, False)],
        run_first=(55, 56), run_mid=(57, 58), run_mono=59, run_last=(60, 61))
    run = doc["run"]
    s = Sheet("Run")
    s.cols = lay.run_w
    s.show_grid = False
    options = run.get("options") or {}
    rows = [("Application", run.get("app") or APP), ("Application Version", run.get("app_version") or APP_VERSION),
            ("Revision", run.get("revision") or APP_REVISION),
            ("Release Date", run.get("release_date") or RELEASE_DATE),
            ("S1000D issue", run.get("issue", "")), ("Mode", run.get("mode", "layers").capitalize()),
            ("Generated (ISO 8601 with offset)", run.get("generated", "")), ("Duration (s)", run.get("duration_s", "")),
            ("Compare (rule kinds)", ", ".join(options.get("rule_kinds", []))),
            ("Matching (options)", ", ".join(x for x, on in (("Normalize XPath", options.get("normalize_xpath")),
                                                           ("Per rulesContext", options.get("per_rules_context"))) if on))]
    for L in run.get("layers") or []:
        lw_ = layer_word(run.get("mode", "layers"), L.get("layer", ""))
        rows.append((f'{lw_} file', L.get("file", "")))
        rows.append((f'{lw_} SHA-256', L.get("sha256", "")))
        rows.append((f'{lw_} marking', L.get("marking", "")))
    record = run.get("record") or {}
    rows += [("Highest marking", run.get("highest_marking", "")),
             ("Record hash (SHA-256)", record.get("record_hash", "")),
             ("Record hash covers", record.get("canonicalization", "")),
             ("Sample", run.get("sample_note", ""))]
    n = len(rows)
    for i, (k, v) in enumerate(rows, 1):
        mono = "SHA-256" in k or k.endswith("file")
        if i == 1:
            label, value = lay.run_first
        elif i == n:
            label, value = lay.run_last
        else:
            label, value = lay.run_mid[0], (lay.run_mono if mono else lay.run_mid[1])
        s.set(i, 1, k, label)
        s.set(i, 2, v, value)
    return s


# Style ids and column records from template_able2.xlsx. Summary keeps the shared styles 1 to 15.
RULES_LAYOUT = SimpleNamespace(
    find_w=[(1, 1, 9.44140625, 18, True), (2, 2, 14.33203125, 18, True), (3, 3, 12.5546875, 18, True),
            (4, 4, 15.5546875, 18, True), (5, 5, 19.44140625, 18, True), (6, 6, 19.6640625, 18, True),
            (7, 7, 50.88671875, 16, True), (8, 10, 56.44140625, 16, False), (11, 11, 8.6640625, 18, True),
            (12, 12, 8.77734375, 18, True), (13, 13, 56.44140625, 16, False), (14, 15, 60.5546875, 16, False),
            (16, 17, 47.77734375, 58, False), (18, 18, 58.44140625, 16, False), (19, 19, 13.44140625, 18, True),
            (20, 20, 11.33203125, 18, True), (21, 21, 8.6640625, 18, True), (22, 22, 8.77734375, 18, True),
            (23, 23, 14.88671875, 18, True), (24, 25, 58.6640625, 16, False), (26, 26, 8.21875, 18, True),
            (27, 27, 26.6640625, 18, True), (28, 28, 46.33203125, 16, False), (29, 29, 48.44140625, 16, False)],
    find_head=[15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 17, 17, 15, 15, 15, 15, 15, 15, 17, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15],
    find_cell=[61, 62, 63, 64, 63, 63, 65, 66, 66, 66, 64, 64, 66, 66, 66, 67, 68, 65, 64, 64, 64, 64, 63, 65, 65, 63, 64, 65, 65],
    find_cat={"Conflict, full": 53, "Conflict, partial": 53, "Loosening": 57, "Widening": 56, "Hardening": 54,
              "Narrowing": 52, "Overlap": 62, "Duplicate": 62},
    find_error=24, find_rec_rating=74, find_rec_text=75,
    find_cf=[("Conflict, full", 15), ("Conflict, partial", 14), ("Loosening", 13), ("Widening", 12),
             ("Hardening", 11), ("Narrowing", 10), ("Overlap", 9), ("Duplicate", 8)],
    find_error_dxf=7,
    coa_w=[(1, 1, 12, 19, True), (2, 2, 14.33203125, 18, True), (3, 3, 7.6640625, 18, True),
           (4, 4, 8.88671875, 18, True), (5, 5, 12.88671875, 18, True), (6, 6, 8, 18, True),
           (7, 7, 16.21875, 18, True), (8, 8, 22.77734375, 19, False), (9, 9, 10.6640625, 18, True),
           (10, 10, 8.44140625, 18, True), (11, 11, 16.5546875, 18, True), (12, 12, 40.88671875, 16, True),
           (13, 13, 24, 60, False), (14, 14, 75.88671875, 20, False)],
    coa_cat={"Conflict, full": 53, "Conflict, partial": 53, "Loosening": 57, "Widening": 56, "Hardening": 54,
             "Narrowing": 52, "Overlap": 55, "Duplicate": 55},
    coa_head=(40, 41, 42), coa_id=28, coa_rank=21, coa_error_rank=24, coa_rating=22, coa_text=26,
    coa_target=23, coa_reason=59, coa_markup=27, coa_cat_default=55, coa_freeze=(0, 1),
    coa_cf=[(2, 6, "Conflict, partial"), (3, 5, "Loosening"), (4, 4, "Widening"), (6, 3, "Narrowing"),
            (7, 2, "Overlap"), (8, 1, "Duplicate")],
    coa_true_dxf=0,
    rule_w=[(1, 1, 8.109375, 39, True), (2, 2, 10.33203125, 29, True), (3, 3, 19.6640625, 29, True),
            (4, 4, 17.21875, 29, True), (5, 5, 44.6640625, 29, False), (6, 6, 6.88671875, 39, True),
            (7, 9, 48.21875, 29, False), (10, 10, 9.5546875, 39, True), (11, 11, 11.5546875, 39, True),
            (12, 12, 25.6640625, 29, False)],
    rule_cell=[43, 44, 45, 44, 44, 22, 44, 44, 45, 22, 21, 46],
    rule_head=(40, 41, 42),
    run_w=[(1, 1, 36.77734375, 30, False), (2, 2, 195.21875, 31, False)],
    run_first=(32, 33), run_mid=(34, 35), run_mono=36, run_last=(37, 38),
)


def _xlsx_path(name):
    """A workbook template beside this module, or in the frozen bundle."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    if os.path.isfile(here):
        return here
    candidates = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(os.path.join(meipass, "reports", name))
        exe = os.path.dirname(os.path.abspath(sys.executable))
        candidates.append(os.path.join(exe, "_internal", "reports", name))
        candidates.append(os.path.join(exe, "reports", name))
    for path in candidates:
        if os.path.isfile(path):
            return path
    return here


def template_path():
    """The evaluation workbook template."""
    return _xlsx_path("template_able.xlsx")


def rules_template_path():
    """The rules-button workbook template."""
    return _xlsx_path("template_able2.xlsx")


def _template_part(name, path=None):
    path = path or template_path()
    with zipfile.ZipFile(path) as book:
        return book.read(name)


def xlsx_bytes(doc, layer_stats=None, layer_objs=None, include_aligned=False, template=None, layout=None):
    marking = doc["run"].get("highest_marking", "")
    path = template or template_path()
    sheets = [summary_sheet(doc), findings_sheet(doc, layout), coa_sheet(doc, layout),
              rules_sheet(doc, layer_objs, include_aligned, layout), run_sheet(doc, layout)]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="xml" ContentType="application/xml"/>'
              '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
              '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
              '<Override PartName="/xl/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
              '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>']
        for i in range(1, len(sheets) + 1):
            ct.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        ct.append("</Types>")
        z.writestr("[Content_Types].xml", "".join(ct))
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                   '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                   '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
                   '</Relationships>')
        wb = [f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook {NS} {RNS}><sheets>']
        rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
        names = []
        for i, sh in enumerate(sheets, 1):
            wb.append(f'<sheet name="{sh.name}" sheetId="{i}" r:id="rId{i}"/>')
            rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
            z.writestr(f"xl/worksheets/sheet{i}.xml", sh.xml(marking))
        rels.append(f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>')
        rels.append(f'<Relationship Id="rId{len(sheets) + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>')
        rels.append("</Relationships>")
        wb.append("</sheets><definedNames>")
        for i, sh in enumerate(sheets):
            if sh.name in ("Findings", "COA"):
                wb.append(f'<definedName name="_xlnm.Print_Titles" localSheetId="{i}">\'{sh.name}\'!$1:$1</definedName>')
            if sh.autofilter:
                a, b = sh.autofilter.split(":")
                ma, mb = re.match(r"([A-Z]+)(\d+)", a), re.match(r"([A-Z]+)(\d+)", b)
                wb.append(f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i}" hidden="1">\'{sh.name}\'!${ma.group(1)}${ma.group(2)}:${mb.group(1)}${mb.group(2)}</definedName>')
        wb.append("</definedNames></workbook>")
        z.writestr("xl/workbook.xml", "".join(wb))
        z.writestr("xl/_rels/workbook.xml.rels", "".join(rels))
        z.writestr("xl/styles.xml", _template_part("xl/styles.xml", path))
        z.writestr("xl/theme/theme1.xml", _template_part("xl/theme/theme1.xml", path))
        z.writestr("docProps/core.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                   'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Analytic BREX Layer Evaluator report</dc:title>'
                   '<dc:creator>Analytic BREX Layer Evaluator</dc:creator></cp:coreProperties>')
        z.writestr("docProps/app.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
                   '<Application>Analytic BREX Layer Evaluator</Application></Properties>')
    return buf.getvalue()
