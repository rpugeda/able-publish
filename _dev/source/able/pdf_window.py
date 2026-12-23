"""Keep a PDF launched by ABLE above other windows.

The PDF stays above every other window, message box, and object. An ABLE HTML
report may stay above that PDF. The keeper runs while the PDF window is open.
"""
import os
import sys
import threading
import time

_REPORT_TITLE = "Analytic BREX Layer Evaluator report"
_RULES_TITLE = "ABLE  |  Current Layering Integrity Tableau"
_HWND_TOPMOST = -1
_SWP_NOSIZE = 0x0001
_SWP_NOMOVE = 0x0002
_SWP_NOACTIVATE = 0x0010
_GA_ROOT = 2
_GWL_EXSTYLE = -20
_WS_EX_TOPMOST = 0x00000008
_RAISE = _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOACTIVATE

_lock = threading.Lock()
_enum_lock = threading.Lock()
_pending = []
_pdfs = {}
_promoted = set()
_thread = None


def is_able_html_report(title):
    """True when the window title is an ABLE HTML report."""
    text = title or ""
    return _REPORT_TITLE in text or _RULES_TITLE in text


def keep_pdf_on_top(pdf_path):
    """Watch the window that opens pdf_path and keep it above other windows."""
    if sys.platform != "win32" or not pdf_path:
        return
    path = os.path.abspath(pdf_path)
    with _lock:
        _pending.append({"path": path, "deadline": time.time() + 8, "shown": False})
        global _thread
        if _thread is None or not _thread.is_alive():
            _thread = threading.Thread(target=_keep, name="able-pdf-top", daemon=True)
            _thread.start()


def pdf_window(pdf_path):
    """HWND of the open window whose title names this PDF, or 0."""
    if sys.platform != "win32":
        return 0
    user32 = _bind()
    return _find_pdf(user32, pdf_path)


def window_is_above(upper, lower):
    """True when upper is closer to the top of the z-order than lower."""
    if sys.platform != "win32" or not upper or not lower:
        return False
    order = _z_order(_bind())
    try:
        return order.index(int(upper)) < order.index(int(lower))
    except ValueError:
        return False


def window_is_topmost(hwnd):
    if sys.platform != "win32" or not hwnd:
        return False
    user32 = _bind()
    return bool(int(user32.GetWindowLongPtrW(hwnd, _GWL_EXSTYLE)) & _WS_EX_TOPMOST)


def _keep():
    user32 = _bind()
    while True:
        try:
            _resolve(user32)
            with _lock:
                pdfs = [hwnd for hwnd in _pdfs if user32.IsWindow(hwnd)]
                for hwnd in list(_pdfs):
                    if hwnd not in pdfs:
                        _pdfs.pop(hwnd, None)
                pending = bool(_pending)
            if not pdfs and not pending:
                _demote(user32)
                return
            if pdfs:
                _stack(user32, pdfs)
        except OSError:
            pass
        time.sleep(0.1)


def _resolve(user32):
    now = time.time()
    with _lock:
        waiting = list(_pending)
    found = []
    remain = []
    for item in waiting:
        hwnd = _find_pdf(user32, item["path"])
        if hwnd:
            found.append((hwnd, item))
        elif now < item["deadline"]:
            remain.append(item)
    show = []
    with _lock:
        _pending[:] = remain
        for hwnd, item in found:
            _pdfs[hwnd] = item["path"]
            if not item["shown"]:
                item["shown"] = True
                show.append(hwnd)
    for hwnd in show:
        _show(user32, hwnd)


def _stack(user32, pdfs):
    reports = _html_reports(user32)
    was_above = [hwnd for hwnd in reports if any(window_is_above(hwnd, pdf) for pdf in pdfs)]
    for hwnd in reports:
        if hwnd not in _promoted and not window_is_topmost(hwnd):
            _promoted.add(hwnd)
        _raise(user32, hwnd)
    for hwnd in pdfs:
        if user32.IsWindow(hwnd):
            _raise(user32, hwnd)
    front = _root(user32, user32.GetForegroundWindow())
    held = []
    for hwnd in reports:
        if not user32.IsWindow(hwnd):
            continue
        if hwnd == front or hwnd in was_above:
            held.append(hwnd)
    if front in pdfs or not held:
        for hwnd in pdfs:
            if user32.IsWindow(hwnd):
                _raise(user32, hwnd)
        return
    for hwnd in pdfs:
        if user32.IsWindow(hwnd):
            _raise(user32, hwnd)
    for hwnd in held:
        _raise(user32, hwnd)


def _demote(user32):
    for hwnd in list(_promoted):
        if user32.IsWindow(hwnd):
            user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, _RAISE)
    _promoted.clear()


def _raise(user32, hwnd):
    user32.SetWindowPos(hwnd, _HWND_TOPMOST, 0, 0, 0, 0, _RAISE)


def _show(user32, hwnd):
    try:
        user32.ShowWindow(hwnd, 9)
        user32.SetForegroundWindow(hwnd)
    except OSError:
        pass


def _find_pdf(user32, pdf_path):
    needle = os.path.basename(pdf_path).lower()
    if not needle:
        return 0
    for hwnd in _visible(user32):
        if needle in _text(user32, hwnd).lower():
            return hwnd
    return 0


def _html_reports(user32):
    found = []
    for hwnd in _visible(user32):
        if is_able_html_report(_text(user32, hwnd)):
            found.append(hwnd)
    return found


def _visible(user32):
    found = []

    def cb(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            found.append(int(hwnd))
        return True

    import ctypes
    from ctypes import wintypes
    enum = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    proc = enum(cb)
    with _enum_lock:
        user32.EnumWindows(proc, 0)
    return found


def _z_order(user32):
    order = []
    hwnd = user32.GetTopWindow(0)
    while hwnd:
        order.append(int(hwnd))
        hwnd = user32.GetWindow(hwnd, 2)
    return order


def _root(user32, hwnd):
    if not hwnd:
        return 0
    root = user32.GetAncestor(hwnd, _GA_ROOT)
    return int(root or hwnd)


def _text(user32, hwnd):
    """Read a title without waiting on a window that is not pumping messages."""
    import ctypes
    buf = ctypes.create_unicode_buffer(512)
    copied = ctypes.c_size_t()
    ok = user32.SendMessageTimeoutW(hwnd, 0x000D, len(buf), ctypes.addressof(buf), 0x0002, 50, ctypes.byref(copied))
    if not ok:
        return ""
    return buf.value or ""


def _bind():
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    if getattr(user32, "_able_pdf_bound", False):
        return user32
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                                           wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
    user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetTopWindow.argtypes = [wintypes.HWND]
    user32.GetTopWindow.restype = wintypes.HWND
    user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetWindow.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32._able_pdf_bound = True
    return user32
