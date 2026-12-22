# PyInstaller spec for Evaluate.exe (Analytic BREX Layer Evaluator (ABLE) desktop app), Windows, one folder.
# Run on the developer's PC with 64-bit Python 3.13 (from the app source folder):
#   py -3.13 -B -m PyInstaller --noconfirm --distpath dist --workpath build packaging_build\Evaluate.spec
# The GUI needs tkinter (included in the python.org Windows installer). No third-party packages.
# Resource folders: fonts and schemas next to the exe; builtin under _internal/builtin (Build-AblePackage.ps1).
# The app finds builtin through app_dir()/_internal/builtin.
# The static Geist and Geist Mono faces the GUI draws with (able.theme.GUI_FONT_FILES) and their OFL.txt are
# also bundled in datas as fonts/, so the window keeps Geist even if the fonts folder beside the exe is missing.
# The variable faces stay out of datas: the HTML report embeds them only from the folder next to the package.
# The approved ABLE app icon (concept A) is icon/app.ico; it is also bundled in datas as icon/ for the window icon.
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, os.pardir))
ICON = os.path.join(ROOT, "icon", "app.ico")
ICON_PNG = os.path.join(ROOT, "icon", "app.png")
RULES_LIGHT = os.path.join(ROOT, "icon", "rules_light.png")
RULES_DARK = os.path.join(ROOT, "icon", "rules_dark.png")
ICON_DATAS = []
if os.path.isfile(ICON):
    ICON_DATAS.append((ICON, "icon"))
if os.path.isfile(ICON_PNG):
    ICON_DATAS.append((ICON_PNG, "icon"))
# Footer rules button: cream plate in light theme, dark plate in dark theme.
for _rules_png in (RULES_LIGHT, RULES_DARK):
    if not os.path.isfile(_rules_png):
        raise SystemExit(f"missing rules button icon: {_rules_png}")
    ICON_DATAS.append((_rules_png, "icon"))

import ast

FONTS = os.path.join(ROOT, "fonts")
FONT_DATAS = []
with open(os.path.join(ROOT, "able", "theme.py"), encoding="utf-8") as _fh:
    for _node in ast.parse(_fh.read()).body:
        if isinstance(_node, ast.Assign) and any(getattr(_t, "id", "") == "GUI_FONT_FILES" for _t in _node.targets):
            for _fn in ast.literal_eval(_node.value) + ("OFL.txt",):
                _p = os.path.join(FONTS, _fn)
                if not os.path.isfile(_p):
                    raise SystemExit(f"missing bundled font file: {_p}")
                FONT_DATAS.append((_p, "fonts"))
if not FONT_DATAS:
    raise SystemExit("GUI_FONT_FILES not found in able/theme.py")

a = Analysis(
    [os.path.join(ROOT, "align_brex.py")],
    pathex=[ROOT],
    binaries=[],
    datas=ICON_DATAS + FONT_DATAS + [
        (os.path.join(ROOT, "able", "reports", "template_able.xlsx"), "reports"),
        (os.path.join(ROOT, "able", "reports", "template_able2.xlsx"), "reports"),
    ],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["jsonschema", "numpy", "PIL", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Evaluate",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=ICON if os.path.isfile(ICON) else None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Evaluate")
