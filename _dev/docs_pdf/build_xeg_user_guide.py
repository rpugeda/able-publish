"""Restyle the XML Error Generator 2.0.1 user guide in the DATUM Suite guide system.

Words, lists, tables, commands and emphasis match xeg_user_guide_2.0.1.
Type, color and page furniture follow the DATUM Suite 1.0.0 User Guide
(Geist, navy #1E3A5F, amber accents, section bars, ruled tables).

The browser print chrome on the source PDF (timestamp, file URL, n/4) is the
print dialog, not the guide. Running headers and footers use the guide's own
title and version, in the DATUM arrangement.
"""
from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Flowable,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]  # _dev
FONTS = ROOT / "source" / "fonts"
OUT = ROOT / "guides" / "xeg_user_guide_2.0.1.pdf"

NAVY = HexColor("#1E3A5F")
AMBER = HexColor("#F2B24C")
AMBER_MARK = HexColor("#B45309")
AMBER_TEXT = HexColor("#78350F")
INK = HexColor("#0F172A")
MONO_INK = HexColor("#1E293B")
MUTED = HexColor("#475569")
FOOT = HexColor("#1E5A8A")
LINE = HexColor("#94A3B8")
HAIR = HexColor("#E2E8F0")
BANNER_BG = HexColor("#F1F5F9")
BANNER_EDGE = HexColor("#CBD5E1")
SECTION_BG = HexColor("#E2E8F0")
CODE_BG = HexColor("#F1F5F9")

PAGE_W, PAGE_H = letter
LEFT = 72
RIGHT = 72
TOP = 64
BOTTOM = 58
CONTENT_W = PAGE_W - LEFT - RIGHT

# Section shown in the running header. Filled on pass 1 from where each
# section actually sits, then read on pass 2.
PAGE_SECTION: dict[int, str] = {}


def register_fonts() -> None:
    faces = {
        "Geist": FONTS / "Geist-Regular.ttf",
        "Geist-Medium": FONTS / "Geist-Medium.ttf",
        "Geist-SemiBold": FONTS / "Geist-SemiBold.ttf",
        "Geist-Bold": FONTS / "Geist-Bold.ttf",
        "GeistMono": FONTS / "GeistMono-Regular.ttf",
        "GeistMono-SemiBold": FONTS / "GeistMono-SemiBold.ttf",
    }
    for name, path in faces.items():
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(path)))
    registerFontFamily(
        "Geist",
        normal="Geist",
        bold="Geist-SemiBold",
        italic="Geist",
        boldItalic="Geist-SemiBold",
    )
    registerFontFamily(
        "GeistMono",
        normal="GeistMono",
        bold="GeistMono-SemiBold",
        italic="GeistMono",
        boldItalic="GeistMono-SemiBold",
    )


def styles() -> dict[str, ParagraphStyle]:
    return {
        "kicker": ParagraphStyle(
            "kicker", fontName="GeistMono-SemiBold", fontSize=8, leading=11,
            textColor=AMBER_TEXT, tracking=0.6,
        ),
        "banner_title": ParagraphStyle(
            "banner_title", fontName="Geist-SemiBold", fontSize=18, leading=22,
            textColor=INK,
        ),
        "body": ParagraphStyle(
            "body", fontName="Geist", fontSize=8.5, leading=12,
            textColor=INK, spaceAfter=8,
        ),
        "step": ParagraphStyle(
            "step", fontName="Geist", fontSize=8.5, leading=12,
            textColor=INK, leftIndent=14, firstLineIndent=0, spaceAfter=4,
        ),
        "bullet": ParagraphStyle(
            "bullet", fontName="Geist", fontSize=8.5, leading=12,
            textColor=INK, leftIndent=18, bulletIndent=6, spaceAfter=3,
            bulletFontName="Geist", bulletFontSize=9, bulletColor=NAVY,
        ),
        "code": ParagraphStyle(
            "code", fontName="GeistMono", fontSize=7.6, leading=10.6,
            textColor=MONO_INK,
        ),
        "th": ParagraphStyle(
            "th", fontName="Geist-SemiBold", fontSize=8, leading=10.5,
            textColor=white,
        ),
        "td": ParagraphStyle(
            "td", fontName="Geist", fontSize=8, leading=10.8,
            textColor=INK,
        ),
        "h_num": ParagraphStyle(
            "h_num", fontName="GeistMono-SemiBold", fontSize=10.5, leading=13,
            textColor=AMBER_TEXT,
        ),
        "h_title": ParagraphStyle(
            "h_title", fontName="Geist-SemiBold", fontSize=12, leading=15,
            textColor=INK,
        ),
    }


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def markup(s: str) -> str:
    """**bold** and `mono` become ReportLab inline markup. Everything else is escaped."""
    out = []
    pos = 0
    for m in re.finditer(r"\*\*(.+?)\*\*|`([^`]+)`", s, re.S):
        out.append(esc(s[pos:m.start()]))
        if m.group(1) is not None:
            out.append(f"<b>{esc(m.group(1))}</b>")
        else:
            out.append(
                f'<font face="GeistMono" color="#1E293B">{esc(m.group(2))}</font>'
            )
        pos = m.end()
    out.append(esc(s[pos:]))
    return "".join(out)


