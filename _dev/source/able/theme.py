"""Design tokens (src/app.css, HANDOFF section 3) and font resolution for the ABLE GUI."""
import os
import sys
import threading

LIGHT = {
    # The architect's required scheme, light (December 4, 2026): white and light-silver surfaces, deep navy
    # primary and ink, safety-orange accent for rules, outlines and chips (never for text).
    "bg": "#F5F4F4", "surface": "#FFFFFF", "ink": "#1A253D", "title": "#141E31", "muted": "#4A5160",
    "quiet": "#5A6170", "faint": "#7B818E", "line": "#D6D4D3", "line_soft": "#EBEAE9", "track": "#EBEAE9",
    "chip_line": "#7E8695", "primary": "#1A253D", "primary_ink": "#FFFFFF", "link": "#1A253D",
    "select": "#EDEFF3", "select_bar": "#D2691E", "mono_ink": "#2B3446", "focus_ring": "#D2691E",
    "disabled_fill": "#EBEAE9", "disabled_ink": "#606674", "accent": "#D2691E",
    # Light-mode header bar (S1KV-style full-width bar): white title on deep navy, a 2 px
    # safety-orange bottom rule, orange Issue chip outline and orange focus ring.
    "header_bg": "#1A253D", "header_title": "#FFFFFF", "header_ink": "#F5F4F4",
    "header_muted": "#DCDBDA", "header_chip_line": "#E0702A", "header_rule": "#E0702A",
    "header_track": "#141E31", "header_selected": "#FFFFFF", "header_selected_ink": "#1A253D",
    "header_focus": "#E0702A",
    "conflict": "#D3122F", "conflict_tint": "#FBD9DF", "conflict_ink": "#7A0E1F",
    "loosening": "#9A3412", "loosening_tint": "#FBF1DE",
    "widening": "#1E5A8A", "widening_tint": "#E8EEF6",
    "hardening": "#0F766E", "hardening_tint": "#E6F4F2",
    "narrowing": "#065F46", "narrowing_tint": "#E6F2EC",
    "overlap": "#475569", "overlap_tint": "#EEF2F6",
    "duplicate": "#475569", "duplicate_tint": "#EEF2F6",
    "rec": "#065F46", "couldnt": "#92400E", "amber": "#9A3412",
    "diff_del_bg": "#EEF2F6", "diff_del_ink": "#475569", "diff_ins_bg": "#E6F4F2", "diff_ins_ink": "#0F5F59",
    "added": "#0F766E", "removed": "#475569", "tightened": "#1E3A5F", "relaxed": "#9A3412",
    "moved": "#1E3A5F",
    "warn_ink": "#9A3412", "warn_tint": "#FBF1DE",
}
DARK = {
    # The architect's required scheme, dark: deep-navy ground, navy-slate surfaces, off-white ink,
    # copper accent for rules, outlines and chips and for the primary button fill.
    "bg": "#0C1119", "surface": "#19263D", "ink": "#E4E1DF", "title": "#F1EFEE", "muted": "#C3BEBB",
    "quiet": "#ACA8A6", "faint": "#8C8886", "line": "#2C3A55", "line_soft": "#141C2B", "track": "#141C2B",
    "chip_line": "#6B7690", "primary": "#E08A52", "primary_ink": "#0C1119", "link": "#D6D2D0",
    "select": "#263553", "select_bar": "#D0743C", "mono_ink": "#D6D2D0", "focus_ring": "#D0743C",
    "disabled_fill": "#141C2B", "disabled_ink": "#8C8886", "accent": "#D0743C",
    # Dark mode has no filled navy title bar (the page is already dark). header_bg falls back to
    # the ground. The orange/copper header_rule separation line under the title band still draws
    # in both themes.
    "header_bg": "#0C1119", "header_title": "#F1EFEE", "header_ink": "#E4E1DF",
    "header_muted": "#C3BEBB", "header_chip_line": "#D0743C", "header_rule": "#D0743C",
    "header_track": "#141C2B", "header_selected": "#19263D", "header_selected_ink": "#F1EFEE",
    "header_focus": "#D0743C",
    "conflict": "#F16D80", "conflict_tint": "#3A242B", "conflict_ink": "#F16D80",
    "loosening": "#F2B24C", "loosening_tint": "#2E2716",
    "widening": "#8DB4E2", "widening_tint": "#1A2433",
    "hardening": "#2DD4BF", "hardening_tint": "#102A2A",
    "narrowing": "#6EE7B7", "narrowing_tint": "#0F2A20",
    "overlap": "#A3B1C2", "overlap_tint": "#1E293B",
    "duplicate": "#A3B1C2", "duplicate_tint": "#1E293B",
    "rec": "#6EE7B7", "couldnt": "#FBBF24", "amber": "#F2B24C",
    "diff_del_bg": "#1E293B", "diff_del_ink": "#A3B1C2", "diff_ins_bg": "#102A2A", "diff_ins_ink": "#5EEAD4",
    "added": "#2DD4BF", "removed": "#A3B1C2", "tightened": "#7FA7D9", "relaxed": "#F2B24C",
    "moved": "#7FA7D9",
    "warn_ink": "#F2B24C", "warn_tint": "#2E2716",
}


