"""Loopback endpoint for the HTML report's PDF button.

The button POSTs the report's file name. This process prints that file to a PDF in the same
folder, then opens the PDF and that folder. The listener binds 127.0.0.1 only and accepts a
folder only after write_reports registered a token for it. Set ABLE_PDF_SERVER=0 to leave the
button on window.print().
"""
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_lock = threading.Lock()
_httpd = None
_tokens = {}


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def do_OPTIONS(self):
        if self.path.split("?", 1)[0] != "/pdf":
            self._reply(404, b"not found")
            return
        self._reply(204, b"")

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/pdf":
            self._reply(404, b"not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._reply(400, b"bad length")
            return
        if length < 0 or length > 4096:
            self._reply(400, b"bad length")
            return
        try:
            body = self.rfile.read(length).decode("utf-8")
        except UnicodeDecodeError:
            self._reply(400, b"bad body")
            return
        token, _, name = body.partition("\n")
        token = token.strip()
        name = name.strip()
        with _lock:
            directory = _tokens.get(token)
        if not directory or not _safe_html_name(name):
            self._reply(403, b"refused")
            return
        path = os.path.join(directory, name)
        real_dir = os.path.realpath(directory)
        real_path = os.path.realpath(path)
        if os.path.normcase(os.path.dirname(real_path)) != os.path.normcase(real_dir) or not os.path.isfile(real_path):
            self._reply(404, b"missing")
            return
        from . import pdf_print
        pdf = pdf_print.save_html_pdf(real_path)
        if not pdf:
            self._reply(500, b"pdf not written")
            return
        from ..session import open_saved_pdf
        open_saved_pdf(pdf)
        self._reply(200, b"saved")

    def _reply(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        # file:// pages send Origin: null. The button has to read the status to know the PDF was saved.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)


def _safe_html_name(name):
    if not name or name != os.path.basename(name):
        return False
    if name in (".", "..") or "/" in name or "\\" in name:
        return False
    return name.lower().endswith(".html")


def register_directory(directory):
    """Start the listener if needed. Returns (port, token) for this output folder."""
    httpd = _ensure()
    token = secrets.token_urlsafe(24)
    with _lock:
        _tokens[token] = os.path.abspath(directory)
    return httpd.server_address[1], token


def _ensure():
    global _httpd
    with _lock:
        if _httpd is not None:
            return _httpd
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=httpd.serve_forever, name="able-pdf", daemon=True).start()
        _httpd = httpd
        return httpd


def stop_server():
    """Stop the listener. Tests use this so a later case does not keep the port."""
    global _httpd
    with _lock:
        httpd = _httpd
        _httpd = None
        _tokens.clear()
    if httpd is not None:
        httpd.shutdown()
        httpd.server_close()
