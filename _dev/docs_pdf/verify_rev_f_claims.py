"""Fail unless the Revision F books match the current claims.

Every cover and every interior running header and footer reads Application
Version 1.0.0, Revision F, Release Date December 22, 2026. The logic model
carries the same three marks on every page. The claim matrix is
_dev/docs/REVISION_F.md.

Run from anywhere:
    python -B _dev/docs_pdf/verify_rev_f_claims.py
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ROOT / "guides"
SRC = ROOT / "source"
ISS = ROOT / "packaging" / "able_1.0.0.iss"

TITLES = {
    "User": "ABLE 1.0.0 User Guide | Revision F",
    "Developer": "ABLE 1.0.0 Developer Guide | Revision F",
}
SUBJECT = "Application Version 1.0.0 | Revision F | Release Date December 22, 2026"

# These phrases describe retired behavior. They may appear only inside a
# revision-history table, and only when the line is not teaching them as current.
RETIRED = (
    "does not edit or save",
    "does not apply it to your",
    "it only reads them",
    "apply it in your xml editor",
    "apply the markup in your editor",
    "allow apply?",
    "this insert controls",
    "the body is obsolete",
    "these pages are not the current guide",
    "this page is not the current guide",
    "drop a brex",
    "before any brex is loaded",
    "three empty layer slots",
    "switch between the light and dark",
    "next to the executables",
    "next to each other",
    "yes lasts",
    "stay read-only",
    "read-only for apply",
    "rejected as read-only",
    "built-in files stay read-only",
    "built-in paths are read-only",
    "20 and 38",
    "has 14 tests",
    "has 17 test",
    "has 20 test",
    r"%localappdata%\programs\ips\able",
)

USER_NEEDLES = (
    r"C:\IPS\able",
    "does not request administrator rights",
    "pugeda.guides_able_v1.0.0.zip",
    "Allow BREX changes?",
    "Apply all now",
    "Apply manually",
    "30 minutes",
    "BREX file is not writable",
    "Copy XML",
    "010-00",
    "004-00",
    "003-00",
    "L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-00_EN-US.XML",
    "L3-DMC-GAASIB0-00-00-00-00-00AAA-022A-D_003-00_EN-US.XML",
    "Switch to dark mode",
    "350 ms",
    "Layer 3 stays empty",
    "OK: record hash",
    "ABLE-V001",
    "reports folder",
    "two HTML files",
    "0.33 in",
    "Export 1 file",
    "Evaluating",
    "Evaluation did not run",
    "stay closed",
    "saves the PDF beside",
    "Table headers are bold",
    "Fragmented",
    "Conformance Posture",
    "Evaluation Session Result",
    "6.5pt",
    "90%",
    "Fractured",
    "Cohesive",
    "worst",
    "REVISION_F.md",
    "Select Evaluate",
)
DEV_F_NEEDLES = (
    "Evaluation did not run",
    "Conformance Posture",
    "Evaluation Session Result",
    "6.5pt",
    "90%",
    "Fractured",
    "worst",
    "REVISION_F.md",
    "0.33 in",
    "Table headers are bold",
    "Publish-AbleRevisionF.ps1",
    "pugeda.able_v1.0.0.zip",
    "pugeda.setup_able_v1.0.0.zip",
    "129416039b9ef3a6bf9208ef977f5f05cb3fb0378b38aadcfee782c737bddfc1",
    "1.0.0, F",
)
LOGIC_NEEDLES = (
    "Logic Model",
    "Evaluation did not run",
    "Evaluating",
    "pugeda.guides_able_v1.0.0.zip",
    "129416039b9ef3a6bf9208ef977f5f05cb3fb0378b38aadcfee782c737bddfc1",
    "003-00",
    "L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-00_EN-US.XML",
    "reports folder",
    "check_report_run_record.py",
    "0.33 in",
    "Table headers on the HTML reports and on the PDF are bold",
    "Fractured is a conflict",
    "zero findings",
    "There is no pink border.",
    "6.4 Pairing a session with one category",
    "Conformance Posture",
    "Evaluation Session Result",
    "6.5pt",
    "90%",
    "source of truth",
)

# Taught as present behavior, these phrases are retired. A revision-history
# table may still record them. check_body drops those lines before looking.
BINARY_NOW = (
    "fragmented when any finding is an error or a warning",
    "cohesive when it is not",
    "the session result is fragmented or cohesive",
    "there are no errors, but there is at least one warning",
    "only info findings",
    "bright border",
)
# The guides now describe the declared categories. The rules-button ban stays.
GUIDE_MODEL = ()
SAMPLE_HASH = "129416039b9ef3a6bf9208ef977f5f05cb3fb0378b38aadcfee782c737bddfc1"
DEV_NEEDLES = (
    r"C:\IPS\able",
    "does not request administrator rights",
    "pugeda.guides_able_v1.0.0.zip",
    "Allow BREX changes?",
    "Apply all now",
    "Apply manually",
    "BREX file is not writable",
    "010-00",
    "004-00",
    "003-00",
    "L2-DMC-USAF-0A00-00-00-00-00A-022A-D_004-00_EN-US.XML",
    "L3-DMC-GAASIB0-00-00-00-00-00AAA-022A-D_003-00_EN-US.XML",
    "Switch to dark mode",
    "350",
    "28 test",
    "has 55",
    "findings.schema.able-1.1.json",
    "does not include",
    "brex.xsd",
    "does not write uninstall.msg",
    "uninstall.exe",
    "uninstall.dat",
    "OK: record hash",
    "ABLE-V001",
    "reports folder",
)


def norm(text: str) -> str:
    return " ".join(text.replace("\xa0", " ").replace("\u2011", "-").split())


def contains(hay: str, needle: str) -> bool:
    """Match a claim even when a PDF line break falls inside it."""
    return needle in hay or needle in norm(hay)


def collapse_letters(text: str) -> str:
    parts = norm(text).split(" ")
    out: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            out.append("".join(buf))
            buf.clear()

    for part in parts:
        if len(part) == 1 and part.isalpha():
            buf.append(part)
        else:
            flush()
            out.append(part)
    flush()
    return " ".join(out)


def page_lines(page: pymupdf.Page) -> list[str]:
    lines = []
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            text = "".join(span["text"] for span in line["spans"])
            if text.strip():
                lines.append((line["bbox"][1], text))
    lines.sort(key=lambda item: item[0])
    return [text for _y, text in lines]


def history_indexes(lines: list[str]) -> set[int]:
    """Lines that belong to a revision-history table, not the instructions after it."""
    indexes: set[int] = set()
    active = False
    for i, line in enumerate(lines):
        folded = norm(line).lower()
        if folded.startswith("revision history") or folded.startswith("table fm-1") or "table fm-1" in folded:
            active = True
        if not active:
            continue
        if re.match(r"^(2\.2|installed components|about this guide|audience)\b", folded):
            active = False
            continue
        indexes.add(i)
    return indexes


def footer_folio(page: pymupdf.Page):
    words = page.get_text("words")
    height = page.rect.height
    cands = [w for w in words if w[3] > height - 72 and w[0] > 500 and w[4].isdigit()]
    if not cands:
        return None
    cands.sort(key=lambda w: w[0])
    return int(cands[-1][4])


def band_lines(page: pymupdf.Page, top: bool) -> list[str]:
    words = page.get_text("words")
    if top:
        chosen = [w for w in words if w[1] < 96]
    else:
        chosen = [w for w in words if w[3] > page.rect.height - 78]
    grouped: dict[int, list] = {}
    for word in chosen:
        grouped.setdefault(round(word[1], 0), []).append(word)
    lines = []
    for group in grouped.values():
        group.sort(key=lambda w: w[0])
        lines.append(collapse_letters(" ".join(w[4] for w in group)))
    return lines


def line_revision(text: str):
    compact = text.replace(" ", "").upper()
    if re.search(r"REVISION\s*F\b", text, re.I) or "REVISIONF" in compact:
        return "F"
    if re.search(r"REVISION\s*E\b", text, re.I) or "REVISIONE" in compact:
        return "E"
    match = re.search(r"REVISION\s*([ABCD])\b", text, re.I)
    if match:
        return match.group(1).upper()
    if re.search(r"REVISION[ABCD]", compact):
        return "OLD"
    return None


def check_running_revision(page: pymupdf.Page, label: str, fails: list[str]) -> None:
    if page.number == 0:
        return
    bands = []
    for where, lines in (("header", band_lines(page, True)), ("footer", band_lines(page, False))):
        for text in lines:
            bands.append((where, text))
    joined = " ".join(text for _where, text in bands)
    folded = joined.lower()
    if "1.0.0" not in joined:
        fails.append(f"{label} p{page.number + 1} header/footer is missing Application Version 1.0.0")
    if "december 22, 2026" not in folded:
        fails.append(f"{label} p{page.number + 1} header/footer is missing Release Date December 22, 2026")
    if "revision f" not in folded and not re.search(r"\bF\b", joined):
        fails.append(f"{label} p{page.number + 1} header/footer is missing Revision F")
    if "3.1.0" in joined:
        fails.append(f"{label} p{page.number + 1} header/footer still shows 3.1.0")
    for where, text in bands:
        mark = line_revision(text)
        if mark and mark != "F":
            fails.append(f"{label} p{page.number + 1} {where} still names revision {mark}")


def check_body(page: pymupdf.Page, label: str, fails: list[str]) -> None:
    lines = page_lines(page)
    history = history_indexes(lines)
    body_lines = [line for i, line in enumerate(lines) if i not in history]
    body = norm("\n".join(body_lines))
    folded = body.lower()
    for phrase in RETIRED:
        if phrase.lower() in folded or phrase.lower() in folded.replace("\\\\", "\\"):
            fails.append(f"{label} p{page.number + 1} still says {phrase!r}")
    for phrase in BINARY_NOW:
        if phrase in folded:
            fails.append(f"{label} p{page.number + 1} still teaches the old session result ({phrase})")
    for phrase in GUIDE_MODEL:
        if phrase in folded:
            fails.append(f"{label} p{page.number + 1} carries session-model detail ({phrase})")
    if "pink border" in folded and "no pink border" not in folded:
        fails.append(f"{label} p{page.number + 1} mentions a pink border")
    if "pause animation" in folded and "no pause animation" not in folded:
        fails.append(f"{label} p{page.number + 1} still presents Pause animation")
    for phrase in ("rules button", "current layering integrity tableau", "brex layering assessment report"):
        if phrase in folded:
            fails.append(f"{label} p{page.number + 1} documents the rules button ({phrase})")
    for phrase in (
        "no pdf writer",
        "one page you can read",
        "those older counts",
        "letter landscape",
        "has 26 test",
        "has 47.",
        "page height",
        "opens its folder",
        "workbook opens its folder",
        "choosing any format also writes and opens",
        "0.25 in",
        "scales with the window",
        "does not scale",
        "full work-area",
        "border is 9pt",
        "the card shows the session category",
        "bright red with black",
    ):
        if phrase in folded:
            fails.append(f"{label} p{page.number + 1} still states a retired fact ({phrase})")
    if "comparison did not run" in folded and "errorlevel" not in folded:
        fails.append(f"{label} p{page.number + 1} still says Comparison did not run")
    if "revision_e.md" in folded:
        fails.append(f"{label} p{page.number + 1} still names REVISION_E.md as the current claim list")
    if "uninstall.msg" in folded and "does not write uninstall.msg" not in folded:
        fails.append(f"{label} p{page.number + 1} documents uninstall.msg as a produced file")
    if "brex.xsd" in folded:
        window = folded
        if not any(ok in window for ok in ("does not include", "does not load", "not include", "not load an xsd")):
            fails.append(f"{label} p{page.number + 1} treats brex.xsd as a shipped file")
    if page.number == 0:
        return
    collapsed = collapse_letters(body)
    for match in re.finditer(r"\bRevision\s+([BCDE])\b", collapsed, re.I):
        start = max(0, match.start() - 80)
        snippet = collapsed[start:match.end() + 40].lower()
        if any(word in snippet for word in ("obsolete", "superseded", "history", "earlier edition")):
            continue
        fails.append(f"{label} p{page.number + 1} presents Revision {match.group(1).upper()} as current")


def check_contents(doc: pymupdf.Document, label: str, fails: list[str]) -> None:
    bookmarks = {item[2] for item in doc.get_toc()}
    for page in doc:
        if len(page.get_links()) < 20:
            continue
        seen = set()
        words = page.get_text("words")
        for link in page.get_links():
            dest = link.get("page")
            if dest is None or dest < 0:
                continue
            y = round((link["from"].y0 + link["from"].y1) / 2, 0)
            if y in seen:
                continue
            seen.add(y)
            mid = (link["from"].y0 + link["from"].y1) / 2
            line = [w for w in words if abs(((w[1] + w[3]) / 2) - mid) < 3.2]
            nums = [w for w in line if w[4].isdigit() and w[0] > 470]
            if not nums:
                continue
            printed = int(nums[-1][4])
            if not (0 <= dest < doc.page_count):
                fails.append(f"{label} contents printed {printed} has no destination")
                continue
            footer = footer_folio(doc[dest])
            if footer != printed:
                fails.append(
                    f"{label} contents printed {printed} opens page {dest + 1} whose footer is {footer}"
                )
            if (dest + 1) not in bookmarks:
                fails.append(f"{label} contents entry for printed page {printed} has no bookmark")


def require_pdf(path: Path, fails: list[str]) -> bool:
    if path.is_file():
        return True
    fails.append(f"{path.name} is missing: {path}")
    return False


def check_cover(path: Path, fails: list[str]) -> None:
    if not require_pdf(path, fails):
        return
    doc = pymupdf.open(path)
    text = doc[0].get_text("text")
    doc.close()
    folded = " ".join(text.split()).lower()
    compact = folded.replace(" ", "")
    label = path.name
    if "1.0.0" not in text and "1.0.0" not in compact and "1 . 0 . 0" not in text:
        fails.append(f"{label} cover is missing Application Version 1.0.0")
    if "december 22, 2026" not in folded:
        fails.append(f"{label} cover is missing Release Date December 22, 2026")
    guide_cover = path.name in {
        "ABLE_1.0.0_User_Guide.pdf",
        "ABLE_1.0.0_Developer_Guide.pdf",
    }
    if guide_cover:
        collapsed = " ".join(collapse_letters(text).split()).lower()
        if "revision" not in collapsed or re.search(r"\bf\b", collapsed) is None:
            fails.append(f"{label} cover is missing Revision F")
        if re.search(r"revision\s*f\s*[·.•]\s*december\s*22,\s*2026", folded):
            fails.append(f"{label} cover still shows the revision badge")
    elif "revision f" not in folded and "revisionf" not in compact:
        fails.append(f"{label} cover is missing Revision F")
    if "3.1.0" in text or "3 . 1 . 0" in text:
        fails.append(f"{label} cover still shows 3.1.0")
    if re.search(r"revision\s*[ae]\b", folded):
        fails.append(f"{label} cover still shows an earlier revision letter")
    for phrase in ("rules button", "current layering integrity tableau", "brex layering assessment report"):
        if phrase in folded:
            fails.append(f"{label} cover documents the rules button ({phrase})")
    if path.name == "ABLE_1.0.0_Logic_Model.pdf":
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if "Logic Model" not in lines:
            fails.append(f"{label} cover document type is not Logic Model")


def check_logic_pages(path: Path, fails: list[str]) -> None:
    if not require_pdf(path, fails):
        return
    doc = pymupdf.open(path)
    for page in doc:
        folded = " ".join(page.get_text("text").split()).lower()
        if "1.0.0" not in folded or "december 22, 2026" not in folded or "revision f" not in folded or "3.1.0" in folded:
            fails.append(f"{path.name} p{page.number + 1} is missing the version, revision, or release date")
    doc.close()


def check_book(path: Path, kind: str, needles: tuple[str, ...], fails: list[str]) -> None:
    doc = pymupdf.open(path)
    meta = doc.metadata or {}
    if meta.get("title") != TITLES[kind]:
        fails.append(f"{kind} title is {meta.get('title')!r}")
    if meta.get("subject") != SUBJECT:
        fails.append(f"{kind} subject is {meta.get('subject')!r}")
    whole = []
    for page in doc:
        label = path.name
        check_running_revision(page, label, fails)
        check_body(page, label, fails)
        whole.append(page.get_text("text"))
    check_contents(doc, path.name, fails)
    text = "\n".join(whole)
    for needle in needles:
        if not contains(text, needle):
            fails.append(f"{kind} missing {needle!r}")
    doc.close()


def check_logic_claims(path: Path, fails: list[str]) -> None:
    if not require_pdf(path, fails):
        return
    doc = pymupdf.open(path)
    text = "\n".join(page.get_text("text") for page in doc)
    doc.close()
    for needle in LOGIC_NEEDLES:
        if not contains(text, needle):
            fails.append(f"Logic Model missing {needle!r}")
    if "REVISION_E.md" in text:
        fails.append("Logic Model still names REVISION_E.md")
    folded = text.lower()
    for phrase in BINARY_NOW:
        if phrase in folded:
            fails.append(f"Logic Model still teaches the old session result ({phrase})")
    if "pink border" in folded and "no pink border" not in folded:
        fails.append("Logic Model mentions a pink border")


def check_source(fails: list[str]) -> None:
    gui = (SRC / "able" / "gui.py").read_text(encoding="utf-8")
    model = (SRC / "able" / "gui_model.py").read_text(encoding="utf-8")
    theme = (SRC / "able" / "theme_switch.py").read_text(encoding="utf-8")
    cli = (SRC / "able" / "cli.py").read_text(encoding="utf-8")
    iss = ISS.read_text(encoding="utf-8")
    publish = (ROOT / "Publish-AbleRevisionF.ps1").read_text(encoding="utf-8")
    release = (ROOT / "RELEASE.json").read_text(encoding="utf-8")
    sample = (SRC / "samples" / "able.findings-1.1-sample-layers-seven-categories.json").read_text(encoding="utf-8")
    checks = [
        ("install dir", "DefaultDirName=C:\\IPS\\able" in iss),
        ("no admin", "PrivilegesRequired=lowest" in iss and "PrivilegesRequired=admin" not in iss),
        ("theme fade", "THEME_FADE_MS = 350.0" in theme and "PANEL_DELAY_MS = 350.0" in theme),
        ("no theme tooltip", 'if kind == "theme":\n            return None' in gui),
        ("switch name", "Switch to dark mode" in gui),
        ("reports folder", "def reports_dir():" in (SRC / "able" / "session.py").read_text(encoding="utf-8")),
        ("reports written beside program", "error: reports are written to" in cli),
        ("setup skips top-level builtin", 'Name: "{app}\\builtin"' not in iss.split("[Dirs]", 1)[1].split("[Files]", 1)[0] and ",\\builtin\\*" in iss and ",builtin\\*" not in iss),
        ("setup removes leftover baked-in-brex.zip", 'Name: "{app}\\baked-in-brex.zip"' in iss),
        ("setup removes leftover builtin baked-in-brex.zip", 'Name: "{app}\\_internal\\builtin\\baked-in-brex.zip"' in iss),
        ("findings schema", (SRC / "schemas" / "findings.schema.able-1.1.json").is_file()),
        ("no xsd", not any(SRC.rglob("*.xsd"))),
        ("layers evaluate", 'compare_lab = "Compare" if self.mode == "iterations" else "Evaluate"' in gui),
        ("evaluating headline", '"Evaluating…"' in model),
        ("evaluation did not run", '"Evaluation did not run"' in model),
        ("allow lasts 30 minutes", "APPLY_AUTH_SECONDS = 30 * 60" in gui),
        ("release revision F", '"revision":  "F"' in release or '"revision": "F"' in release),
        ("publish checks revision F", "verify_rev_f_claims.py" in publish and "verify_rev_e_claims.py" not in publish),
        ("publish checks run record", "check_report_run_record.py" in publish),
        ("report revision F", 'APP_REVISION = "F"' in (SRC / "able" / "engine" / "report.py").read_text(encoding="utf-8")),
        ("report release date", 'RELEASE_DATE = "December 22, 2026"' in (SRC / "able" / "engine" / "report.py").read_text(encoding="utf-8")),
        ("run record heading", '<h2>Run record</h2>' in (SRC / "able" / "reports" / "html_report.py").read_text(encoding="utf-8")),
        ("no retrieved by", "Retrieved by" not in (SRC / "able" / "reports" / "html_report.py").read_text(encoding="utf-8")),
        ("carbon black prefix", "$CbPrefix = 'pugeda.'" in publish),
        ("sample hash", SAMPLE_HASH in sample),
        ("claim matrix", (ROOT / "docs" / "REVISION_F.md").is_file()),
    ]
    for name, cond in checks:
        if not cond:
            fails.append(f"source check failed: {name}")
    ng = len(re.findall(r"^    def test_", (SRC / "tests" / "test_gui.py").read_text(encoding="utf-8"), re.M))
    na = len(re.findall(r"^    def test_", (SRC / "tests" / "test_app.py").read_text(encoding="utf-8"), re.M))
    if ng != 28:
        fails.append(f"test_gui count {ng} != 28")
    if na != 55:
        fails.append(f"test_app count {na} != 55")


def check_hashes(fails: list[str]) -> None:
    expected = (ROOT / "guides_expected.txt").read_text(encoding="utf-8")
    for name in ("ABLE_1.0.0_User_Guide.pdf", "ABLE_1.0.0_Developer_Guide.pdf"):
        data = (GUIDES / name).read_bytes()
        md5 = hashlib.md5(data).hexdigest()
        sha = hashlib.sha256(data).hexdigest()
        if md5 not in expected or sha not in expected:
            fails.append(f"guides_expected.txt does not list the current hash of {name}")


def main() -> int:
    fails: list[str] = []
    user = GUIDES / "ABLE_1.0.0_User_Guide.pdf"
    developer = GUIDES / "ABLE_1.0.0_Developer_Guide.pdf"
    logic = GUIDES / "ABLE_1.0.0_Logic_Model.pdf"
    if require_pdf(user, fails):
        check_book(user, "User", USER_NEEDLES, fails)
        check_cover(user, fails)
    if require_pdf(developer, fails):
        check_book(developer, "Developer", DEV_NEEDLES + DEV_F_NEEDLES, fails)
        check_cover(developer, fails)
    check_cover(logic, fails)
    check_logic_pages(logic, fails)
    check_logic_claims(logic, fails)
    check_source(fails)
    check_hashes(fails)
    if fails:
        print(f"FAILURES {len(fails)}")
        for item in fails:
            print(" ", item)
        return 1
    print("ALL_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