def tokens(theme):
    return DARK if theme == "dark" else LIGHT


def category_color(t, key):
    base = "conflict" if key.startswith("conflict") else key
    return t.get(base, t["overlap"])


GUI_FONT_FILES = ("Geist-Regular.ttf", "Geist-SemiBold.ttf", "Geist-Bold.ttf", "Geist-Italic.ttf",
                  "Geist-BoldItalic.ttf", "GeistMono-Regular.ttf", "GeistMono-Italic.ttf",
                  "GeistMono-BoldItalic.ttf")

# DATUM Suite 1.0.0 User Guide cover (December 4, 2026): "DATUM Suite" is Geist-SemiBold
# 40 pt, the line under it is Geist-Regular 11 pt design size, left-aligned, letter-spacing 0.
# Refinement (December 5, 2026): COVER_GAP_PT is the optical gap from the title baseline to the subtitle
# cap top: 6 pt (8 px at 96 dpi) from 3:02 PM (was 4.5 pt). The subtitle is drawn 2 pt smaller than this
# design size (gui.SUBTITLE_DELTA_PX).
COVER_TITLE_PT = 40
COVER_SUBTITLE_PT = 11
COVER_GAP_PT = 6
# Geist cap height, units per em (OS/2 sCapHeight 710 of 1000), used for optical placement.
GEIST_CAP_RATIO = 0.71

FONT_STAGE = "fonts"
FONT_STATUS = {"dirs": [], "loaded": 0, "fallbacks": []}
_LOADED_FONT_PATHS = set()


def font_log(level, msg):
    """Log a font event in the CLI log format (cli.Log): ISO time, level, stage, message, on stderr.
    A windowed build has no stderr, so the event is also kept in FONT_STATUS."""
    import datetime
    FONT_STATUS.setdefault("events", []).append((level, msg))
    if sys.stderr is None:
        return
    t = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        print(f"{t} {level.upper():<5} {FONT_STAGE:<10} {msg}", file=sys.stderr)
    except (OSError, ValueError):
        pass


def font_search_dirs():
    """Folders that may hold the bundled Geist faces: PyInstaller datas, the folder beside the exe, then the
    fonts/ folder next to the able package (dev tree)."""
    dirs = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            dirs.append(os.path.join(meipass, "fonts"))
        dirs.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "fonts"))
    dirs.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts"))
    out, seen = [], set()
    for d in dirs:
        key = os.path.normcase(os.path.abspath(d))
        if key not in seen:
            seen.add(key)
            out.append(d)
    return out


def default_fonts_dir():
    """The first fonts/ folder that holds the GUI faces (see font_search_dirs)."""
    dirs = font_search_dirs()
    for d in dirs:
        if os.path.isfile(os.path.join(d, GUI_FONT_FILES[0])):
            return d
    return dirs[-1]


def load_bundled_fonts(fonts_dir=None):
    """Register the bundled Geist faces so Tk can use them. Nothing is installed on the system.

    Windows: AddFontResourceExW, FR_PRIVATE, the way S1KV loads its bundled faces (s1kv/style.py).
    Other systems: fontconfig FcConfigAppFontAddFile when the library is present (process-local).
    Geist is SIL OFL 1.1, the same face DATUM ships. Static instances are for the GUI; the
    variable files are for the HTML report.
    """
    fonts_dir = fonts_dir or default_fonts_dir()
    if not os.path.isdir(fonts_dir):
        return 0
    if sys.platform == "win32":
        n = _load_fonts_windows(fonts_dir)
    else:
        n = _load_fonts_fontconfig(fonts_dir)
    FONT_STATUS["dirs"].append(fonts_dir)
    FONT_STATUS["loaded"] += n
    return n


