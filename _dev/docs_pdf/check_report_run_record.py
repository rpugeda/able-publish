"""Fail unless every report ends with the run record for this application release.

The run record names Application Version, Revision, and Release Date from the
application identity. The section opens with the Run record heading.

Run from anywhere:
    python -B _dev/docs_pdf/check_report_run_record.py
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "source"
sys.path.insert(0, str(SRC))
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["ABLE_PDF_SERVER"] = "0"
os.environ["ABLE_EXPORT_LAUNCH"] = "0"
os.environ.pop("ABLE_WRITE_PDF", None)

from able.engine import report as R  # noqa: E402
from able.reports.common import APP, APP_REVISION, APP_VERSION, RELEASE_DATE  # noqa: E402
from able.reports.pdf_print import find_browsers, pdf_path_for, render_pdf  # noqa: E402
from able.reports.rules_sheet import build_rules_html, rules_workbook_bytes  # noqa: E402
from able.session import builtin_brex, demo_brex, run_iterations, run_layers, write_reports  # noqa: E402

RELEASE = json.loads((ROOT / "RELEASE.json").read_text(encoding="utf-8"))
MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def release_date_text(packaged: str) -> str:
    year, month, day = packaged.split("-")
    return f"{MONTHS[int(month) - 1]} {int(day)}, {year}"


def fail(fails: list[str], message: str) -> None:
    fails.append(message)


def check_identity(fails: list[str]) -> None:
    want_date = release_date_text(RELEASE["packaged"])
    checks = (
        ("RELEASE version", RELEASE.get("version") == APP_VERSION == R.APP_VERSION),
        ("RELEASE revision", RELEASE.get("revision") == APP_REVISION == R.APP_REVISION),
        ("RELEASE date", want_date == RELEASE_DATE == R.RELEASE_DATE),
        ("application name", RELEASE.get("app") == APP == R.APP),
    )
    for name, ok in checks:
        if not ok:
            fail(fails, f"identity mismatch: {name}")


def expected_rows(doc: dict) -> list[tuple[str, str]]:
    from able.reports.common import run_record_rows
    return [(str(k), str(v)) for k, v in run_record_rows(doc)]


def check_html(path: Path, doc: dict, fails: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    marker = '<section class="report-section keep"><h2>Run record</h2>'
    start = text.rfind(marker)
    if start < 0:
        fail(fails, f"{path.name}: missing run record section")
        return
    tail = text[start:]
    if text.find(marker, start + 1) >= 0:
        fail(fails, f"{path.name}: run record is not the last section")
    if "Retrieved by" in text:
        fail(fails, f"{path.name}: Retrieved by is still on the report")
    if "<h2>Run record</h2>" not in tail:
        fail(fails, f"{path.name}: Run record heading is missing")
    rows = expected_rows(doc)
    labels = [k for k, _ in rows]
    if labels[labels.index("Revision") + 1] != "Release Date":
        fail(fails, f"{path.name}: Release Date is not under Revision")
    for label, value in rows:
        if f">{label}</th>" not in tail or f">{_escape(value)}</td>" not in tail:
            fail(fails, f"{path.name}: run record missing {label}")
    if doc["run"].get("app_version") != RELEASE["version"]:
        fail(fails, f"{path.name}: Application Version does not match the app")
    if doc["run"].get("revision") != RELEASE["revision"]:
        fail(fails, f"{path.name}: Revision does not match the app")
    if doc["run"].get("release_date") != release_date_text(RELEASE["packaged"]):
        fail(fails, f"{path.name}: Release Date does not match the app")
    if not tail.rstrip().endswith("</section>") and "</section>" not in tail:
        fail(fails, f"{path.name}: run record section is incomplete")
    after = text[start + len(tail.split("</section>", 1)[0]) :]
    if '<section class="report-section' in after:
        fail(fails, f"{path.name}: content follows the run record")


def _escape(value: str) -> str:
    import html
    return html.escape(value)


def check_pdf(path: Path, doc: dict, fails: list[str]) -> None:
    try:
        import pymupdf
    except ImportError:
        fail(fails, f"{path.name}: pymupdf is required to read the PDF run record")
        return
    pdf = pymupdf.open(path)
    text = "\n".join(page.get_text("text") for page in pdf)
    pdf.close()
    folded = " ".join(text.split())
    if "Retrieved by" in text:
        fail(fails, f"{path.name}: PDF still shows Retrieved by")
    for needle in (
        "Run record",
        "Application Version",
        RELEASE["version"],
        "Revision",
        RELEASE["revision"],
        "Release Date",
        release_date_text(RELEASE["packaged"]),
        "Record hash (SHA-256)",
        doc["run"]["record"]["record_hash"],
    ):
        if needle not in folded and needle not in text:
            fail(fails, f"{path.name}: PDF run record missing {needle}")
    if "Run record" not in folded and "Run record" not in text:
        fail(fails, f"{path.name}: PDF does not show the run record")


def _sheet_text(xml: str) -> str:
    return xml.replace("<b/>", "").replace("<rPr>", "").replace("</rPr>", "")


def check_xlsx(path: Path, doc: dict, fails: list[str]) -> None:
    with zipfile.ZipFile(path) as book:
        wb = book.read("xl/workbook.xml").decode("utf-8")
        names = []
        for part in wb.split("<sheet ")[1:]:
            names.append(part.split('name="', 1)[1].split('"', 1)[0])
        if not names or names[-1] != "Run":
            fail(fails, f"{path.name}: Run sheet is not last")
            return
        xml = book.read(f"xl/worksheets/sheet{len(names)}.xml").decode("utf-8")
    if "Retrieved by" in xml:
        fail(fails, f"{path.name}: Run sheet still shows Retrieved by")
    plain = _sheet_text(xml)
    if "Application" not in plain or 'r="A1"' not in xml:
        fail(fails, f"{path.name}: Run sheet does not start with the run record")
    if plain.find("Revision") > plain.find("Release Date"):
        fail(fails, f"{path.name}: Release Date is not under Revision")
    for label, value in (
        ("Application Version", RELEASE["version"]),
        ("Revision", RELEASE["revision"]),
        ("Release Date", release_date_text(RELEASE["packaged"])),
        ("Record hash (SHA-256)", doc["run"]["record"]["record_hash"]),
    ):
        if label not in plain or str(value) not in plain:
            fail(fails, f"{path.name}: Run sheet missing {label}")


def check_csv(path: Path, doc: dict, fails: list[str]) -> None:
    raw = path.read_bytes()
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    if not rows or len(rows[0]) != 47:
        fail(fails, f"{path.name}: CSV header is not 47 columns")
        return
    finding_count = len(doc["findings"])
    body = rows[1:]
    split = None
    for i, row in enumerate(body):
        if row == []:
            split = i
            break
    if split is None:
        fail(fails, f"{path.name}: CSV does not end with the run record")
        return
    findings = body[:split]
    if len(findings) < finding_count or any(len(row) != 47 for row in findings):
        fail(fails, f"{path.name}: finding rows are not 47 columns")
    tail = body[split + 1 :]
    if any(row and row[0] == "Retrieved by:" for row in tail):
        fail(fails, f"{path.name}: CSV still shows Retrieved by")
    if not tail or tail[0][:1] != ["Run record"]:
        fail(fails, f"{path.name}: CSV run record heading is missing")
    labels = [row[0] for row in tail[1:] if row]
    if "Revision" not in labels or labels[labels.index("Revision") + 1] != "Release Date":
        fail(fails, f"{path.name}: CSV Release Date is not under Revision")
    values = {row[0]: row[1] for row in tail if len(row) > 1}
    if values.get("Application Version") != RELEASE["version"] or values.get("Revision") != RELEASE["revision"]:
        fail(fails, f"{path.name}: CSV version or revision does not match the app")
    if values.get("Release Date") != release_date_text(RELEASE["packaged"]):
        fail(fails, f"{path.name}: CSV Release Date does not match the app")
    if values.get("Record hash (SHA-256)") != doc["run"]["record"]["record_hash"]:
        fail(fails, f"{path.name}: CSV record hash does not match the run")
    if not tail or tail[-1][:1] != ["Record hash check"]:
        fail(fails, f"{path.name}: CSV does not end with the run record")


def check_json(path: Path, doc: dict, fails: list[str], run_only: bool = False) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if list(payload)[-1] != "run":
        fail(fails, f"{path.name}: run record is not at the end")
    run = payload["run"]
    if run.get("app_version") != RELEASE["version"] or run.get("revision") != RELEASE["revision"]:
        fail(fails, f"{path.name}: version or revision does not match the app")
    if run.get("release_date") != release_date_text(RELEASE["packaged"]):
        fail(fails, f"{path.name}: Release Date does not match the app")
    if run.get("record", {}).get("record_hash") != doc["run"]["record"]["record_hash"]:
        fail(fails, f"{path.name}: record hash does not match the run")
    if not run_only and R.record_hash(payload) != run["record"]["record_hash"]:
        fail(fails, f"{path.name}: record hash does not recompute")
    if "retrieved" in json.dumps(payload).lower():
        fail(fails, f"{path.name}: Retrieved by must stay out of the report JSON")


def print_pdf(html_path: Path, fails: list[str]) -> Path | None:
    browsers = find_browsers()
    if not browsers:
        fail(fails, f"{html_path.name}: no browser to print the PDF run record")
        return None
    pdf = Path(pdf_path_for(str(html_path)))
    for browser in browsers:
        if render_pdf(browser, str(html_path), str(pdf)):
            return pdf
    fail(fails, f"{html_path.name}: PDF was not written")
    return None


def check_written(folder: Path, doc: dict, fails: list[str]) -> None:
    files = list(folder.iterdir())
    htmls = [p for p in files if p.name.endswith(".html") and not p.name.endswith(".findings.html")]
    findings = [p for p in files if p.name.endswith(".findings.html")]
    if len(htmls) != 1 or len(findings) != 1:
        fail(fails, "comparison HTML and findings HTML were not both written")
    for path in htmls + findings:
        check_html(path, doc, fails)
        pdf = print_pdf(path, fails)
        if pdf:
            check_pdf(pdf, doc, fails)
    for path in files:
        if path.suffix == ".xlsx":
            check_xlsx(path, doc, fails)
        elif path.suffix == ".csv":
            check_csv(path, doc, fails)
        elif path.name.endswith(".run.json"):
            check_json(path, doc, fails, run_only=True)
        elif path.suffix == ".json":
            check_json(path, doc, fails)


def check_rules(folder: Path, doc: dict, layers, fails: list[str]) -> None:
    html_path = folder / "rules-check.html"
    html_path.write_text(build_rules_html(doc), encoding="utf-8")
    check_html(html_path, doc, fails)
    pdf = print_pdf(html_path, fails)
    if pdf:
        check_pdf(pdf, doc, fails)
    xlsx_path = folder / "rules-check.xlsx"
    xlsx_path.write_bytes(rules_workbook_bytes(doc, layer_objs=layers))
    check_xlsx(xlsx_path, doc, fails)


def builtin_files() -> dict[str, str]:
    files = {"L1": builtin_brex(), "L2": demo_brex("L2"), "L3": demo_brex("L3")}
    missing = [name for name, path in files.items() if not path]
    if missing:
        raise SystemExit("built-in BREX missing: " + ", ".join(missing))
    return files


def main() -> int:
    fails: list[str] = []
    check_identity(fails)
    files = builtin_files()
    doc, _warns, stats, layers = run_layers(files)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        write_reports(doc, str(folder), ["html", "xlsx", "csv", "json"], stats)
        check_written(folder, doc, fails)
        check_rules(folder, doc, layers, fails)
    iterations = {
        "A": str(SRC / "tests" / "fixtures" / "iterations" / "A.XML"),
        "B": str(SRC / "tests" / "fixtures" / "iterations" / "B.XML"),
    }
    idoc, _iw, istats, _ilayers = run_iterations(iterations)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        write_reports(idoc, str(folder), ["html", "xlsx", "csv", "json"], istats)
        check_written(folder, idoc, fails)
    if fails:
        print(f"FAILURES {len(fails)}")
        for item in fails:
            print(" ", item)
        return 1
    print("RUN_RECORD_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
