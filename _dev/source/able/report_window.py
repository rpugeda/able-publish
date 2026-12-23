"""Open an HTML report window.

The sheet is 17 by 11 (html_report @page). On screen the page launches at 90% zoom.
The window keeps the 17 by 11 ratio so the report columns and the session-result and
paired-rules blocks stay visible. The window is centered when it fits. If the screen
is wider than the report window, the window launches at the max height and stays
anchored to the left limit.
"""
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

# html_report CSS: @page{size:17in 11in}. The on-screen sheet is that page.
PAGE_WIDTH_IN = 17
PAGE_HEIGHT_IN = 11
PAGE_ZOOM = 0.9
_REPORT_TITLE = "Analytic BREX Layer Evaluator report"
_ABLE_TITLE = "Analytic BREX Layer Evaluator (ABLE)"


def report_size_px(dpi_x, dpi_y=None):
    """Design sheet size in physical pixels. dpi is pixels per inch."""
    if dpi_y is None:
        dpi_y = dpi_x
    return int(round(PAGE_WIDTH_IN * dpi_x)), int(round(PAGE_HEIGHT_IN * dpi_y))


def _ratio_size(max_width, max_height):
    """Largest size that fits in max_width by max_height and keeps 17:11."""
    max_width = max(1, int(max_width))
    max_height = max(1, int(max_height))
    height = max_height
    width = int(round(height * PAGE_WIDTH_IN / PAGE_HEIGHT_IN))
    if width > max_width:
        width = max_width
        height = int(round(width * PAGE_HEIGHT_IN / PAGE_WIDTH_IN))
    return max(1, width), max(1, height)


def report_client_size(screen_width, screen_height, dpi_x=96, dpi_y=96,
                       frame_left=0, frame_top=0, frame_right=0, frame_bottom=0):
    """Client size and whether the 90% sheet fits.

    The window keeps the 17 by 11 ratio. Width and height are the largest such
    rectangle that fits in the work area, so the scaled columns and the session
    result block stay visible when that rectangle can hold them.
    """
    if dpi_y is None:
        dpi_y = dpi_x
    avail_w = max(1, int(screen_width) - int(frame_left) - int(frame_right))
    avail_h = max(1, int(screen_height) - int(frame_top) - int(frame_bottom))
    width, height = _ratio_size(avail_w, avail_h)
    sheet_w = int(round(PAGE_WIDTH_IN * dpi_x * PAGE_ZOOM))
    sheet_h = int(round(PAGE_HEIGHT_IN * dpi_y * PAGE_ZOOM))
    return width, height, sheet_w <= width and sheet_h <= height