S = {}


def P(text: str, style: str, **kw) -> Paragraph:
    return Paragraph(markup(text), S[style], **kw)


def th(text: str) -> Paragraph:
    return Paragraph(markup(text), S["th"])


def td(text: str) -> Paragraph:
    return Paragraph(markup(text), S["td"])


class ChapterBanner(Flowable):
    """DATUM chapter opener: pale panel, amber kicker, title, navy rule with amber lead."""

    def __init__(self, kicker: str, title: str):
        super().__init__()
        self.kicker = kicker
        self.title = title
        self.section = "User guide"
        self.outline = None
        self._title = None

    def wrap(self, aw, ah):
        self.width = aw
        self._title = Paragraph(markup(self.title), S["banner_title"])
        tw, th_ = self._title.wrap(aw - 36, ah)
        self.height = 16 + 12 + 8 + th_ + 16 + 8
        self._title_h = th_
        return aw, self.height

    def draw(self):
        c = self.canv
        box_h = self.height - 8
        c.setFillColor(BANNER_BG)
        c.setStrokeColor(BANNER_EDGE)
        c.setLineWidth(0.7)
        c.roundRect(0, 8, self.width, box_h, 6, fill=1, stroke=1)
        # Square the bottom edge so the rule sits flush, as on the DATUM banner.
        c.setFillColor(BANNER_BG)
        c.rect(0.4, 8, self.width - 0.8, 8, fill=1, stroke=0)
        c.setStrokeColor(BANNER_EDGE)
        c.setLineWidth(0.7)
        c.line(0, 8, 0, 16)
        c.line(self.width, 8, self.width, 16)

        text = c.beginText()
        text.setTextOrigin(16, 8 + box_h - 22)
        text.setFont("GeistMono-SemiBold", 8)
        text.setFillColor(AMBER_TEXT)
        text.setCharSpace(0.6)
        text.textOut(self.kicker)
        c.drawText(text)
        self._title.drawOn(c, 16, 8 + 14)

        # Amber lead over a navy rule, sitting on the panel's bottom edge.
        c.setFillColor(NAVY)
        c.rect(0, 4, self.width, 1.4, fill=1, stroke=0)
        c.setFillColor(AMBER)
        c.rect(0, 4, 83, 4, fill=1, stroke=0)


class SectionBar(Flowable):
    """DATUM subsection bar. Number, when present, is the amber mono index."""

    def __init__(self, title: str, number: str | None = None, header: str | None = None):
        super().__init__()
        self.title = title
        self.number = number
        self.section = header or (f"{number} {title}" if number else title)
        self.outline = self.section
        self.outline_key = re.sub(r"[^A-Za-z0-9]+", "-", self.section).strip("-").lower()

    def wrap(self, aw, ah):
        self.width = aw
        self.height = 28
        return aw, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(SECTION_BG)
        c.setStrokeColor(BANNER_EDGE)
        c.setLineWidth(0.55)
        c.roundRect(0, 0, self.width, self.height, 4, fill=1, stroke=1)
        x = 12
        if self.number:
            c.setFillColor(AMBER_TEXT)
            c.setFont("GeistMono-SemiBold", 10.5)
            c.drawString(x, 9, self.number)
            x += c.stringWidth(self.number, "GeistMono-SemiBold", 10.5) + 8
        c.setFillColor(INK)
        c.setFont("Geist-SemiBold", 12)
        c.drawString(x, 8.5, self.title)
        # Remember where this section landed so pass 2 can label the page.
        matrix = getattr(c, "_currentMatrix", None)
        y = matrix[5] if matrix else 0
        PAGE_SECTION.setdefault("_events", []).append(
            (c.getPageNumber(), self.section, y + self.height)
        )


