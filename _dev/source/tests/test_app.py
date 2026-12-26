"""ABLE 1.0.0 application tests: engine categories, change markup, reports, CLI, GUI model, content rules.

Run from the app folder:  python -B -m unittest discover -s tests -v
"""
import csv
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
sys.path.insert(0, str(APP / "tests" / "fixtures"))
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["ABLE_WRITE_PDF"] = "0"
os.environ["ABLE_PDF_SERVER"] = "0"
os.environ["ABLE_EXPORT_LAUNCH"] = "0"

import make_fixtures as MF  # noqa: E402
from able.engine import classify as C  # noqa: E402
from able.engine import loader  # noqa: E402
from able.session import reports_dir, run_iterations, run_layers, write_reports  # noqa: E402

FX = APP / "tests" / "fixtures"
AK = FX / "answer-key"
SEVEN = FX / "seven"
IT = FX / "iterations"
SCHEMA = APP / "schemas" / "findings.schema.able-1.1.json"


def ak_files():
    return {k: glob.glob(str(AK / f"{k}-*.XML"))[0] for k in ("L1", "L2", "L3")}


def reports_before():
    folder = reports_dir()
    os.makedirs(folder, exist_ok=True)
    return folder, set(os.listdir(folder))


def drop_new_reports(folder, before):
    for name in os.listdir(folder):
        if name not in before:
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                os.remove(path)


def validate(doc):
    import jsonschema
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(doc)]


def cli(*args, env=None):
    e = dict(os.environ)
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    if env:
        e.update(env)
    return subprocess.run([sys.executable, "-B", str(APP / "align_brex_cli.py"), *args], capture_output=True,
                          text=True, env=e)


class Engine(unittest.TestCase):
    def test_seven_category_fixtures(self):
        for case, cat, step, up, lo in MF.CASES:
            with self.subTest(case=case):
                d = SEVEN / case
                doc, *_ = run_layers({"L1": str(d / "L1.XML"), "L2": str(d / "L2.XML")})
                self.assertEqual(len(doc["findings"]), 1)
                f = doc["findings"][0]
                self.assertEqual(f["category"], cat)
                self.assertEqual(f["decision_step"], step)
                self.assertEqual(f["severity"], C.STORED_SEVERITY[cat])
                self.assertTrue(f["recommended_fix"])

    def test_answer_key(self):
        doc, *_ = run_layers(ak_files())
        key = json.loads((AK / "expected-findings.json").read_text(encoding="utf-8"))
        got = {(f["pair"], f["rules"][0]["rule_id"], f["rules"][1]["rule_id"]): (f["category"], f["conflict_scope"])
               for f in doc["findings"]}
        exp = {(f["pair"], f["upper_rule"], f["lower_rule"]): (f["category"], f["conflict_scope"])
               for f in key["findings"]}
        self.assertEqual(got, exp)

    def test_schema_1_1_and_record_hash(self):
        doc, *_ = run_layers(ak_files())
        self.assertEqual(doc["schema"], "able.findings/1.1")
        self.assertEqual(validate(doc), [])
        from able.engine.report import APP_REVISION, APP_VERSION, RELEASE_DATE, record_hash
        self.assertEqual(doc["run"]["app_version"], APP_VERSION)
        self.assertEqual(doc["run"]["revision"], APP_REVISION)
        self.assertEqual(doc["run"]["release_date"], RELEASE_DATE)
        self.assertEqual(record_hash(doc), doc["run"]["record"]["record_hash"])

    def test_internal_keys_not_exported(self):
        doc, *_ = run_layers(ak_files())
        for f in doc["findings"]:
            for coa in f["coa"]:
                self.assertNotIn("template", coa)
                self.assertNotIn("_template_index", coa)


class ChangeMarkup(unittest.TestCase):
    def test_layers_coas_carry_markup(self):
        doc, *_ = run_layers(ak_files())
        seen = 0
        ids = {}
        for f in doc["findings"]:
            for coa in f["coa"]:
                cm = coa.get("change_markup")
                self.assertIsNotNone(cm, f["id"])
                if cm.get("markup_snippet"):
                    seen += 1
                    self.assertIn('changeMark="1"', cm["markup_snippet"])
                    self.assertRegex(cm["rfu_id"], r"^rfu-\d{4}$")
                    self.assertEqual(cm["urt"], "urt02")
                    self.assertIn('updateHighlight="1"', cm["markup_snippet"])
                    self.assertNotIn('updateHighlight="0"', cm["markup_snippet"])
                    # simplePara is COA prose only — change markup is on attributes, not in the para text.
                    self.assertNotIn("Change markup attributes:", cm["rfu_text"] or "")
                    self.assertNotIn('changeMark="', cm["rfu_text"] or "")
                    self.assertIn(f'reasonForUpdateRefIds="{cm["rfu_id"]}"', cm["markup_snippet"])
                    ids.setdefault(cm.get("target_dm"), set())
                    ids[cm.get("target_dm")].add(cm["rfu_id"])
        self.assertGreater(seen, 0)

    def test_deletion_tags_rule_and_object_path(self):
        doc, *_ = run_layers(ak_files())
        deletes = [coa["change_markup"] for f in doc["findings"] for coa in f["coa"]
                   if ((coa.get("change_markup") or {}).get("change_type") or "").startswith("delete")
                   and "structureObjectRule" in (coa["change_markup"].get("markup_snippet") or "")]
        whole = [d for d in deletes if re.search(r"<structureObjectRule[^>]*changeType=\"delete\"", d["markup_snippet"])]
        for d in whole:
            self.assertRegex(d["markup_snippet"], r"<objectPath[^>]*changeType=\"delete\"")

    def test_pattern_partial_conflict_markup_has_change_mark(self):
        """Pattern-vs-pattern conflicts leave violating_values empty; CF-1/CF-3 must still tag changeMark."""
        from able.session import demo_brex
        l2, l3 = demo_brex("L2"), demo_brex("L3")
        if not l2 or not l3:
            self.skipTest("demo L2/L3 BREX not present")
        doc, *_ = run_layers({"L2": l2, "L3": l3})
        f = next((x for x in doc["findings"] if x["id"] == "BA-0018"), None)
        if f is None:
            self.skipTest("BA-0018 not in current demo BREX pair")
        self.assertEqual(f.get("violating_values") or [], [])
        for coa in f["coa"]:
            sn = (coa.get("change_markup") or {}).get("markup_snippet") or ""
            self.assertIn('changeMark="1"', sn, coa.get("text"))


class ProgramBrexStandards(unittest.TestCase):
    def test_load_standards_from_program_brex_fixture(self):
        from able.brex_standards import StandardsError, load_standards
        path = FX / "program-brex-standards" / "PROGRAM-BREX-STANDARDS.XML"
        layer = loader.load_layer("L2", str(path))
        std = load_standards(layer)
        self.assertIn(std.source, ("program", "mixed"))
        std.validate_referential_id("rfu-0000", slot="reasonForUpdate_id")
        ok, _ = std.validate_id("acr-0042", element="acronymDefinition", attribute="id")
        self.assertTrue(ok)
        ok, msg = std.validate_id("acr-42", element="acronymDefinition", attribute="id")
        self.assertFalse(ok)
        with self.assertRaises(StandardsError):
            std.validate_referential_id("rfu-1", slot="reasonForUpdate_id")
        self.assertEqual(std.next_id("rfu", []), "rfu-0000")  # no prior ids → first in sequence
        self.assertEqual(std.next_id("rfu", ["rfu-0001", "rfu-0004"]), "rfu-0005")  # last used + 1
        self.assertEqual(std.format_id("acr", 0), "acr-0000")
        # Program patterns for figure/table ids (prefix-[0-9]{4}).
        for el, val in (("figure", "fig-0001"), ("table", "tab-0002"), ("levelledPara", "par-0003")):
            ok, msg = std.validate_id(val, element=el, attribute="id")
            self.assertTrue(ok, msg)

    def test_usaf_program_brex_if_present(self):
        """Optional live check against the USAF program BREX the architect pointed at."""
        from able.brex_standards import load_standards
        usaf = Path(r"C:\Projects\BREXs\LATEST PROGRAM\DMC-USAF-0A00-00-00-00-00A-022A-D_004-01_EN-US.XML")
        if not usaf.is_file():
            self.skipTest("USAF program BREX not on this machine")
        layer = loader.load_layer("L2", str(usaf))
        std = load_standards(layer)
        self.assertEqual(std.source, "program")
        for pref in ("rfu", "acr", "fig", "tab", "par", "stp"):
            self.assertIn(pref, std.prefixes)
        ok, _ = std.validate_id("fig-0001", element="figure", attribute="id")
        self.assertTrue(ok)
        ok, _ = std.validate_id("acr-0001", element="acronymDefinition", attribute="id")
        self.assertTrue(ok)
        ok, _ = std.validate_id("bad-1", element="figure", attribute="id")
        self.assertFalse(ok)

    def test_fallback_without_program_layer(self):
        from able.brex_standards import load_standards
        std = load_standards(None)
        self.assertEqual(std.source, "able_fallback")
        std.validate_referential_id("rfu-0099", slot="reasonForUpdate_id")


class BrexApply(unittest.TestCase):
    def test_rfu_id_must_be_rfu_0000_form(self):
        from able.brex_apply import ApplyError, format_rfu_id, validate_rfu_id
        self.assertEqual(format_rfu_id(0), "rfu-0000")
        self.assertEqual(format_rfu_id(1), "rfu-0001")
        self.assertEqual(format_rfu_id(42), "rfu-0042")
        validate_rfu_id("rfu-0000")
        with self.assertRaises(ApplyError):
            validate_rfu_id("rfu-1")
        with self.assertRaises(ApplyError):
            validate_rfu_id("RFU-0001")
        with self.assertRaises(ApplyError):
            validate_rfu_id("rfu-00001")

    def test_apply_writes_rfu_and_change_mark(self):
        from able.brex_apply import apply_change_markup
        import shutil
        doc, warns, stats, layers = run_layers(ak_files())
        finding = next(f for f in doc["findings"] if any((c.get("change_markup") or {}).get("markup_snippet")
                                                         and (c.get("change_markup") or {}).get("target_dm") == layers["L2"].dmc
                                                         for c in f["coa"]))
        coa = next(c for c in finding["coa"] if (c.get("change_markup") or {}).get("markup_snippet")
                   and c["change_markup"]["target_dm"] == layers["L2"].dmc)
        cm = coa["change_markup"]
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t) / Path(layers["L2"].path).name
            shutil.copy2(layers["L2"].path, dest)
            result = apply_change_markup(str(dest), cm, finding=finding, backup=True)
            self.assertRegex(result["rfu_id"], r"^rfu-\d{4}$")
            text = dest.read_text(encoding="utf-8")
            self.assertIn(f'id="{result["rfu_id"]}"', text)
            self.assertIn('updateReasonType="urt02"', text)
            self.assertIn('updateHighlight="1"', text)
            self.assertIn('changeMark="1"', text)
            self.assertIn(f'reasonForUpdateRefIds="{result["rfu_id"]}"', text)
            self.assertIn('issueType="changed"', text)
            self.assertTrue(result.get("rfu_inserted", True))
            # simplePara must not repeat change-markup attributes (those are on the elements).
            for m in re.finditer(r"<reasonForUpdate\b[^>]*>.*?<simplePara[^>]*>(.*?)</simplePara>", text, re.S):
                para = " ".join(m.group(1).split())
                self.assertNotIn("Change markup attributes:", para)
                self.assertNotIn('changeMark="', para)
                self.assertNotIn("\n", m.group(1).strip())
            # Second apply continues the sequence after the last used rfu-NNNN.
            finding2 = next(f for f in doc["findings"]
                            if f["id"] != finding["id"]
                            and any((c.get("change_markup") or {}).get("markup_snippet")
                                    and (c.get("change_markup") or {}).get("target_dm") == layers["L2"].dmc
                                    for c in f["coa"]))
            coa2 = next(c for c in finding2["coa"] if (c.get("change_markup") or {}).get("markup_snippet")
                        and c["change_markup"]["target_dm"] == layers["L2"].dmc)
            result2 = apply_change_markup(str(dest), coa2["change_markup"], finding=finding2, backup=False)
            self.assertNotEqual(result2["rfu_id"], result["rfu_id"])
            self.assertRegex(result2["rfu_id"], r"^rfu-\d{4}$")
            reloaded = loader.load_layer("L2", str(dest))
            self.assertEqual(reloaded.dmc, layers["L2"].dmc)