def _new_font_paths(fonts_dir):
    """Bundled GUI faces in fonts_dir that this process has not registered yet."""
    out = []
    for fn in GUI_FONT_FILES:
        path = os.path.join(fonts_dir, fn)
        key = os.path.normcase(os.path.abspath(path))
        if os.path.isfile(path) and key not in _LOADED_FONT_PATHS:
            out.append((key, path))
    return out


def _load_fonts_windows(fonts_dir):
    try:
        import ctypes
        from ctypes import wintypes
        gdi = ctypes.WinDLL("gdi32", use_last_error=True)
        add = gdi.AddFontResourceExW
        add.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p]
        add.restype = ctypes.c_int
    except (OSError, AttributeError):
        return 0
    n = 0
    for key, path in _new_font_paths(fonts_dir):
        try:
            if add(path, 0x10, None) > 0:   # FR_PRIVATE: this process only, nothing installed
                n += 1
                _LOADED_FONT_PATHS.add(key)
        except OSError:
            pass
    return n


def _load_fonts_fontconfig(fonts_dir):
    try:
        import ctypes
        fc = ctypes.cdll.LoadLibrary("libfontconfig.so.1")
        add = fc.FcConfigAppFontAddFile
        add.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        add.restype = ctypes.c_int
    except (OSError, AttributeError):
        return 0
    n = 0
    for key, path in _new_font_paths(fonts_dir):
        try:
            if add(None, path.encode("utf-8")):
                n += 1
                _LOADED_FONT_PATHS.add(key)
        except OSError:
            pass
    return n