def report_window_box(screen_left, screen_top, screen_width, screen_height,
                      frame_left=0, frame_top=0, frame_right=0, frame_bottom=0,
                      dpi_x=96, dpi_y=96):
    """Outer window rectangle (x, y, w, h).

    The window keeps the 17 by 11 ratio. It is centered when the screen is not
    wider than the window. If the screen is wider, the window uses the max height
    and stays anchored to the left limit.
    """
    if dpi_y is None:
        dpi_y = dpi_x
    report_width, report_height, _fits = report_client_size(
        screen_width, screen_height, dpi_x, dpi_y, frame_left, frame_top, frame_right, frame_bottom)
    outer_w = int(report_width + frame_left + frame_right)
    outer_h = int(report_height + frame_top + frame_bottom)
    if int(screen_width) > outer_w:
        x = int(screen_left)
        y = int(screen_top)
    else:
        x = int(screen_left + max(0, (int(screen_width) - outer_w) // 2))
        y = int(screen_top + max(0, (int(screen_height) - outer_h) // 2))
    return x, y, outer_w, outer_h


def chromium_command(exe, path, box):
    """App window at box. No browser chrome, so the client area is the page."""
    x, y, w, h = box
    return [
        exe,
        "--no-first-run",
        "--disable-session-crashed-bubble",
        "--new-window",
        "--window-position=%d,%d" % (x, y),
        "--window-size=%d,%d" % (w, h),
        "--app=%s" % Path(path).resolve().as_uri(),
    ]


def open_html_pages(paths):
    """Launch one HTML report at page size. Returns False when no browser can be started.

    A second HTML path in the same call stays closed. Placement runs on a side thread
    so the export dialog is not held. ABLE stays up until that thread finishes.
    """
    seen = []
    for path in paths:
        if path and path not in seen:
            seen.append(path)
    primary = [path for path in seen if not os.path.basename(path).lower().endswith(".findings.html")]
    paths = (primary or seen)[:1]
    if not paths:
        return False
    exe = _browser_exe()
    if not exe:
        return False
    threading.Thread(target=_open_and_place, args=(exe, list(paths)),
                     name="able-report-window", daemon=False).start()
    return True


def _browser_exe():
    """Edge or Chrome: the http handler when it is one of those, else a known install."""
    if sys.platform == "win32":
        exe = _http_browser()
        if exe:
            return exe
    try:
        from .reports.pdf_print import find_browsers
        found = find_browsers()
    except Exception:
        found = []
    return found[0] if found else ""


def _http_browser():
    if sys.platform != "win32":
        return ""
    found = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice") as key:
            prog = winreg.QueryValueEx(key, "ProgId")[0]
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, prog + r"\shell\open\command") as key:
            command = winreg.QueryValueEx(key, "")[0]
        quoted = command.split('"')
        exe = quoted[1] if len(quoted) > 2 else command.split()[0]
        if exe and os.path.isfile(exe) and any(tok in exe.lower() for tok in ("msedge", "chrome", "chromium", "brave")):
            found.append(exe)
    except OSError:
        pass
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    local = os.environ.get("LOCALAPPDATA", "")
    for path in (
        os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
    ):
        if path and os.path.isfile(path):
            found.append(path)
    return found[0] if found else ""


def _open_and_place(exe, paths):
    """Start each report and, on Windows, move it onto the page rectangle."""
    if sys.platform != "win32":
        for path in paths:
            try:
                subprocess.Popen(chromium_command(exe, path, (0, 0, 1280, 800)))
            except OSError:
                _fallback_open(path)
        return
    user32 = _bind()
    previous = _enter_dpi(user32)
    try:
        screen = _screen(user32)
        hint = report_window_box(screen["left"], screen["top"], screen["width"], screen["height"],
                                 dpi_x=screen["dpi_x"], dpi_y=screen["dpi_y"])
        placed = []
        for path in paths:
            before = _hwnds(user32)
            try:
                subprocess.Popen(chromium_command(exe, path, hint))
            except OSError:
                _fallback_open(path)
                continue
            hwnd = _wait_hwnd(user32, before, path, os.path.basename(exe))
            if hwnd:
                _place_hwnd(user32, hwnd, screen)
                placed.append(hwnd)
        if placed:
            _foreground(user32, placed[0])
    finally:
        _leave_dpi(user32, previous)


def _fallback_open(path):
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def _bind():
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    if getattr(user32, "_able_bound", False):
        return user32
    user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
    user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.IsZoomed.argtypes = [wintypes.HWND]
    user32.IsZoomed.restype = wintypes.BOOL
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetClientRect.restype = wintypes.BOOL
    user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.ClientToScreen.restype = wintypes.BOOL
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.MonitorFromWindow.restype = ctypes.c_void_p
    user32.MonitorFromWindow.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    user32.MonitorFromPoint.restype = ctypes.c_void_p
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    user32._able_bound = True
    return user32


def _enter_dpi(user32):
    try:
        return user32.SetThreadDpiAwarenessContext(ctypes_void(-4))
    except (AttributeError, OSError):
        return None


def _leave_dpi(user32, previous):
    if previous:
        try:
            user32.SetThreadDpiAwarenessContext(previous)
        except (AttributeError, OSError):
            pass


def ctypes_void(value):
    import ctypes
    return ctypes.c_void_p(value)


def _screen(user32):
    """Work area of the monitor ABLE is on, else the monitor under the pointer, in physical pixels."""
    import ctypes
    from ctypes import wintypes

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD)]

    user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    mon = None
    able = _find_title(user32, _ABLE_TITLE)
    if able:
        mon = user32.MonitorFromWindow(ctypes.c_void_p(able), 2)
    if not mon:
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        mon = user32.MonitorFromPoint(pt, 1)
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if mon and user32.GetMonitorInfoW(mon, ctypes.byref(info)):
        work = info.rcWork
        dpi_x, dpi_y = _monitor_dpi(mon)
        return {"left": int(work.left), "top": int(work.top),
                "width": int(work.right - work.left), "height": int(work.bottom - work.top),
                "dpi_x": dpi_x, "dpi_y": dpi_y}
    dpi_x, dpi_y = _desktop_dpi()
    return {"left": 0, "top": 0, "width": int(user32.GetSystemMetrics(0)),
            "height": int(user32.GetSystemMetrics(1)), "dpi_x": dpi_x, "dpi_y": dpi_y}


def _monitor_dpi(hmon):
    import ctypes
    from ctypes import wintypes
    try:
        shcore = ctypes.windll.shcore
        dpi_x = wintypes.UINT()
        dpi_y = wintypes.UINT()
        shcore.GetDpiForMonitor.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                            ctypes.POINTER(wintypes.UINT), ctypes.POINTER(wintypes.UINT)]
        shcore.GetDpiForMonitor.restype = ctypes.c_long
        if shcore.GetDpiForMonitor(ctypes.c_void_p(hmon), 0, ctypes.byref(dpi_x), ctypes.byref(dpi_y)) == 0 and dpi_x.value:
            return int(dpi_x.value), int(dpi_y.value)
    except (AttributeError, OSError):
        pass
    return _desktop_dpi()


def _desktop_dpi():
    import ctypes
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    hdc = user32.GetDC(0)
    try:
        dpi = int(gdi32.GetDeviceCaps(hdc, 88) or 96)
    except (AttributeError, OSError):
        dpi = 96
    finally:
        if hdc:
            user32.ReleaseDC(0, hdc)
    return dpi, dpi