class Iterations(unittest.TestCase):
    def test_three_issues(self):
        doc, *_ = run_iterations({"A": str(IT / "A.XML"), "B": str(IT / "B.XML"), "C": str(IT / "C.XML")})
        self.assertEqual(doc["run"]["mode"], "iterations")
        cats = sorted(f["category"] for f in doc["findings"])
        self.assertEqual(cats, ["moved", "relaxed", "removed", "tightened"])   # Reworded dropped (Design 3:53 AM)
        self.assertEqual(validate(doc), [])

    def test_two_issues_identical_no_changes(self):
        doc, *_ = run_iterations({"A": str(IT / "A.XML"), "B": str(IT / "A.XML")})
        self.assertEqual(doc["findings"], [])

    def test_change_markup_delete_is_tightened_and_removed(self):
        d = FX / "iterations-changemark"
        doc, *_ = run_iterations({"A": str(d / "A.XML"), "B": str(d / "B.XML")})
        self.assertEqual(sorted(f["category"] for f in doc["findings"]), ["removed", "tightened"])
        tight = next(f for f in doc["findings"] if f["category"] == "tightened")
        self.assertEqual(tight["object"], "//dmCode/@infoCode")
        live = next(r for r in tight["rules"] if r["layer"] == "B")
        self.assertEqual(live["rule_id"], "R1")
        self.assertEqual(live["object_path"], "//dmCode/@infoCode")
        self.assertEqual(live["allowed_object_flag"], "2")
        self.assertEqual(live["object_value"], ["01"])
        removed = next(f for f in doc["findings"] if f["category"] == "removed")
        self.assertEqual([r["rule_id"] for r in removed["rules"]], ["R2"])
        self.assertEqual(validate(doc), [])


