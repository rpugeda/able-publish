"""Run a comparison (Layers or Iterations) and write the requested report formats. Used by the CLI and the GUI."""
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .engine import loader
from .engine import report as R
from .iterations import IterationsError, compare_iterations
from .reports import csv_report as CR
from .reports import html_report as HR
from .reports import xlsx_report as XR
from .reports.common import export_name
from .reports.pdf_print import save_html_pdf

FORMATS = ("html", "xlsx", "csv", "json")


class RunError(Exception):
    def __init__(self, code, message, exit_code):
        super().__init__(message)
        self.code, self.message, self.exit_code = code, message, exit_code


def app_dir():
    """Folder that holds the app (source tree, or the folder of the frozen executable)."""
    import sys
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def reports_dir():
    """Every report is written here: the reports folder beside the program."""
    return os.path.join(app_dir(), "reports")


def builtin_dir():
    """Built-in BREX folder: app_dir()/_internal/builtin (legacy app_dir()/builtin as fallback)."""
    root = app_dir()
    for rel in (os.path.join("_internal", "builtin"), "builtin"):
        d = os.path.join(root, rel)
        if os.path.isdir(d):
            return d
    return None


def builtin_brex():
    """S1000D default BREX for Layer 1 (first L1-*.xml, else first xml in _internal/builtin)."""
    d = builtin_dir()
    if not d:
        return None
    names = sorted(fn for fn in os.listdir(d) if fn.lower().endswith(".xml"))
    for fn in names:
        if fn.upper().startswith("L1-"):
            return os.path.join(d, fn)
    return os.path.join(d, names[0]) if names else None


def demo_brex(layer):
    """Built-in L2/L3 BREX baselines (_internal/builtin/L2-*.xml or L3-*.xml)."""
    if layer not in ("L2", "L3"):
        return None
    d = builtin_dir()
    if not d:
        return None
    prefix = f"{layer}-"
    for fn in sorted(os.listdir(d)):
        if fn.lower().endswith(".xml") and fn.upper().startswith(prefix.upper()):
            return os.path.join(d, fn)
    return None


def resolve_input(spec):
    if spec and spec.lower() == "builtin":
        b = builtin_brex()
        if not b:
            raise RunError("ABLE-E001", "error: L1: built-in BREX not found in _internal/builtin", 2)
        return b
    return spec


def run_layers(files, pairs="all", normalize=True, per_context=True, stop=None, progress=None):
    """files: dict L1|L2|L3 -> path. Returns (doc, load_warnings, layer_stats, layers).

    progress: optional dict updated in place with phase 'loading' then 'evaluating' (GUI status).
    """
    t0 = time.time()
    if progress is not None:
        progress["phase"] = "loading"
    layers = {}
    for k in ("L1", "L2", "L3"):
        if files.get(k):
            try:
                layers[k] = loader.load_layer(k, resolve_input(files[k]))
            except loader.InputError as e:
                raise RunError(e.code, e.message, e.exit_code)
    if len(layers) < 2:
        raise RunError("ABLE-E010", "error: at least two layers are required", 3)
    if progress is not None:
        progress["phase"] = "evaluating"
    doc, warns, debug = R.compare_layers(layers, pairs=pairs, per_context=per_context, normalize=normalize,
                                         duration=time.time() - t0, stop=stop)
    _finish(doc, t0)
    stats = {k: dict(rules=len(L.rules), other_kinds=dict(L.other_kinds)) for k, L in layers.items()}
    return doc, warns, stats, layers


def _finish(doc, t0):
    """Set the duration, then recompute the record hash so it covers the stored run object."""
    doc["run"]["duration_s"] = round(time.time() - t0, 3)
    doc["run"]["record"]["record_hash"] = R.record_hash(doc)


def run_iterations(files, normalize=True, per_context=True, stop=None, progress=None):
    t0 = time.time()
    if progress is not None:
        progress["phase"] = "loading"
    issues = {}
    for k in ("A", "B", "C"):
        if files.get(k):
            try:
                issues[k] = loader.load_layer(k, files[k])
            except loader.InputError as e:
                raise RunError(e.code, e.message, e.exit_code)
    if progress is not None:
        progress["phase"] = "evaluating"
    try:
        doc, warns = compare_iterations(issues, per_context=per_context, normalize=normalize,
                                        duration=time.time() - t0, stop=stop)
    except IterationsError as e:
        raise RunError(e.code, e.message, e.exit_code)
    _finish(doc, t0)
    stats = {k: dict(rules=len(L.rules), other_kinds=dict(L.other_kinds)) for k, L in issues.items()}
    return doc, warns, stats, issues


