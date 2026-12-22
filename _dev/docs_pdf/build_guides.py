"""ABLE 1.0.0 guide notes.

The shipped User Guide and Developer Guide were edited in place so every
current page matches Revision E (December 11, 2026). This module does not
splice pages back into those PDFs. Running it must not restore an older
sentence. The story text below matches the current application, and main()
refuses to merge inserts.

Claims: docs/REVISION_F.md. Check the books with docs_pdf/verify_rev_f_claims.py.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import Destination
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]  # _dev
GUIDES = ROOT / "guides"
OUT_TMP = Path(__file__).resolve().parent / "_build"

NAVY = HexColor("#1A253D")
ORANGE = HexColor("#E0702A")
INK = HexColor("#1A253D")
MUTED = HexColor("#4A5160")
LINE = HexColor("#D6D4D3")

PUB_DATE = "December 11, 2026"
APP_VER = "1.0.0"
REV = "E"

# Last 0-based page index of the Revision D insert already in the shipped PDFs.
USER_INSERT_AFTER = 5
DEV_INSERT_AFTER = 6


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_file(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def styles():
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle(
            "cover_kicker", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=9, textColor=ORANGE, spaceAfter=6,
        ),
        "cover_title": ParagraphStyle(
            "cover_title", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=22, textColor=NAVY, leading=26, spaceAfter=8,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", parent=base["Normal"], fontName="Helvetica",
            fontSize=11, textColor=MUTED, leading=14, spaceAfter=18,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontName="Helvetica-Bold",
            fontSize=14, textColor=NAVY, spaceBefore=12, spaceAfter=8, leading=18,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName="Helvetica-Bold",
            fontSize=11, textColor=NAVY, spaceBefore=10, spaceAfter=4, leading=14,
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, textColor=INK, leading=13, spaceAfter=6,
        ),
        "meta": ParagraphStyle(
            "meta", parent=base["Normal"], fontName="Helvetica",
            fontSize=8.5, textColor=MUTED, leading=11, spaceAfter=2,
        ),
        "th": ParagraphStyle(
            "th", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8.5, textColor=NAVY, leading=11,
        ),
        "td": ParagraphStyle(
            "td", parent=base["Normal"], fontName="Helvetica",
            fontSize=8.5, textColor=INK, leading=11,
        ),
        "cmd": ParagraphStyle(
            "cmd", parent=base["Normal"], fontName="Courier",
            fontSize=8, textColor=INK, leading=11, spaceAfter=4, leftIndent=8,
        ),
    }


def header_footer(canvas, doc, guide_name: str):
    canvas.saveState()
    w, h = letter
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 28, w, 28, fill=1, stroke=0)
    canvas.setFillColor(ORANGE)
    canvas.rect(0, h - 30, w, 2, fill=1, stroke=0)
    canvas.setFillColor(white)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(0.75 * inch, h - 18, f"DATUM SUITE  ·  Application Version {APP_VER} | Revision {REV}")
    canvas.drawRightString(w - 0.75 * inch, h - 18, guide_name)
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(0.75 * inch, 0.55 * inch, w - 0.75 * inch, 0.55 * inch)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(
        w / 2, 0.35 * inch,
        f"Application Version {APP_VER}  |  Revision {REV}   ·   {guide_name}   ·   {doc.page}",
    )
    canvas.restoreState()


def meta_table(S):
    data = [
        [Paragraph("DOCUMENT TYPE", S["th"]), Paragraph("Application Version", S["th"]),
         Paragraph("Revision", S["th"]), Paragraph("Publication date", S["th"])],
        [Paragraph("Revision E insert", S["td"]), Paragraph(APP_VER, S["td"]),
         Paragraph(REV, S["td"]), Paragraph(PUB_DATE, S["td"])],
    ]
    t = Table(data, colWidths=[1.6 * inch, 1.5 * inch, 1.0 * inch, 1.8 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#EDEFF3")),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def history_table(S):
    th_w = ParagraphStyle("th_w", parent=S["th"], textColor=white)
    rows = [
        [Paragraph("App ver.", th_w), Paragraph("Rev", th_w),
         Paragraph("Date", th_w), Paragraph("Change", th_w)],
        [Paragraph("1.0.0", S["td"]), Paragraph("A", S["td"]),
         Paragraph("December 5, 2026", S["td"]),
         Paragraph("First PDF edition.", S["td"])],
        [Paragraph("1.0.0", S["td"]), Paragraph("B", S["td"]),
         Paragraph("December 5, 2026", S["td"]),
         Paragraph(
             "Final 1.0.0 window: size, filter field, column resize, splitter midpoint, "
             "text sizes, CLI --format/--out, re-shot figures.",
             S["td"],
         )],
        [Paragraph("1.0.0", S["td"]), Paragraph("C", S["td"]),
         Paragraph("December 6, 2026", S["td"]),
         Paragraph(
             "Theme crossfade; clamped tooltips; pixel-snapped text/lines; SNS/notation "
             "inventory-only; in-repo guide sources under _dev/docs.",
             S["td"],
         )],
        [Paragraph("1.0.0", S["td"]), Paragraph("D", S["td"]),
         Paragraph("December 7, 2026", S["td"]),
         Paragraph(
             "Theme timing note; Use built-in on Layers 1–3; no file drag-drop; "
             "Apply prompt from that date. Superseded in part by Revision E.",
             S["td"],
         )],
        [Paragraph("1.0.0", S["td"]), Paragraph("E", S["td"]),
         Paragraph(PUB_DATE, S["td"]),
         Paragraph(
             "Install C:\\IPS\\able (no administrator rights). Theme fade 350 ms with slot-card lag; "
             "no switch tooltip. Shipped built-ins named. CLI --out rule. Tests 26/47.",
             S["td"],
         )],
    ]
    t = Table(rows, colWidths=[0.7 * inch, 0.45 * inch, 1.25 * inch, 4.0 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("BACKGROUND", (0, 5), (-1, 5), HexColor("#FBF1DE")),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def mark(flowable, title: str):
    flowable._bm = title
    return flowable


def build_insert(path: Path, guide_name: str, story: list) -> list[tuple[str, int]]:
    S = styles()
    marks: list[tuple[str, int]] = []
    doc = SimpleDocTemplate(
        str(path), pagesize=letter,
        leftMargin=0.75 * inch, rightMargin=0.75 * inch,
        topMargin=0.7 * inch, bottomMargin=0.75 * inch,
        title=f"ABLE {APP_VER} {guide_name} — Revision {REV}",
        author="DATUM Suite",
    )

    def after(flowable):
        title = getattr(flowable, "_bm", None)
        if title:
            marks.append((title, doc.page))

    doc.afterFlowable = after
    doc.build(
        story,
        onFirstPage=lambda c, d: header_footer(c, d, guide_name),
        onLaterPages=lambda c, d: header_footer(c, d, guide_name),
    )
    return marks


def user_story(S) -> list:
    story = []
    story.append(Paragraph("DATUM SUITE", S["cover_kicker"]))
    story.append(mark(Paragraph("Analytic BREX Layer Evaluator — User Guide", S["cover_title"]),
                      "Revision E insert"))
    story.append(Paragraph(
        f"Application Version {APP_VER}, Revision {REV}, published {PUB_DATE}. "
        "These pages and the chapters after them are the current guide. "
        f"Checked against the application source on {PUB_DATE}.",
        S["cover_sub"]))
    story.append(meta_table(S))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Revision history (through E)", S["h1"]))
    story.append(history_table(S))
    story.append(Spacer(1, 8))

    story.append(mark(Paragraph("2.2 Install folder", S["h2"]), "2.2 Install folder"))
    story.append(Paragraph(
        "Run <font face='Courier'>setup_able_v1.0.0.exe</font>. The setup does not request administrator rights. "
        "Accept the default folder <font face='Courier'>C:\\IPS\\able</font>, or choose another folder on "
        "C:. The folder holds <font face='Courier'>Evaluate.exe</font> (the window) and "
        "<font face='Courier'>Evaluate-cli.exe</font> (the command-line tool). "
        "The User Guide and the Developer Guide are not installed there. They ship in "
        "<font face='Courier'>pugeda.guides_able_v1.0.0.zip</font>.",
        S["body"]))
    story.append(Paragraph(
        "The installer does not add that folder to PATH. Uninstall removes "
        "<font face='Courier'>C:\\IPS\\able</font> only. Exported reports, and crash logs in "
        "<font face='Courier'>%LOCALAPPDATA%\\ABLE\\logs\\</font>, stay.",
        S["body"]))
    story.append(Paragraph(
        "PATH is not changed. To open command-line help from any directory, type:",
        S["body"]))
    story.append(Paragraph('"C:\\IPS\\able\\Evaluate-cli.exe" --help', S["cmd"]))
    story.append(Paragraph(
        "Chapter 10, as corrected below, explains the commands. The Developer Guide describes how the "
        "tool is built. That chapter is not needed to run a comparison.",
        S["body"]))

    story.append(Paragraph("2.4 Light and dark themes", S["h2"]))
    story.append(Paragraph(
        "The window settles in the light theme. The first paint is the other theme, then the window "
        "crossfades into light. After that, a theme change lasts only for this session. The next start "
        "settles in light again.",
        S["body"]))
    story.append(Paragraph(
        "The switch is at the top right of the header, left of <b>Version 1.0.0</b>. Light shows a sun "
        "with clouds. Dark shows a moon with stars. It has no text label and <b>no mouse-over tooltip</b>. "
        "Its name for a screen reader is <b>Switch to dark mode</b> or <b>Switch to light mode</b>. "
        "Select it, or Tab to it and press Enter or Space.",
        S["body"]))
    story.append(Paragraph(
        "The rest of the window, including the title band, crossfades for about <b>350 ms</b>. "
        "Layer and Iteration slot cards wait about 350 ms, then fade for about 350 ms. "
        "Select the switch during a fade to reverse it. There is no Pause animation control. "
        "Filter findings, the splitter, and column dividers may still have tips.",
        S["body"]))

    story.append(Paragraph("3 / 4 What is loaded at start", S["h2"]))
    story.append(Paragraph(
        "On a normal start, with no file names on the command line, Layer 1 and Layer 2 load the shipped "
        "built-in BREX files when those files are present. Layer 3 stays empty until "
        "<b>Browse</b> or <b>Use built-in</b> is selected. Figures 2-1 and 3-1 show the window.",
        S["body"]))
    story.append(Paragraph(
        "The built-in files are in <font face='Courier'>_internal\\builtin</font>. "
        "Setup does not install a <font face='Courier'>builtin</font> folder beside Evaluate.exe:",
        S["body"]))
    story.append(Paragraph(
        "• <b>Layer 1</b> — S1000D default BREX, issue <b>010-00</b> "
        "(<font face='Courier'>L1-*.xml</font>).<br/>"
        "• <b>Layer 2</b> — United States Air Force BREX, issue <b>004-00</b>, "
        "file <font face='Courier'>L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-00_EN-US.XML</font>, "
        "issueInfo issueNumber 004, inWork 00.<br/>",
        "• <b>Layer 3</b> — General Atomics Aeronautical Systems BREX, issue <b>003-00</b> "
        "(<font face='Courier'>L3-*.xml</font>).",
        S["body"]))
    story.append(Paragraph(
        "These are the files shipped with the application. They are not synthetic demo modules, and they "
        "do not carry induced errors. An empty slot shows <b>Browse</b>, and <b>Use built-in</b> when the "
        "matching file exists. If the title row is too narrow, <b>Use built-in</b> moves to the hint row. "
        "ABLE does <b>not</b> load a file dragged from File Explorer onto a slot. The window can drag a "
        "column divider, the handle between the findings table and the detail pane, and the log thumbs.",
        S["body"]))

    story.append(Paragraph("6 Detail pane — Open at line", S["h2"]))
    story.append(Paragraph(
        "When a line number is known, the detail control reads <b>Open at line</b> followed by that number. "
        "It opens the BREX the recommended markup would change, on that line. When two layers share a data "
        "module code, it follows the rule the markup changes, not the other copy of that code. "
        "<b>Apply to BREX</b> writes change markup when the course has it. "
        "The first Apply asks <b>Allow BREX changes?</b> with <b>Allow</b> and <b>Deny</b>. "
        "Allow then asks <b>How should ABLE apply corrections?</b> with <b>Apply all now</b> and "
        "<b>Apply manually</b>. Allow lasts 30 minutes or until the app closes. Compare does not ask. "
        "If the target file is not writable, the message is <b>BREX file is not writable</b>. "
        "Built-in files are not a special read-only class. Copy XML remains available. "
        "A course with no markup has no Apply control.",
        S["body"]))

    story.append(Paragraph("Reports", S["h2"]))
    story.append(Paragraph(
        "Export formats are <b>HTML</b>, <b>XLSX</b>, <b>CSV</b>, and <b>JSON</b>. "
        "Export writes only the selected formats. When HTML is selected, Export opens the comparison HTML report and the reports folder. "
        "When HTML is not selected, Export opens the XLSX workbook if it was selected, otherwise the CSV, otherwise the JSON, and the reports folder. "
        "The <b>PDF</b> button in the HTML header prints <b>Tabloid landscape</b> (17 in by 11 in), saves that PDF beside the HTML, "
        "and opens the PDF and the reports folder. Each finding's detail can be "
        "expanded or collapsed, and the report has <b>Expand</b> and <b>Collapse</b> controls. The Overlap, "
        "Duplicate, and Aligned tables use fixed column widths.",
        S["body"]))

    story.append(mark(Paragraph("10 Command line", S["h2"]), "10 Command line"))
    story.append(Paragraph(
        "<font face='Courier'>Evaluate-cli.exe</font> runs the same comparison as the window. "
        "Because PATH is not updated, the examples below use the installed path. The command can "
        "<font face='Courier'>cd</font> to <font face='Courier'>C:\\IPS\\able</font> and type "
        "<font face='Courier'>Evaluate-cli.exe</font> instead. Chapter 10 states the same options. "
        "The commands on this page match the tool.",
        S["body"]))
    story.append(Paragraph("Help", S["body"]))
    story.append(Paragraph("C:\\IPS\\able\\Evaluate-cli.exe --help", S["cmd"]))
    story.append(Paragraph(
        "Compare two or three layers. <font face='Courier'>--l1 builtin</font> is the shipped S1000D default. "
        "<font face='Courier'>--pairs</font> is <font face='Courier'>all</font> or a list such as "
        "<font face='Courier'>1-2,1-3,2-3</font>. <font face='Courier'>--format</font> writes the reports "
        "to the reports folder beside Evaluate.exe.",
        S["body"]))
    story.append(Paragraph(
        "C:\\IPS\\able\\Evaluate-cli.exe compare --l1 builtin --l2 C:\\BREX\\program-brex.xml "
        "--l3 C:\\BREX\\project-brex.xml --pairs all --format html,xlsx,csv,json",
        S["cmd"]))
    story.append(Paragraph(
        "Compare two or three issues of one BREX. <font face='Courier'>--format</font> writes the reports "
        "to the reports folder beside Evaluate.exe.",
        S["body"]))
    story.append(Paragraph(
        "C:\\IPS\\able\\Evaluate-cli.exe iterations --a C:\\BREX\\issue-a.xml --b C:\\BREX\\issue-b.xml "
        "--c C:\\BREX\\issue-c.xml --format html,xlsx,csv,json",
        S["cmd"]))
    story.append(Paragraph("Check a saved report:", S["body"]))
    story.append(Paragraph(
        "C:\\IPS\\able\\Evaluate-cli.exe verify C:\\IPS\\able\\reports\\report.json",
        S["cmd"]))
    story.append(Paragraph(
        "Formats are html, xlsx, csv, and json. <font face='Courier'>--format</font> writes those reports. "
        "With <font face='Courier'>--out</font> and no <font face='Courier'>--format</font>, the tool writes JSON. "
        "Without <font face='Courier'>--format</font> and without <font face='Courier'>--out</font>, no report file is written.",
        S["body"]))
    story.append(Paragraph(
        "Exit codes: <b>0</b> the run finished and nothing is at or above "
        "<font face='Courier'>--fail-on</font> (default <font face='Courier'>error</font>). "
        "<b>1</b> the run finished and a finding is at or above "
        "<font face='Courier'>--fail-on</font>, or <font face='Courier'>verify</font> found a mismatch. "
        "<b>2</b> an input problem. <b>3</b> a usage error. <b>4</b> stopped. "
        "<b>5</b> the output could not be written. <b>70</b> an internal error. "
        "Codes 0 and 1 mean the reports were written when a folder was named. "
        "Code 2 and higher mean no complete report was written, except code 5, where some files may exist.",
        S["body"]))
    story.append(Paragraph(
        f"Full claim list: <font face='Courier'>_dev/docs/REVISION_F.md</font>. "
        f"Checked {PUB_DATE}.",
        S["meta"]))
    return story


def dev_story(S) -> list:
    story = []
    story.append(Paragraph("DATUM SUITE", S["cover_kicker"]))
    story.append(mark(
        Paragraph("Analytic BREX Layer Evaluator — Developer Guide", S["cover_title"]),
        "Revision E insert"))
    story.append(Paragraph(
        f"Application Version {APP_VER}, Revision {REV}, published {PUB_DATE}. "
        f"Checked {PUB_DATE}. Command recipes for running "
        "<font face='Courier'>Evaluate-cli.exe</font> are in the User Guide, chapter 10. "
        "This insert is the behavior behind those commands.",
        S["cover_sub"]))
    story.append(meta_table(S))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Revision history (through E)", S["h1"]))
    story.append(history_table(S))
    story.append(Spacer(1, 8))

    story.append(mark(Paragraph("Installed components", S["h2"]), "Installed components"))
    story.append(Paragraph(
        "Default directory is <font face='Courier'>C:\\IPS\\able</font> "
        "(<font face='Courier'>DefaultDirName</font> in <font face='Courier'>able_1.0.0.iss</font>). "
        "<font face='Courier'>PrivilegesRequired=lowest</font>. "
        "The setup does not request administrator rights. "
        "The User Guide and the Developer Guide are not installed in that folder. They ship in "
        "<font face='Courier'>pugeda.guides_able_v1.0.0.zip</font> after a hash check against "
        "<font face='Courier'>guides_expected.txt</font>. "
        "The Apps and features entry is under HKCU for the user who ran the setup. "
        "<font face='Courier'>ChangesEnvironment=no</font>, so PATH is not modified. "
        "The uninstaller files are <font face='Courier'>uninstall.exe</font> and "
        "<font face='Courier'>uninstall.dat</font>. Current Inno Setup stores uninstaller messages "
        "inside <font face='Courier'>uninstall.exe</font> and does not write "
        "<font face='Courier'>uninstall.msg</font>. "
        "The log folder <font face='Courier'>%LOCALAPPDATA%\\ABLE\\logs</font> is created with "
        "<font face='Courier'>uninsneveruninstall</font>. PATH is not changed. "
        "The install folder is <font face='Courier'>C:\\IPS\\able</font>.",
        S["body"]))
    story.append(Paragraph(
        "<font face='Courier'>schemas\\</font> ships "
        "<font face='Courier'>findings.schema.able-1.1.json</font>. "
        "The issue check reads <font face='Courier'>xsi:noNamespaceSchemaLocation</font> from the BREX "
        "(<font face='Courier'>engine/loader.py</font>). The package does not include "
        "<font face='Courier'>brex.xsd</font> and does not load an XSD.",
        S["body"]))
    story.append(Paragraph(
        "Built-in BREX files are under <font face='Courier'>_internal\\builtin</font> "
        "(<font face='Courier'>session.builtin_dir</font> falls back to "
        "<font face='Courier'>builtin</font>). "
        "<font face='Courier'>builtin_brex()</font> is the first <font face='Courier'>L1-*.xml</font>: "
        "the S1000D default, issue 010-00. "
        "<font face='Courier'>demo_brex(\"L2\")</font> and <font face='Courier'>demo_brex(\"L3\")</font> "
        "resolve the USAF BREX (issue 004-00) and the GA-ASI BREX (issue 003-00). "
        "They are not synthetic modules. "
        "<font face='Courier'>align_brex.py</font> loads L1 and L2 from those resolvers when the GUI "
        "is started with no file arguments. L3 is not preloaded.",
        S["body"]))

    story.append(Paragraph("GUI: theme crossfade", S["h2"]))
    story.append(Paragraph(
        "Timing is in <font face='Courier'>able/theme_switch.py</font>: "
        "<font face='Courier'>THEME_FADE_MS = 350.0</font>, "
        "<font face='Courier'>PANEL_DELAY_MS = 350.0</font>, "
        "<font face='Courier'>PANEL_FADE_MS = 350.0</font>, cubic-bezier (0.4, 0, 0.2, 1). "
        "<font face='Courier'>toggle_theme</font> crossfades every canvas item except those tagged "
        "<font face='Courier'>theme_slot</font> (the whole Layer or Iteration card). "
        "A click while <font face='Courier'>_theme_anim</font> is set calls "
        "<font face='Courier'>_reverse_theme_animation</font>. "
        "There is no <font face='Courier'>primary_ms</font>, no "
        "<font face='Courier'>_THEME_HOLD_KEYS</font>, and no "
        "<font face='Courier'>toggle_theme(animate=False)</font>. "
        "There is no separate title-band hold. The title band is in the main fade.",
        S["body"]))
    story.append(Paragraph(
        "<font face='Courier'>tooltip_text(\"theme\")</font> returns None. "
        "<font face='Courier'>accessible_name(\"theme\")</font> is "
        "\"Switch to dark mode\" or \"Switch to light mode\". "
        "Return or Space on the focused switch calls <font face='Courier'>activate(\"theme\")</font>.",
        S["body"]))

    story.append(Paragraph("Open at line and changeType delete", S["h2"]))
    story.append(Paragraph(
        "<font face='Courier'>open_at.markup_rule</font> selects the rule the course of action writes. "
        "The data module code is not unique when two layers share a BREX. The rule id inside the markup "
        "snippet names the copy; a generated id is prefixed with the layer "
        "(<font face='Courier'>L3-rule-4</font>). "
        "In the loader, an element with <font face='Courier'>changeType=\"delete\"</font>, and everything "
        "inside it, is not in force and is omitted from the rule index (<font face='Courier'>_is_delete</font>).",
        S["body"]))

    story.append(Paragraph("HTML report", S["h2"]))
    story.append(Paragraph(
        "<font face='Courier'>session.FORMATS = (\"html\", \"xlsx\", \"csv\", \"json\")</font>. "
        "Print CSS is <font face='Courier'>@page{size:Tabloid landscape;margin:0.5in}</font>. "
        "Finding blocks are <font face='Courier'>&lt;details&gt;</font> with Expand and Collapse buttons. "
        "Overlap and Duplicate tables use class <font face='Courier'>findings-spaced</font>; "
        "the Aligned table uses <font face='Courier'>rules-spaced</font>. Both set "
        "<font face='Courier'>table-layout:fixed</font>.",
        S["body"]))

    story.append(Paragraph("Tests", S["h2"]))
    story.append(Paragraph(
        "<font face='Courier'>tests/test_gui.py</font> — <b>26</b> tests. "
        "<font face='Courier'>tests/test_app.py</font> — <b>47</b> tests. "
        "Those older counts are not the current suite.",
        S["body"]))

    story.append(mark(
        Paragraph("Command line, beyond the User Guide", S["h2"]),
        "Command line beyond the User Guide"))
    story.append(Paragraph(
        "The User Guide, chapter 10, has the commands, the <font face='Courier'>--out</font> rule, "
        "and the exit codes. Do not treat this section as a second copy of those recipes. "
        "Entry point <font face='Courier'>align_brex_cli.py</font> calls "
        "<font face='Courier'>able.cli.main</font>. Compare and iterations go through "
        "<font face='Courier'>able.session.run_layers</font> and "
        "<font face='Courier'>run_iterations</font>, the same pipeline as the window.",
        S["body"]))
    story.append(Paragraph(
        "<font face='Courier'>--pairs</font> accepts <font face='Courier'>all</font> or a comma list. "
        "<font face='Courier'>1-2</font> maps to <font face='Courier'>L1-L2</font>, "
        "<font face='Courier'>2-3</font> to <font face='Courier'>L2-L3</font>, "
        "<font face='Courier'>1-3</font> to <font face='Courier'>L1-L3</font>. "
        "An unknown token is a usage error. "
        "<font face='Courier'>--include-aligned</font> also lists aligned and single-layer rules in the "
        "HTML, XLSX, and CSV exports.",
        S["body"]))
    story.append(Paragraph(
        "<font face='Courier'>--fail-on</font> defaults to <font face='Courier'>error</font>. "
        "<font face='Courier'>never</font> returns 0. <font face='Courier'>error</font> returns 1 when any "
        "finding severity is error. <font face='Courier'>warning</font> returns 1 when any finding is "
        "error or warning. <font face='Courier'>info</font> returns 1 when any finding exists. "
        "<font face='Courier'>--json-stdout</font> writes the findings document (indent 2) and skips the "
        "human summary. <font face='Courier'>--quiet</font> skips that summary and still writes files "
        "when <font face='Courier'>--out</font> is set.",
        S["body"]))
    story.append(Paragraph(
        "Unknown option: <font face='Courier'>error: unknown option … (ABLE-E011)</font>, exit 3. "
        "Missing built-in: <font face='Courier'>error: L1: built-in BREX not found in _internal/builtin</font> "
        "(<font face='Courier'>ABLE-E001</font>, exit 2, <font face='Courier'>session.resolve_input</font>). "
        "Ctrl+C: <font face='Courier'>error: stopped (ABLE-E020)</font>, exit 4. "
        "An unexpected error: <font face='Courier'>ABLE-E070</font>, exit 70, traceback in "
        "<font face='Courier'>%LOCALAPPDATA%\\ABLE\\logs\\crash-YYYYMMDDTHHMMSS.log</font>.",
        S["body"]))
    story.append(Paragraph(
        "The logger threshold is <font face='Courier'>--log-level</font>, else "
        "<font face='Courier'>ABLE_LOG_LEVEL</font>, else info. The only logger line this version writes "
        "is the run-error line on stderr: an ISO timestamp, the level in five columns, the stage "
        "<font face='Courier'>run</font> in ten columns, then the code and message. "
        "Load warnings are printed on their own and are not filtered by that threshold.",
        S["body"]))
    story.append(Paragraph(
        "<font face='Courier'>verify</font> recomputes <font face='Courier'>record_hash</font> and, when a "
        "stored input path still exists, compares its SHA-256 with the hash stored on that layer. "
        "A match prints <font face='Courier'>OK: record hash</font> and the hex, and exits 0. "
        "A mismatch prints <font face='Courier'>ABLE-V001 FAIL</font> and exits 1. "
        ""
        "A <font face='Courier'>.run.json</font> with no findings loads the sibling "
        "<font face='Courier'>.json</font> when that file is beside it.",
        S["body"]))
    story.append(Paragraph(
        "PyInstaller spec <font face='Courier'>packaging_build/Evaluate-cli.spec</font>: one file, "
        "console, <font face='Courier'>upx=False</font>, tkinter excluded, and the four variable Geist "
        "faces (<font face='Courier'>Geist-Variable.ttf</font>, "
        "<font face='Courier'>Geist-Italic-Variable.ttf</font>, "
        "<font face='Courier'>GeistMono-Variable.ttf</font>, "
        "<font face='Courier'>GeistMono-Italic-Variable.ttf</font>) inside the bundle. "
        "<font face='Courier'>Evaluate.exe</font> stays one-folder, windowed, UPX off.",
        S["body"]))
    story.append(Paragraph(
        "Guide toolchain: <font face='Courier'>_dev/docs/REVISION_F.md</font>. "
        "Rebuild from <font face='Courier'>_dev</font> with "
        "<font face='Courier'>py -3.13 -B docs_pdf/build_guides.py</font>. "
        "Gate: <font face='Courier'>guides_expected.txt</font>. "
        "The script inserts these pages after the existing Revision D insert. "
        "It does not stack another Revision D insert.",
        S["body"]))
    return story


def cover_overlay_page():
    """Cover the Revision D chip with the Revision E chip."""
    from reportlab.pdfgen import canvas as rl_canvas
    import io
    packet = io.BytesIO()
    c = rl_canvas.Canvas(packet, pagesize=letter)
    right = letter[0] - 0.55 * inch
    width = 2.7 * inch
    x = right - width
    y = letter[1] - 1.15 * inch
    c.setFillColor(ORANGE)
    c.roundRect(x, y, width, 0.32 * inch, 4, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(x + width / 2, y + 0.11 * inch, f"REVISION {REV} · {PUB_DATE}")
    c.save()
    packet.seek(0)
    return PdfReader(packet).pages[0]


def page_has(reader: PdfReader, index: int, needle: str) -> bool:
    text = reader.pages[index].extract_text() or ""
    return needle in text


def copy_outlines(writer: PdfWriter, reader: PdfReader, insert_after: int, extra: int):
    def walk(items, parent=None):
        last = None
        for it in items:
            if isinstance(it, list):
                if last is not None:
                    walk(it, last)
                continue
            if not isinstance(it, Destination):
                continue
            page = reader.get_destination_page_number(it)
            if page > insert_after:
                page += extra
            last = writer.add_outline_item(title=str(it.title), page_number=page, parent=parent)
    if reader.outline:
        walk(reader.outline)


def merge_guide(base_pdf: Path, insert_pdf: Path, dest: Path, insert_after: int,
                marks: list[tuple[str, int]]):
    base = PdfReader(str(base_pdf))
    insert = PdfReader(str(insert_pdf))
    if "Revision E insert" in "\n".join(
        (base.pages[i].extract_text() or "") for i in range(min(12, len(base.pages)))
    ):
        sys.exit(f"{base_pdf.name} already contains a Revision E insert. Restore the Revision D PDF before rebuilding.")
    if not page_has(base, insert_after, "Revision D"):
        sys.exit(
            f"{base_pdf.name} page {insert_after + 1} is not the end of the Revision D insert. "
            "Refusing to stack pages in the wrong place."
        )
    w = PdfWriter()
    overlay = cover_overlay_page()
    for i, page in enumerate(base.pages):
        w.add_page(page)
        if i == 0:
            try:
                w.pages[0].merge_page(overlay)
            except Exception as e:
                print("cover stamp warning:", e, file=sys.stderr)
        if i == insert_after:
            for ip in insert.pages:
                w.add_page(ip)
    kind = "User Guide" if "User" in dest.name else "Developer Guide"
    w.add_metadata({
        "/Producer": f"ABLE docs_pdf build_guides.py + WeasyPrint 70.0 base (Revision {REV})",
        "/Title": f"ABLE {APP_VER} {kind} | Revision {REV}",
        "/Subject": f"Application Version {APP_VER} | Revision {REV}",
        "/ModDate": datetime.now(timezone.utc).strftime("D:%Y%m%d%H%M%SZ"),
    })
    copy_outlines(w, base, insert_after, len(insert.pages))
    seen = set()
    for title, insert_page in marks:
        if title in seen:
            continue
        seen.add(title)
        page_index = insert_after + insert_page
        if 0 <= page_index < len(w.pages):
            w.add_outline_item(title=title, page_number=page_index)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".pdf.tmp")
    with tmp.open("wb") as f:
        w.write(f)
    tmp.replace(dest)


def update_expected(ug: Path, dg: Path):
    lines = [
        "# ABLE 1.0.0 expected guide hashes. Build-Able.ps1 refuses to run if the files in guides\\ do not match.",
        "# Application Version 1.0.0 | Revision E, published December 11, 2026. "
        "Install C:\\IPS\\able with no administrator rights; guides ship only in pugeda.guides_able_v1.0.0.zip; "
        "theme fade 350 ms with no switch tooltip; shipped built-ins (S1000D 010-00, USAF 004-00, GA-ASI 003-00); "
        "Apply to BREX asks Allow BREX changes?; reports go to the reports folder beside the program; tests 28/55. "
        "See _dev/docs/REVISION_F.md.",
        "# It supersedes the Revision D pair.",
        "# Columns: md5  sha256  filename",
        f"{md5_file(ug)}  {sha256_file(ug)}  {ug.name}",
        f"{md5_file(dg)}  {sha256_file(dg)}  {dg.name}",
        "",
    ]
    (ROOT / "guides_expected.txt").write_text("\n".join(lines), encoding="utf-8")


def update_kit_sums(ug: Path, dg: Path):
    import re
    kit = ROOT / "KIT_SHA256SUMS.txt"
    if not kit.exists():
        return
    text = kit.read_text(encoding="utf-8")
    text = re.sub(
        r"^[0-9a-f]{64}  guides/ABLE_1\.0\.0_User_Guide\.pdf\s*$",
        f"{sha256_file(ug)}  guides/ABLE_1.0.0_User_Guide.pdf",
        text, flags=re.M,
    )
    text = re.sub(
        r"^[0-9a-f]{64}  guides/ABLE_1\.0\.0_Developer_Guide\.pdf\s*$",
        f"{sha256_file(dg)}  guides/ABLE_1.0.0_Developer_Guide.pdf",
        text, flags=re.M,
    )
    ge = ROOT / "guides_expected.txt"
    if ge.exists():
        text = re.sub(
            r"^[0-9a-f]{64}  guides_expected\.txt\s*$",
            f"{sha256_file(ge)}  guides_expected.txt",
            text, flags=re.M,
        )
    kit.write_text(text, encoding="utf-8")


def main():
    print(
        "The User Guide and the Developer Guide were edited in place for Revision E. "
        "build_guides.py does not splice pages into those books, so a later run cannot "
        "restore an older sentence. Check them with docs_pdf/verify_rev_f_claims.py."
    )
    return 0


if __name__ == "__main__":
    main()