class Reports(unittest.TestCase):
    def setUp(self):
        self.doc, self.warns, self.stats, _ = run_layers(ak_files())

    def test_all_formats(self):
        with tempfile.TemporaryDirectory() as t:
            written = write_reports(self.doc, t, ["html", "xlsx", "csv", "json"], self.stats)
            names = sorted(Path(p).name for p in written)
            for ext in (".html", ".xlsx", ".csv", ".json"):
                self.assertTrue(any(n.endswith(ext) and n.startswith("Analytic-BREX-Layer-Evaluator_") for n in names), ext)
            x = [p for p in written if str(p).endswith(".xlsx")][0]
            with zipfile.ZipFile(x) as z:
                wb = z.read("xl/workbook.xml").decode("utf-8")
                for sheet in ("Summary", "Findings", "COA", "Rules", "Run"):
                    self.assertIn(f'name="{sheet}"', wb)
                # Excel repairs a workbook whose font children are out of schema order.
                font_order = ["b", "i", "strike", "condense", "extend", "outline", "shadow", "u",
                              "vertAlign", "sz", "color", "name", "family", "charset", "scheme"]
                ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
                styles = ET.fromstring(z.read("xl/styles.xml"))
                fonts = list(styles.find(f"{ns}fonts"))
                self.assertGreaterEqual(len(fonts), 1)
                self.assertIn("xl/theme/theme1.xml", z.namelist())
                for font in fonts:
                    indexes = [font_order.index(child.tag[len(ns):]) for child in font]
                    self.assertEqual(indexes, sorted(indexes))
                xfs = list(styles.find(f"{ns}cellXfs"))
                for sheet_name in ("sheet2.xml", "sheet3.xml", "sheet4.xml"):
                    sheet = ET.fromstring(z.read("xl/worksheets/" + sheet_name))
                    header = sheet.find(f"{ns}sheetData/{ns}row")
                    self.assertIsNotNone(header, sheet_name)
                    for cell in header.findall(f"{ns}c"):
                        style = int(cell.get("s") or 0)
                        font = fonts[int(xfs[style].get("fontId") or 0)]
                        self.assertIsNotNone(font.find(f"{ns}b"), (sheet_name, cell.get("r")))
            htmls = [p for p in written if Path(p).name.endswith(".html") and not Path(p).name.endswith(".findings.html")]
            findings = [p for p in written if Path(p).name.endswith(".findings.html")]
            self.assertEqual(len(htmls), 1)
            self.assertEqual(len(findings), 1)
            h = Path(htmls[0]).read_text(encoding="utf-8")
            detail = Path(findings[0]).read_text(encoding="utf-8")
            self.assertIn("Analytic BREX Layer Evaluator", h)
            self.assertIn("size:17in 11in", h)
            self.assertIn("table-header-group", h)
            self.assertIn('class="report-section', h)
            self.assertIn("<thead>", h)
            self.assertIn("overflow-wrap:anywhere", h)
            self.assertRegex(h, r"@media print")
            self.assertIn(Path(findings[0]).resolve().as_uri(), h)
            self.assertIn(Path(htmls[0]).resolve().as_uri(), detail)
            self.assertIn(Path(findings[0]).name[:-5] + ".pdf", h)
            body = re.sub(r"<style>.*?</style>", "", h, flags=re.S)
            for bad in ("Layer L1", "Layer L2", "Layer L3"):
                self.assertNotIn(bad, body)
            for cat in ("Widening", "Hardening"):
                self.assertIn(cat, h)
            # Category finding tables expose column titles in <thead> for print carry-forward.
            self.assertIn("<thead><tr><th>Finding</th>", body)
            for page in (h, detail):
                tail = page[page.rfind('<section class="report-section keep"><h2>Run record</h2>'):]
                self.assertIn("<h2>Run record</h2>", tail)
                self.assertNotIn("Retrieved by", page)
                self.assertIn(">Application Version</th>", tail)
                self.assertIn(">1.0.0</td>", tail)
                self.assertIn(">Revision</th>", tail)
                self.assertIn(">F</td>", tail)
                self.assertIn(">Release Date</th>", tail)
                self.assertIn(">December 22, 2026</td>", tail)
                self.assertLess(tail.index(">Revision</th>"), tail.index(">Release Date</th>"))
                self.assertGreater(page.rfind("Run record"), page.rfind("report-section"))
            book = [p for p in written if str(p).endswith(".xlsx")][0]
            with zipfile.ZipFile(book) as z:
                run_xml = z.read("xl/worksheets/sheet5.xml").decode("utf-8")
            self.assertNotIn("Retrieved by", run_xml)
            self.assertIn("Release Date", run_xml)
            self.assertIn("December 22, 2026", run_xml)
            self.assertIn(">F</t>", run_xml)
            self.assertLess(run_xml.index("Revision"), run_xml.index("Release Date"))
            payload = json.loads(Path([p for p in written if str(p).endswith(".json") and not str(p).endswith(".run.json")][0]).read_text(encoding="utf-8"))
            self.assertEqual(list(payload)[-1], "run")
            self.assertEqual(payload["run"]["revision"], "F")
            self.assertEqual(payload["run"]["release_date"], "December 22, 2026")

    def test_html_spacing_tabloid_and_detail_controls(self):
        from able.reports import html_report
        from able.reports.common import TILES, category_key
        h = html_report.build_html(
            self.doc, self.stats, include_aligned=True,
            findings_href="file:///C:/BREX/reports/sample.findings.html",
            findings_pdf="sample.findings.pdf")
        self.assertIn("@page{size:17in 11in;margin:0.5in}", h)
        self.assertIn(".wrap{width:16in;", h)
        self.assertIn("padding:1in 0.33in", h)
        self.assertNotIn("zoom:var(--report-scale)", h)
        self.assertNotIn("--report-scale", h)
        self.assertIn("zoom:0.9", h)
        self.assertIn('class="gui-light session-sheet eval-report"', h)
        self.assertIn("body.gui-light header.top .result{background-color:#101820;background-image:linear-gradient(#101820,#101820),var(--result-border);color:#FFFFFF}", h)
        self.assertIn("body.gui-dark header.top .result{background-color:#F7F4EF;background-image:linear-gradient(#F7F4EF,#F7F4EF),var(--result-border);color:#000000}", h)
        self.assertIn("border:2pt solid transparent", h)
        self.assertNotIn("border:3pt solid transparent", h)
        self.assertNotIn("border:6.5pt solid transparent", h)
        self.assertIn("header.top .result .compliance{font-family:'Segoe UI',SegoeUI,Arial,sans-serif;font-size:22pt", h)
        self.assertIn("header.top .result .compliance{font-family:'Segoe UI',SegoeUI,Arial,sans-serif;font-size:22pt;line-height:1.05;font-weight:400;font-style:normal", h)
        self.assertNotIn("header.top .result .compliance{font-family:'Segoe UI',SegoeUI,Arial,sans-serif;font-size:22pt;line-height:1.05;font-weight:400;font-style:italic", h)
        self.assertIn("font-style:normal", h)
        self.assertIn("header.top .r-pass .lbl,header.top .r-fail .lbl,header.top .r-review .lbl{font-family:Calibri,Carlito,'Segoe UI','Liberation Sans',Geist,Arial,sans-serif;font-size:9pt", h)
        self.assertIn("header.top .result .word{font-family:Consolas,'Courier New',monospace;font-size:10pt", h)
        self.assertIn("header.top .result .counts{font-family:Consolas,'Courier New',monospace;font-size:9pt", h)
        self.assertIn("header.top .result .counts,header.top .result .n-find,header.top .result .n-sev,header.top .result .n-aligned{font-family:Consolas,'Courier New',monospace;font-size:9pt", h)
        self.assertIn('class="result-lines"', h)
        self.assertIn("header.top .result.rb-optimal .compliance{color:#0070C0}", h)
        self.assertIn("header.top .result.rb-compliant .compliance{color:#339933}", h)
        self.assertIn("header.top .result.rb-noncompliant .compliance{color:#B91C1C}", h)
        self.assertNotIn("linear-gradient(to top left,var(--result-grad-light),var(--result-grad-dark))", h)
        self.assertIn("font-family:'Outfit'", h)
        self.assertNotIn("#1A0000", h)
        self.assertNotIn("#111111", h)
        self.assertIn("background-clip:padding-box,border-box", h)
        self.assertGreater(h.count("background-image:linear-gradient(#101820,#101820),var(--result-border)"), 1)
        self.assertGreater(h.count("background-image:linear-gradient(#F7F4EF,#F7F4EF),var(--result-border)"), 1)
        self.assertNotIn("#FF2BD6", h)
        self.assertNotIn("rb-critical", h)
        self.assertNotIn("rb-mid", h)
        self.assertNotIn("rb-calm", h)
        self.assertNotIn("repeating-linear-gradient", h)
        self.assertIn("header.top .result.rb-optimal{--result-border:linear-gradient(128deg,", h)
        self.assertIn("#B9E6FF 0.00%", h)
        self.assertIn("#F6C445", h)
        self.assertIn("#1E4F86", h)
        self.assertIn("header.top .result.rb-compliant{--result-border:linear-gradient(128deg,", h)
        self.assertIn("#34D37A", h)
        self.assertIn("#8B3A22", h)
        self.assertIn("header.top .result.rb-noncompliant{--result-border:linear-gradient(128deg,", h)
        self.assertIn("#FF1A1A", h)
        self.assertIn("#9B1B30", h)
        self.assertIn("#000000", h)
        self.assertIn("header.top .result.rb-noncompliant::before{", h)
        self.assertIn("border-image:var(--result-border) 1", h)
        self.assertIn("transparent 24deg 31deg", h)
        self.assertNotIn("rb-fractured", h)
        self.assertNotIn("rb-permissive", h)
        self.assertNotIn("rb-cohesive", h)
        self.assertNotIn("rb-normalized", h)
        self.assertIn('class="result r-fail rb-noncompliant"', h)
        self.assertIn("body.eval-report header.top .meta .sep{font-size:1em", h)
        self.assertIn('class="sep"', h)
        self.assertIn("body.eval-report header.top .id{background:#000000;border:6px solid #005BD1", h)
        self.assertIn("body.eval-report header.top .result{text-align:right;justify-content:flex-start;padding:calc(6px + 14px - 2pt) 14px 12px}", h)
        self.assertIn("body.eval-report header.top .result .compliance{font-weight:700}", h)
        self.assertIn("body.eval-report header.top .result .lbl{font-family:'Segoe UI',SegoeUI,Arial,sans-serif;font-size:18px;font-weight:600;letter-spacing:5.5px;line-height:1;text-transform:uppercase;margin-right:-5.5px}", h)
        self.assertIn("body.eval-report.gui-light header.top .result{background-color:#FFFFFF;background-image:linear-gradient(#FFFFFF,#FFFFFF),var(--result-border);color:#000000}", h)
        self.assertIn("body.eval-report.gui-dark header.top .result{background-color:#000000;background-image:linear-gradient(#000000,#000000),var(--result-border);color:#FFFFFF}", h)
        self.assertIn("body.eval-report.gui-light header.top .result.rb-noncompliant{background-image:linear-gradient(#FFFFFF,#FFFFFF)}", h)
        self.assertIn("body.eval-report.gui-dark header.top .result.rb-noncompliant{background-image:linear-gradient(#000000,#000000)}", h)
        self.assertIn("body.eval-report.gui-light header.top .result.rb-optimal .compliance,body.eval-report.gui-light header.top .result.rb-optimal .n-sev .n-val{color:#0070C0}", h)
        self.assertIn("body.eval-report.gui-light header.top .result.rb-compliant .n-sev .n-val{color:#339933}", h)
        self.assertIn("body.eval-report.gui-light header.top .result.rb-noncompliant .n-sev .n-val{color:#C00000}", h)
        self.assertIn("body.eval-report.gui-dark header.top .result.rb-optimal .compliance,body.eval-report.gui-dark header.top .result.rb-optimal .n-sev .n-val{color:#40B0FF}", h)
        self.assertIn("body.eval-report.gui-dark header.top .result.rb-compliant .n-sev .n-val{color:#66CC66}", h)
        self.assertIn("body.eval-report.gui-dark header.top .result.rb-noncompliant .n-sev .n-val{color:#FF4040}", h)
        self.assertIn("border:2pt solid transparent", h)
        self.assertIn("body.eval-report header.top .eyebrow{color:#0093F5;letter-spacing:calc(5.5px * 8.5 * 4 / 3 / 18);font-size:8.5pt", h)
        self.assertIn("body.eval-report header.top h1{font-size:24pt", h)
        self.assertIn("body.eval-report header.top .meta{color:#FFFFFF;font-size:9pt", h)
        self.assertIn("body.eval-report header.top .eyebrow{color:#0369a1;font-size:8.5pt;letter-spacing:1px}", h)
        self.assertIn("body.eval-report header.top .meta{color:#334155;font-size:9pt;line-height:1.35}", h)
        self.assertIn("body.eval-report header.top h1{font-size:24pt;margin:2px 0 6px;color:#111827}", h)
        self.assertIn("body.eval-report header.top .meta .v{color:#00CCFF", h)
        self.assertIn("body.eval-report button.pdf{color:#005BD1;border-color:#005BD1;background:#FFFFFF}", h)
        self.assertIn("body.gui-light header.top .result .counts,body.gui-light header.top .result .n-find,body.gui-light header.top .result .n-sev,body.gui-light header.top .result .n-aligned,body.gui-light header.top .result .n-unit", h)
        self.assertIn("color:#FFFFFF", h)
        self.assertIn("body.gui-dark header.top .result .counts,body.gui-dark header.top .result .n-find,body.gui-dark header.top .result .n-sev,body.gui-dark header.top .result .n-aligned,body.gui-dark header.top .result .n-unit", h)
        self.assertIn("color:#E08A52", h)
        self.assertIn("color:#000000", h)
        self.assertIn("body.gui-light header.top .r-pass .word,body.gui-light header.top .r-fail .word,body.gui-light header.top .r-review .word", h)
        self.assertIn("body.gui-dark header.top .result .n-sev .n-val{color:#800000}", h)
        self.assertIn("body.gui-light header.top .result .n-sev .n-val{color:#FF8A8A}", h)
        dark = html_report.build_html(self.doc, self.stats, theme="dark")
        self.assertIn('class="gui-dark session-sheet eval-report"', dark)
        self.assertIn("body.gui-dark header.top .r-pass .word,body.gui-dark header.top .r-fail .word,body.gui-dark header.top .r-review .word", dark)
        self.assertNotIn("--report-scale", dark)
        self.assertIn("table.findings col.finding{width:11%}", h)
        self.assertIn("table.findings col.pair{width:9%}", h)
        self.assertIn("table.findings col.object{width:20%}", h)
        self.assertIn("table.findings col.governing{width:13%}", h)
        self.assertIn("table.findings col.stronger{width:14%}", h)
        self.assertIn("table.findings col.summary{width:16%}", h)
        self.assertIn("table.findings col.coa{width:17%}", h)
        self.assertIn("table.findings td.id,table.findings td.pair{white-space:nowrap}", h)
        self.assertIn("word-break:normal", h)
        self.assertIn("table.rules-spaced col.layer{width:8%}", h)
        self.assertIn("table.rules-spaced col.rule{width:12%}", h)
        self.assertIn("table.rules-spaced col.context{width:14%}", h)
        self.assertIn("table.rules-spaced col.path{width:28%}", h)
        self.assertIn("table.rules-spaced col.flag{width:6%}", h)
        self.assertIn("table.rules-spaced col.value{width:16%}", h)
        self.assertIn("table.rules-spaced col.line{width:6%}", h)
        self.assertIn("table.rules-spaced col.status{width:10%}", h)
        self.assertIn("table.layers{table-layout:fixed;width:100%;min-width:16in}", h)
        self.assertIn("table.layers col.layer{width:16%}", h)
        self.assertIn("table.layers col.dmc{width:26%}", h)
        self.assertIn("table.layers col.issue{width:8%}", h)
        self.assertIn("table.layers col.issued{width:10%}", h)
        self.assertIn("table.layers col.rules{width:14%}", h)
        self.assertIn("table.layers col.marking{width:14%}", h)
        self.assertIn("table.layers col.hash{width:12%}", h)
        self.assertIn("table.layers td.code,table.layers td.issue,table.layers td.issued,table.layers td.rules,table.layers td.hash{white-space:nowrap}", h)
        self.assertIn('class="card layers"', h)
        self.assertIn('class="m code"', h)
        self.assertIn('class="m hash"', h)
        self.assertIn('class="pdf"', h)
        self.assertIn('>PDF</button>', h)
        self.assertIn('<header class="top">', h)
        self.assertIn("background:#0B0F14", h)
        self.assertIn("border-left:6px solid #0EA5E9", h)
        self.assertIn(".wrap{width:16in;margin:0;padding:0}", h)
        self.assertNotIn("min-width: 16.01in", h)
        self.assertIn(">BREX layer evaluation</div>", h)
        self.assertIn(">Analytic BREX Layer Evaluator Report</h1>", h)
        generated = html_report.header_generated(self.doc["run"])
        self.assertIn(f'<span class="k">Generated</span> <span class="v">{generated}</span>', h)
        self.assertNotIn(" UTC", h.split("<header", 1)[1].split("</header>", 1)[0])
        self.assertIn('<span class="k">Version</span> <span class="v">1.0.0</span> <span class="k">Compared</span>', h)
        self.assertIn('<span class="v">Layer 1 ↔ Layer 2 ↔ Layer 3</span>', h)
        self.assertIn('<span class="k">S1000D Issue</span> <span class="v">4.1.A</span>', h)
        self.assertIn('<span class="k">Rules</span> <span class="v">', h)
        self.assertIn(' compared</span>', h)
        self.assertNotIn('<span class="k">compared</span>', h)
        header = h.split("<header", 1)[1].split("</header>", 1)[0]
        self.assertNotIn("compared in", header)
        self.assertNotIn("Findings", header)
        self.assertNotIn("Aligned or single-layer", header)
        self.assertEqual(header.count('class="meta"'), 2)
        self.assertIn('class="lbl">SESSION RESULT</div>', h)
        self.assertIn("Conformance Posture: <b>Fractured</b></div>", h)
        self.assertIn('<span class="n-unit">findings</span>', h)
        self.assertIn('<span class="n-unit">errors</span>', h)
        self.assertIn('<span class="n-unit">warnings</span>', h)
        self.assertIn('<span class="n-unit">aligned or single-layer</span>', h)
        self.assertIn('class="n-val"', h)
        self.assertIn('class="compliance">Non-Compliant</div>', h)
        self.assertIn('aria-label="Session result: Non-Compliant, Conformance Posture: Fractured"', h)
        self.assertNotIn("Conformance Posture: <b>Fragmented</b></div>", h)
        self.assertIn("color:#E08A52", h)
        self.assertLess(h.index('class="compliance">Non-Compliant</div>'), h.index("Conformance Posture: <b>Fractured</b></div>"))
        self.assertIn("color:#FFFFFF", h)
        self.assertIn("color:#0070C0", h)
        self.assertIn("color:#339933", h)
        self.assertIn("color:#B91C1C", h)
        self.assertIn("color:#800000", h)
        self.assertNotIn("color:#21AC4B", h)
        self.assertNotIn("color:#FFCF0E", h)
        self.assertNotIn("color:#BCEF1E", h)
        self.assertNotIn("color:#9D479E", h)
        self.assertIn('class="n-find"', h)
        self.assertIn('class="n-sev"', h)
        self.assertIn('class="n-aligned"', h)
        self.assertNotIn('class="n-rest"', h)
        self.assertNotIn(">REVIEW<", h)
        self.assertNotIn(">PASSED<", h)
        self.assertNotIn(">Cohesive<", h)
        from able.gui_model import verdict_state
        from able.reports.common import session_border_class, session_category, verdict
        run = dict(mode="layers", layers=[], aligned_or_single=0, duration_s=1)
        widen = dict(run=run, findings=[dict(category="widening", severity="warning")])
        clean = dict(run=run, findings=[])
        conflict = dict(run=run, findings=[dict(category="conflict", severity="error", conflict_scope="partial")])
        loosening = dict(run=run, findings=[dict(category="loosening", severity="error")])
        duplicate = dict(run=run, findings=[dict(category="duplicate", severity="warning")])
        hardening = dict(run=run, findings=[dict(category="hardening", severity="info")])
        self.assertEqual(verdict(conflict), "1 error to resolve")
        self.assertEqual(verdict(loosening), "1 error to resolve")
        self.assertEqual(verdict(widen), "Permissive")
        self.assertEqual(verdict(duplicate), "Overlapping")
        self.assertEqual(verdict(hardening), "Coherent")
        self.assertEqual(verdict(clean), "Cohesive")
        self.assertEqual(verdict(clean, stopped=True), "Stopped · partial results")
        self.assertEqual(verdict_state("done", "layers", conflict)[1], "1 error to resolve")
        self.assertEqual(verdict_state("done", "layers", conflict)[3], "conflict")
        self.assertEqual(verdict_state("done", "layers", loosening)[1], "1 error to resolve")
        self.assertEqual(verdict_state("done", "layers", widen)[1], "Permissive")
        self.assertEqual(verdict_state("done", "layers", clean)[1], "Cohesive")
        none_iter = dict(run=dict(mode="iterations"), findings=[])
        moved_iter = dict(run=dict(mode="iterations"), findings=[dict(category="moved", severity="info", change_types=["moved"])])
        relaxed_iter = dict(run=dict(mode="iterations"), findings=[dict(category="relaxed", severity="warning", change_types=["relaxed"])])
        tight_iter = dict(run=dict(mode="iterations"), findings=[dict(category="tightened", severity="info", change_types=["tightened"])])
        self.assertEqual(verdict(none_iter), "No rule differences")
        self.assertEqual(verdict_state("done", "iterations", none_iter)[1], "No rule differences")
        self.assertEqual(verdict(moved_iter), "Disjointed")
        self.assertEqual(verdict(relaxed_iter), "Fragmented")
        self.assertEqual(verdict(tight_iter), "Coherent")
        self.assertEqual(session_category([dict(category="conflict", conflict_scope="full")]), "Fractured")
        self.assertEqual(session_category([dict(category="conflict", conflict_scope="partial")]), "Fractured")
        self.assertEqual(session_category([dict(category="loosening")]), "Fragmented")
        self.assertEqual(session_category([dict(category="removed")]), "Fragmented")
        self.assertEqual(session_category([dict(category="moved", change_types=["moved"])]), "Disjointed")
        self.assertEqual(session_category([dict(category="moved", change_types=["moved", "relaxed"])]), "Fragmented")
        self.assertEqual(session_category([dict(category="moved", change_types=["moved", "tightened"])]), "Coherent")
        self.assertEqual(session_category([
            dict(category="moved", change_types=["moved"]),
            dict(category="tightened", change_types=["tightened"]),
        ]), "Disjointed")
        self.assertEqual(session_category([dict(
            category="moved", change_types=["moved"],
            step_changes=[dict(change_types=["added"]), dict(change_types=["moved"])],
        )]), "Disjointed")
        self.assertEqual(session_category([dict(category="widening")]), "Permissive")
        self.assertEqual(session_category([dict(category="duplicate")]), "Overlapping")
        self.assertEqual(session_category([dict(category="overlap")]), "Overlapping")
        self.assertEqual(session_category([dict(category="hardening")]), "Coherent")
        self.assertEqual(session_category([dict(category="narrowing")]), "Coherent")
        self.assertEqual(session_category([dict(category="added")]), "Coherent")
        self.assertEqual(session_category([dict(category="tightened")]), "Coherent")
        self.assertEqual(session_category([]), "Cohesive")
        self.assertNotEqual(session_category([dict(category="duplicate")]), "Normalized")
        mixed = [dict(category="duplicate", severity="warning"), dict(category="conflict", severity="error")]
        self.assertEqual(session_category(mixed), "Fractured")
        self.assertEqual(session_border_class([dict(category="conflict", severity="error")]), "rb-noncompliant")
        self.assertEqual(session_border_class([dict(category="loosening", severity="error")]), "rb-noncompliant")
        self.assertEqual(session_border_class([dict(category="moved", severity="info")]), "rb-noncompliant")
        self.assertEqual(session_border_class([dict(category="widening", severity="warning")]), "rb-compliant")
        self.assertEqual(session_border_class([dict(category="duplicate", severity="warning")]), "rb-compliant")
        self.assertEqual(session_border_class([dict(category="overlap", severity="warning")]), "rb-compliant")
        self.assertEqual(session_border_class([dict(category="hardening", severity="info")]), "rb-compliant")
        self.assertEqual(session_border_class([dict(category="narrowing", severity="info")]), "rb-compliant")
        self.assertEqual(session_border_class([]), "rb-optimal")
        self.assertEqual(session_border_class(mixed), "rb-noncompliant")
        self.assertNotEqual(session_border_class([dict(category="duplicate")]), "rb-normalized")
        calm_card = html_report._result_card(
            dict(findings=[dict(category="hardening", severity="info")]),
            dict(aligned_or_single=4))
        self.assertIn('class="result r-pass rb-compliant"', calm_card)
        self.assertIn("Conformance Posture: <b>Coherent</b></div>", calm_card)
        self.assertIn('class="compliance">Compliant</div>', calm_card)
        self.assertIn('aria-label="Session result: Compliant, Conformance Posture: Coherent"', calm_card)
        mid_card = html_report._result_card(
            dict(findings=[dict(category="widening", severity="warning")]),
            dict(aligned_or_single=0))
        self.assertIn('class="result r-pass rb-compliant"', mid_card)
        self.assertIn("Conformance Posture: <b>Permissive</b></div>", mid_card)
        self.assertIn('class="compliance">Compliant</div>', mid_card)
        loose_card = html_report._result_card(
            dict(findings=[dict(category="loosening", severity="error")]),
            dict(aligned_or_single=0))
        self.assertIn('class="result r-review rb-noncompliant"', loose_card)
        self.assertIn("Conformance Posture: <b>Fragmented</b></div>", loose_card)
        self.assertIn('class="compliance">Non-Compliant</div>', loose_card)
        dup_card = html_report._result_card(
            dict(findings=[dict(category="duplicate", severity="warning")]),
            dict(aligned_or_single=1))
        self.assertIn('class="result r-pass rb-compliant"', dup_card)
        self.assertIn("Conformance Posture: <b>Overlapping</b></div>", dup_card)
        self.assertIn('class="compliance">Compliant</div>', dup_card)
        self.assertNotIn("Normalized", dup_card)
        empty_card = html_report._result_card(dict(findings=[]), dict(aligned_or_single=2))
        self.assertIn('class="result r-pass rb-optimal"', empty_card)
        self.assertIn("Conformance Posture: <b>Cohesive</b></div>", empty_card)
        self.assertIn('<span class="n-unit">findings</span>', empty_card)
        self.assertIn('<span class="n-unit">errors</span>', empty_card)
        self.assertIn('<span class="n-unit">warnings</span>', empty_card)
        self.assertIn(" • ", empty_card)
        self.assertIn('class="compliance">Optimized</div>', empty_card)
        self.assertIn('class="n-find"', empty_card)
        self.assertIn('class="n-sev"', empty_card)
        self.assertIn('class="n-aligned"', empty_card)
        moved_card = html_report._result_card(
            dict(findings=[dict(category="moved", severity="info", change_types=["moved"])]),
            dict(aligned_or_single=0))
        self.assertIn('class="result r-pass rb-noncompliant"', moved_card)
        self.assertIn("Conformance Posture: <b>Disjointed</b></div>", moved_card)
        self.assertIn('class="compliance">Non-Compliant</div>', moved_card)
        self.assertIn("th{font-size:9pt;font-weight:700;", h)
        self.assertIn("font-size:9pt", h)
        self.assertIn("font-family:Geist,'Segoe UI',Arial,sans-serif;font-size:9pt", h)
        self.assertIn("window.print()", h)
        self.assertIn("button.pdf{display:none !important}", h)
        self.assertIn("word-break:normal;overflow-wrap:break-word", h)
        groups = {}
        for finding in self.doc["findings"]:
            groups.setdefault(category_key(finding), []).append(finding)
        n_tables = sum(1 for key in TILES if groups.get(key))
        self.assertGreater(n_tables, 2)
        self.assertEqual(h.count("findings findings-spaced"), n_tables)
        self.assertIn('<col class="finding">', h)
        self.assertIn('<td class="m id">', h)
        self.assertIn('<td class="m pair">', h)
        self.assertIn('<td class="path">', h)
        self.assertIn('class="card rules-list rules-spaced"', h)
        self.assertIn('<col class="path">', h)
        self.assertIn('<td class="m path">', h)
        self.assertIn('class="brex-home">BREX compared</button>', h)
        self.assertIn('class="detail-jump" href="file:///C:/BREX/reports/sample.findings.html"', h)
        self.assertIn('data-pdf-href="sample.findings.pdf"', h)
        self.assertNotIn("<details", h)
        self.assertNotIn('id="finding-detail"', h)
        self.assertIn("beforeprint", h)
        self.assertIn("afterprint", h)
        detail = html_report.build_findings_html(
            self.doc, self.stats, report_href="file:///C:/BREX/reports/sample.html")
        self.assertEqual(detail.count('<header class="top">'), 1)
        self.assertIn('id="finding-detail"', detail)
        self.assertIn(">Findings detail</h2>", detail)
        self.assertIn('class="brex-home" href="file:///C:/BREX/reports/sample.html">BREX compared</a>', detail)
        self.assertIn('id="expand-findings" class="expand">Expand</button>', detail)
        self.assertIn('id="collapse-findings" class="collapse">Collapse</button>', detail)
        self.assertIn("<details>", detail)
        self.assertNotIn("<details open>", detail)
        self.assertIn('class="sheet"', detail)
        self.assertEqual(detail.count("findings findings-spaced"), 0)
        self.assertIn("beforeprint", detail)
        self.assertIn("afterprint", detail)
        self.assertIn('class="pdf"', detail)
        self.assertIn('>PDF</button>', detail)
        self.assertIn("window.print()", detail)
        self.assertIn('id="expand-findings"', detail)
        self.assertIn('id="collapse-findings"', detail)
        self.assertIn("table.layers col.dmc{width:26%}", detail)
        self.assertIn("th{font-size:9pt;font-weight:700;", detail)
        self.assertIn("@page{size:17in 11in;margin:0.5in}", detail)
        self.assertIn('setOpen(true)', detail)
        self.assertIn('setOpen(false)', detail)

    def test_selected_format_launches_with_the_html_report(self):
        from able.session import open_reports, report_launch_paths
        from able import session as S
        written = [
            r"C:\BREX\reports\A.xlsx",
            r"C:\BREX\reports\A.csv",
            r"C:\BREX\reports\A.json",
            r"C:\BREX\reports\A.run.json",
            r"C:\BREX\reports\A.html",
            r"C:\BREX\reports\A.findings.html",
            r"C:\BREX\reports\A.pdf",
            r"C:\BREX\reports\A.findings.pdf",
        ]
        html_launch = [r"C:\BREX\reports", r"C:\BREX\reports\A.html"]
        xlsx_launch = [r"C:\BREX\reports", r"C:\BREX\reports\A.xlsx"]
        csv_launch = [r"C:\BREX\reports", r"C:\BREX\reports\A.csv"]
        json_launch = [r"C:\BREX\reports", r"C:\BREX\reports\A.json"]
        self.assertEqual(report_launch_paths(written, ["xlsx"]), xlsx_launch)
        self.assertEqual(report_launch_paths(written, ["html"]), html_launch)
        self.assertEqual(report_launch_paths(written, ["html", "xlsx"]), html_launch)
        self.assertEqual(report_launch_paths(written, ["csv", "json"]), csv_launch)
        self.assertEqual(report_launch_paths(written, ["html", "csv", "json"]), html_launch)
        self.assertEqual(report_launch_paths(written, ["json"]), json_launch)
        for combo in (["html"], ["html", "xlsx"], ["html", "csv"], ["html", "json"],
                      ["html", "xlsx", "csv"], ["html", "xlsx", "json"], ["html", "csv", "json"],
                      ["html", "xlsx", "csv", "json"], ["xlsx"], ["csv"], ["json"],
                      ["xlsx", "csv"], ["xlsx", "json"], ["csv", "json"], ["xlsx", "csv", "json"]):
            launched = report_launch_paths(written, combo)
            self.assertEqual(launched, list(dict.fromkeys(launched)), combo)
            self.assertEqual(launched.count(r"C:\BREX\reports"), 1, combo)
            htmls = [path for path in launched if path.lower().endswith(".html")]
            self.assertEqual(len(htmls), len(set(htmls)), combo)
            self.assertLessEqual(len(htmls), 1, combo)
            self.assertNotIn(r"C:\BREX\reports\A.findings.html", launched, combo)
            if "html" in combo:
                self.assertEqual(launched, html_launch, combo)
            elif "xlsx" in combo:
                self.assertEqual(launched, xlsx_launch, combo)
            elif "csv" in combo:
                self.assertEqual(launched, csv_launch, combo)
            else:
                self.assertEqual(launched, json_launch, combo)
        calls = []
        real = S._open_path
        real_pages = S._open_html_pages
        S._open_path = lambda path: calls.append(("open", path)) or True
        S._open_html_pages = lambda paths: calls.append(("page", list(paths))) or True
        try:
            self.assertEqual(open_reports(written[:1]), [])
            os.environ["ABLE_EXPORT_LAUNCH"] = "1"
            launched = report_launch_paths(written, ["html", "xlsx"])
            self.assertEqual(open_reports(launched), launched)
            self.assertEqual(calls, [
                ("open", r"C:\BREX\reports"),
                ("page", [r"C:\BREX\reports\A.html"]),
            ])
            calls.clear()
            both = [r"C:\BREX\reports", r"C:\BREX\reports\A.findings.html", r"C:\BREX\reports\A.html"]
            self.assertEqual(open_reports(both), [r"C:\BREX\reports", r"C:\BREX\reports\A.html"])
            self.assertEqual(calls, [
                ("open", r"C:\BREX\reports"),
                ("page", [r"C:\BREX\reports\A.html"]),
            ])
            self.assertNotIn(("open", r"C:\BREX\reports\A.xlsx"), calls)
            calls.clear()
            book_launch = report_launch_paths(written, ["xlsx"])
            self.assertEqual(open_reports(book_launch), book_launch)
            self.assertEqual(calls, [("open", r"C:\BREX\reports"), ("open", r"C:\BREX\reports\A.xlsx")])
        finally:
            S._open_path = real
            S._open_html_pages = real_pages
            os.environ["ABLE_EXPORT_LAUNCH"] = "0"
        with tempfile.TemporaryDirectory() as t:
            produced = write_reports(self.doc, t, ["xlsx"], self.stats)
            htmls = [p for p in produced if p.endswith(".html") and not p.endswith(".findings.html")]
            findings = [p for p in produced if p.endswith(".findings.html")]
            books = [p for p in produced if p.endswith(".xlsx")]
            self.assertEqual(htmls, [])
            self.assertEqual(findings, [])
            self.assertEqual(len(books), 1)
            self.assertEqual(report_launch_paths(produced, ["xlsx"]),
                             [os.path.dirname(books[0]), books[0]])
            html_written = write_reports(self.doc, t, ["html", "xlsx"], self.stats)
            htmls = [p for p in html_written if p.endswith(".html") and not p.endswith(".findings.html")]
            findings = [p for p in html_written if p.endswith(".findings.html")]
            self.assertEqual(len(htmls), 1)
            self.assertEqual(len(findings), 1)
            self.assertEqual(report_launch_paths(html_written, ["html", "xlsx"]),
                             [os.path.dirname(books[0]), htmls[0]])
            self.assertNotIn(findings[0], report_launch_paths(html_written, ["html", "xlsx"]))
            page = Path(htmls[0]).read_text(encoding="utf-8")
            self.assertIn('class="pdf"', page)
            self.assertIn('>PDF</button>', page)
            self.assertIn("window.print()", page)
        others = ("xlsx", "csv", "json")
        for mask in range(16):
            selected = [fmt for i, fmt in enumerate(("html",) + others) if mask & (1 << i)]
            if not selected:
                continue
            with tempfile.TemporaryDirectory() as t:
                produced = write_reports(self.doc, t, selected, self.stats)
                names = [os.path.basename(path).lower() for path in produced]
                html_present = any(name.endswith(".html") and not name.endswith(".findings.html") for name in names)
                findings_present = any(name.endswith(".findings.html") for name in names)
                self.assertEqual(html_present, "html" in selected, selected)
                self.assertEqual(findings_present, "html" in selected, selected)
                for fmt in others:
                    present = any(name.endswith("." + fmt) and not name.endswith(".run.json") for name in names)
                    self.assertEqual(present, fmt in selected, (selected, fmt, names))
                launched = report_launch_paths(produced, selected)
                self.assertEqual(launched[0], t)
                self.assertEqual(len(launched), len(set(launched)))
                html_launched = [path for path in launched if path.lower().endswith(".html")]
                if "html" in selected:
                    self.assertEqual(len(html_launched), 1, selected)
                    self.assertFalse(html_launched[0].lower().endswith(".findings.html"), selected)
                else:
                    self.assertEqual(html_launched, [], selected)
                    chosen = next(fmt for fmt in ("xlsx", "csv", "json") if fmt in selected)
                    self.assertEqual(len(launched), 2, selected)
                    self.assertTrue(launched[1].lower().endswith("." + chosen), selected)

    def test_report_window_is_the_page_anchored_left_or_centered(self):
        from able.report_window import (PAGE_HEIGHT_IN, PAGE_WIDTH_IN, chromium_command, report_client_size,
                                        report_size_px, report_window_box)
        self.assertEqual((PAGE_WIDTH_IN, PAGE_HEIGHT_IN), (17, 11))
        self.assertEqual(report_size_px(96, 96), (17 * 96, 11 * 96))
        sheet_w = 17 * 96
        # A tall screen keeps the 17 by 11 ratio and centers the window.
        tall_w, tall_h, tall_fits = report_client_size(1080, 1920, 96, 96)
        self.assertEqual(tall_w, 1080)
        self.assertEqual(tall_h, int(round(1080 * 11 / 17)))
        self.assertFalse(tall_fits)
        tall = report_window_box(0, 0, 1080, 1920)
        self.assertEqual(tall, (0, (1920 - tall_h) // 2, tall_w, tall_h))
        wide_w, wide_h, wide_fits = report_client_size(1920, 1080, 96, 96)
        self.assertTrue(wide_fits)
        self.assertEqual(wide_h, 1080)
        self.assertEqual(wide_w, int(round(1080 * 17 / 11)))
        wide = report_window_box(0, 0, 1920, 1080)
        self.assertEqual(wide, (0, 0, wide_w, wide_h))
        framed_w, framed_h, framed_fits = report_client_size(2000, 1200, 96, 96, 8, 40, 8, 8)
        self.assertTrue(framed_fits)
        self.assertEqual(framed_h, 1200 - 48)
        self.assertEqual(framed_w, int(round(framed_h * 17 / 11)))
        framed = report_window_box(10, 20, 2000, 1200, 8, 40, 8, 8)
        self.assertEqual(framed, (10, 20, framed_w + 16, framed_h + 48))
        command = chromium_command("msedge", r"C:\BREX\reports\A.html", wide)
        self.assertNotIn("--start-fullscreen", command)
        self.assertTrue(any(part.startswith("--app=") for part in command))
        self.assertIn("--window-size=%d,%d" % (wide_w, wide_h), command)
        self.assertIn("--window-position=%d,%d" % (0, 0), command)

    def test_pdf_button_saves_beside_the_html_file(self):
        import urllib.error
        import urllib.request
        import able.session as S
        import able.reports.pdf_print as pdf_print
        from able.reports import pdf_server
        saved = []

        def fake_save(path):
            pdf = pdf_print.pdf_path_for(path)
            Path(pdf).write_bytes(b"%PDF-1.4")
            saved.append(pdf)
            return pdf

        real_session = S.save_html_pdf
        real_print = pdf_print.save_html_pdf
        S.save_html_pdf = fake_save
        pdf_print.save_html_pdf = fake_save
        os.environ["ABLE_PDF_SERVER"] = "1"
        os.environ["ABLE_WRITE_PDF"] = "1"
        try:
            with tempfile.TemporaryDirectory() as t:
                produced = write_reports(self.doc, t, ["html"], self.stats)
                htmls = [p for p in produced if p.endswith(".html") and not p.endswith(".findings.html")]
                findings = [p for p in produced if p.endswith(".findings.html")]
                self.assertEqual(saved[:2], [htmls[0][:-5] + ".pdf", findings[0][:-5] + ".pdf"])
                page = Path(htmls[0]).read_text(encoding="utf-8")
                url = re.search(r"""xhr\.open\('POST',"([^"]+)",true\)""", page)
                token = re.search(r"""xhr\.send\("([^"]+)"\+""", page)
                self.assertIsNotNone(url)
                self.assertIsNotNone(token)
                name = os.path.basename(findings[0])
                body = (token.group(1) + "\n" + name).encode("utf-8")
                request = urllib.request.Request(url.group(1), data=body, method="POST")
                request.add_header("Content-Type", "text/plain")
                with urllib.request.urlopen(request, timeout=5) as response:
                    self.assertEqual(response.status, 200)
                self.assertTrue(Path(findings[0][:-5] + ".pdf").is_file())
                launched = []
                kept = []
                real_open = S._open_path
                import able.pdf_window as pdf_window
                real_keep = pdf_window.keep_pdf_on_top
                S._open_path = lambda path: launched.append(path) or True
                pdf_window.keep_pdf_on_top = lambda path: kept.append(path)
                os.environ["ABLE_EXPORT_LAUNCH"] = "1"
                try:
                    request = urllib.request.Request(url.group(1), data=body, method="POST")
                    request.add_header("Content-Type", "text/plain")
                    with urllib.request.urlopen(request, timeout=5) as response:
                        self.assertEqual(response.status, 200)
                    pdf = findings[0][:-5] + ".pdf"
                    self.assertEqual(launched, [os.path.abspath(t), pdf])
                    self.assertEqual(kept, [pdf])
                    self.assertEqual(len(launched), len(set(launched)))
                    self.assertTrue(pdf_window.is_able_html_report("Analytic BREX Layer Evaluator report"))
                    self.assertFalse(pdf_window.is_able_html_report("ABLE message"))
                finally:
                    S._open_path = real_open
                    pdf_window.keep_pdf_on_top = real_keep
                    os.environ["ABLE_EXPORT_LAUNCH"] = "0"
                escaped = (token.group(1) + "\n../secret.html").encode("utf-8")
                request = urllib.request.Request(url.group(1), data=escaped, method="POST")
                request.add_header("Content-Type", "text/plain")
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(request, timeout=5)
                self.assertEqual(caught.exception.code, 403)
        finally:
            S.save_html_pdf = real_session
            pdf_print.save_html_pdf = real_print
            os.environ["ABLE_PDF_SERVER"] = "0"
            os.environ["ABLE_WRITE_PDF"] = "0"
            pdf_server.stop_server()

    def test_pdf_command_targets_the_sibling_file(self):
        from able.reports.pdf_print import find_browsers, pdf_path_for, print_command, render_pdf
        html = os.path.join(tempfile.gettempdir(), "A.findings.html")
        pdf = pdf_path_for(html)
        self.assertEqual(pdf, os.path.join(tempfile.gettempdir(), "A.findings.pdf"))
        command = print_command("msedge", html, pdf)
        self.assertIn("--print-to-pdf=" + pdf, command)
        self.assertIn("--headless=new", command)
        self.assertIn("--no-pdf-header-footer", command)
        browsers = find_browsers()
        if not browsers:
            self.skipTest("no browser")
        with tempfile.TemporaryDirectory() as t:
            page = os.path.join(t, "page.html")
            out = os.path.join(t, "page.pdf")
            Path(page).write_text(
                "<!DOCTYPE html><html><head><style>@page{size:17in 11in;margin:0.5in}"
                "body{margin:0}</style></head><body><p>Tabloid landscape</p></body></html>",
                encoding="utf-8")
            self.assertTrue(render_pdf(browsers[0], page, out, timeout=60))
            data = Path(out).read_bytes()
            self.assertTrue(data.startswith(b"%PDF"))
            boxes = re.findall(rb"/MediaBox\s*\[\s*([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s*\]", data)
            self.assertTrue(boxes)
            width = float(boxes[0][2]) - float(boxes[0][0])
            height = float(boxes[0][3]) - float(boxes[0][1])
            self.assertAlmostEqual(width, 17 * 72, delta=2)
            self.assertAlmostEqual(height, 11 * 72, delta=2)

    def test_csv_47_columns_bom(self):
        with tempfile.TemporaryDirectory() as t:
            written = write_reports(self.doc, t, ["csv"], self.stats)
            p = [p for p in written if str(p).endswith(".csv")][0]
            raw = Path(p).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            self.assertIn(b"\r\n", raw)
            rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            self.assertEqual(len(rows[0]), 47)
            finding_rows = rows[1:1 + len(self.doc["findings"])]
            self.assertEqual(len(finding_rows), len(self.doc["findings"]))
            self.assertTrue(all(len(row) == 47 for row in finding_rows))
            tail = rows[1 + len(self.doc["findings"]):]
            self.assertEqual(tail[0], [])
            self.assertEqual(tail[1], ["Run record"])
            labels = [row[0] for row in tail[2:] if row]
            self.assertNotIn("Retrieved by:", [row[0] for row in tail if row])
            self.assertEqual(labels[labels.index("Revision") + 1], "Release Date")
            self.assertIn("December 22, 2026", [row[1] for row in tail if len(row) > 1])
            self.assertEqual(tail[-1][0], "Record hash check")
            comps = [n for n in os.listdir(t) if n.endswith(".run.json")]
            self.assertTrue(comps)
            run_doc = json.loads(Path(os.path.join(t, comps[0])).read_text(encoding="utf-8"))
            self.assertEqual(list(run_doc)[-1], "run")
            self.assertEqual(run_doc["run"]["revision"], "F")
            self.assertEqual(run_doc["run"]["app_version"], "1.0.0")


class CommandLine(unittest.TestCase):
    def test_compare_exit_1_on_errors(self):
        f = ak_files()
        folder, before = reports_before()
        try:
            r = cli("compare", "--l1", f["L1"], "--l2", f["L2"], "--l3", f["L3"], "--format", "json", "--out", folder)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("Analytic BREX Layer Evaluator 1.0.0", r.stdout)
            self.assertIn("errors to resolve", r.stdout)
            self.assertTrue(any(name.endswith(".json") for name in os.listdir(folder) if name not in before))
        finally:
            drop_new_reports(folder, before)

    def test_iterations_and_verify(self):
        folder, before = reports_before()
        try:
            r = cli("iterations", "--a", str(IT / "A.XML"), "--b", str(IT / "B.XML"), "--c", str(IT / "C.XML"),
                    "--format", "json")
            self.assertIn(r.returncode, (0, 1), r.stderr)
            js = [os.path.join(folder, name) for name in os.listdir(folder)
                  if name not in before and name.endswith(".json") and not name.endswith(".run.json")]
            self.assertTrue(js)
            v = cli("verify", js[0])
            self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
        finally:
            drop_new_reports(folder, before)

    def test_usage_and_input_errors(self):
        f = ak_files()
        self.assertEqual(cli("compare", "--l1", f["L1"]).returncode, 3)
        self.assertEqual(cli("compare", "--l1", f["L1"], "--l2", "/nonexistent.XML").returncode, 2)
        folder, before = reports_before()
        try:
            r = cli("compare", "--l1", f["L1"], "--l2", f["L2"], "--format", "html")
            self.assertIn(r.returncode, (0, 1), r.stderr)
            self.assertTrue(any(name.endswith(".html") for name in os.listdir(folder) if name not in before))
        finally:
            drop_new_reports(folder, before)
        r = cli("compare", "--l1", f["L1"], "--l2", f["L2"], "--format", "json", "--out", "C:\\BREX\\reports")
        self.assertEqual(r.returncode, 3)
        self.assertEqual(r.stderr.strip(), "error: reports are written to " + reports_dir())
        r = cli("compare", "--help")
        self.assertIn("builtin", r.stdout)

    def test_e011_unknown_option(self):
        r = cli("compare", "--kinds")
        self.assertEqual(r.returncode, 3)
        self.assertEqual(r.stderr.strip(), "error: unknown option --kinds (ABLE-E011)")
        r = cli("compare", "--foo", "--bar")
        self.assertEqual(r.returncode, 3)
        self.assertEqual(r.stderr.strip(), "error: unknown option --foo --bar (ABLE-E011)")

    def test_e020_stopped(self):
        from unittest.mock import patch
        from io import StringIO
        from able import cli as C
        f = ak_files()
        buf = StringIO()
        with patch("able.cli.run_layers", side_effect=KeyboardInterrupt), patch("sys.stderr", buf):
            code = C.main(["compare", "--l1", f["L1"], "--l2", f["L2"]])
        self.assertEqual(code, 4)
        self.assertEqual(buf.getvalue().strip(), "error: stopped (ABLE-E020)")


class GuiModel(unittest.TestCase):
    def test_chip_order_and_filters(self):
        from able.gui_model import CHIP_ORDER, visible_findings
        self.assertEqual(list(CHIP_ORDER), ["conflict", "loosening", "widening", "hardening", "narrowing", "overlap",
                                            "duplicate"])
        doc, *_ = run_layers(ak_files())
        fs = doc["findings"]
        self.assertEqual(len(visible_findings(fs, "all", "all", "")), len(fs))
        conf = visible_findings(fs, "conflict", "all", "")
        self.assertTrue(all(f["category"] == "conflict" for f in conf))
        both = visible_findings(fs, "conflict", "L1-L2", "")
        self.assertTrue(all(f["pair"] == "L1-L2" for f in both))
        sub = visible_findings(fs, "all", "all", "INFOCODE")
        self.assertTrue(all("infocode" in json.dumps(f).lower() for f in sub))

    def test_tokens_no_purple(self):
        from able.theme import LIGHT, DARK
        want = {"conflict": ("#D3122F", "#F16D80"), "loosening": ("#9A3412", "#F2B24C"),
                "widening": ("#1E5A8A", "#8DB4E2"), "hardening": ("#0F766E", "#2DD4BF"),
                "narrowing": ("#065F46", "#6EE7B7"), "overlap": ("#475569", "#A3B1C2"),
                "duplicate": ("#475569", "#A3B1C2")}
        for cat, (l, d) in want.items():
            self.assertEqual(LIGHT[cat].upper(), l, cat)
            self.assertEqual(DARK[cat].upper(), d, cat)
        for th in (LIGHT, DARK):
            for k, v in th.items():
                if isinstance(v, str):
                    self.assertNotIn(v.upper(), ("#5B21B6", "#C4B5FD", "#7C3AED", "#8B5CF6"), k)


class ContentRules(unittest.TestCase):
    EXT = (".py", ".md", ".json", ".txt", ".iss", ".ps1")

    def files(self):
        for p in APP.rglob("*"):
            if p.is_file() and p.suffix in self.EXT and "screenshots" not in p.parts:
                yield p

    def test_no_legacy_names(self):
        legacy = ["BREX " + "Alignment Engine", r"\bBA" + r"E\b"]
        for p in self.files():
            t = p.read_text(encoding="utf-8", errors="replace")
            for pat in legacy:
                self.assertIsNone(re.search(pat, t), f"{pat} in {p}")

    def test_no_banned_text_and_no_em_dash(self):
        banned = ["General " + "Atomics", "GA-" + "ASI", "Pente" + "com"]
        for p in self.files():
            t = p.read_text(encoding="utf-8", errors="replace")
            for b in banned:
                self.assertNotIn(b, t, f"{b} in {p}")
            if "\u2014" in t:
                self.fail(f"em-dash in {p}")

    def test_window_title(self):
        from able.gui import APP_TITLE
        self.assertEqual(APP_TITLE, "Analytic BREX Layer Evaluator (ABLE)")



class AuditCoaFixes(unittest.TestCase):
    """Design audit_coa.py: the six checks that failed on sample 355b9c17 (fixed in the generator)."""

    @classmethod
    def setUpClass(cls):
        sv = FX / "seven-all"
        cls.doc, *_ = run_layers({k: glob.glob(str(sv / f"{k}-*.XML"))[0] for k in ("L1", "L2", "L3")})
        cls.f = {f["id"]: f for f in cls.doc["findings"]}

    @staticmethod
    def snippet(coa):
        return (coa.get("change_markup") or {}).get("markup_snippet") or ""

    def test_wi1_widening_review_is_a_no_change_coa(self):
        c = self.f["BA-0006"]["coa"][0]
        self.assertEqual(c["text"], "Review the wider Layer 2 objectPath for permissive drift. No change.")
        self.assertFalse(self.snippet(c))

    def test_lo1_delete_rule_tags_rule_and_object_path(self):
        for fid in ("BA-0008", "BA-0009"):
            c = self.f[fid]["coa"][0]
            sn = self.snippet(c)
            self.assertIn("Delete the Layer 3 rule", c["text"], fid)
            self.assertEqual(c["change_markup"]["change_type"], "delete", fid)
            self.assertRegex(sn, r"<structureObjectRule[^>]*changeType=\"delete\"", fid)
            self.assertRegex(sn, r"<objectPath[^>]*changeType=\"delete\"", fid)

    def test_allow_change_request_rewrites_prohibiting_object_use(self):
        want = {"BA-0008": "Unverified DMs may be released.", "BA-0009": "Unverified data modules may be released."}
        for fid, text in want.items():
            sn = self.snippet(self.f[fid]["coa"][1])
            m = re.search(r"<objectUse([^>]*)>(.*?)</objectUse>", sn, re.S)
            self.assertIsNotNone(m, fid)
            self.assertIn('changeType="modify"', m.group(1), fid)
            self.assertEqual(" ".join(m.group(2).split()), text, fid)
            self.assertNotIn("Do not", m.group(2), fid)

    def test_overlap_align_names_the_upper_object_path(self):
        c = self.f["BA-0013"]["coa"][1]
        self.assertEqual(c["text"], "Align the Layer 3 objectPath to //para/@applicRefId.")
        self.assertIn("to //para/@applicRefId", self.snippet(c))


class IterationsStop(unittest.TestCase):
    def files(self):
        return {k: str(IT / f"{k}.XML") for k in ("A", "B", "C")}

    def test_iterations_stop_is_cooperative(self):
        from able.engine import report as R
        calls = []

        def stop():
            calls.append(1)
            return len(calls) > 2      # let a couple of rule pairs through, then stop

        with self.assertRaises(R.Stopped) as cm:
            run_iterations(self.files(), stop=stop)
        info = cm.exception.args[0]
        self.assertEqual(info["done"], 2)
        self.assertGreater(info["total"], info["done"])

    def test_iterations_stop_false_completes(self):
        doc, *_ = run_iterations(self.files(), stop=lambda: False)
        self.assertEqual(doc["run"]["mode"], "iterations")


class DesignAnswers(unittest.TestCase):
    """Design spec answers, 3:34 AM: (8) CF-1 modify+delete with objectUse rewritten; (2) Iterations widening is Moved,
    per-step changes, changed-cell dots and Iteration change markup."""

    def _snippet_use(self, snip):
        m = re.search(r"<objectUse([^>]*)>(.*?)</objectUse>", snip, re.S)
        return (m.group(1), " ".join(m.group(2).split())) if m else (None, None)

    def test_8_remove_value_is_modify_plus_delete_and_object_use_rewritten(self):
        sv = FX / "seven-all"
        for files in (ak_files(), {k: glob.glob(str(sv / f"{k}-*.XML"))[0] for k in ("L1", "L2", "L3")}):
            doc, *_ = run_layers(files)
            removes = [(f, coa) for f in doc["findings"] for coa in f["coa"]
                       if re.search(r"remove \w+ from .*objectvalue", coa["text"], re.I)]
            self.assertTrue(removes)
            for f, coa in removes:
                cm = coa["change_markup"]
                v = re.search(r"remove (\w+) from", coa["text"], re.I).group(1)
                self.assertEqual(cm["change_type"], "modify+delete", f["id"])
                self.assertRegex(cm["markup_snippet"], rf'<objectValue[^>]*valueAllowed="{v}"[^>]*changeType="delete"')
                attrs, use = self._snippet_use(cm["markup_snippet"])
                self.assertIn('changeType="modify"', attrs, f["id"])
                self.assertNotRegex(use.lower(), rf"\b(or|and) {v.lower()}\b|\b{v.lower()} or\b|\ballow {v.lower()}\b")

    def test_8_ba0001_object_use_says_classify_01_only(self):
        doc, *_ = run_layers(ak_files())
        f = next(f for f in doc["findings"] if f["id"] == "BA-0001")
        _, use = self._snippet_use(f["coa"][0]["change_markup"]["markup_snippet"])
        self.assertEqual(use, "Classify 01 only.")

    def test_2_iterations_added_then_moved_is_one_row_and_moved_plus_tightened(self):
        d = FX / "iterations-scope"
        doc, *_ = run_iterations({"A": str(d / "A.XML"), "B": str(d / "B.XML"), "C": str(d / "C.XML")})
        rows = [f for f in doc["findings"] if f.get("step_changes")]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["step_changes"], [{"step": "A-B", "change_types": ["added"]},
                                                   {"step": "B-C", "change_types": ["moved", "tightened"]}])
        self.assertEqual(rows[0]["change_types"], ["moved", "tightened"])
        self.assertNotIn("relaxed", rows[0]["change_types"])
        self.assertEqual(validate(doc), [])

    def test_2_iterations_restore_coa_has_change_markup(self):
        doc, *_ = run_iterations({"A": str(IT / "A.XML"), "B": str(IT / "B.XML"), "C": str(IT / "C.XML")})
        relaxed = next(f for f in doc["findings"] if f["category"] == "relaxed")
        restore = [c for c in relaxed["coa"] if "restore the" in c["text"]][0]
        cm = restore["change_markup"]
        self.assertEqual(cm["change_type"], "modify")
        self.assertRegex(cm["markup_snippet"], r'<objectPath[^>]*allowedObjectFlag="0"[^>]*changeType="modify"')
        for f in doc["findings"]:
            for c in f["coa"]:
                if c is not restore:
                    self.assertIsNone(c["change_markup"]["markup_snippet"])
                    self.assertEqual(c["change_markup"]["note"], "No change to the BREX, so no change markup is written.")


class DesignAlignment353(unittest.TestCase):
    """Design 3:53 AM: Iterations change types are Added, Removed, Tightened, Relaxed and Moved (no Reworded);
    no --kinds CLI option; the results window shows the Load warnings strip when a layer has ABLE-W001 warnings."""

    def test_object_use_only_change_is_not_reported(self):
        doc, *_ = run_iterations({"A": str(IT / "A.XML"), "B": str(IT / "B.XML"), "C": str(IT / "C.XML")})
        for f in doc["findings"]:
            self.assertNotIn("reworded", f.get("change_types") or [])
            self.assertNotEqual(f["category"], "reworded")
            for sc in f.get("step_changes") or []:
                self.assertNotIn("reworded", sc["change_types"])
        self.assertNotIn("reworded", doc["run"]["counts"])
        self.assertNotIn("objectUse wording changed", " ".join(f["summary"] for f in doc["findings"]))
        self.assertEqual(validate(doc), [])

    def test_schema_has_no_reworded(self):
        self.assertNotIn("reworded", SCHEMA.read_text(encoding="utf-8").lower())

    def test_no_kinds_cli_option(self):
        r = cli("compare", "--help")
        self.assertNotIn("--kinds", r.stdout)
        f = ak_files()
        r = cli("compare", "--l1", f["L1"], "--l2", f["L2"], "--kinds", "structure")
        self.assertEqual(r.returncode, 3)
        self.assertEqual(r.stderr.strip(), "error: unknown option --kinds structure (ABLE-E011)")


class OpenAtTargetLayer(unittest.TestCase):
    """Open at line follows the rule the markup changes when two layers share a data module code."""

    def _finding(self, rule_id="L3-rule-4", change_type="delete", same_id=False):
        dmc = "DMC-USAF-0A00-00-00-00-00A-022A-D"
        lower_id = "R-4" if same_id else rule_id
        upper_id = "R-4" if same_id else "L2-rule-9"
        snippet = (
            "<structureObjectRule\n"
            'id="%s"\n'
            'changeMark="1"\n'
            'changeType="%s"\n'
            'reasonForUpdateRefIds="rfu-0054">\n'
            "</structureObjectRule>"
        ) % (lower_id, change_type)
        return {
            "id": "BA-0143",
            "category": "duplicate",
            "governing_layer": "L2",
            "stronger_rule": "Equal",
            "rules": [
                {"layer": "L2", "brex_dmc": dmc, "rule_id": upper_id, "source_line": 131,
                 "file": "/layers/L2.xml",
                 "excerpt": [{"line": 131, "text": "upper", "focus": True}]},
                {"layer": "L3", "brex_dmc": dmc, "rule_id": lower_id, "source_line": 240,
                 "file": "/layers/L3.xml",
                 "excerpt": [{"line": 240, "text": "lower", "focus": True}]},
            ],
            "coa": [{
                "recommended": True,
                "change_markup": {"target_dm": dmc, "markup_snippet": snippet},
            }],
        }

    def test_shared_dmc_opens_the_rule_named_in_the_snippet(self):
        from able.open_at import correction_target
        from able.brex_apply import resolve_target_path, target_rule_info
        finding = self._finding()
        self.assertEqual(correction_target(finding), ("L3", 240))
        info = target_rule_info(finding, dict(finding["coa"][0]["change_markup"]))
        self.assertEqual(info["layer"], "L3")
        self.assertEqual(info["source_line"], 240)

        class Layer:
            def __init__(self, layer, dmc, path):
                self.layer, self.dmc, self.path = layer, dmc, path

        dmc = finding["rules"][0]["brex_dmc"]
        layers = {
            "L2": Layer("L2", dmc, "/layers/L2.xml"),
            "L3": Layer("L3", dmc, "/layers/L3.xml"),
        }
        path, name = resolve_target_path(
            finding, finding["coa"][0]["change_markup"], layer_objs=layers)
        self.assertEqual((path, name), ("/layers/L3.xml", "L3"))

    def test_shared_rule_id_delete_opens_the_child_layer(self):
        from able.open_at import correction_target
        finding = self._finding(same_id=True)
        self.assertEqual(correction_target(finding), ("L3", 240))

    def test_distinct_data_modules_still_follow_the_markup_target(self):
        from able.open_at import correction_target, focus_line
        doc, *_ = run_layers(ak_files())
        duplicates = [f for f in doc["findings"] if f["category"] == "duplicate"]
        self.assertGreaterEqual(len(duplicates), 1)
        for finding in duplicates:
            layer, line = correction_target(finding)
            lower = finding["rules"][-1]
            self.assertEqual(layer, lower["layer"], finding["id"])
            self.assertEqual(line, focus_line(lower), finding["id"])


class OpenAtLineShift(unittest.TestCase):
    """Manual apply moves only lines strictly below the edit. Open-at uses original coordinates."""

    def _fold(self, events, prior=None):
        from able.brex_apply import original_of_current
        folded = list(prior or [])
        for threshold, delta in events:
            if not delta:
                continue
            folded.append((original_of_current(threshold, folded), int(delta)))
        return folded

    def test_rfu_rule_zero_negative_and_two_applies(self):
        from able.brex_apply import line_shift_event, shift_line
        before = "L1\nL2\nL3\nL4\n"
        after_rfu = "L1\nL2\nR1\nR2\nL3\nL4\n"
        rfu = line_shift_event(before, after_rfu)
        self.assertEqual(rfu, (2, 2))
        folded = self._fold([rfu])
        self.assertEqual(shift_line(1, folded), 1)
        self.assertEqual(shift_line(2, folded), 2)
        self.assertEqual(shift_line(3, folded), 5)
        self.assertEqual(shift_line(4, folded), 6)

        # A line inserted under L3 (now line 5) does not move L3 or anything above it.
        after_rule = "L1\nL2\nR1\nR2\nL3\nX\nL4\n"
        rule = line_shift_event(after_rfu, after_rule)
        self.assertEqual(rule, (5, 1))
        folded = self._fold([rule], folded)
        self.assertEqual(shift_line(3, folded), 5)
        self.assertEqual(shift_line(2, folded), 2)
        self.assertEqual(shift_line(4, folded), 7)

        self.assertIsNone(line_shift_event(after_rule, after_rule.replace("X", "Y")))

        # Deleting that inserted line subtracts, and only for lines below it.
        deleted = "L1\nL2\nR1\nR2\nL3\nL4\n"
        neg = line_shift_event(after_rule, deleted)
        self.assertEqual(neg[1], -1)
        neg_only = self._fold([neg])
        self.assertEqual(shift_line(neg[0], neg_only), neg[0])
        self.assertEqual(shift_line(neg[0] + 1, neg_only), neg[0])
        self.assertEqual(shift_line(1, neg_only), 1)

        # A second apply on the same file: another RFU above every finding, then the map stacks.
        second = "L1\nL2\nZ\nR1\nR2\nL3\nX\nL4\n"
        again = line_shift_event(after_rule, second)
        self.assertEqual(again[1], 1)
        folded = self._fold([again], folded)
        self.assertEqual(shift_line(1, folded), 1)
        self.assertEqual(shift_line(3, folded), 6)
        self.assertEqual(shift_line(4, folded), 8)
        self.assertEqual(sum(d for _, d in folded), second.count("\n") - before.count("\n"))

    def test_apply_events_match_the_file_and_spare_line_one(self):
        from able.brex_apply import apply_change_markup, original_of_current, shift_line, target_rule_info
        import shutil
        doc, warns, stats, layers = run_layers(ak_files())
        marked = [f for f in doc["findings"]
                  if any((c.get("change_markup") or {}).get("markup_snippet")
                         and (c.get("change_markup") or {}).get("target_dm") == layers["L2"].dmc
                         for c in f["coa"])]
        self.assertGreaterEqual(len(marked), 2)
        finding, finding2 = marked[0], marked[1]

        def coa_for(f):
            return next(c for c in f["coa"] if (c.get("change_markup") or {}).get("markup_snippet")
                        and c["change_markup"]["target_dm"] == layers["L2"].dmc)

        with tempfile.TemporaryDirectory() as t:
            dest = Path(t) / Path(layers["L2"].path).name
            shutil.copy2(layers["L2"].path, dest)
            before = dest.read_text(encoding="utf-8")
            cm = coa_for(finding)["change_markup"]
            result = apply_change_markup(str(dest), cm, finding=finding, backup=False)
            mid = dest.read_text(encoding="utf-8")
            events = [(e["threshold"], e["delta"]) for e in result["line_events"]]
            self.assertEqual(sum(d for _, d in events), mid.count("\n") - before.count("\n"))
            folded = self._fold(events)
            self.assertGreater(min(th for th, _ in folded), 0)
            self.assertEqual(shift_line(1, folded), 1)
            info = target_rule_info(finding, cm) or {}
            source = int(info.get("source_line") or 0)
            if source:
                # The search shift for this finding excludes the edit just written.
                self.assertEqual(shift_line(source, []), source)
            below = max(th for th, _ in folded) + 3
            self.assertEqual(shift_line(below, folded), below + sum(d for _, d in folded))
            # A rule-body event, when the apply changed the rule's line count, does not move
            # a line that is not strictly below that edit.
            if len(folded) >= 2:
                rule_threshold, rule_delta = folded[-1]
                self.assertEqual(shift_line(rule_threshold, [(rule_threshold, rule_delta)]), rule_threshold)
                if rule_threshold > 1:
                    self.assertEqual(shift_line(rule_threshold - 1, [(rule_threshold, rule_delta)]),
                                     rule_threshold - 1)

            cm2 = coa_for(finding2)["change_markup"]
            source2 = int((target_rule_info(finding2, cm2) or {}).get("source_line") or 0)
            passed = (shift_line(source2, folded) - source2) if source2 else 0
            result2 = apply_change_markup(str(dest), cm2, finding=finding2, backup=False, line_shift=passed)
            after = dest.read_text(encoding="utf-8")
            second = [(e["threshold"], e["delta"]) for e in result2["line_events"]]
            folded = self._fold(second, folded)
            self.assertEqual(sum(d for _, d in folded), after.count("\n") - before.count("\n"))
            self.assertEqual(shift_line(1, folded), 1)
            if source2:
                # The shift handed to the second apply is only what earlier edits did to that line.
                self.assertEqual(passed, shift_line(source2, self._fold(events)) - source2)


class RulesSheet(unittest.TestCase):
    def _rule(self, layer, line, rid):
        return dict(layer=layer, brex_issue="001-00", rule_id=rid, source_line=line,
                    object_path="//dmIdent/dmCode/@infoCode", allowed_object_flag="1",
                    object_value=["a"], value_tailoring=["closed"], object_use="explanation",
                    excerpt=[dict(line=4242, text="EXCERPT-LINE-TEXT"), dict(line=4243, text="NEXT-EXCERPT-LINE")])

    def _finding(self, fid, pair, cat, scope=None, silent=False):
        upper, lower = pair.split("-")
        return dict(id=fid, category=cat, conflict_scope=scope, pair=pair, l2_silent=silent,
                    summary=f"summary {fid}",
                    rules=[self._rule(upper, 100 + len(fid), fid + "u"), self._rule(lower, 200 + len(fid), fid + "l")])

    def _doc(self, findings, layers=("L1", "L2", "L3")):
        return dict(
            run=dict(generated="2026-12-17T12:00:00-08:00", mode="layers", revision="F",
                     release_date="December 22, 2026", issue="S1000D Issue 4.1.A", duration_s=0,
                     options=dict(rule_kinds=["structureObjectRule"], normalize_xpath=True, per_rules_context=True),
                     layers=[dict(layer=name, file=name + ".xml", sha256="a" * 64, marking="") for name in layers],
                     highest_marking="", record=dict(record_hash="abc", canonicalization="")),
            findings=findings,
        )

    def test_tab_and_section_order_and_start_line_only(self):
        from able.reports.rules_sheet import build_rules_html, rules_sheet_name
        # Listed backwards so the writer, not the input order, sets the sections.
        cats = ["narrowing", "hardening", "widening", "loosening", "conflict", "overlap", "duplicate"]
        findings = [self._finding(f"F{i}", "L1-L2", cat, "partial" if cat == "conflict" else None)
                    for i, cat in enumerate(cats)]
        findings.append(self._finding("S1", "L1-L3", "duplicate", silent=True))
        findings.append(self._finding("T1", "L2-L3", "overlap"))
        doc = self._doc(findings)
        html = build_rules_html(doc)
        self.assertLess(html.index('id="panel-L1-L2"'), html.index('id="panel-L1-L3"'))
        self.assertLess(html.index('id="panel-L1-L3"'), html.index('id="panel-L2-L3"'))
        self.assertLess(html.index("Layer 1 and Layer 2"), html.index("Layer 1 and Layer 3"))
        self.assertLess(html.index("Layer 1 and Layer 3"), html.index("Layer 2 and Layer 3"))
        panel = html.split('id="panel-L1-L2"', 1)[1].split('id="panel-', 1)[0]
        heads = [h.split(" · ")[0] for h in re.findall(r"<summary>([^<]+)</summary>", panel)]
        self.assertEqual(heads, ["Duplicate", "Overlap", "Conflict", "Loosening", "Widening", "Hardening", "Narrowing"])
        self.assertIn("Conflict · partial", panel)
        self.assertLess(panel.index(">F6u<"), panel.index(">F4u<"))  # duplicate before conflict
        # Notes sit above the table. Every compared layer shares the header row, and every field is one row.
        conflict = panel.split("Conflict · partial", 1)[1]
        thead = re.search(r"<thead><tr>(.*?)</tr></thead>", conflict, re.S).group(1)
        self.assertNotIn("Conflict", thead)
        self.assertIn(">Layer 1</th>", thead)
        self.assertIn(">Layer 2</th>", thead)
        self.assertLess(thead.index(">Layer 1</th>"), thead.index(">Layer 2</th>"))
        field = re.search(r'<tr><th scope="row">objectPath</th>(.*?)</tr>', conflict).group(1)
        self.assertEqual(field.count("<td"), 2)
        pair23 = html.split('id="panel-L2-L3"', 1)[1]
        head23 = re.search(r"<thead><tr>(.*?)</tr></thead>", pair23, re.S).group(1)
        self.assertIn(">Layer 2</th>", head23)
        self.assertIn(">Layer 3</th>", head23)
        self.assertLess(head23.index(">Layer 2</th>"), head23.index(">Layer 3</th>"))
        silent = html.split('id="panel-L1-L3"', 1)[1].split('id="panel-', 1)[0]
        self.assertIn("Layer 2 silent on this rule", silent)
        body = html.split("</style>", 1)[-1]
        self.assertNotIn("EXCERPT-LINE-TEXT", body)
        self.assertNotIn("NEXT-EXCERPT-LINE", body)
        self.assertNotIn("4242", body)
        self.assertNotIn("4243", body)
        # source_line is 100 + len(finding id). "F0" is 102. Excerpt lines stay out.
        self.assertIn("Line 102", body)
        self.assertIn("Line 202", body)
        self.assertNotIn("Save or print this page to keep a copy.", html)
        self.assertNotIn("<details open", html)
        self.assertIn("<details>", html)
        self.assertIn(".wrap{width:16in;margin:0;padding:0}", html)
        self.assertNotIn("--report-scale", html)
        self.assertIn('class="sep"', html)
        self.assertIn("border:2pt solid transparent", html)
        self.assertNotIn("border:3pt solid transparent", html)
        self.assertIn("padding:1in 0.33in", html)
        self.assertIn('class="gui-light session-sheet rules-report"', html)
        self.assertIn("@page{size:17in 11in;margin:0.5in}", html)
        self.assertIn("overflow-wrap", html)
        self.assertIn("th{font-size:9pt;font-weight:700;", html)
        self.assertIn("table.rules-pair th,table.rules-pair thead th{color:#0F172A;font-weight:700}", html)
        self.assertIn('class="pdf"', html)
        self.assertIn(">PDF</button>", html)
        self.assertIn('id="expand-rules" class="expand">Expand</button>', html)
        self.assertIn('id="collapse-rules" class="collapse">Collapse</button>', html)
        self.assertIn(".detail-actions .expand,.detail-actions .collapse,button.pdf{display:none !important}", html)
        self.assertIn("details:not([open]) > :not(summary){display:block !important}", html)
        self.assertIn("beforeprint", html)
        self.assertIn("afterprint", html)
        self.assertIn('class="result r-rules rb-noncompliant"', html)
        self.assertNotIn("rb-critical", html)
        self.assertNotIn("rb-mid", html)
        self.assertNotIn("rb-calm", html)
        self.assertNotIn("rb-normalized\"", html)
        self.assertNotIn("#FF2BD6", html)
        self.assertIn("<h1>ABLE  |  Current Layering Integrity Tableau</h1>", html)
        self.assertIn(">BREX Layering Assessment Report</div>", html)
        self.assertIn("<title>ABLE  |  Current Layering Integrity Tableau</title>", html)
        self.assertIn("body.rules-report header.top{background:#000000;color:#FFFFFF;border-left:0", html)
        self.assertIn("body.rules-report header.top .eyebrow{color:#0093F5;letter-spacing:5.5px;font-size:18px", html)
        self.assertIn("body.rules-report header.top h1{white-space:pre-wrap;font-size:24pt", html)
        self.assertIn("body.rules-report header.top .meta{color:#FFFFFF;font-size:18px", html)
        self.assertIn("body.rules-report header.top .meta .k{color:#FFFFFF;font-weight:600}", html)
        self.assertIn("body.rules-report header.top .meta .v{color:#00CCFF;font-weight:600}", html)
        self.assertIn("body.rules-report header.top button.pdf{font-size:calc(12.5px + 1pt);color:#FFFFFF;border-color:#94A3B8;background:transparent}", html)
        self.assertIn("body.rules-report:has(#tab-L1-L2:checked) a.pair-jump[href=\"#panel-L1-L2\"]", html)
        self.assertIn("background:#1A8CFF;border-color:#1A8CFF;color:#FFFFFF}", html)
        self.assertNotIn("header.top h1{white-space:pre-wrap;font-size:calc(24px + 4pt)}", html)
        self.assertNotIn("header.top .eyebrow{text-transform:none;letter-spacing:0}", html)
        self.assertIn('<span class="k">Generated</span>', html)
        self.assertIn('<span class="k">Layers</span>', html)
        self.assertIn('<span class="v">Layer 1</span>', html)
        self.assertIn('href="#panel-L1-L2"', html)
        self.assertIn('href="#panel-L1-L3"', html)
        self.assertIn('href="#panel-L2-L3"', html)
        self.assertIn('class="pair-jump"', html)
        self.assertIn("body.rules-report header.top{background:#fff;color:#111827;border:1px solid #cbd5e1;border-left:5px solid #0284c7", html)
        self.assertIn("body.rules-report header.top h1{font-size:19pt;margin:2px 0 6px;color:#111827}", html)
        self.assertIn("body.rules-report header.top .eyebrow{color:#0369a1;font-size:8pt;letter-spacing:1px}", html)
        self.assertIn("body.rules-report header.top .meta{color:#334155;font-size:8.5pt;line-height:1.35}", html)
        self.assertIn("body.rules-report header.top .meta .k{color:#0f172a}", html)
        self.assertIn("body.rules-report header.top .meta .v{color:#0369a1}", html)
        self.assertIn("body.rules-report a.pair-jump{color:#0f172a;background:#fff;border-color:#0284c7;font-size:10pt}", html)
        self.assertIn("header.top .r-rules{color:#CCFBF1;font-family:Outfit,'Segoe UI',Arial,sans-serif}", html)
        self.assertIn("header.top .result .counts{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:calc(15px + 5pt)}", html)
        dark_rules = build_rules_html(doc, theme="dark")
        self.assertIn('class="gui-dark session-sheet rules-report"', dark_rules)
        self.assertIn("body.rules-report header.top{background:#000000;color:#FFFFFF;border-left:0", dark_rules)
        calm_rules = build_rules_html(self._doc([self._finding("H1", "L1-L2", "hardening")]))
        self.assertIn('class="result r-rules rb-compliant"', calm_rules)
        mid_rules = build_rules_html(self._doc([self._finding("W1", "L1-L2", "widening")]))
        self.assertIn('class="result r-rules rb-compliant"', mid_rules)
        dup_rules = build_rules_html(self._doc([self._finding("D2", "L1-L2", "duplicate")]))
        self.assertIn('class="result r-rules rb-compliant"', dup_rules)
        loose_rules = build_rules_html(self._doc([self._finding("L1", "L1-L2", "loosening")]))
        self.assertIn('class="result r-rules rb-noncompliant"', loose_rules)
        empty_rules = build_rules_html(self._doc([]))
        self.assertIn('class="result r-rules rb-optimal"', empty_rules)
        header = html.split("<header", 1)[1].split("</header>", 1)[0]
        self.assertIn('href="#panel-L1-L2"', header)
        self.assertIn("Layer 1 and Layer 2", header)
        self.assertIn("Layer 1 and Layer 3", header)
        self.assertIn("Layer 2 and Layer 3", header)
        self.assertNotIn("Analytic BREX Layer Evaluator Rules", html)
        self.assertNotIn(">BREX rules</div>", html)
        self.assertNotIn('class="logo"', html)
        self.assertNotIn(">REVIEW<", html)
        self.assertNotIn(">Fragmented<", html)
        self.assertNotIn(">Cohesive<", html)
        self.assertNotIn("is not loaded.", html)
        name = rules_sheet_name(doc)
        self.assertTrue(name.endswith(".rules.html"))
        self.assertIn("L1-L2-L3", name)
        self.assertIn("<h2>Run record</h2>", html)
        self.assertNotIn("Retrieved by", html)
        self.assertLess(html.index('id="rules-detail"'), html.rfind("<h2>Run record</h2>"))
        self.assertLess(html.rfind("<h2>Run record</h2>"), html.rfind("</html>"))
        self.assertIn(">Release Date</th>", html)
        self.assertIn(">December 22, 2026</td>", html)

    def test_workbook_uses_rules_template_and_sheet_order(self):
        import zipfile
        from able.reports.rules_sheet import rules_workbook_bytes, rules_xlsx_name
        from able.reports.xlsx_report import rules_template_path, template_path, xlsx_bytes
        cats = ["conflict", "duplicate", "overlap"]
        findings = [self._finding(f"F{i}", "L1-L2", cat, "partial" if cat == "conflict" else None)
                    for i, cat in enumerate(cats)]
        for f in findings:
            f["severity"] = "warning"
            f["governing_layer"] = "L1"
            f["inheritance_path"] = "L1 governs"
            f["violating_values"] = []
            f["object"] = "//dmIdent/dmCode/@infoCode"
            f["stronger_rule"] = "Equal"
            f["rationale"] = ""
            f["coa"] = [dict(rank=1, rating="c1|v1", complexity=1, value=1, recommended=False,
                             text="Review.", change_markup={})]
        doc = self._doc(findings)
        doc["run"]["options"] = dict(rule_kinds=["structureObjectRule"], normalize_xpath=True, per_rules_context=True)
        doc["run"]["record"] = dict(record_hash="abc", canonicalization="")
        for layer in doc["run"]["layers"]:
            layer["sha256"] = "a" * 64
            layer["file"] = layer["layer"] + ".xml"
            layer["marking"] = ""
        original = [f["id"] for f in findings]
        data = rules_workbook_bytes(doc)
        self.assertEqual([f["id"] for f in findings], original)
        self.assertTrue(rules_xlsx_name(doc).endswith(".rules.xlsx"))
        with zipfile.ZipFile(io.BytesIO(data)) as book:
            names = book.namelist()
            self.assertIn("xl/styles.xml", names)
            self.assertIn("xl/worksheets/sheet1.xml", names)
            wb = book.read("xl/workbook.xml").decode("utf-8")
            styles = book.read("xl/styles.xml").decode("utf-8")
            style_root = ET.fromstring(styles)
            ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            fonts = list(style_root.find(f"{ns}fonts"))
            xfs = list(style_root.find(f"{ns}cellXfs"))
            for sheet_name in ("xl/worksheets/sheet2.xml", "xl/worksheets/sheet3.xml", "xl/worksheets/sheet4.xml"):
                header = ET.fromstring(book.read(sheet_name)).find(f"{ns}sheetData/{ns}row")
                for cell in header.findall(f"{ns}c"):
                    font = fonts[int(xfs[int(cell.get("s") or 0)].get("fontId") or 0)]
                    self.assertIsNotNone(font.find(f"{ns}b"), (sheet_name, cell.get("r")))
            findings_xml = book.read("xl/worksheets/sheet2.xml").decode("utf-8")
            coa_xml = book.read("xl/worksheets/sheet3.xml").decode("utf-8")
            rules_xml = book.read("xl/worksheets/sheet4.xml").decode("utf-8")
            run_xml = book.read("xl/worksheets/sheet5.xml").decode("utf-8")
            with zipfile.ZipFile(rules_template_path()) as template:
                self.assertEqual(book.read("xl/styles.xml"), template.read("xl/styles.xml"))
                self.assertEqual(book.read("xl/theme/theme1.xml"), template.read("xl/theme/theme1.xml"))
        for sheet in ("Summary", "Findings", "COA", "Rules", "Run"):
            self.assertIn(f'name="{sheet}"', wb)
        self.assertLess(wb.index('name="Summary"'), wb.index('name="Findings"'))
        self.assertLess(wb.index('name="Findings"'), wb.index('name="COA"'))
        self.assertLess(wb.index('name="COA"'), wb.index('name="Rules"'))
        self.assertLess(wb.index('name="Rules"'), wb.index('name="Run"'))
        self.assertIn("xl/theme/theme1.xml", names)
        self.assertIn('patternType="none"', styles)
        self.assertIn("9.44140625", findings_xml)
        findings[0]["coa"][0]["change_markup"] = {"markup_snippet": "X" * 40000}
        data = rules_workbook_bytes(doc)
        with zipfile.ZipFile(io.BytesIO(data)) as book:
            coa = book.read("xl/worksheets/sheet3.xml").decode("utf-8")
        self.assertIn("[truncated]", coa)
        self.assertNotIn("X" * 32768, coa)
        snippet = re.search(r"<t[^>]*>(X+ \[truncated\])</t>", coa)
        self.assertIsNotNone(snippet)
        self.assertLessEqual(len(snippet.group(1)), 32767)
        self.assertIn("1E3A5F", styles)
        self.assertIn("autoFilter", findings_xml)
        self.assertIn('r="K1" s="17"', findings_xml)
        self.assertIn("47.77734375", findings_xml)
        self.assertIn('dxfId="15"', findings_xml)
        self.assertIn('ySplit="1"', coa_xml)
        self.assertNotIn("xSplit", coa_xml)
        self.assertIn('r="A1" s="40"', coa_xml)
        self.assertIn('r="A1" s="40"', rules_xml)
        self.assertIn("36.77734375", run_xml)
        self.assertNotIn("Retrieved by", run_xml)
        self.assertIn("Release Date", run_xml)
        self.assertIn('r="A1" s="32"', run_xml)
        ev = xlsx_bytes(doc)
        with zipfile.ZipFile(io.BytesIO(ev)) as book, zipfile.ZipFile(template_path()) as template:
            self.assertEqual(book.read("xl/styles.xml"), template.read("xl/styles.xml"))
            ev_findings = book.read("xl/worksheets/sheet2.xml").decode("utf-8")
            ev_coa = book.read("xl/worksheets/sheet3.xml").decode("utf-8")
        self.assertIn('r="K1" s="22"', ev_findings)
        self.assertIn('s="61"', findings_xml)
        self.assertNotIn('s="61"', ev_findings)
        self.assertNotIn("47.77734375", ev_findings)
        self.assertIn('xSplit="1"', ev_coa)
        # F1 is the duplicate and must sort ahead of F0, the conflict.
        self.assertLess(findings_xml.index("F1u"), findings_xml.index("F0u"))
        self.assertIn("102", findings_xml)
        self.assertNotIn("EXCERPT-LINE-TEXT", findings_xml)
        self.assertNotIn("4242", findings_xml)

    def test_pdf_button_posts_when_given_an_endpoint(self):
        from able.reports.rules_sheet import build_rules_html
        html = build_rules_html(self._doc([self._finding("D1", "L1-L2", "duplicate")]),
                                pdf_post="http://127.0.0.1:9/pdf", pdf_token="tok-1")
        self.assertIn("http://127.0.0.1:9/pdf", html)
        self.assertIn("tok-1", html)
        self.assertIn("window.print()", html)

    def test_missing_layer_omits_its_tabs(self):
        from able.reports.rules_sheet import build_rules_html
        html = build_rules_html(self._doc([self._finding("D1", "L1-L2", "duplicate")], layers=("L1", "L2")))
        self.assertIn('id="panel-L1-L2"', html)
        self.assertNotIn('id="panel-L1-L3"', html)
        self.assertNotIn('id="panel-L2-L3"', html)
        self.assertIn("Layer 3 is not loaded.", html)
        self.assertNotIn("Layer 1 is not loaded.", html)
        self.assertNotIn("Layer 2 is not loaded.", html)


class ScrollbarMapping(unittest.TestCase):
    def test_width_ease_and_thumb_drag(self):
        from able.gui_model import SB_GROW, SB_HOVER_MS, scrollbar_ease, scrollbar_width, thumb_scroll
        self.assertEqual(SB_HOVER_MS, 160.0)
        self.assertEqual(scrollbar_width(5, 0), 5)
        self.assertEqual(scrollbar_width(6, 0), 6)
        self.assertEqual(scrollbar_width(5, 1, SB_GROW), 5 * SB_GROW)
        self.assertEqual(scrollbar_width(6, 1), 15)
        mid = scrollbar_width(5, 0.5)
        self.assertGreater(mid, 5)
        self.assertLess(mid, 12.5)
        self.assertEqual(scrollbar_ease(0), 0.0)
        self.assertEqual(scrollbar_ease(1), 1.0)
        self.assertGreater(scrollbar_ease(0.25), 0.25)
        # Track top is scroll 0. Track bottom (thumb flush with the end) is max scroll.
        self.assertEqual(thumb_scroll(0, 0, 10, 100, 20, 400), 0.0)
        self.assertAlmostEqual(thumb_scroll(90, 0, 10, 100, 20, 400), 400.0)
        self.assertAlmostEqual(thumb_scroll(50, 0, 10, 100, 20, 400), 200.0)
        # Grabbing the thumb mid-way does not jump the scroll.
        self.assertEqual(thumb_scroll(30, 20, 10, 100, 20, 80), 0.0)
        self.assertEqual(thumb_scroll(0, 0, 0, 50, 10, 0), 0.0)


if __name__ == "__main__":
    unittest.main()