class CodeBlock(Flowable):
    def __init__(self, text: str):
        super().__init__()
        self.text = text
        self._p = None
        self.spaceBefore = 2
        self.spaceAfter = 2

    def wrap(self, aw, ah):
        self.width = aw
        self._p = Paragraph(esc(self.text), S["code"])
        pw, ph = self._p.wrap(aw - 16, ah)
        self.height = ph + 12
        self._ph = ph
        return aw, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(CODE_BG)
        c.roundRect(0, 0, self.width, self.height, 3, fill=1, stroke=0)
        self._p.drawOn(c, 8, 6)

    def split(self, aw, ah):
        return []


def draw_page(canvas, doc):
    canvas.saveState()
    PAGE_SECTION["_max"] = max(PAGE_SECTION.get("_max", 1), doc.page)
    section = PAGE_SECTION.get(doc.page)
    if not isinstance(section, str):
        earlier = [p for p in PAGE_SECTION if isinstance(p, int) and p < doc.page]
        section = PAGE_SECTION[max(earlier)] if earlier else "User guide"
    # Header
    canvas.setFillColor(AMBER_MARK)
    canvas.rect(LEFT, PAGE_H - 34.2, 5.2, 5.2, fill=1, stroke=0)
    canvas.setFillColor(NAVY)
    canvas.setFont("Geist-SemiBold", 8.5)
    name = "XML Error Generator"
    canvas.drawString(LEFT + 10, PAGE_H - 34.6, name)
    name_w = canvas.stringWidth(name, "Geist-SemiBold", 8.5)
    canvas.setFillColor(MUTED)
    canvas.setFont("Geist", 8.5)
    if section == "User guide":
        rest = "  User Guide"
    else:
        rest = f"  User Guide  |  {section}"
    canvas.drawString(LEFT + 10 + name_w, PAGE_H - 34.6, rest)
    canvas.setFont("Geist", 8.5)
    right = "2.0.1"
    canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 34.6, right)
    canvas.setStrokeColor(HAIR)
    canvas.setLineWidth(0.6)
    canvas.line(LEFT, PAGE_H - 46, PAGE_W - RIGHT, PAGE_H - 46)

    # Footer
    canvas.line(LEFT, 48, PAGE_W - RIGHT, 48)
    canvas.setFillColor(FOOT)
    canvas.setFont("Geist-SemiBold", 8)
    canvas.drawString(LEFT, 32, "User guide")
    canvas.setFillColor(MUTED)
    canvas.setFont("Geist", 8)
    canvas.drawCentredString(PAGE_W / 2, 32, "XML Error Generator  |  2.0.1")
    num = str(doc.page)
    canvas.setFont("Geist-SemiBold", 8)
    tw = canvas.stringWidth(num, "Geist-SemiBold", 8)
    pill_w = max(22, tw + 12)
    pill_x = PAGE_W - RIGHT - pill_w
    pill_y = 26
    canvas.setFillColor(NAVY)
    canvas.roundRect(pill_x, pill_y, pill_w, 14, 7, fill=1, stroke=0)
    canvas.setFillColor(white)
    canvas.drawString(pill_x + (pill_w - tw) / 2, 30, num)
    canvas.restoreState()


