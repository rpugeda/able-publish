"""Entry point for Evaluate.exe (Analytic BREX Layer Evaluator (ABLE) desktop app)."""
import sys

sys.dont_write_bytecode = True

import tkinter as tk  # noqa: E402

from able.gui import AbleApp, BASE_WINDOW, WINDOW_GROW  # noqa: E402
from able.session import app_dir  # noqa: E402
from able.theme import enable_windows_dpi, load_bundled_fonts, place_initial_window  # noqa: E402
import os  # noqa: E402


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    enable_windows_dpi()
    load_bundled_fonts(os.path.join(app_dir(), "fonts"))
    root = tk.Tk()
    root.withdraw()
    app = AbleApp(root)
    # Paint the opposite theme first so the opening crossfade has a start frame.
    # begin_initial_transition toggles back to the theme AbleApp was constructed with.
    app.theme = "dark" if app.theme == "light" else "light"
    # 20 % larger than the earlier 1440 x 900 (at the display scale), clamped to the work area, centered on the
    # monitor the window opens on (December 5, 2026)
    place_initial_window(root, BASE_WINDOW, WINDOW_GROW, app.fonts.scale)
    root.deiconify()
    # optional: files given on the command line fill the slots in order
    files = [a for a in argv if not a.startswith("--")]
    if files:
        for k, p in zip(app.slot_keys(), files):
            app.load_slot(k, p)
    elif app.mode == "layers":
        # Launch with Layer 1 and Layer 2 already on the built-in BREX baselines.
        from able.session import builtin_brex, demo_brex
        for k, path in (("L1", builtin_brex()), ("L2", demo_brex("L2"))):
            if path:
                app.load_slot(k, path)
    # Flush the map redraw (opposite theme) before arming the crossfade, so a
    # queued Configure cannot cancel the opening transition.
    root.update()
    app.schedule_initial_transition()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