def enable_windows_dpi():
    """Per-monitor DPI awareness (S1KV windowfit.process_dpi_aware). Call before the first Tk window.
    Windows 10 1703+: SetProcessDpiAwarenessContext(PER_MONITOR_AWARE_V2); then SetProcessDpiAwareness(2)
    (Windows 8.1+); then SetProcessDPIAware (system aware). Text and lines are then drawn at the monitor's real
    pixel density instead of being bitmap-stretched (blurry) by Windows."""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        fn = ctypes.windll.user32.SetProcessDpiAwarenessContext
        fn.restype = ctypes.c_bool
        fn.argtypes = [ctypes.c_void_p]
        if fn(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0:
            return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def display_scale(root):
    """Window scale for the monitor the app opens on: its dpi / 96 on Windows (the process is DPI aware), rounded to
    0.05 and kept within 1 to 3. Other systems draw at 1.0 (the X server reports a nominal dpi)."""
    if sys.platform != "win32":
        return 1.0
    try:
        sc = float(root.winfo_fpixels("1i")) / 96.0
    except Exception:
        return 1.0
    return min(3.0, max(1.0, round(sc * 20) / 20.0))


def work_area(root):
    """(left, top, right, bottom) of the work area (screen minus taskbar) of the monitor the window is on, in
    physical px. Windows: MonitorFromWindow / GetMonitorInfoW (multi-monitor safe), falling back to the monitor
    under the pointer, then SPI_GETWORKAREA. Other systems: the whole screen."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                            ("dwFlags", wintypes.DWORD)]
            u = ctypes.windll.user32
            u.MonitorFromWindow.restype = ctypes.c_void_p
            u.MonitorFromWindow.argtypes = [ctypes.c_void_p, wintypes.DWORD]
            u.MonitorFromPoint.restype = ctypes.c_void_p
            u.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
            u.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
            mon = None
            try:
                hwnd = int(root.wm_frame(), 16)
                mon = u.MonitorFromWindow(ctypes.c_void_p(hwnd), 2)      # MONITOR_DEFAULTTONEAREST
            except Exception:
                mon = None
            if not mon:
                pt = wintypes.POINT()
                u.GetCursorPos(ctypes.byref(pt))
                mon = u.MonitorFromPoint(pt, 2)
            mi = MONITORINFO()
            mi.cbSize = ctypes.sizeof(MONITORINFO)
            if mon and u.GetMonitorInfoW(mon, ctypes.byref(mi)):
                r = mi.rcWork
                return r.left, r.top, r.right, r.bottom
            r = wintypes.RECT()
            if u.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0):                 # SPI_GETWORKAREA
                return r.left, r.top, r.right, r.bottom
        except Exception:
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def window_frame_extra(root):
    """(extra width, extra height) the window frame and title bar add around the client area, in physical px."""
    if sys.platform == "win32":
        try:
            import ctypes
            gm = ctypes.windll.user32.GetSystemMetrics
            pad = gm(92)                                    # SM_CXPADDEDBORDER
            bx = gm(32) + pad                               # SM_CXSIZEFRAME
            by = gm(33) + pad                               # SM_CYSIZEFRAME
            cap = gm(4)                                     # SM_CYCAPTION
            return 2 * bx, cap + 2 * by
        except Exception:
            pass
    return 0, 0


def place_initial_window(root, base=(1440, 900), grow=1.2, scale=1.0, margin=24):
    """Size the window to base x grow (logical px, times the display scale), clamped to the monitor's work area minus
    a margin, and center it there. Call while the window is withdrawn; returns the geometry string."""
    root.update_idletasks()
    left, top, right, bottom = work_area(root)
    ex, ey = window_frame_extra(root)
    m = int(round(margin * scale))
    aw, ah = (right - left) - 2 * m - ex, (bottom - top) - 2 * m - ey
    w = int(min(round(base[0] * grow * scale), max(320, aw)))
    h = int(min(round(base[1] * grow * scale), max(240, ah)))
    x = left + max(0, ((right - left) - (w + ex)) // 2)
    y = top + max(0, ((bottom - top) - (h + ey)) // 2)
    geo = f"{w}x{h}+{x}+{y}"
    root.minsize(min(int(round(1280 * scale)), w), min(int(round(720 * scale)), h))
    root.geometry(geo)
    return geo


def pick_family(available, candidates):
    low = {a.lower(): a for a in available}
    for c in candidates:
        if c.lower() in low:
            return low[c.lower()]
    return candidates[-1]


def guard_font_deletion(root):
    """tkinter.Font.__del__ calls into Tcl ("font delete"). A comparison runs on a worker thread, and if that thread's
    allocations trigger garbage collection of a Font whose window was already destroyed, the Tcl call from the worker
    waits on the Tcl lock while the main thread may be waiting on the GIL: a stall of many seconds. Destroyed Fonts are
    therefore kept referenced until the main thread releases them (release_closed_fonts, from the main-thread poll)."""
    import tkinter.font as tkfont
    if getattr(tkfont.Font, "_able_guarded", False):
        return
    orig = tkfont.Font.__del__
    main = threading.main_thread()

    def safe_del(self):
        if threading.current_thread() is main:
            orig(self)
            return
        _CLOSED_FONTS.append(self)
        self.delete_font = False   # a later main-thread collection must not delete a name Tcl may have reused

    tkfont.Font.__del__ = safe_del
    tkfont.Font._able_guarded = True


_CLOSED_FONTS = []


def release_closed_fonts():
    """Main thread only: drop Fonts parked by guard_font_deletion. Their Tcl font is left to the interpreter, which
    frees it when the window is destroyed, so no Tcl call is made here."""
    if threading.current_thread() is threading.main_thread():
        _CLOSED_FONTS.clear()


class Fonts:
    def __init__(self, root):
        import tkinter.font as tkfont
        self.tkfont = tkfont
        guard_font_deletion(root)
        load_bundled_fonts(default_fonts_dir())
        avail = list(tkfont.families(root))
        # Geist for all UI text, Geist Mono for code, XPath, DMC and XML; Segoe UI and Consolas on Windows otherwise.
        self.sans = pick_family(avail, ["Geist", "Segoe UI", "Arial", "Liberation Sans", "DejaVu Sans"])
        self.mono = pick_family(avail, ["Geist Mono", "Consolas", "Cascadia Mono", "Liberation Mono", "DejaVu Sans Mono"])
        self.fallbacks = []
        for want, got in (("Geist", self.sans), ("Geist Mono", self.mono)):
            if got.lower() != want.lower():
                self.fallbacks.append((want, got))
                FONT_STATUS["fallbacks"].append((want, got))
                font_log("warn", f"{want} not available (bundled fonts folder {default_fonts_dir()}); using {got}")
        # DATUM cover wordmark is Geist SemiBold. After AddFontResourceEx, Windows often exposes
        # that file as the family "Geist SemiBold". Fontconfig usually merges it into "Geist",
        # which Tk can only select as Regular or Bold, so Bold is the closest available weight.
        self.title = pick_family(avail, ["Geist SemiBold", "Geist", self.sans])
        if self.title.lower() == "geist semibold":
            self.title_weight = "normal"
        elif self.title.lower() == "geist":
            self.title_weight = "bold"
        else:
            self.title_weight = "bold"
        self._cache = {}
        self.scale = 1.0

    def get(self, kind="sans", px=13, weight="normal", italic=False):
        size = -max(1, int(round(px * self.scale)))
        key = (kind, size, weight, italic)
        if key not in self._cache:
            fam = {"sans": self.sans, "mono": self.mono, "title": self.title}[kind]
            self._cache[key] = self.tkfont.Font(family=fam, size=size, weight=weight,
                                                slant="italic" if italic else "roman")
        return self._cache[key]

    def width(self, text, *a, **k):
        return self.get(*a, **k).measure(text)

    def pt_to_px(self, pt):
        """Convert typographic points to pixels at the 96 dpi reference, then apply the app scale.
        24 pt is 32 px at 96 dpi, the same conversion used for the title size."""
        return (pt * 96.0 / 72.0) * self.scale

    def get_raw(self, family, tk_size, weight="normal", italic=False):
        key = ("raw", family, tk_size, weight, italic)
        if key not in self._cache:
            self._cache[key] = self.tkfont.Font(family=family, size=tk_size, weight=weight,
                                                slant="italic" if italic else "roman")
        return self._cache[key]

    def fit_width(self, text, family, target_width, weight="bold", italic=True, min_px=4, max_px=200):
        """Binary search Tk pixel sizes (negative size) so measure(text) is as close as possible to target_width."""
        def meas(px):
            return self.get_raw(family, -int(px), weight, italic).measure(text)

        lo, hi = int(min_px), int(max_px)
        best_px = lo
        best_w = meas(lo)
        best_d = abs(best_w - target_width)
        while lo <= hi:
            mid = (lo + hi) // 2
            w = meas(mid)
            d = abs(w - target_width)
            if d < best_d or (d == best_d and mid > best_px):
                best_px, best_w, best_d = mid, w, d
            if w < target_width:
                lo = mid + 1
            elif w > target_width:
                hi = mid - 1
            else:
                break
        for px in range(max(int(min_px), best_px - 4), min(int(max_px), best_px + 5)):
            w = meas(px)
            d = abs(w - target_width)
            if d < best_d or (d == best_d and px > best_px):
                best_px, best_w, best_d = px, w, d
        font = self.get_raw(family, -best_px, weight, italic)
        return font, -best_px, best_w

def icon_search_dirs():
    """Folders that may hold app.ico / app.png: PyInstaller datas, the exe folder, then the app source."""
    dirs = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            dirs.append(os.path.join(meipass, "icon"))
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        # One-folder builds keep datas in _internal. The exe folder itself has no icon copy.
        dirs.append(os.path.join(exe_dir, "_internal", "icon"))
        dirs.append(os.path.join(exe_dir, "icon"))
    dirs.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icon"))
    out, seen = [], set()
    for d in dirs:
        key = os.path.normcase(os.path.abspath(d))
        if key not in seen:
            seen.add(key)
            out.append(d)
    return out


def rules_icon_path(name):
    """First existing footer rules-button PNG. Frozen datas live under _MEIPASS/icon or _internal/icon."""
    folders = icon_search_dirs()
    for folder in folders:
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            return path
    if folders:
        return os.path.join(folders[-1], name)
    return name


def _toplevel_hwnd(root):
    """Win32 HWND for a Tk toplevel (outer frame), or 0."""
    if sys.platform != "win32":
        return 0
    import ctypes
    root.update_idletasks()
    hwnd = int(root.winfo_id())
    parent = ctypes.windll.user32.GetParent(hwnd)
    return int(parent or hwnd)


def apply_window_chrome(root, dark):
    """Match the Windows title bar to the theme (DWM immersive dark mode).

    S1KV gets this from color-scheme in WebView2; ABLE is Tk, so the caption is set here.
    Call this at the end of the GUI fade so the title bar pops after the canvas, like S1KV.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        hwnd = _toplevel_hwnd(root)
        if not hwnd:
            return False
        value = wintypes.DWORD(1 if dark else 0)
        dwm = ctypes.windll.dwmapi
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE (Windows 10 1903+); 19 on an earlier build.
        for attr in (20, 19):
            if dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                return True
    except Exception:
        return False
    return False


def capture_window_photo(root):
    """Snapshot the toplevel client area as a Tk PhotoImage (Windows BitBlt → PPM). None on failure."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        import tempfile
        import tkinter as tk
        from ctypes import wintypes

        hwnd = _toplevel_hwnd(root)
        if not hwnd:
            return None
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        rect = wintypes.RECT()
        if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
            return None
        w, h = int(rect.right - rect.left), int(rect.bottom - rect.top)
        if w < 2 or h < 2:
            return None
        hdc = user32.GetDC(hwnd)
        if not hdc:
            return None
        mem = gdi32.CreateCompatibleDC(hdc)
        bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
        old = gdi32.SelectObject(mem, bmp)
        # SRCCOPY
        gdi32.BitBlt(mem, 0, 0, w, h, hdc, 0, 0, 0x00CC0020)

        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [
                ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD),
            ]

        class BITMAPINFO(ctypes.Structure):
            _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

        # 32bpp avoids row padding and lets BGR→RGB use slice assignment (~4ms vs ~200ms Python loops).
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h  # top-down
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        buf = (ctypes.c_ubyte * (w * h * 4))()
        gdi32.GetDIBits(mem, bmp, 0, h, ctypes.byref(buf), ctypes.byref(bmi), 0)
        gdi32.SelectObject(mem, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(hwnd, hdc)
        bgra = bytes(buf)
        rgb = bytearray(w * h * 3)
        rgb[0::3] = bgra[2::4]
        rgb[1::3] = bgra[1::4]
        rgb[2::3] = bgra[0::4]
        # Tk PhotoImage reads PPM from a file reliably (base64 data= path failed on this build).
        fd, path = tempfile.mkstemp(suffix=".ppm")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(b"P6\n%d %d\n255\n" % (w, h))
                fh.write(rgb)
            img = tk.PhotoImage(master=root, file=path)
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
        return img
    except Exception:
        return None


def set_window_alpha(hwnd, alpha):
    """0..255 layered-window alpha. Returns False when unsupported."""
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        LWA_ALPHA = 0x00000002
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED)
        return bool(user32.SetLayeredWindowAttributes(hwnd, 0, int(alpha) & 255, LWA_ALPHA))
    except Exception:
        return False


def client_screen_origin(root):
    """Screen (x, y) of the toplevel client area's top-left, or (None, None)."""
    if sys.platform != "win32":
        return None, None
    try:
        import ctypes
        from ctypes import wintypes
        hwnd = _toplevel_hwnd(root)
        if not hwnd:
            return None, None
        pt = wintypes.POINT(0, 0)
        if not ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt)):
            return None, None
        return int(pt.x), int(pt.y)
    except Exception:
        return None, None


def apply_window_icon(root):
    """Set the window and taskbar icon from bundled app.ico / app.png. No-op if the files are missing."""
    ico = png = None
    for d in icon_search_dirs():
        if ico is None:
            cand = os.path.join(d, "app.ico")
            if os.path.isfile(cand):
                ico = cand
        if png is None:
            cand = os.path.join(d, "app.png")
            if os.path.isfile(cand):
                png = cand
        if ico and png:
            break
    if sys.platform == "win32" and ico:
        try:
            root.iconbitmap(ico)
        except Exception:
            pass
    image = None
    if png:
        try:
            import tkinter as tk

            class _IconPhoto(tk.PhotoImage):
                def __del__(self):
                    try:
                        self.tk.call('image', 'delete', self.name)
                    except Exception:
                        pass

            image = _IconPhoto(file=png)
            root.iconphoto(True, image)
        except Exception:
            image = None
    if image is not None:
        root._able_icon_image = image
    return ico, png