def ruled_table(rows, col_widths, repeat: bool = True) -> Table:
    t = Table(rows, colWidths=col_widths, repeatRows=1 if repeat else 0)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Geist-SemiBold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, 0), 5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
        ("TOPPADDING", (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("BACKGROUND", (0, 1), (-1, -1), white),
    ]
    t.setStyle(TableStyle(style))
    t.spaceBefore = 4
    t.spaceAfter = 8
    return t


def section(number: str | None, title: str, header: str | None = None) -> SectionBar:
    bar = SectionBar(title, number, header)
    bar.keepWithNext = True
    bar.spaceBefore = 12
    bar.spaceAfter = 8
    return bar


def bullet(text: str) -> Paragraph:
    p = P(text, "bullet")
    p.bulletText = "•"
    return p


def step(number: str, text: str) -> Paragraph:
    return Paragraph(
        f'<font color="#1E3A5F">{number}.</font>  {markup(text)}',
        S["step"],
    )


def code(text: str) -> CodeBlock:
    return CodeBlock(text)


def build_story() -> list:
    story: list = []
    story.append(ChapterBanner(
        "XML Error Generator 2.0.1",
        "XML Error Generator 2.0.1: user guide",
    ))
    story.append(Spacer(1, 14))
    story.append(P(
        "The XML Error Generator (xeg) plants known errors into a **copy** of an S1000D Issue 4.1 "
        "data set and writes an answer key for them. It can also build timed training and interview "
        "packs and grade the answer sheets that come back.",
        "body",
    ))
    story.append(P("It has four commands:", "body"))
    story.append(ruled_table(
        [
            [th("Command"), th("What it does")],
            [td("`plant`"), td(
                "Copies a set, plants errors, checks the result with S1KV (and s1kd-tools if you have it), "
                "then writes the candidate folder and the proctor key."
            )],
            [td("`pack`"), td(
                "Builds a timed drill, refresher, interview or expert pack from an **S1KG synthetic** set: "
                "a CANDIDATE zip and a separate PROCTOR zip."
            )],
            [td("`grade`"), td(
                "Scores an answer sheet against the key: finding, explaining and fixing, the false-report "
                "penalty, precision, recall and a band."
            )],
            [td("`catalog`"), td("Lists the error catalog, or exports it to CSV.")],
        ],
        [78, CONTENT_W - 78],
    ))

    story.append(section("1.", "Set-up on Windows (once)", "1. Set-up on Windows (once)"))
    story.append(step(
        "1",
        "Python 3.11 or later must be installed (`py -3 --version`). Your PC has 3.13.5.",
    ))
    story.append(step(
        "2",
        "Install the two libraries: `py -3 -m pip install lxml openpyxl`. "
        "Both are already on your PC (lxml 6.1.3, openpyxl 3.1.5).",
    ))
    story.append(step(
        "3",
        "Unzip `XEG_2.0.1_app.zip` anywhere, for example "
        r"`C:\Projects\XML_Error_Generator\3_Test\2.0.1-candidate\xeg_2.0.1`.",
    ))
    story.append(step(
        "4",
        "Tell xeg where S1KV is, once per PowerShell window: "
        r'`$env:XEG_S1KV = "C:\Projects\S1KV\5_Released\1.0.8-candidate\src\dist\S1KV\Validate-cli.exe"` '
        "(or pass `--s1kv <path>` on each command). S1KV 1.0.8 or later is required, because the "
        "catalog was calibrated against 1.0.8.",
    ))
    story.append(step(
        "5",
        "Run commands from the `xeg_2.0.1` folder with `.\\xeg.bat ...`, "
        "or with `py -3 -m xeg ...` from inside that folder.",
    ))
    story.append(Spacer(1, 4))
    story.append(P(
        "s1kd-tools is optional. If you have the s1kd-tools binaries, add "
        "`--s1kd-bin <folder> --schemas <S1000D 4.1 Schemas folder>` to get a second, "
        "independent check.",
        "body",
    ))

    story.append(section("2.", "Plant errors into an existing set", "2. Plant errors into an existing set"))
    story.append(code(
        r'.\xeg.bat plant --input "D:\sets\my_clean_set" --output "D:\xeg_runs\run1" '
        "--count 25 --level practitioner --seed 42"
    ))
    story.append(Spacer(1, 6))
    story.append(bullet(
        "`--input` is never changed. xeg hashes every file before and after the run and reports "
        "`originals unchanged: True`."
    ))
    story.append(bullet("`--output` must be a new or empty folder. It gets:"))
    story.append(bullet(
        r"`candidate\dataset\`: the full set with the errors in it. Every file carries the same date "
        "and time, so the planted ones don't stand out."
    ))
    story.append(bullet(
        r"`candidate\INSTRUCTIONS.html` and `.md`, plus `answer_sheet.xlsx` and `.csv`."
    ))
    story.append(bullet(
        r"`proctor\answer_key.csv` and `.json`: one row per error, giving the file, XPath, line, tier, "
        "points, what changed, the original value, why it is wrong, the fix, S1000D chapters, the S1KV "
        "rule IDs and NBU code, whether a tool can detect it, and any knock-on findings in other files."
    ))
    story.append(bullet(
        r"`proctor\review.html`: the refresher view, one card per error with its explanation."
    ))
    story.append(bullet(
        r"`proctor\pre_existing_findings.csv`: findings that were already in the set before planting. "
        "Dirty files are never used as carriers, and the grader treats these findings as neutral."
    ))
    story.append(bullet(r"`proctor\verification.json`: the check results."))
    story.append(bullet("**How many errors:**"))
    story.append(bullet(
        "`--count N --level novice|practitioner|expert|all` spreads N errors over the tiers that suit the level."
    ))
    story.append(bullet("`--mix T1=3,T2=5,T4=2` sets exact counts per tier."))
    story.append(bullet("`--per-file-max` sets how many errors one file can carry (default 1)."))
    story.append(bullet(
        "`--categories` keeps only some kinds, for example `Characters,References` or a tier such as `T5`."
    ))
    story.append(bullet("`--legacy-only` uses only the 134 v1 errors that NBU detects."))
    story.append(bullet(
        "**Same seed, same output.** With the same input, seed and options, the candidate folder and the "
        "CANDIDATE zip come out byte-for-byte the same, so any pack can be rebuilt for an appeal, and a "
        "CANDIDATE zip is identical whether it is built on Windows or Linux. The proctor files also record "
        "timings and the source folder name, so `verification.json` and the PROCTOR zip can differ between "
        "runs. If you leave out `--seed`, xeg picks one and prints it."
    ))
    story.append(bullet("**No unplanted errors that the checkers can see.**"))
    story.append(bullet("xeg runs S1KV on the copy before planting."))
    story.append(bullet("It plants in batches and runs S1KV again after each batch."))
    story.append(bullet(
        "Any plant whose findings don't match the calibrated expectation, or that changes anything in "
        "another file without that being declared, is rolled back. Rollback runs in reverse order, and any "
        "later plant written into the same file on top of a rejected one is rolled back with it, so a "
        "rejected plant leaves no edit behind. xeg then tries another place; if none passes, it reports a "
        "shortfall instead of planting the error unchecked."
    ))
    story.append(bullet(
        "A final full run must show exactly the baseline plus the planted errors. The run ends with "
        "`S1KV check: PASS`. If the final check fails, the command prints `VERIFICATION FAILED`, exits "
        "with code 1, and `pack` writes no zips. Delete that output folder and run again with another seed."
    ))
    story.append(bullet(
        "This proves the absence of unplanted errors only for what S1KV (and s1kd-tools, when used) can "
        "detect. T3, T6 and T7 kinds of error are mostly invisible to both tools, so xeg also checks, in "
        "the final check, that every file that differs from the source belongs to a planted error "
        "(`changed files: PASS`)."
    ))
    story.append(bullet(
        "`--no-verify` skips all of this, and the key is then marked UNVERIFIED. Use it only for experiments."
    ))

    story.append(section(None, "Tiers (from the rubric)", "Tiers (from the rubric)"))
    story.append(ruled_table(
        [
            [th("Tier"), th("Points"), th("Kind of error"), th("Example")],
            [td("T1"), td("1"), td("XML well-formedness, characters"),
             td("unescaped `&`, zero-width space")],
            [td("T2"), td("2"), td("Schema validity"),
             td('`issueType="revision"`, missing required element')],
            [td("T3"), td("3"), td("Identification and status meaning"),
             td("country code `UK`, issue date in the future")],
            [td("T4"), td("3"), td("BREX conformance"),
             td("forbidden attribute value, element not allowed by the project BREX")],
            [td("T5"), td("4"), td("References and CSDB consistency"),
             td("dmRef to a module not in the set, ICN not delivered")],
            [td("T6"), td("5"), td("Applicability"),
             td("asserts with no ACT reference, contradictory `andOr`")],
            [td("T7a"), td("5"), td("Expert, rule-backed (scored from the key)"),
             td("change mark with no reason, missing required tool")],
            [td("T7b"), td("6"), td("Expert, judgement (scored by a person)"),
             td("technical name from the wrong system, wrong verb in infoName")],
        ],
        [40, 46, 176, CONTENT_W - 40 - 46 - 176],
    ))
    story.append(P(
        "Errors that a validator can catch are marked `tool_detectable = yes` in the key. T3, T6 and T7 "
        "errors are mostly invisible to the tools: they measure what a person knows.",
        "body",
    ))

    story.append(section("3.", "Build a training or interview pack", "3. Build a training or interview pack"))
    story.append(code(r"py -3 -m s1kg generate --count 80 --seed 1234 --output D:\s1kg\set1234"))
    story.append(Spacer(1, 4))
    story.append(code(r".\xeg.bat pack --source D:\s1kg\set1234 --format interview --output D:\packs"))
    story.append(Spacer(1, 6))
    story.append(ruled_table(
        [
            [th("Format"), th("Time"),
             Paragraph("Errors<br/>(T1/T2/T3/T4/T5/T6/T7a/T7b)", S["th"]),
             Paragraph("Clean<br/>files", S["th"]), th("Max per file"), th("Use")],
            [td("drill"), td("30 min"), td("2/2/2/1/1/0/0/0 = 8"), td("2"), td("1"),
             td("Practice. Show the key straight after. Not for records.")],
            [td("refresher"), td("60 min"), td("2/3/3/2/2/2/1/0 = 15"), td("3"), td("1"),
             td("Current staff. Follow up any tier under 70%.")],
            [td("interview"), td("90 min + 15 min debrief"), td("2/3/4/3/3/3/2/2 = 22"), td("4"),
             td("3 (max one T5-T7)"), td("Hiring.")],
            [td("expert"), td("120 min"), td("1/2/3/3/5/5/4/4 = 27"), td("5"), td("3"),
             td("Senior roles.")],
        ],
        [56, 74, 132, 38, 80, CONTENT_W - 56 - 74 - 132 - 38 - 80],
    ))
    story.append(bullet(
        "**Sources.** `pack` accepts only S1KG synthetic sets, because real program data may be "
        "proprietary or export-controlled. `--allow-real-data` overrides this for internal training on "
        "data the trainees are already cleared to see. Use a set of about 40 S1KG modules for drill and "
        "refresher, and about 80 for interview and expert."
    ))
    story.append(bullet(
        "**Output.** Two zips: `S1000D_<format>_<id>_CANDIDATE.zip` and "
        "`S1000D_<format>_<id>_PROCTOR.zip`. The id comes from the seed but does not reveal "
        "it. Give only the CANDIDATE zip to the candidate."
    ))
    story.append(bullet(
        "**Tool policy.** `--tools allowed` (the default) lets candidates use a validator. "
        "`--tools free` means reading and judgement only. `--tools split` means 20 minutes without "
        "tools, then tools. The policy is printed in the candidate instructions."
    ))
    story.append(bullet(
        "**Before use.** Every pack is checked the same way as `plant`, and a pack must start from a "
        "clean set. Run each new form as a pilot with two or three known practitioners first."
    ))

    story.append(section("4.", "Grade an answer sheet", "4. Grade an answer sheet"))
    story.append(code(
        r".\xeg.bat grade --key D:\packs\S1000D_interview_B64C3E_PROCTOR.zip "
        r"--answers D:\returns\jdoe\answer_sheet.xlsx --output D:\returns\jdoe\score"
    ))
    story.append(Spacer(1, 6))
    story.append(bullet("Each planted error is scored on three parts:"))
    story.append(bullet(
        "**Finding (40%):** the right file and place. The place counts when the answer gives the key's "
        "XPath, or names the planted element or attribute (or the last step of the XPath). A line number "
        "counts (within one line) only where that line holds just the planted element: S1KG writes the "
        'whole `identAndStatusSection` on line 2, so "line 2" is not a place there. The right file with '
        "no place, or a wrong place, earns half of this part. For an extra file that was delivered by "
        "mistake (for example an unreferenced ICN), the place is that file: name it as the file, or name "
        "it in the location of the module that carries it."
    ))
    story.append(bullet(
        "**Explaining (30%):** a correct S1000D chapter or S1KV rule earns all of it. Only the first two "
        "citations in an answer are read, so listing every chapter does not earn the credit. A correct "
        "plain-language explanation earns 75%."
    ))
    story.append(bullet(
        "**Fixing (30%):** the written fix is checked against the key. With "
        "`--fixed <their corrected dataset folder>`, xeg instead checks the corrected file: "
        "restored exactly, change undone, or still there."
    ))
    story.append(bullet(
        "**Matching.** Each answer is matched to at most one planted error in the same file, and each "
        "planted error to at most one answer. xeg picks the assignment with the best total fit: place "
        "first (XPath, then element or attribute name, then line), then whether the answer names the "
        "planted attribute or the original value, then the fix text, then the explanation. An exact copy "
        "of an earlier answer ranks below a distinct answer that fits as well, so it fills a slot only "
        "when nothing else fits. A copied answer therefore can't take another error's credit. Differently "
        "worded duplicates need proctor review; edit the answer sheet to remove such a duplicate and "
        "grade it again."
    ))
    story.append(bullet(
        "**False reports:** an answer that is not matched to a planted error, and that is not one of the "
        "neutral kinds below, is a false report. That includes answers in a file that does contain a "
        "planted error. Each one costs half the points of the tier the candidate claims for it, with a "
        "minimum of 1 point; an empty or unknown tier is read as T2 (1 point). Because the cost follows "
        "the claimed tier, a candidate who claims T1 pays only the 1-point minimum. The total deduction "
        "is capped at 25% of the raw score."
    ))
    story.append(bullet(
        "**Neutral findings** neither earn nor cost points: an exact copy of a matched answer (ignoring "
        "letter case and extra whitespace; a duplicate), a knock-on finding in another file that the key "
        "declares, and a finding in a file that already had findings before planting."
    ))
    story.append(bullet(
        "**Precision and recall** count only true findings, that is answers that found the place (full "
        "finding credit). Recall is true findings divided by planted errors. Precision is true findings "
        "divided by true findings, false reports and right-file-only answers. A proctor override of the "
        "finding score is honoured."
    ))
    story.append(bullet(
        "**T7b items:** xeg scores only the finding part. The proctor scores the rationale and the fix in "
        r"`score\proctor_scores_template.csv`, saves it as `proctor_scores.csv`, and grades again with "
        "`--proctor-scores proctor_scores.csv`. The same file can override any automatic score, for "
        "example to credit a real defect that is not in the key."
    ))
    story.append(bullet("**Outputs:**"))
    story.append(bullet(
        "`score_report.html`: the band, weighted score, precision, recall, a bar for each tier, and one "
        "line per error."
    ))
    story.append(bullet("`score.json` and `score_items.csv`."))
    story.append(bullet(
        "**Bands** (Novice, Practitioner, Senior practitioner, Expert) follow the rubric gates. The cut "
        "scores are **placeholders** from the research draft: they have not been set by a panel or checked "
        "against real candidates. Set them with a modified-Angoff session of at least 6 practitioners "
        "(8 to 10 is better, as the cited source recommends) before using results for hiring decisions, "
        "and re-check them after the first 20 to 30 candidates."
    ))

    story.append(section(None, "Exit codes", "Exit codes"))
    story.append(ruled_table(
        [
            [th("Command"), th("0"), th("1"), th("2")],
            [td("`plant`"), td("verified, no shortfall"),
             td("final check failed (`VERIFICATION FAILED`), or a shortfall"),
             td("refused (output folder not empty, or inside the input)")],
            [td("`pack`"), td("verified, zips written"),
             td("final check failed (no zips written), or a shortfall (zips written, fewer errors than the format)"),
             td("refused (not an S1KG set, or a bad output folder)")],
            [td("`grade`"), td("report written"),
             td("no answer key found at `--key`"), td("-")],
            [td("`catalog`"), td("list printed"), td("-"), td("-")],
        ],
        [62, 78, CONTENT_W - 62 - 78 - 150, 150],
    ))
    story.append(P(
        "A missing S1KV path stops `plant` and `pack` with a message before any work starts.",
        "body",
    ))

    story.append(section("5.", "Refresher explanations", "5. Refresher explanations"))
    story.append(P(
        r"`proctor\review.html` has one card per planted error: where it is, what changed, why it is "
        "wrong, how to fix it, the S1000D chapter (number and title from the Issue 4.1 specification) "
        "and what each checker reports. After a drill, share it with the trainee. Keep it from interview "
        "candidates.",
        "body",
    ))

    story.append(section("6.", "Answer key columns", "6. Answer key columns"))
    story.append(ruled_table(
        [
            [th("Column"), th("Meaning")],
            [td("plant_id"), td("P001 and up, in file order")],
            [td("file, xpath, line, element, attribute"),
             td("where the error is. For an inserted element the XPath can name the sibling that follows "
                "it; the element column names the inserted element")],
            [td("line_specific"),
             td("true when the line of the change holds only that element, so a line number is a fair "
                "place (new in 2.0.1)")],
            [td("tier, tier_name, points"), td("rubric tier and weight")],
            [td("entry_id, title, category"), td("catalog entry (X... new, T.../P... v1 pool)")],
            [td("what_was_changed, original_value, original_text, planted_text"), td("the edit")],
            [td("why_it_is_wrong, fix, citations"), td("the explanation")],
            [td("tool_detectable, s1kv_rule, s1kv_rule_ids, s1kd, nbu_code"),
             td("what the tools report for this error")],
            [td("knock_on"), td("findings it causes in other files, which are expected and neutral")],
            [td("carrier, carrier_sha256_original, original_context, planted_context"),
             td("used by `grade --fixed`")],
        ],
        [210, CONTENT_W - 210],
    ))

    story.append(section("7.", "Limits", "7. Limits"))
    story.append(bullet(
        "**Catalog coverage:** 167 of 180 entries are on. Most of the 13 that are off had nowhere to go "
        "in the reference sets, mainly v1 entries for module types those sets lack. X507 (DML lists a "
        "module that is not delivered) is off because S1KG DMLs list almost no modules. See "
        "`CALIBRATION_REPORT.html`."
    ))
    story.append(bullet(
        "**Thin tiers:** T3, T6, T7a and T7b have only 3 to 6 kinds each. On a small or one-sided set, "
        "xeg may plant the same kind twice in different files. If it cannot find a verified place for an "
        "error, it reports a shortfall instead of planting it unchecked."
    ))
    story.append(bullet(
        '**s1kd-tools BREX checking** needs the project BREX inside the set. When the BREX is missing, '
        'the BREX side is reported as "not available".'
    ))
    story.append(bullet(
        "**a-Shell (iPhone or iPad):** 2.0.1 needs lxml and S1KV, which are not available there. The v1 "
        "`generate.py` in `2_Development` still runs in a-Shell and is unchanged."
    ))
    return story


def _apply_page_sections(events: list[tuple[int, str, float]], page_count: int) -> None:
    """Header shows the section in force at the top of each page."""
    frame_top = PAGE_H - TOP
    by_page: dict[int, list[tuple[str, float]]] = {}
    for page, section, top in events:
        by_page.setdefault(page, []).append((section, top))
    current = "User guide"
    for page in range(1, page_count + 1):
        items = by_page.get(page, [])
        # A bar counts as the page opening only when it is the first thing in the frame.
        # A lower bar means the page is still in the previous section.
        at_top = [s for s, y in items if y >= frame_top - 16]
        if at_top:
            PAGE_SECTION[page] = at_top[0]
            current = items[-1][0]
        else:
            PAGE_SECTION[page] = current
            if items:
                current = items[-1][0]


def build(path: Path) -> None:
    global S
    register_fonts()
    S = styles()
    path.parent.mkdir(parents=True, exist_ok=True)

    def make_doc(dest: Path):
        doc = BaseDocTemplate(
            str(dest),
            pagesize=letter,
            title="XML Error Generator 2.0.1: user guide",
            author="",
            subject="XML Error Generator 2.0.1 user guide",
        )
        frame = Frame(
            LEFT, BOTTOM, CONTENT_W, PAGE_H - TOP - BOTTOM,
            id="body", showBoundary=0,
            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
        )
        doc.addPageTemplates([
            PageTemplate(id="main", frames=[frame], onPage=draw_page),
        ])

        def after(flowable):
            outline = getattr(flowable, "outline", None)
            key = getattr(flowable, "outline_key", None)
            if outline and key:
                doc.canv.bookmarkPage(key)
                doc.canv.addOutlineEntry(outline, key, level=0, closed=False)

        doc.afterFlowable = after
        return doc

    # Pass 1 records where each section sits. Pass 2 paints the running header from that.
    PAGE_SECTION.clear()
    PAGE_SECTION["_events"] = []
    scratch = path.with_suffix(".pass1.pdf")
    make_doc(scratch).build(build_story())
    scratch.unlink(missing_ok=True)
    events = list(PAGE_SECTION.get("_events", []))
    page_count = int(PAGE_SECTION.get("_max", 1))
    PAGE_SECTION.clear()
    _apply_page_sections(events, page_count)
    make_doc(path).build(build_story())


def main() -> None:
    build(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