def _hwnds(user32):
    import ctypes
    from ctypes import wintypes
    found = []

    def cb(hwnd, _lparam):
        found.append(int(hwnd))
        return True

    enum = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(enum(cb), 0)
    return set(found)


def _find_title(user32, title):
    import ctypes
    from ctypes import wintypes
    found = []

    def cb(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd) and _text(user32, hwnd) == title:
            found.append(int(hwnd))
        return True

    enum = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(enum(cb), 0)
    return found[0] if found else 0


def _text(user32, hwnd):
    import ctypes
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(max(length, 0) + 1)
    user32.GetWindowTextW(hwnd, buf, len(buf))
    return buf.value or ""


def _class_name(user32, hwnd):
    import ctypes
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value or ""


def _wait_hwnd(user32, before, path, exe_name):
    stem = os.path.splitext(os.path.basename(path))[0]
    deadline = time.time() + 8
    fallback = 0
    while time.time() < deadline:
        for hwnd in _hwnds(user32):
            if hwnd in before or not user32.IsWindowVisible(hwnd):
                continue
            if _class_name(user32, hwnd) not in ("Chrome_WidgetWin_1", "MozillaWindowClass"):
                continue
            title = _text(user32, hwnd)
            if _REPORT_TITLE in title or (stem and stem in title):
                return hwnd
            if _client_big(user32, hwnd) and _image_matches(user32, hwnd, exe_name):
                fallback = hwnd
        if fallback and time.time() + 1.5 > deadline:
            return fallback
        time.sleep(0.05)
    return fallback


def _client_big(user32, hwnd):
    from ctypes import wintypes
    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes_byref(rect)):
        return False
    return (rect.right - rect.left) > 200 and (rect.bottom - rect.top) > 200


def ctypes_byref(obj):
    import ctypes
    return ctypes.byref(obj)


def _image_matches(user32, hwnd, exe_name):
    import ctypes
    from ctypes import wintypes
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value or not exe_name:
        return False
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                    ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    handle = kernel32.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return False
    try:
        size = wintypes.DWORD(1024)
        buf = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return False
        return os.path.basename(buf.value).lower() == exe_name.lower()
    finally:
        kernel32.CloseHandle(handle)


def _place_hwnd(user32, hwnd, screen):
    for delay in (0.0, 0.25, 0.7):
        if delay:
            time.sleep(delay)
        if not user32.IsWindow(hwnd):
            return
        if user32.IsZoomed(hwnd):
            user32.ShowWindow(hwnd, 9)
        frame = _frame(user32, hwnd) or (0, 0, 0, 0)
        report_w, report_h, _quadrant = report_client_size(
            screen["width"], screen["height"], screen["dpi_x"], screen["dpi_y"], *frame)
        _fit_page(user32, hwnd, report_w, report_h)
        frame = _frame(user32, hwnd) or frame
        box = report_window_box(screen["left"], screen["top"], screen["width"], screen["height"],
                                *frame, dpi_x=screen["dpi_x"], dpi_y=screen["dpi_y"])
        # FRAMECHANGED applies a borderless style when the window is larger than Windows' max track.
        user32.SetWindowPos(hwnd, 0, box[0], box[1], box[2], box[3], 0x0040 | 0x0020)


def _fit_page(user32, hwnd, report_w, report_h):
    """Drop the sizing frame when the page is larger than the screen will otherwise allow.

    A captioned window cannot exceed SM_CXMAXTRACK. The 17 by 11 window can be wider
    than some screens. A popup window can be that size. Alt+F4 still closes it.
    """
    max_w = int(user32.GetSystemMetrics(59))
    max_h = int(user32.GetSystemMetrics(60))
    if report_w <= max_w and report_h <= max_h:
        return
    style = int(user32.GetWindowLongPtrW(hwnd, -16)) & 0xFFFFFFFF
    # Clear caption, thick frame, border, dialog frame, and the min/max boxes. Keep a system menu.
    new_style = (style & ~0x00CF0000) | 0x80000000 | 0x00080000 | 0x10000000
    if new_style == style:
        return
    user32.SetWindowLongPtrW(hwnd, -16, new_style)
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0020 | 0x0001 | 0x0002)


def _frame(user32, hwnd):
    from ctypes import wintypes
    window = wintypes.RECT()
    client = wintypes.RECT()
    origin = wintypes.POINT(0, 0)
    if not user32.GetWindowRect(hwnd, ctypes_byref(window)):
        return None
    if not user32.ClientToScreen(hwnd, ctypes_byref(origin)):
        return None
    if not user32.GetClientRect(hwnd, ctypes_byref(client)):
        return None
    client_w = int(client.right - client.left)
    client_h = int(client.bottom - client.top)
    if client_w < 50 or client_h < 50:
        return None
    left = int(origin.x - window.left)
    top = int(origin.y - window.top)
    right = int(window.right - (origin.x + client_w))
    bottom = int(window.bottom - (origin.y + client_h))
    if min(left, top, right, bottom) < 0:
        return None
    return left, top, right, bottom


def _foreground(user32, hwnd):
    try:
        user32.ShowWindow(hwnd, 9)
        user32.SetForegroundWindow(hwnd)
    except OSError:
        pass