def write_reports(doc, out_dir, formats, layer_stats=None, stamp=None, include_aligned=False, layer_objs=None,
                  theme="light"):
    """Write only the chosen formats.

    Returns list of written paths. Raises RunError exit 5 on write errors.
    A PDF is saved beside each HTML file when HTML was selected and a browser can print it.
    theme is the GUI light or dark mode. The evaluation session result block follows that mode.
    Light mode uses a white background and black text. Dark mode uses a black background and white text.
    The paired-rules block uses the opposite mode.
    """
    written = []
    chosen = []
    for fmt in formats:
        if fmt in FORMATS and fmt not in chosen:
            chosen.append(fmt)
    formats = chosen
    theme = "dark" if str(theme).lower() == "dark" else "light"
    pdf_post = pdf_token = None
    try:
        os.makedirs(out_dir, exist_ok=True)
        if formats and os.environ.get("ABLE_PDF_SERVER", "1") != "0":
            from .reports.pdf_server import register_directory
            port, pdf_token = register_directory(out_dir)
            pdf_post = f"http://127.0.0.1:{port}/pdf"
        for fmt in formats:
            name = export_name(doc, stamp=stamp, ext=fmt)
            path = os.path.join(out_dir, name)
            if fmt == "json":
                data = CR.json_bytes(doc)
            elif fmt == "csv":
                data = CR.csv_bytes(doc, include_aligned=include_aligned)
            elif fmt == "html":
                html_name = export_name(doc, stamp=stamp, ext="html")
                findings_name = export_name(doc, stamp=stamp, ext="findings.html")
                pdf_name = export_name(doc, stamp=stamp, ext="findings.pdf")
                html_path = os.path.join(out_dir, html_name)
                findings_path = os.path.join(out_dir, findings_name)
                main_uri = Path(html_path).resolve().as_uri()
                findings_uri = Path(findings_path).resolve().as_uri()
                with open(html_path, "wb") as fh:
                    fh.write(HR.build_html(doc, layer_stats, include_aligned=include_aligned,
                                           findings_href=findings_uri, findings_pdf=pdf_name,
                                           pdf_post=pdf_post, pdf_token=pdf_token, theme=theme).encode("utf-8"))
                written.append(html_path)
                with open(findings_path, "wb") as fh:
                    fh.write(HR.build_findings_html(doc, layer_stats, report_href=main_uri,
                                                    pdf_post=pdf_post, pdf_token=pdf_token,
                                                    theme=theme).encode("utf-8"))
                written.append(findings_path)
                for html_file in (html_path, findings_path):
                    pdf = save_html_pdf(html_file)
                    if pdf:
                        written.append(pdf)
                continue
            elif fmt == "xlsx":
                data = XR.xlsx_bytes(doc, layer_stats, layer_objs=layer_objs, include_aligned=include_aligned)
            else:
                continue
            with open(path, "wb") as fh:
                fh.write(data)
            written.append(path)
            if fmt == "csv":
                base = os.path.splitext(path)[0]
                with open(base + ".run.json", "wb") as fh:
                    fh.write(CR.run_json_bytes(doc))
                written.append(base + ".run.json")
    except OSError as e:
        raise RunError("ABLE-E030", f"error: could not write output: {e}", 5)
    return written


def report_launch_paths(written, selected):
    """Reports folder, and the one report format that Export launches.

    HTML launches when it was selected. Otherwise XLSX launches when it was
    selected, then CSV, then JSON. Only the comparison HTML report launches.
    The findings page stays closed. PDFs stay closed. Each path appears once.
    """
    selected = [fmt for fmt in selected if fmt in FORMATS]
    folder = ""
    for path in written:
        folder = os.path.dirname(path)
        if not folder and "\\" in path:
            folder = path.rsplit("\\", 1)[0]
        elif not folder and "/" in path:
            folder = path.rsplit("/", 1)[0]
        if folder:
            break
    out = []
    if folder:
        out.append(folder)
    if "html" in selected:
        html = [path for path in written
                if os.path.basename(path).lower().endswith(".html")
                and not os.path.basename(path).lower().endswith(".findings.html")]
        html.sort()
        if html and html[0] not in out:
            out.append(html[0])
        return out
    launch_ext = None
    for fmt in ("xlsx", "csv", "json"):
        if fmt in selected:
            launch_ext = "." + fmt
            break
    if not launch_ext:
        return out
    for path in written:
        name = os.path.basename(path).lower()
        if name.endswith(launch_ext) and not name.endswith(".run.json") and path not in out:
            out.append(path)
            break
    return out


def open_reports(paths):
    """Open each path. ABLE_EXPORT_LAUNCH=0 skips this, which the tests set.

    A folder opens in the file manager. One HTML report opens in the report window.
    XLSX, CSV, and JSON open in the program registered for that file.
    Each path opens once. A second HTML report does not open in the same event.
    """
    if os.environ.get("ABLE_EXPORT_LAUNCH", "1") == "0":
        return []
    opened = []
    htmls = []
    for path in paths:
        if os.path.basename(path).lower().endswith(".html"):
            if path not in htmls:
                htmls.append(path)
            continue
        if _open_path(path):
            opened.append(path)
    primary = [path for path in htmls if not os.path.basename(path).lower().endswith(".findings.html")]
    html = (primary or htmls or [""])[0]
    if html and _open_html_pages([html]):
        opened.append(html)
    elif html and _open_path(html):
        opened.append(html)
    return opened


def _open_html_pages(paths):
    from .report_window import open_html_pages
    return open_html_pages(paths)


def open_saved_pdf(pdf_path):
    """Launch a PDF written from a report, and the reports folder that holds it.

    ABLE_EXPORT_LAUNCH=0 skips this, which the tests set. Each path opens once.
    The PDF window stays above every other window, message box, and object.
    An ABLE HTML report may stay above that PDF.
    """
    if os.environ.get("ABLE_EXPORT_LAUNCH", "1") == "0":
        return []
    opened = []
    folder = os.path.dirname(os.path.abspath(pdf_path))
    if folder and _open_path(folder):
        opened.append(folder)
    if pdf_path and _open_path(pdf_path):
        opened.append(pdf_path)
        from .pdf_window import keep_pdf_on_top
        keep_pdf_on_top(pdf_path)
    return opened


def _open_path(path):
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: E501 - Windows-only
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False
