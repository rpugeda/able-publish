"""Write an HTML report to a PDF beside that HTML file.

The page size comes from the report stylesheet (@page size 17in 11in, tabloid landscape).
Headless Edge or Chrome honors that rule. Set ABLE_WRITE_PDF=0 to skip the write, which the
tests do so a missing browser never fails an export.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

_print_lock = threading.Lock()


def pdf_path_for(html_path):
    root, ext = os.path.splitext(html_path)
    if ext.lower() == ".html":
        return root + ".pdf"
    return html_path + ".pdf"


def print_command(browser, html_path, pdf_path):
    """Argv for a headless print. The stylesheet owns the paper size and orientation."""
    command = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        Path(html_path).resolve().as_uri(),
    ]
    if sys.platform != "win32":
        command.insert(1, "--no-sandbox")
    return command


def find_browsers():
    """Edge first on Windows, then Chrome. Elsewhere, whatever is on PATH."""
    found = []
    seen = set()

    def add(path):
        if not path:
            return
        candidate = path if os.path.isfile(path) else shutil.which(path)
        if not candidate:
            return
        key = os.path.normcase(os.path.abspath(candidate))
        if key in seen:
            return
        seen.add(key)
        found.append(candidate)

    if sys.platform == "win32":
        for env, rel in (
            ("PROGRAMFILES", r"Microsoft\Edge\Application\msedge.exe"),
            ("PROGRAMFILES(X86)", r"Microsoft\Edge\Application\msedge.exe"),
            ("PROGRAMFILES", r"Google\Chrome\Application\chrome.exe"),
            ("PROGRAMFILES(X86)", r"Google\Chrome\Application\chrome.exe"),
            ("LOCALAPPDATA", r"Google\Chrome\Application\chrome.exe"),
        ):
            root = os.environ.get(env, "")
            if root:
                add(os.path.join(root, rel))
        for name in ("msedge", "chrome", "chromium"):
            add(name)
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                     "microsoft-edge", "microsoft-edge-stable", "msedge", "chrome"):
            add(name)
    return found


def render_pdf(browser, html_path, pdf_path, timeout=180):
    """Print one HTML file. Headless Chrome can stay up after the PDF is written, so stop it once the file is stable."""
    profile = tempfile.mkdtemp(prefix="able-pdf-")
    command = print_command(browser, html_path, pdf_path)
    command[1:1] = ["--disable-dev-shm-usage", f"--user-data-dir={profile}"]
    try:
        proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        shutil.rmtree(profile, ignore_errors=True)
        return False
    try:
        deadline = time.time() + timeout
        last = 0
        while time.time() < deadline:
            size = os.path.getsize(pdf_path) if os.path.isfile(pdf_path) else 0
            if size > 0 and size == last:
                return True
            last = size
            if proc.poll() is not None:
                return size > 0
            time.sleep(0.25)
        return os.path.isfile(pdf_path) and os.path.getsize(pdf_path) > 0
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        shutil.rmtree(profile, ignore_errors=True)


def save_html_pdf(html_path):
    """Print html_path to the sibling PDF. Returns that path, or None when it could not be written."""
    if os.environ.get("ABLE_WRITE_PDF", "1") == "0":
        return None
    pdf_path = pdf_path_for(html_path)
    browsers = find_browsers()
    if not browsers:
        return None
    with _print_lock:
        for browser in browsers:
            if render_pdf(browser, html_path, pdf_path):
                return pdf_path
        if os.path.isfile(pdf_path) and os.path.getsize(pdf_path) == 0:
            try:
                os.remove(pdf_path)
            except OSError:
                pass
    return None
