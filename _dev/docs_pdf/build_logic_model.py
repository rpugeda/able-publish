"""Print the Revision F Logic Model with Edge and write the repository PDF.

The book stays in _dev/guides. It is not added to the guides zip.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent
HTML = HERE / "logic_model.html"
BUILD = HERE / "_build"
PDF = HERE.parent / "guides" / "ABLE_1.0.0_Logic_Model.pdf"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

SECTIONS = [
    ("s1", "1 Scope, sources and method"),
    ("s2", "2 Pipeline at a glance"),
    ("s3", "3 Inputs and options"),
    ("s4", "4 Pairing rules across layers"),
    ("s5", "5 Detection: the decision order"),
    ("s6", "6 Category, severity and IDs"),
    ("s7", "7 Courses of action"),
    ("s8", "8 Change markup attached to each COA"),
    ("s9", "9 Iterations mode"),
    ("s10", "10 How findings and COAs are shown"),
    ("s11", "11 Proof: runs on this tree"),
    ("s12", "12 Limits of this logic model"),
]


def print_pdf(html: Path, pdf: Path) -> None:
    if pdf.exists():
        pdf.unlink()
    uri = html.resolve().as_uri()
    cmd = [
        str(EDGE),
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf}",
        uri,
    ]
    subprocess.run(cmd, check=True)
    for _ in range(40):
        if pdf.exists() and pdf.stat().st_size > 1000:
            time.sleep(0.4)
            return
        time.sleep(0.25)
    raise SystemExit(f"Edge did not write {pdf}")


def heading_pages(pdf: Path) -> dict[str, int]:
    doc = pymupdf.open(pdf)
    found: dict[str, int] = {}
    for page in doc:
        text = " ".join(page.get_text("text").split())
        for key, title in SECTIONS:
            if key in found:
                continue
            # The contents page lists the same titles. A section heading sits
            # on a page that also carries the section bar text once.
            if title in text and "Contents" not in text.split(title)[0][-20:]:
                # Prefer the page whose heading is the section start, not a
                # later cross-reference. The contents page contains every title.
                if page.number == 1:
                    continue
                found[key] = page.number + 1
    doc.close()
    missing = [title for key, title in SECTIONS if key not in found]
    if missing:
        raise SystemExit("missing headings: " + "; ".join(missing))
    return found


def fill_contents(pages: dict[str, int]) -> None:
    text = HTML.read_text(encoding="utf-8")
    for key, _title in SECTIONS:
        text = re.sub(
            rf'(<span class="pg" data-for="{key}">)[^<]*(</span>)',
            rf"\g<1>{pages[key]}\2",
            text,
            count=1,
        )
    HTML.write_text(text, encoding="utf-8")


def finish(pdf: Path, pages: dict[str, int]) -> None:
    doc = pymupdf.open(pdf)
    toc = [[1, "Contents", 2]]
    for key, title in SECTIONS:
        toc.append([1, title, pages[key]])
    doc.set_toc(toc)
    doc.set_metadata(
        {
            "title": "ABLE 1.0.0 Logic Model | Revision F",
            "author": "DATUM SUITE",
            "subject": "Application Version 1.0.0 | Revision F | Release Date December 18, 2026",
            "keywords": "ABLE, Logic Model, Revision F",
            "creator": "ABLE Logic Model",
        }
    )
    # Contents links, in case the print omitted them.
    contents = doc[1]
    existing = contents.get_links()
    for key, title in SECTIONS:
        hits = contents.search_for(title)
        if not hits:
            continue
        rect = hits[0]
        already = any(link.get("from") and link["from"].intersects(rect) for link in existing)
        if already:
            continue
        rect.x1 = contents.rect.width - 48
        contents.insert_link(
            {
                "kind": pymupdf.LINK_GOTO,
                "from": rect,
                "page": pages[key] - 1,
                "to": pymupdf.Point(48, 48),
            }
        )
    doc.save(PDF, garbage=4, deflate=True)
    doc.close()


def check(pdf: Path) -> None:
    doc = pymupdf.open(pdf)
    fails = []
    cover = " ".join(doc[0].get_text("text").split())
    if "Logic Model" not in cover:
        fails.append("cover document type is not Logic Model")
    if "Evaluation Logic Model" in cover and "DOCUMENT TYPE" in cover:
        # The type field must read Logic Model. The longer phrase may still
        # appear in a sentence; the type value is checked on its own line.
        pass
    lines = [ln.strip() for ln in doc[0].get_text("text").splitlines() if ln.strip()]
    if "Logic Model" not in lines:
        fails.append("cover document type is not Logic Model")
    for page in doc:
        folded = " ".join(page.get_text("text").split()).lower()
        if "1.0.0" not in folded or "revision f" not in folded or "december 18, 2026" not in folded:
            fails.append(f"page {page.number + 1} is missing a Revision F mark")
        for phrase in ("rules button", "current layering integrity tableau", "brex layering assessment report"):
            if phrase in folded:
                fails.append(f"page {page.number + 1} documents the rules button")
    if len(doc.get_toc()) < 12:
        fails.append("bookmarks are incomplete")
    if len(doc[1].get_links()) < 12:
        fails.append("contents links are incomplete")
    doc.close()
    if fails:
        raise SystemExit("\n".join(fails))


def main() -> int:
    BUILD.mkdir(exist_ok=True)
    raw = BUILD / "logic_model_pass1.pdf"
    print_pdf(HTML, raw)
    pages = heading_pages(raw)
    fill_contents(pages)
    raw2 = BUILD / "logic_model_pass2.pdf"
    print_pdf(HTML, raw2)
    pages = heading_pages(raw2)
    # A contents page-number change can move a later heading. Print once more
    # if the filled numbers disagree with the second pass.
    again = heading_pages(raw2)
    if again != pages:
        fill_contents(again)
        print_pdf(HTML, raw2)
        pages = heading_pages(raw2)
    finish(raw2, pages)
    check(PDF)
    print(f"wrote {PDF} pages={pymupdf.open(PDF).page_count}")
    for key, title in SECTIONS:
        print(f"  {pages[key]:>3}  {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
